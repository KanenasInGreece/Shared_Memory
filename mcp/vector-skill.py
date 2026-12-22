# /// script
# requires-python = ">=3.10"
# dependencies = ["fastmcp==4.1.2", "httpx==0.28.1", "certifi==2026.10.23"]
# ///
#
# PEP 723 inline metadata: the connector declares its own dependencies, so the
# spawn line is `uv run --no-project <this file>`. The versions above are the
# ones `requirements-mcp.lock` pins, checked by tests/test_mcp_spawn_lines_pinned.py.
# certifi is not imported here: it is httpx's CA bundle, pinned so a cached
# environment cannot keep a bundle that trusts the compromised emSign ECC
# Root CA - G3 (GHSA-6q48-6c7w-9gw2).
#
# `--with-requirements requirements-mcp.lock` resolves the lock relative to the
# spawning process's working directory, and an MCP host spawns stdio servers
# from a directory nobody documents. Inline metadata travels with the script, so
# it cannot be aimed at another file.
"""
Vector Skill — MCP server exposing the shared memory to an MCP host (LM Studio).

THIN CLIENT (ADR-014). This process owns no database connections. Every
operation is an HTTP call to the Hive-Mind Gateway on :8888, which is the single
component that talks to Postgres and Neo4j.

A client that queried the stores directly would apply no read-visibility
predicate, would drift from the one retrieval chain, and would need server-only
modules it is not shipped. So search, graph queries, lineage and saves all go
through the gateway, and this file holds rendering plus the MCP tool surface.

MCP tools: hybrid_search_and_rerank, save_artifact, save_decision,
save_retrospective, supersede, review_hold, check_memory_health,
memory_telemetry, record_lineage, graph_query.

OUTCOME PARITY with the CLI skill (memory_bridge.py): the same input stores the
same record and gets the same JSON reply through either door. Each tool
returns, as a JSON string, the object the CLI prints for its twin, except
check_memory_health, which returns /health plus `role` and `client`. The
connection follows the CLI's rule too, so the gateway can read the calling
account (this server process's account, not the person in the chat) from the
socket peer:

  COORDINATOR_UDS   the gateway's Unix socket. Unset: $XDG_RUNTIME_DIR (or /tmp)
                    /shared-memory-gw.sock when that path is a socket owned by
                    this user, else TCP. Empty: always TCP. A value set here is
                    used as given. The bearer token is sent either way.
"""
import asyncio
import concurrent.futures
import json
import logging
import os
import re
import stat
import sys
from datetime import datetime
from typing import Annotated

import httpx
from fastmcp import FastMCP
from pydantic import BeforeValidator

# ── Client-scoped credentials ────────────────────────────────────────────────
# This client may hold only its own AGENT_TOKEN and the gateway URL, so a .env
# carrying any of these server keys is refused rather than loaded, because it
# would hand this process every other agent's credentials.
# VECTOR_SKILL_ENV names another file, and a host that injects AGENT_TOKEN
# through its own config block needs no file at all.
_SERVER_ONLY_KEYS = frozenset({"AGENT_TOKENS", "PG_PASSWORD", "NEO4J_PASSWORD"})

# The key is the text before the first "=", with an optional `export` of any
# casing stripped, so a shell-sourceable line is classified by its key rather
# than by a substring that could also appear inside an unrelated value.
_ENV_KEY_RE = re.compile(r"^(?:export\s+)?([^=\s]+)\s*=", re.IGNORECASE)


_EXPORT_PREFIX_RE = re.compile(r"^export\s+", re.IGNORECASE)


def _strip_export_prefix(key: str) -> str:
    """Drop a leading shell ``export`` from a .env key so ``export AGENT_TOKENS`` is still classified as a secret."""
    s = key
    while s and (s[0].isspace() or s[0] == "﻿"):
        s = s[1:]
    s = _EXPORT_PREFIX_RE.sub("", s, count=1)
    while s and (s[0].isspace() or s[0] == "﻿"):
        s = s[1:]
    return s


def _strip_balanced_quotes(value: str) -> str:
    """Strip one matching pair of surrounding quotes from a .env value, and leave every other quote untouched."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        return value[1:-1]
    return value


def _looks_like_server_env(path: str) -> bool:
    """True when this .env is the framework's rather than a client's; an unreadable file is not treated as one, since the loader will fail to read it anyway."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                stripped = line.lstrip().lstrip("﻿")
                if not stripped or stripped.startswith("#"):
                    continue
                m = _ENV_KEY_RE.match(stripped)
                if not m:
                    continue
                key = m.group(1).strip().upper()
                if key in _SERVER_ONLY_KEYS:
                    return True
    except OSError:
        return False
    return False


# AGENT_TOKEN from the file stays in this variable, never in os.environ where
# /proc and child processes would see it, and an operator export still wins
# (fact:1816: this door used to export its whole .env, token included).
_AGENT_TOKEN_FROM_FILE = ""

# Same secret names as the server, pinned by test_client_secret_mirror_parity.py, because this client ships alone and a missed name would land in os.environ.
_CLIENT_KNOWN_SECRET_NAMES = {
    "PG_PASSWORD", "NEO4J_PASSWORD", "TAVILY_API_KEY", "AGENT_TOKENS",
    "BACKUP_ADMIN_TOKEN", "PG_CONN",
}
_CLIENT_SECRET_SUFFIXES = (
    "_PASSWORD", "_TOKEN", "_API_KEY", "_SECRET", "_KEY",
    "_CREDENTIAL", "_CREDENTIALS",
)


def _client_key_norm(name: str) -> str:
    """Strip a leading or trailing BOM and whitespace in either order, then upper-case, matching the server key normaliser."""
    s = name
    while s and (s[0].isspace() or s[0] == "﻿"):
        s = s[1:]
    while s and (s[-1].isspace() or s[-1] == "﻿"):
        s = s[:-1]
    return s.upper()


def _is_client_secret_key(name: str) -> bool:
    """True when this name must stay out of os.environ; AGENT_TOKEN is excluded because it has its own private variable, and the check normalises the name first."""
    key_norm = _client_key_norm(name)
    if key_norm == "AGENT_TOKEN":
        return False
    if key_norm in _CLIENT_KNOWN_SECRET_NAMES:
        return True
    return key_norm.endswith(_CLIENT_SECRET_SUFFIXES)


_ENV_PATH = os.environ.get("VECTOR_SKILL_ENV", "").strip() or os.path.join(
    os.path.dirname(os.path.realpath(__file__)), ".env")


def _load_env_manually(path: str) -> None:
    """Parse this client's `.env` with the gateway's rules: a value runs to the end of its line, an inline hash stays in the value, and an unbalanced quote does not swallow the next line.

    The parser is written out here rather than imported so a missing
    dependency can never make the loader silently no-op.
    """
    global _AGENT_TOKEN_FROM_FILE
    try:
        # utf-8-sig, matching memory_bridge.py: a BOM would otherwise stick to
        # the first key, and the per-key strip below catches one left mid-file.
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, val = line.partition("=")
                # Strip `export` before classifying, or the key of an
                # `export AGENT_TOKENS=` line matches neither the token
                # diversion nor the secret list.
                key = _strip_export_prefix(key).strip()
                val = _strip_balanced_quotes(val.strip())
                if not key:
                    continue
                # One normalised form classifies the key, and the stored name
                # keeps the caller's casing. This catches every case variant of
                # the token, which memory_bridge.py diverts case-sensitively.
                key_norm = _client_key_norm(key)
                if key_norm == "AGENT_TOKEN":
                    if not _AGENT_TOKEN_FROM_FILE:
                        _AGENT_TOKEN_FROM_FILE = val
                    continue
                if _is_client_secret_key(key_norm):
                    continue
                if key not in os.environ:   # first definition wins
                    os.environ[key] = val
    except OSError:
        pass  # absent file = rely on externally-set env vars


if os.path.isfile(_ENV_PATH) and _looks_like_server_env(_ENV_PATH):
    sys.stderr.write(
        f"[rag-orchestrator] refusing to load {_ENV_PATH}: it holds "
        "server-only keys (AGENT_TOKENS / PG_PASSWORD / NEO4J_PASSWORD), so "
        "it is the framework env, not this client's. Give this MCP client its "
        "own directory with its own .env containing only AGENT_TOKEN (and "
        "optionally COORDINATOR_URL / AGENT_ID), set VECTOR_SKILL_ENV to that "
        "file, or inject AGENT_TOKEN via the MCP host's own env block.\n")
else:
    _load_env_manually(_ENV_PATH)

# Configure logging to stderr for MCP visibility
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("RAG_Orchestrator")

mcp = FastMCP("Local_RAG_Orchestrator")

# The one endpoint this process talks to. Env-overridable like every other
# endpoint in the framework — never assume the bundled port layout.
COORDINATOR_BASE = os.environ.get("COORDINATOR_URL", "http://localhost:8888")
AGENT_ID = os.environ.get("AGENT_ID", "vector_skill")

# API_VERSION is the wire contract; bump only when shape, auth, routes, or a monitor
# contract change breaks older clients. v6: entries carry text, text_is, full_record.
API_VERSION = 7
VERSION = "1.2.20"
CLIENT_VERSION_HEADER = "X-SM-Api-Version"
# Framework build, separate from api_version, so two clients on the same wire contract can still be counted apart in clients.versions_seen.
CLIENT_BUILD_HEADER = "X-Shared-Memory-Client"

# Outcome states, not valence: 'reversed' drives the supersession cascade; nuance goes in notes.
RETRO_RATINGS = ("validated", "mixed", "refined", "pending", "reversed")
# A record id is unique only within its table, so a reference is qualified (decision 822: a bare integer off a summary resolved against the facts table and returned an unrelated record).
RECORD_TYPES = ("fact", "decision", "retrospective", "summary", "insight")

CALL_TIMEOUT = httpx.Timeout(30.0, connect=5.0)


def _uds_path() -> str | None:
    """The Unix socket that lets the gateway read this account via SO_PEERCRED, or None when COORDINATOR_UDS is empty or the default socket is absent."""
    p = os.environ.get("COORDINATOR_UDS")
    if p is None:
        base = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
        cand = os.path.join(base, "shared-memory-gw.sock")
        # The default path is trusted only as a socket this user owns, because any local user can create /tmp/shared-memory-gw.sock and the bearer token goes to whatever listens there.
        try:
            st = os.stat(cand)
            p = cand if stat.S_ISSOCK(st.st_mode) and st.st_uid == os.getuid() else ""
        except OSError:
            p = ""
    return p or None


def _async_client(timeout: float) -> "httpx.AsyncClient":
    """The one place this process builds a gateway client: over the socket when one is configured or present, over TCP otherwise, and never reading proxy settings from the environment."""
    uds = _uds_path()
    if uds:
        return httpx.AsyncClient(timeout=timeout, transport=httpx.AsyncHTTPTransport(uds=uds, trust_env=False), trust_env=False)
    return httpx.AsyncClient(timeout=timeout, trust_env=False)

# The search wait comes from /health projections, not a fixed 60s (fact:1112: the shipped client used a fixed wait and reported a live gateway as down).
HEALTH_PROBE_TIMEOUT_S    = float(os.environ.get("HEALTH_PROBE_TIMEOUT_S", "3"))
SEARCH_TIMEOUT_S          = float(os.environ.get("SEARCH_TIMEOUT_S", "0") or 0)
SEARCH_TIMEOUT_FLOOR_S    = float(os.environ.get("SEARCH_TIMEOUT_FLOOR_S", "30"))
SEARCH_TIMEOUT_MAX_S      = float(os.environ.get("SEARCH_TIMEOUT_MAX_S", "300"))
SEARCH_TIMEOUT_FALLBACK_S = float(os.environ.get("SEARCH_TIMEOUT_FALLBACK_S", "120"))
SEARCH_SAFETY_FACTOR      = float(os.environ.get("SEARCH_SAFETY_FACTOR", "1.5"))
SEARCH_OVERHEAD_S         = float(os.environ.get("SEARCH_OVERHEAD_S", "15"))


def search_ceiling(capability: dict | None, capacity: dict | None = None) -> float:
    """Seconds to wait for a search, matching memory_bridge.search_ceiling; a mixed or unknown encoder pair floors at SEARCH_TIMEOUT_FALLBACK_S (fact:1560: an unknown backend cost is not a zero cost)."""
    if SEARCH_TIMEOUT_S > 0:
        return SEARCH_TIMEOUT_S

    projected, probed, unknown = 0.0, False, False
    for backend in ("reranker", "embedder"):
        block = (capability or {}).get(backend)
        if not isinstance(block, dict) or not block:
            unknown = True
            continue
        try:
            value = float(block.get("projected_full_payload_s") or 0)
        except (TypeError, ValueError):
            value = 0.0
        if value > 0:
            projected += value
            probed = True
        elif block.get("status") in ("failing", "auth_failed") or block.get("projection_stale"):
            unknown = True   # this backend's real cost is unknown, not zero

    if not probed:
        derived = SEARCH_TIMEOUT_FALLBACK_S
    else:
        # Postgres vector search, the graph traversal and response assembly sit
        # outside both probes, so they are ADDED rather than scaled.
        floor = SEARCH_TIMEOUT_FALLBACK_S if unknown else SEARCH_TIMEOUT_FLOOR_S
        derived = max(floor, projected * SEARCH_SAFETY_FACTOR + SEARCH_OVERHEAD_S)

    capacity_derived = (capacity or {}).get("derived")
    if isinstance(capacity_derived, dict):
        client_ceiling_s = capacity_derived.get("client_ceiling_s")
        if isinstance(client_ceiling_s, (int, float)) and client_ceiling_s > 0:
            derived = max(derived, client_ceiling_s)
        s_max_measured_s = capacity_derived.get("s_max_measured_s")
        if isinstance(s_max_measured_s, (int, float)) and s_max_measured_s > 0:
            derived = max(derived, s_max_measured_s * SEARCH_SAFETY_FACTOR + SEARCH_OVERHEAD_S)
        s_mean_s = capacity_derived.get("s_mean_s")
        if isinstance(s_mean_s, (int, float)) and s_mean_s > 0:
            derived = max(derived, s_mean_s * SEARCH_SAFETY_FACTOR + SEARCH_OVERHEAD_S)

    return min(derived, SEARCH_TIMEOUT_MAX_S)


_CAPABILITY_CACHE: dict | None = None
_CAPACITY_CACHE: dict | None = None
# Stops two searches that start in the same instant from both firing a /health request.
_HEALTH_FETCH_LOCK = asyncio.Lock()


async def _fetch_health_blocks() -> None:
    """GET /health once per process and cache both ``backend_capability`` and ``capacity`` from that one request, never raising, because sizing the search must not be what fails it.

    The call carries this client's auth headers: both blocks sit behind auth,
    so an anonymous call would silently fall back to the constant ceiling.
    """
    global _CAPABILITY_CACHE, _CAPACITY_CACHE
    if _CAPABILITY_CACHE is not None:
        return   # already attempted this process — do not retry
    async with _HEALTH_FETCH_LOCK:
        if _CAPABILITY_CACHE is not None:
            return   # a concurrent waiter already filled it while we queued
        try:
            async with _async_client(HEALTH_PROBE_TIMEOUT_S) as client:
                health = _reply_json(await client.get(f"{COORDINATOR_BASE}/health",
                                                      headers=_auth_headers()),
                                     "_fetch_health_blocks", accept_status=(503,),
                                     log_auth=False)
            block = health.get("backend_capability")
            _CAPABILITY_CACHE = block if isinstance(block, dict) else {}
            capacity = health.get("capacity")
            _CAPACITY_CACHE = capacity if isinstance(capacity, dict) else None
        except Exception:
            _CAPABILITY_CACHE = {}      # tried and got nothing; do not retry
            _CAPACITY_CACHE = None


async def _gateway_capability() -> dict | None:
    """The cached ``backend_capability`` block — see ``_fetch_health_blocks``."""
    await _fetch_health_blocks()
    return _CAPABILITY_CACHE or None


async def _gateway_capacity() -> dict | None:
    """The cached ``capacity`` block — see ``_fetch_health_blocks``. None on an
    older/unreachable gateway, or one with no derivation yet."""
    await _fetch_health_blocks()
    return _CAPACITY_CACHE


def _auth_headers() -> dict:
    """Headers for every coordinator request: the API version so the gateway can log skew, and a Bearer token read fresh on each call so an operator export wins over the file value."""
    headers = {CLIENT_VERSION_HEADER: str(API_VERSION),
               CLIENT_BUILD_HEADER: VERSION}
    # Deliberate truthiness, not a presence check: an exported empty token
    # falls back to the file value rather than suppressing the header, which is
    # the CLI door's rule too. Pinned by
    # test_exported_empty_agent_token_falls_back_to_file_token.
    token = os.environ.get("AGENT_TOKEN", "").strip() or _AGENT_TOKEN_FROM_FILE
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


_CONTENT_SIZE_WARN_BYTES = 10 * 1024


_LOG_EXECUTOR = concurrent.futures.ThreadPoolExecutor(
    max_workers=1, thread_name_prefix="sm-audit-log")


def _append_line(path: str, line: str) -> None:
    try:
        with open(path, "a") as f:
            f.write(line)
    except OSError as e:
        print(f"[WARN] shared-memory: audit log unavailable ({e})", file=sys.stderr)


def _append_log(tool: str, min_level: int, event: str, data: dict, content: str = None) -> None:
    log_level = int(os.environ.get("MEMORY_LOG_LEVEL", "0"))
    if log_level < min_level:
        return
    log_dir = os.path.expanduser(os.environ.get("MEMORY_LOG_PATH", "~/.shared-memory/logs"))
    try:
        os.makedirs(log_dir, exist_ok=True)
        entry = {"ts": datetime.now().isoformat(), "tool": tool, "event": event, **data}
        if log_level >= 4 and content is not None:
            entry["content"] = content
            if len(content.encode()) > _CONTENT_SIZE_WARN_BYTES:
                entry["content_size_warn"] = f"content is {len(content.encode())} bytes — reduce log level to avoid large logs"
        # One worker thread, because a sync append on the event loop would
        # stall every concurrent tool call and a second thread would reorder.
        _LOG_EXECUTOR.submit(_append_line,
                             os.path.join(log_dir, f"{tool}.log"),
                             json.dumps(entry) + "\n")
    except OSError as e:
        print(f"[WARN] shared-memory: audit log unavailable ({e})", file=sys.stderr)
    except Exception:
        pass  # logging must never break the save path


def _as_json(obj) -> str:
    """The text every tool returns: the object the CLI prints for its twin, serialised the way the CLI serialises it."""
    return json.dumps(obj, indent=2)


def rewrite_mcp_read_with(payload):
    """Rebuild every full_record.read_with from full_record.ref.

    The gateway emits the CLI command. This door's call is
    hybrid_search_and_rerank(refs=["<ref>"]) (decision:3501: read_with is
    the command for the door in use; decision:3001: parity is of outcome,
    not of bytes).
    """
    if isinstance(payload, dict):
        full = payload.get("full_record")
        if isinstance(full, dict) and isinstance(full.get("ref"), str):
            ref = full["ref"]
            full["read_with"] = f'hybrid_search_and_rerank(refs=["{ref}"])'
        for value in payload.values():
            rewrite_mcp_read_with(value)
    elif isinstance(payload, list):
        for item in payload:
            rewrite_mcp_read_with(item)
    return payload


def _as_read_json(obj) -> str:
    """A read tool's text: the CLI object with this door's read_with."""
    return _as_json(rewrite_mcp_read_with(obj))


def _error_obj(message: str) -> dict:
    """An error object in the CLI's shape, for a refusal this client makes before any network call."""
    return {"status": "error", "message": message}


def _auth_rejected(tool: str, log: bool = True) -> dict:
    """The one 401 object, logged under the calling tool's name so the audit trail says which call was rejected.

    It branches on whether a credential was sent, because a 401 with no
    Authorization header is a missing token rather than a rejected one.
    """
    presented = "Authorization" in _auth_headers()
    where = ("this client's own .env (beside this script, or wherever "
             "VECTOR_SKILL_ENV points), or in the MCP host's env block")
    if presented:
        if log:
            _append_log(tool, 2, "auth_failed",
                        {"hint": "Check AGENT_TOKEN matches a gateway AGENT_TOKENS entry"})
        return _error_obj(
            f"The gateway rejected this client's token. Set AGENT_TOKEN in "
            f"{where}. It must match an entry in the gateway's AGENT_TOKENS.")
    if log:
        _append_log(tool, 2, "auth_failed",
                    {"hint": "No AGENT_TOKEN was sent; the gateway requires auth"})
    return _error_obj(
        f"No AGENT_TOKEN was sent and the gateway requires "
        f"authentication. Set AGENT_TOKEN in {where}.")


class GatewayReplyError(Exception):
    """The gateway answered, and its answer was not a 2xx JSON payload; ``payload`` is the error object the caller sees.

    ``logged_event`` names the audit event the raise site already wrote, or is
    None when it wrote nothing, so a catch block does not record one refused
    call twice. It is an attribute rather than a phrase read back out of the
    message, which would tie the audit trail to wording meant to improve.
    """

    def __init__(self, payload: dict, *, logged_event: str | None = None):
        super().__init__(payload.get("message", ""))
        self.payload = payload
        self.message = payload.get("message", "")
        self.logged_event = logged_event


def _coordinator_unavailable(exc: Exception, ceiling: float | None = None) -> dict:
    """A timeout means the gateway is slow, a GatewayReplyError means it answered, and only a failed connection is unreachable (fact:1112: a fixed wait reported a live gateway as down; fact:1503: a 403 was decoded and reported as unreachable)."""
    if isinstance(exc, GatewayReplyError):
        return exc.payload
    if isinstance(exc, httpx.TimeoutException):
        waited = f"{ceiling:.0f}s" if ceiling else "the client timeout"
        return {
            "status": "error",
            "message": (
                f"Gateway did not answer within {waited} — it is most likely UP and "
                f"SLOW, not down. A search costs what the reranker costs. Read "
                f"`backend_capability` on {COORDINATOR_BASE}/health, and raise "
                f"SEARCH_TIMEOUT_S if its projection exceeds that ceiling."
            ),
        }
    uds = _uds_path()
    if uds:
        # No silent fall back to TCP: the gateway would then see a different caller.
        return {
            "status": "error",
            "message": (
                f"Memory coordinator unreachable over the socket {uds} ({exc}) — the socket "
                f"may be stale or not yours to use. This client does not fall back to TCP by "
                f"itself; set COORDINATOR_UDS= (empty) to make it use {COORDINATOR_BASE}."
            ),
        }
    return {
        "status": "error",
        "message": (
            f"Memory coordinator unreachable at {COORDINATOR_BASE} — "
            f"is hive_mind_proxy.py running? ({exc})"
        ),
    }


async def check_gateway_compat() -> dict:
    """Compare this client's api_version with /health and return compat ok, incompatible, or unknown, without raising."""
    try:
        async with _async_client(3.0) as client:
            h = _reply_json(await client.get(f"{COORDINATOR_BASE}/health",
                                             headers=_auth_headers()),
                            "check_gateway_compat", accept_status=(503,))
    except GatewayReplyError as exc:
        # The gateway answered. Marking this unreachable would send the reader to restart a
        # service that is only refusing.
        return {"reachable": True, "error": exc.payload.get("message", str(exc)),
                "compat": "unknown"}
    except Exception as exc:
        return {"reachable": False, "error": str(exc), "compat": "unknown"}

    srv = h.get("api_version")
    diag = {
        "reachable": True,
        "gateway_status":     h.get("status"),
        "gateway_version":    h.get("version"),
        "client_version":     VERSION,
        "server_api_version": srv,
        "client_api_version": API_VERSION,
    }
    if "agent" in h:
        diag["agent"] = h.get("agent")
    diag["role"] = _role_diagnosis(h)
    if srv is None:
        diag["compat"]  = "unknown"
        diag["warning"] = (
            "Gateway does not report api_version — it predates the version "
            "contract. Upgrade the gateway (git pull + restart)."
        )
    elif srv != API_VERSION:
        lag = "client (re-sync the skill)" if srv < API_VERSION else "gateway (git pull + restart)"
        diag["compat"]  = "incompatible"
        diag["warning"] = (
            f"API contract skew: client speaks v{API_VERSION}, gateway speaks v{srv}. "
            f"Upgrade the {lag}."
        )
    else:
        diag["compat"] = "ok"
    return diag


async def _warn_on_skew(result: dict) -> dict:
    """On an error result, attach a version-skew warning from /health when the two sides disagree, as the CLI does."""
    if not isinstance(result, dict) or result.get("status") != "error":
        return result
    diag = await check_gateway_compat()
    if diag.get("compat") in ("incompatible", "unknown") and diag.get("warning"):
        print(f"[WARN] shared-memory: {diag['warning']}", file=sys.stderr)
        result["version_warning"] = diag["warning"]
    return result


def _body_snippet(r, limit: int = 200) -> str:
    """A short, whitespace-collapsed piece of the response body, or "". Never
    raises: this runs on the error path, where a second failure would replace a
    diagnosis with a traceback."""
    try:
        # Gateway-controlled text bound for a terminal, so control characters
        # are stripped before the collapse and the cap.
        return " ".join(_clean_gateway_text(r.text or "").split())[:limit]
    except Exception:
        return ""


# COORDINATOR_BASE is env-overridable, so the gateway's own words are capped
# and stripped before they reach a log or a terminal. The longest message any
# deployed refusal emits measured 378 characters, so this cap truncates only a
# body no deployed path produces.
_GATEWAY_MESSAGE_MAX = 600


def _clean_gateway_text(msg: str) -> str:
    """Strip ASCII control characters, keeping newline and tab, then cap the length, because an ANSI escape printed to a terminal can rewrite the line the operator is reading."""
    cleaned = "".join(
        ch for ch in msg
        if ch in ("\n", "\t") or (ord(ch) >= 32 and ord(ch) != 127)
    )
    return cleaned.strip()[:_GATEWAY_MESSAGE_MAX]


def _gateway_message(r) -> str | None:
    """The gateway's own ``message`` when the body is JSON and carries one, capped and control-stripped, with a decode failure returned as a result rather than raised into the transport handler."""
    try:
        body = r.json()
    except Exception:
        return None
    if isinstance(body, dict):
        msg = body.get("message") or body.get("error")
        if isinstance(msg, str) and msg.strip():
            return _clean_gateway_text(msg) or None
    return None


def _error_token(body: object) -> str | None:
    """The body's error token when it is a single word distinct from the sentence, so a 403 can name decision_not_visible beside the gateway's own words."""
    if not isinstance(body, dict):
        return None
    code = body.get("error")
    if not isinstance(code, str) or not code.strip():
        return None
    token = code.strip()
    message = body.get("message")
    if isinstance(message, str) and message.strip() == token:
        return None
    if " " in token:
        return None
    return token


def _refusal_object(message: str, parsed: object) -> dict:
    """The error object for a 4xx, carrying the gateway's own error code and every other machine-readable field it sent, because a caller branches on those and the sentence alone loses them (P5)."""
    out: dict = {"status": "error"}
    code = _error_token(parsed)
    if code:
        out["error"] = code
    out["message"] = message
    if isinstance(parsed, dict):
        for key, value in parsed.items():
            if key not in ("status", "message", "error"):
                out[key] = value
    return out


def _reply_json(r, tool: str, accept_status: tuple = (), log_auth: bool = True) -> dict:
    """Decode JSON only after the status class is known (fact:1503)."""
    # _auth_rejected has already logged `auth_failed`, which is what
    # `logged_event` tells the catch block.
    if r.status_code == 401:
        raise GatewayReplyError(_auth_rejected(tool, log_auth),
                                logged_event="auth_failed" if log_auth else None)

    # The gateway's own words come before this client's framing.
    # The error code is part of that answer: decision_not_visible is not a role refusal, and the sentence alone hides the code.
    if r.status_code == 403:
        detail = _gateway_message(r) or _body_snippet(r)
        try:
            parsed = r.json()
        except Exception:
            parsed = None
        code = _error_token(parsed)
        if code and detail:
            head = f"Gateway refused this request (HTTP 403 {code}): {detail}"
        elif detail:
            head = f"Gateway refused this request (HTTP 403): {detail}"
        else:
            head = "Gateway refused this request (HTTP 403)."
        message = (f"{head} — the gateway ANSWERED and the credential was ACCEPTED, so "
                   f"this is an authorization refusal, not an authentication failure "
                   f"and not a transport fault.")
        raise GatewayReplyError(_refusal_object(message, parsed))

    if r.status_code == 409:
        try:
            parsed = r.json()
            if isinstance(parsed, dict) and parsed.get("error") == "decision_loses_last_ground":
                return parsed
        except Exception:
            pass

    if r.status_code >= 400 and r.status_code not in accept_status:
        try:
            parsed = r.json()
        except Exception:
            parsed = None
        if isinstance(parsed, dict) and parsed.get("error") == "refs_invalid":
            return parsed
        detail = _gateway_message(r) or _body_snippet(r) or "(empty body)"
        message = (f"Gateway answered HTTP {r.status_code}: {detail} — it is UP at "
                   f"{COORDINATOR_BASE} and refused or failed this request.")
        if r.status_code < 500:
            raise GatewayReplyError(_refusal_object(message, parsed))
        raise GatewayReplyError(_error_obj(message))

    try:
        return r.json()
    except Exception as exc:
        raise GatewayReplyError(_error_obj(
            f"Gateway answered HTTP {r.status_code} at {COORDINATOR_BASE} with a body this "
            f"client could not parse as JSON ({exc}). The gateway is LIVE and ANSWERED "
            f"— this is a malformed reply, not a transport fault. Body began: "
            f"{_body_snippet(r, 120) or '(empty)'}")) from exc


_PLACEHOLDER_CANONICAL = frozenset({
    "operator acknowledged",
    "operator reason",
    "operator words",
    "operator confirmed",
    "placeholder",
    "todo",
    "tbd",
    "none",
    "n/a",
})
_ACK_TRAILING_PUNCT = re.compile(r"""[\s.,;:!?"'`]+$""")
_ACK_ANGLE = re.compile(r"^<[^>]+>$")


def _normalised_ack_words(text: str) -> str:
    """Fold case, internal whitespace, and trailing punctuation so a dotted stand-in compares equal to the bare word."""
    folded = " ".join(text.split()).lower()
    previous = None
    while previous != folded:
        previous = folded
        folded = _ACK_TRAILING_PUNCT.sub("", folded).strip()
    return folded


def _is_placeholder_words(text: str) -> bool:
    """True when the text is empty or a stand-in after that fold, so the tool cannot forward 'TODO!' as the operator's words (fact:2809: the operator's words are carried per decision)."""
    if not isinstance(text, str):
        return True
    folded = _normalised_ack_words(text)
    if not folded:
        return True
    if folded in _PLACEHOLDER_CANONICAL:
        return True
    return _ACK_ANGLE.match(folded) is not None


_MAX_RECORD_ID = 2**63 - 1


def _parse_record_id(value) -> int | None:
    """The record id ``value`` stands for under the gateway's rule, else None."""
    # Mirrors record_ref._parse_id (not imported: the clients ship alone, ADR-014): an int
    # that is not a bool, or ASCII digits after stripping, within 1..2**63-1. Bare int()
    # would also take "+5", "1_6" and non-ASCII digits and resolve them to a wrong row.
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        text = value.strip()
        if not (text.isascii() and text.isdigit()):
            return None
        try:
            value = int(text)
        except ValueError:  # past the interpreter's int-string digit limit
            return None
    if not isinstance(value, int):
        return None
    return value if 0 < value <= _MAX_RECORD_ID else None


def _strict_record_id(value):
    """BeforeValidator for a record-id tool parameter: only a real JSON integer in range."""
    # FastMCP validates in pydantic lax mode (strict=False overrides a field-level Strict()),
    # which turns "1_6" into 16; this runs first and refuses every non-int shape.
    if isinstance(value, bool) or not isinstance(value, int) or _parse_record_id(value) is None:
        raise ValueError(f"record id must be an integer from 1 to {_MAX_RECORD_ID}, got {value!r}")
    return value


def _strict_record_id_or_zero(value):
    """Like _strict_record_id, but integer 0 passes: supersede's `by` omit sentinel."""
    if isinstance(value, int) and not isinstance(value, bool) and value == 0:
        return value
    return _strict_record_id(value)


RecordId = Annotated[int, BeforeValidator(_strict_record_id)]
RecordIdOrZero = Annotated[int, BeforeValidator(_strict_record_id_or_zero)]


def _normalize_ack(raw: dict) -> dict[int, str]:
    """Turn the tool's {decision_id: operator's words} map into the {int: words} map the CLI sends, refusing what the CLI refuses as ValueError text worded for this tool's argument.
    A key that is not a decision id, an empty string, or a placeholder is refused: this client must not invent the operator's words (fact:2809: the operator's words are carried per decision)."""
    if not isinstance(raw, dict):
        raise ValueError(
            "acknowledge_standing must be a map of {decision_id: the operator's words}. "
            "A list of ids is refused (fact:2809, the operator's words are carried per decision)."
        )
    out: dict[int, str] = {}
    for k, v in raw.items():
        if not isinstance(v, str):
            raise ValueError(f"acknowledge_standing[{k!r}] must be the operator's words")
        if isinstance(k, bool):
            raise ValueError("acknowledge_standing keys must be decision ids")
        d_id = _parse_record_id(k)
        if d_id is None:
            raise ValueError(
                f"acknowledge_standing key {k!r} is not a decision id; the form is "
                "{decision_id: the operator's words}."
            )
        if not v or _is_placeholder_words(v):
            raise ValueError(
                f"acknowledge_standing[{d_id}] requires the operator's non-empty words "
                "(fact:2809, the operator's words are carried per decision). "
                "An empty string or a placeholder is refused."
            )
        out[d_id] = v.strip()
    if not out:
        raise ValueError("acknowledge_standing map cannot be empty")
    return out


def _canonical_ref(ref) -> str | None:
    """The canonical `type:id` (or bare id) the gateway would accept for ``ref``, else None."""
    # Mirrors record_ref.parse_ref (not imported: the clients ship alone, ADR-014); the
    # parity test in tests/test_fix_batch_e.py pins the two together.
    text = str(ref).strip()
    rtype, sep, num = text.partition(":")
    if sep:
        rtype = rtype.strip().lower()
        if rtype not in RECORD_TYPES:
            return None
    else:
        rtype, num = None, text
    pid = _parse_record_id(num)
    if pid is None:
        return None
    return str(pid) if rtype is None else f"{rtype}:{pid}"


# ── Retrieval ────────────────────────────────────────────────────────────────

def _unranked_warning(results) -> str | None:
    """The sentence both doors share for an unranked result set, held byte-identical to ``memory_bridge._unranked_warning`` by a parity test and decorated per door."""
    if not isinstance(results, list):
        return None
    unranked = sum(1 for row in results if isinstance(row, dict) and row.get("ranked") is False)
    if not unranked:
        return None
    return (f"{unranked} of {len(results)} results are UNRANKED — the reranker "
            f"timed out, this is vector order (see backend_capability on /health)")


def _fallback_warning(payload: object) -> str | None:
    """Warn that the gateway served a keyword fallback instead of failing the search, firing on an empty result list too, since that is the shape a natural-language query takes against a substring match (fact:1609)."""
    if not isinstance(payload, dict) or payload.get("fallback") != "keyword":
        return None
    results = payload.get("results")
    n = len(results) if isinstance(results, list) else 0
    return (f"EMBEDDING UNAVAILABLE — keyword (substring) fallback served "
            f"{n} result(s), unranked; the embedder is down or still "
            f"starting (see embedder on /health)")


def _stale_projection_note(capability: dict | None) -> str | None:
    """Name each backend whose cost projection has gone stale, so the ceiling above reads as a lower bound rather than a measurement."""
    if not isinstance(capability, dict):
        return None
    notes = []
    for backend in ("reranker", "embedder"):
        block = capability.get(backend)
        if not isinstance(block, dict) or not block.get("projection_stale"):
            continue
        age = block.get("projection_age_s")
        if isinstance(age, (int, float)) and age > 0:
            notes.append(f"{backend} projection stale for {age:.0f}s")
        else:
            notes.append(f"{backend} projection stale")
    return "; ".join(notes) if notes else None


def _domain_names(domains) -> list[str]:
    """The section names to send, exactly as the CLI sends repeated --domain flags: a list as given, one name as one entry, never split on a separator."""
    if isinstance(domains, list):
        return list(domains)
    return [domains] if isinstance(domains, str) and domains else []


def _results_of(payload):
    """What the CLI prints for a search: the ``results`` list, or the whole payload when it has none (an error object, a refs_invalid refusal)."""
    return payload.get("results", payload) if isinstance(payload, dict) else payload


async def _search_payload(query: str, limit: int = 5, project: str = "",
                           domains: list[str] | str = "",
                           since: str = "") -> dict:
    """Make the search call and return the decoded payload, or the error object the CLI would print, so one round trip feeds both the unranked and the keyword-fallback warnings."""
    # Sized from the gateway's published cost, never a constant.
    ceiling = search_ceiling(await _gateway_capability(), await _gateway_capacity())
    body = {"query": query, "limit": limit, "agent_id": AGENT_ID, "wait_s": ceiling}
    encoder_wait = ceiling - SEARCH_OVERHEAD_S
    if encoder_wait > 0:
        body["encoder_wait_s"] = encoder_wait
    if project:
        body["project"] = project
    _domains = _domain_names(domains)
    if _domains:
        body["domains"] = _domains
    if since:
        body["since"] = since
    try:
        r = await _post_memory_search(body, ceiling)
        return _reply_json(r, "hybrid_search_and_rerank")
    except GatewayReplyError as exc:
        logger.error(f"Search refused: {exc.message}")
        return exc.payload
    except Exception as exc:
        logger.error(f"Search failed: {exc}")
        return await _warn_on_skew(_coordinator_unavailable(exc, ceiling))


def _search_refs(refs) -> list[str] | dict:
    """Refs to read whole, an error object when a list item is not a string, or empty when this call stays a ranked search.

    A string is comma-separated. A list is already split, so a comma inside one item stays one ref.
    """
    if isinstance(refs, str):
        return [part.strip() for part in refs.split(",") if part.strip()]
    if isinstance(refs, list):
        if any(not isinstance(part, str) for part in refs):
            return _error_obj("every ref must be a string type:id")
        return [part.strip() for part in refs if part.strip()]
    return []


async def _post_memory_search(body: dict, ceiling: float):
    """The one search client. A ranked query and a by-ref read both post through it."""
    async with _async_client(ceiling) as client:
        return await client.post(
            f"{COORDINATOR_BASE}/memory/search",
            json=body,
            headers=_auth_headers(),
        )


async def _search_refs_payload(refs: list[str]) -> dict:
    """POST only the refs. Ranking fields are a different call, and this one must not send them."""
    ceiling = search_ceiling(await _gateway_capability(), await _gateway_capacity())
    try:
        r = await _post_memory_search({"refs": list(refs)}, ceiling)
        return _reply_json(r, "hybrid_search_and_rerank")
    except GatewayReplyError as exc:
        logger.error("Search by ref refused (%s)", type(exc).__name__)
        return exc.payload
    except Exception as exc:
        logger.error("Search by ref failed (%s)", type(exc).__name__)
        return await _warn_on_skew(_coordinator_unavailable(exc, ceiling))


@mcp.tool()
async def hybrid_search_and_rerank(query: str = "", limit: int = 5, project: str = "",
                                   domains: list[str] | str = "",
                                   since: str = "",
                                   refs: list[str] | str = "") -> str:
    """
    Search the shared memory: Tier-3 thematic/insight narratives for orientation,
    Tier-1 facts for precision, expanded through the entity graph.

    Returns, as JSON text, the same list of record objects the CLI's `search`
    prints. Every record entry on search `graph_context`, `lineage` and
    `/memory/graph` is looked up in Postgres on each call and carries `text`
    (never cut), `text_is` (`summary` = a whole shorter summary, REM's or a
    decision's rationale; `full_record` = the whole record; `pointer` = no
    text, the ref is the only context) and `full_record` `{ref, chars,
    read_with}`. A decision's rationale is not the whole decision: `read_with`
    gives its choice and alternatives. Any entry can be expanded by its ref,
    and a `pointer` entry must be. Relations are triples `{relation: {from,
    relation, to, props}, record}`; a null end is a record this caller cannot
    read. A non-record far end is an object `{label, name}` and that item has
    no `record` key. Search never returns superseded or reversed records.
    Explicit reads show them with `obsolete` and `superseded_by` when the
    successor is readable. `retired_grounds` on a decision hit means its
    evidence was retired: read the successor before relying on it. Each
    `retired_grounds` item names a relation, and `superseded_by` when that
    successor is readable. `latest_verdict` on a retrospective names the
    verdict that counts most. `found: false` means there is nothing to read.
    An unprocessed fact or retrospective is a `pointer` whose ref must be expanded.
    Reading is two steps. Step one ranks and expands. Step two is
    hybrid_search_and_rerank(refs=["<ref>"]). `read_with` names that call.
    Those explicit reads are record_lineage,
    hybrid_search_and_rerank(refs=["<ref>"]) and graph_query. When the CLI
    would print a note on stderr
    for the same search (unranked rows, the keyword fallback served because
    the embedder is down, a stale cost projection), the reply is instead the
    object {"warnings": [<those exact texts>], "results": [<the list>]}.
    Read `warnings` first: an empty `results` beside a keyword-fallback
    warning means the ranked search was unavailable, not that nothing is
    known. A refusal or a transport failure returns the CLI's error object,
    {"status": "error", "message": ...}, with the gateway's `error` code
    beside it when it sent one.

    Delegates the whole retrieval chain — embedding, vector search, reranking,
    graph expansion, and READ AUTHORIZATION — to the gateway, so this host sees
    exactly what every other agent sees, and only what it is permitted to see.

    `project`/`domains`/`since` are optional AXIS FILTERS applied to the
    candidate set BEFORE reranking — a named place (project/domain) or time
    (since) is a FILTER, not query text: folding a project name into the query
    text instead ranks records that merely MENTION it above records that
    BELONG to it. `domains` is a list, or one name (a single string is ONE
    section name and is never split — pass a list for several; OR semantics, any
    match qualifies). `since` is an ISO date/datetime
    (e.g. "2026-08-01T00:00:00") — records created at/after it. An unknown
    project/domain name is not refused, it simply matches nothing (the read
    path never blocks on registry state).

    `refs` names records to read instead of ranking a query: a non-empty
    list, or one comma-separated string, returns those records and ignores
    the query. The named records come back whole, unranked, obsolete ones
    included and marked.

    Read each hit's `content` and the `text` of each `graph_context` entry first, and stop
    if they already answer (after lifecycle checks: `stale_sources` and `retired_summaries`
    → `record_lineage` before relying; `retired_grounds` → read the successor; do not call
    `read_with` to confirm); call `read_with` (`hybrid_search_and_rerank(refs=[...])`) only
    when the question needs more than `text`: a `pointer` entry has no text, so it must be
    expanded before its relevance can be judged;
    a decision's `text` is only its rationale; `read_with` gives its choice and alternatives;
    and a `summary` entry is a shorter version of its record where whether the question needs
    the whole record is the reader's call (before answering that something is not recorded,
    weigh whether an on-topic summary may hold it). When an unfiltered search is ranked (no
    keyword-fallback warning and no `ranked: false`) and every hit scores near zero on
    `score_normalized` (if you used a filter, drop it once first; an empty result is not a
    near-zero result), nothing relevant came back: say "not found" with the scope searched
    and stop. For an in-domain question, the score ranks topic, not answerability, so judge
    from the content you read, rephrase once, and drop any `project`, `domains`, or `since`
    filter once (`domains` misses retrospectives, decisions without sections, and a thematic
    summary whose section is stored in the singular `metadata.domain`); if a retry finds it,
    answer from it, and answer "not found in the store" (naming the searches you ran) only
    if the rephrased and unfiltered searches, and any expansions they need, still lack the
    answer. A hit with `tier` `insight_summary` or `community_summary` answers thematic
    questions ("what is the pattern, principle, or history") — for a summary hit, answer
    from its `content`; for a specific fact, number, or decision not in its `content`, open
    the refs in its `graph_context` or call `record_lineage(<the hit's ref>)` (`summary:N`
    or `insight:N`) and read its `sources`, and never pass a bare `source_pg_ids` number to
    `record_lineage`.

    The wait for this call is sized from the gateway's own published backend
    capability, not a constant — set SEARCH_TIMEOUT_S (env) to pin an explicit
    override instead.
    """
    named = _search_refs(refs)
    if isinstance(named, dict):
        return _as_read_json(named)
    if named:
        logger.info("Search by ref: %d named", len(named))
        return _as_read_json(_results_of(await _search_refs_payload(named)))
    if not (query or "").strip():
        return _as_read_json(_error_obj("query is required"))
    logger.info(f"Search: {query[:50]}...")
    payload = await _search_payload(query, limit, project=project,
                                     domains=domains, since=since)
    results = _results_of(payload)
    # The texts the CLI prints on stderr. An MCP host does not show this server's stderr to the model, so they also travel in the reply.
    warnings = []
    warning = _unranked_warning(results)
    if warning:
        warnings.append(warning)
    fallback_warning = _fallback_warning(payload)
    if fallback_warning:
        warnings.append(fallback_warning)
    stale_note = _stale_projection_note(await _gateway_capability())
    if stale_note:
        warnings.append(f"NOTE: {stale_note} — the ceiling above still used its last "
                        f"number as a lower bound (see backend_capability on /health)")
    for text in warnings:
        print(text, file=sys.stderr)
    if warnings:
        return _as_read_json({"warnings": warnings, "results": results})
    return _as_read_json(results)


def _normalize_domains(metadata: dict) -> dict:
    """Fold 'domain' and 'domains' into 'domains' when both have valid shapes.

    Acts only when domain (if present) is a string or list of strings, AND
    domains (if present) is a string or list of strings. For any other shape
    it returns the object untouched. The gateway refuses such values; the
    client never repairs or drops what it does not understand.

    Computes one list: singular values first, then plural; each stripped;
    blanks and duplicates dropped, first occurrence kept.
    If the list is empty, returns the object untouched.
    Otherwise sets 'domains' to the list and deletes 'domain'.
    """
    domain_val = metadata.get("domain")
    domains_val = metadata.get("domains")

    if domain_val is None:
        return metadata

    if not (isinstance(domain_val, str) or (isinstance(domain_val, list) and all(isinstance(v, str) for v in domain_val))):
        return metadata

    if domains_val is not None:
        if not (isinstance(domains_val, str) or (isinstance(domains_val, list) and all(isinstance(v, str) for v in domains_val))):
            return metadata

    out = []
    seen = set()

    domain_values = domain_val if isinstance(domain_val, list) else [domain_val]
    for value in domain_values:
        if isinstance(value, str):
            name = value.strip()
            if name and name not in seen:
                seen.add(name)
                out.append(name)

    if domains_val is not None:
        domains_values = domains_val if isinstance(domains_val, list) else [domains_val]
        for value in domains_values:
            if isinstance(value, str):
                name = value.strip()
                if name and name not in seen:
                    seen.add(name)
                    out.append(name)

    if not out:
        return metadata

    metadata["domains"] = out
    del metadata["domain"]

    return metadata


@mcp.tool()
async def save_artifact(content: str, metadata_json: str = "{}") -> str:
    """Store an artifact in shared memory through the Hive-Mind Gateway.

    Write the record in Simplified Technical English: put the point in the first
    sentence, put one idea in each sentence, use active voice, aim for 25 words
    or fewer (20 in an instruction) and use one term for one thing. Keep quotes,
    commands, numbers and error text exactly. Do not drop evidence to be brief.

    Returns, as JSON text, the object the CLI prints for its twin: the
    gateway's reply (`status`, `pg_id`, `neo4j`, `message`, and the `*_resolved`
    fields it adds). A refusal or a transport failure returns the CLI's error
    object, {"status": "error", "message": ...}, with the gateway's `error`
    code and its other machine-readable fields (for example the `proposals` of
    `domain_unknown`, or `decisions_needing_answer`) beside it.

    Requires a write-capable agent token: a read-only token receives an
    honest HTTP 403 role refusal from the gateway — expected, do not retry.

    Routes through the Memory Coordinator (POST /memory/save) — no direct DB
    writes here — so the save gets the full server-side path: BGE-M3 embedding
    (hard mandate; the coordinator returns 503 if the embedder is down), SHA-256
    idempotent upsert into Postgres, and a neo4j_outbox row written in the SAME
    transaction and applied asynchronously by the outbox worker. That closes the
    ADR-001 dangling-Fact gap the old direct Postgres+Neo4j write left open: the
    two stores can no longer diverge on a crash between them.

    Idempotent: identical content reuses the existing row.

    The gateway records the verified agent of the token as the record's
    `source`, whatever the caller sends, so none is required here. A caller who
    wants the model name kept puts it under its own key in the metadata (for
    example "model").

    metadata_json MUST carry "project" on a fact — the canonical value is the
    project folder name, checked against a registry. A save with none, or with an
    unregistered value, returns 400 carrying an "error" of project_required or
    project_unknown plus near-match "proposals". Ask the operator which project
    applies rather than inferring one; re-send with "new_project": true to
    register a genuinely new project, or use "general_discussion" for a record
    that belongs to no project (it saves and searches normally but is never
    folded into a project's narrative).

    metadata_json MAY carry "domains": ["SECTION_NAME"] — registered SECTIONS of that
    project as a list of strings. A bare string "domain": "NAME" is still accepted
    and normalized to "domains". Sections are project-local: the same name under two
    projects is two sections. The same protocol as project applies — an unregistered
    value returns 400 with "error": "domain_unknown" plus proposals (matched on a
    section's DESCRIPTION as well as its name), and "new_domain": true registers it
    after the operator confirms. A value that is not a string or list of strings
    returns 400 "domain_shape_invalid". Ask only when the project already HAS
    registered sections; a record with no domain is filed under its project, which
    is always correct.

    ⛔ A RETROSPECTIVE MUST NOT CARRY ONE (400
    "domain_not_allowed_on_judgement"). Facts and decisions assert their own
    project and domain. Omit on a decision stores no section. It does not
    take the grounding facts' sections. `belonging` is read-side only. A
    retrospective does not store sections.

    Supersede-on-save: include "supersedes": <old_pg_id> in metadata_json to save
    this as a CORRECTION that retires an older fact in one call (the old fact is
    kept but flagged + hidden from search). To retract a fact WITHOUT a
    replacement, use the `supersede` tool instead.
    """
    # Validated here so the model gets a clear error before any network call;
    # the coordinator is the authority and re-checks.
    if isinstance(metadata_json, str):
        try:
            m_data = json.loads(metadata_json)
        except (json.JSONDecodeError, ValueError) as e:
            _append_log("vector_skill", 2, "bad_metadata", {"error": str(e), "content_preview": content[:100]}, content)
            return _as_json(_error_obj(f"Invalid metadata JSON: {e}"))
    else:
        m_data = metadata_json

    if not isinstance(m_data, dict):
        _append_log("vector_skill", 2, "bad_metadata_type", {"got": type(m_data).__name__, "content_preview": content[:100]}, content)
        return _as_json(_error_obj(f"Metadata must be a JSON object, got {type(m_data).__name__}"))

    # Normalize domain and domains keys
    m_data = _normalize_domains(m_data)

    # Project is required on this door except for a decision, whose project is the blob. There is no
    # cwd to derive it from, because the host launches this server anywhere. A retrospective is not a save.
    if m_data.get("type") != "decision" and not m_data.get("project"):
        _append_log("vector_skill", 2, "missing_project", {"content_preview": content[:100]}, content)
        return _as_json(_error_obj(
            "metadata.project is required — the canonical value is the "
            "PROJECT FOLDER NAME. Ask the operator which project this belongs to "
            "rather than inferring one; a plausible wrong project is worse than "
            "none. If it belongs to no project, use 'general_discussion', which "
            "saves and searches normally but is never folded into a project's "
            "narrative. If the project is new, also set metadata.new_project=true."
        ))

    entities = m_data.get("entities", [])
    result = await _post_save("save_artifact", content, m_data)
    if isinstance(result, str):
        return result

    if result.get("status") == "success":
        pg_id = result.get("pg_id")
        if not entities:
            _append_log("vector_skill", 1, "no_entities", {"pg_id": pg_id, "source": m_data.get("source")}, content)
        _append_log("vector_skill", 3, "save_success", {"pg_id": pg_id, "source": m_data.get("source"), "entity_count": len(entities)}, content)
    else:
        _append_log("vector_skill", 2, "save_rejected", {"message": result.get("message", result)}, content)
    return _as_json(result)


async def _embedder_deadline() -> tuple:
    """Return (wait_s, client_timeout) for a call that waits on the embedder.

    wait_s is None when the gateway published no embedder projection, because a
    deadline is never invented; the timeout is then 60.0.
    """
    capability = await _gateway_capability()
    embedder = (capability or {}).get("embedder")
    try:
        projected = float(embedder.get("projected_full_payload_s") or 0) if isinstance(embedder, dict) else 0
    except (TypeError, ValueError):
        projected = 0
    if projected <= 0:
        return None, 60.0
    wait_s = min(SEARCH_TIMEOUT_MAX_S, max(
        SEARCH_TIMEOUT_FLOOR_S, projected * SEARCH_SAFETY_FACTOR + SEARCH_OVERHEAD_S))
    # Leave time for the gateway's deadline response to reach the caller.
    return wait_s, wait_s + SEARCH_OVERHEAD_S


async def _post_save(tool: str, content: str, metadata: dict):
    """POST /memory/save with the body the CLI posts: content, metadata exactly as the caller built it, and agent_id; the reply object, or the JSON text of the error object."""
    body = {"content": content, "metadata": metadata, "agent_id": AGENT_ID}
    # Save uses only the embedder projection; without one, do not invent a deadline.
    wait_s, timeout = await _embedder_deadline()
    if wait_s is not None:
        body["wait_s"] = wait_s

    try:
        async with _async_client(timeout) as client:
            r = await client.post(
                f"{COORDINATOR_BASE}/memory/save",
                json=body,
                headers=_auth_headers(),
            )
            return _reply_json(r, tool)
    except GatewayReplyError as exc:
        # One refused save is one audit line: a 401 was already logged by
        # _auth_rejected, and every other class logs `save_rejected` here.
        if exc.logged_event is None:
            _append_log("vector_skill", 2, "save_rejected", {"message": exc.message}, content)
        return _as_json(exc.payload)
    except Exception as exc:
        _append_log("vector_skill", 2, "gateway_down", {"content_preview": content[:100]}, content)
        return _as_json(await _warn_on_skew(_coordinator_unavailable(exc)))


def _alternatives_list(alternatives) -> list[str]:
    """One value in, one alternative out, verbatim and never split, because a well-written alternative contains commas and splitting on one stored fragments that do not stand alone.

    A list is one entry per option and a lone string is exactly one option,
    since under-splitting never invents an option nobody wrote.
    """
    if alternatives is None:
        return []
    if isinstance(alternatives, str):
        alternatives = [alternatives]
    return [str(a).strip() for a in alternatives if str(a).strip()]


@mcp.tool()
async def save_decision(
    title: str,
    decided_by: str,
    project: str,
    rationale: str,
    source: str,
    assisted_by: str = "",
    alternatives: list[str] | str = "",
    confidence: str = "",
    grounded_in: str = "",
    elicited: bool = False,
    new_project: bool = False,
    confirm_distinct_from: str = "",
    domain: list[str] | str = "",
    new_domain: bool = False,
) -> str:
    """Save an architectural or design decision with full PROV-O provenance.

    Write the record in Simplified Technical English: put the point in the first
    sentence, put one idea in each sentence, use active voice, aim for 25 words
    or fewer (20 in an instruction) and use one term for one thing. Keep quotes,
    commands, numbers and error text exactly. Do not drop evidence to be brief.

    Returns, as JSON text, the object the CLI prints for its twin: the
    gateway's reply (`status`, `pg_id`, `neo4j`, `message`, and the `*_resolved`
    fields it adds). A refusal or a transport failure returns the CLI's error
    object, {"status": "error", "message": ...}, with the gateway's `error`
    code and its other machine-readable fields (for example the `proposals` of
    `domain_unknown`, or `decisions_needing_answer`) beside it.

    Requires a write-capable agent token: a read-only token receives an
    honest HTTP 403 role refusal from the gateway — expected, do not retry.

    Routes through the Memory Coordinator so the Decision→Human→Project→AIAgent
    subgraph is written by the outbox worker — no direct Neo4j writes here.

    `domain` names the SECTION(S) of the project this decision belongs to —
    a list, or one name. A decision asserts its own sections just as it asserts
    its own project. Naming none stores no section. It does not take the
    grounding facts' sections. `belonging` is read-side only.
    Each must already be registered, or pass new_domain=True after the operator
    confirms. A RETROSPECTIVE may never carry one.

    Required: title, decided_by, project, rationale, source (loaded model name).
    Optional: assisted_by (comma-separated), confidence, and `alternatives` —
    a LIST, one entry per alternative. `alternatives` is never split on any
    separator, so an entry may contain commas and brackets; passing a lone
    string records exactly one alternative. This is deliberate: splitting on
    commas shredded 21% of the decisions that carried alternatives, because a
    well-written option contains them.

    grounded_in is the important one: a decision NAMES NO ENTITIES of its own,
    it inherits its topics from the facts it rests on, so an ungrounded decision
    reaches no cluster and never enters cross-project synthesis. Format
    "pgid[:role],pgid" — role one of based_on/considered/rejected/
    under_conditions/informed_by (bare id picks the fact's kind-derived default).
    A decision or retrospective that named entities of its own is refused by
    the gateway (decision:1664) — this tool accepts none.

    The rationale carries the two things no other field holds: the CONDITIONS
    the decision is expected to hold under, and WHY each alternative was
    rejected — `alternatives` records only what was passed over, never why.
    Write both into the rationale. State "conditions: none" explicitly when
    there are none, so a deliberate absence cannot be mistaken for an unasked
    question. Synthesis is told to state each principle's limits and what it
    chose against; supplying neither invites the model to invent both.

    decided_by names the PERSON only. Do not fold the assisting model into it
    ("<operator> + <agent>") — that is what assisted_by is for. Each such
    spelling mints its own :Human node and splits one operator across provenance.
    Over a UNIX socket the gateway canonicalises this onto the kernel-attested
    OS account and keeps the wording as decided_by_claimed. This client uses
    the socket by the same rule as the CLI (COORDINATOR_UDS; see the header of
    this file); when it connects over TCP instead there is no kernel
    credential, nothing is attested, and whatever is typed here is stored
    verbatim.

    elicited: set True when the operator was asked for these fields (drives
    spine-coverage telemetry, decision 559).

    project is checked against the registry exactly as a fact's is: an
    unregistered value is refused with near-match proposals rather than
    silently creating a project. new_project=true declares the value genuinely
    new and registers it — pass it ONLY after the operator has confirmed the
    spelling, because it is what separates a new project from a typo, and a
    registry row is permanent. Work that introduces a project declares it ONCE,
    on the first record that names it; everything saved afterwards simply uses
    the now-registered name. If the name is not settled yet, save on
    "general_discussion" and promote later — never invent a placeholder.
    """
    decision_data: dict = {
        "title": title,
        "decided_by": decided_by,
        "project": project,
        "rationale": rationale,
        "date": datetime.now().date().isoformat(),
    }
    if assisted_by:
        decision_data["assisted_by"] = [a.strip() for a in assisted_by.split(",") if a.strip()]
    alts = _alternatives_list(alternatives)
    if alts:
        decision_data["alternatives"] = alts
    if confidence:
        decision_data["confidence"] = confidence

    metadata = {
        "type": "decision",
        "source": source or AGENT_ID,
        # A decision has one project, written both here and in the blob,
        # because the top-level key is what a reader inspecting Postgres reads.
        "project": project,
        # A decision mints no entity of its own, so the gateway accepts this
        # empty list and refuses a non-empty one (decision:1664).
        "entities": [],
        "decision": decision_data,
    }
    # A decision asserts its own sections as it asserts its own project, so
    # naming none stores none and does not take the grounding facts'.
    _domains = _domain_names(domain)
    if _domains:
        decision_data["domains"] = _domains
    if new_domain:
        metadata["new_domain"] = True
    # The operator has confirmed the name is new, so the save registers it
    # instead of being refused; the registry check only means something while
    # declaring a new project stays a deliberate act.
    if new_project:
        metadata["new_project"] = True
    # The registered projects this new one is deliberately not, needed only
    # after the gateway refuses the name as confusable and names which.
    _distinct = [d.strip() for d in (confirm_distinct_from or "").split(",") if d.strip()]
    if _distinct:
        metadata["confirm_distinct_from"] = _distinct
    # The "pgid[:role],pgid" grammar the CLI door uses, materialised by the
    # outbox worker as typed edges out of the decision.
    gi: list = []
    grounded_roles: dict = {}
    for tok in grounded_in.split(","):
        tok = tok.strip()
        if not tok:
            continue
        pid_str, _, role = tok.partition(":")
        pid_str = pid_str.strip()
        pid = _parse_record_id(pid_str)
        if pid is None:
            continue
        gi.append(pid)
        if role.strip():
            grounded_roles[str(pid)] = role.strip().lower()
    if gi:
        metadata["grounded_in"] = gi
    if grounded_roles:
        metadata["grounded_roles"] = grounded_roles
    if elicited:
        metadata["elicited"] = True
    content = f"{title}\n\n{rationale}"

    result = await _post_save("save_decision", content, metadata)
    if isinstance(result, str):
        return result
    return _as_json(result)


@mcp.tool()
async def save_retrospective(
    pg_id: RecordId,
    rating: str,
    notes: str,
    source: str,
    date: str = "",
    grounded_in: str = "",
    elicited: bool = False,
) -> str:
    """Record an outcome for an existing Decision as a full retrospective
    record: its own searchable record plus a Retrospective node behind the
    decision's HAD_OUTCOME trigger edge.

    Write the record in Simplified Technical English: put the point in the first
    sentence, put one idea in each sentence, use active voice, aim for 25 words
    or fewer (20 in an instruction) and use one term for one thing. Keep quotes,
    commands, numbers and error text exactly. Do not drop evidence to be brief.

    Returns, as JSON text, the object the CLI prints for its twin: the
    gateway's reply (`status`, `pg_id`, `neo4j`, `message`, and the `*_resolved`
    fields it adds). A refusal or a transport failure returns the CLI's error
    object, {"status": "error", "message": ...}, with the gateway's `error`
    code and its other machine-readable fields (for example the `proposals` of
    `domain_unknown`, or `decisions_needing_answer`) beside it.

    Requires a write-capable agent token: a read-only token receives an
    honest HTTP 403 role refusal from the gateway — expected, do not retry.

    Use this after a decision has been acted on to close the Why-To loop.
    Multiple retrospectives per decision are allowed — the newest is the
    decision's current verdict.

    Required: pg_id (returned by save_decision), rating, notes, source.
    rating is a closed outcome-state enum: validated | mixed | refined |
    pending | reversed ('reversed' supersedes the decision; nuance goes in notes).
    Optional: date (ISO string, default: today). grounded_in: pg_ids of the facts
    that MEASURED this outcome, same "pgid[:role],pgid" grammar as save_decision
    (test-grounded retrospectives, decision 542). A retrospective names no
    entities either — it inherits its topics from those facts, falling back to
    the decision it judges — so grounded_in is what carries the outcome into
    synthesis. elicited: set True when the operator was asked for these fields.
    """
    # Same refusal, same words, as the CLI, before any network call.
    if rating.strip().lower() not in RETRO_RATINGS:
        return _as_json(_error_obj(
            f"rating must be one of {list(RETRO_RATINGS)} — outcome "
            "states, not valence; put the nuance in --notes"))

    payload = {
        "pg_id": pg_id,
        "rating": rating.strip().lower(),
        "notes": notes,
        "date": date or datetime.now().date().isoformat(),
        "agent_id": source or AGENT_ID,
    }
    gi: list = []
    grounded_roles: dict = {}
    for tok in grounded_in.split(","):
        tok = tok.strip()
        if not tok:
            continue
        pid_str, _, role = tok.partition(":")
        pid_str = pid_str.strip()
        pid = _parse_record_id(pid_str)
        if pid is None:
            continue
        gi.append(pid)
        if role.strip():
            grounded_roles[str(pid)] = role.strip().lower()
    if gi:
        payload["grounded_in"] = gi
    if grounded_roles:
        payload["grounded_roles"] = grounded_roles
    if elicited:
        payload["elicited"] = True
    # Send the same wait as the save path; the gateway answers 503
    # embed_deadline_exceeded or 499 on it.
    wait_s, timeout = await _embedder_deadline()
    if wait_s is not None:
        payload["wait_s"] = wait_s

    try:
        async with _async_client(timeout) as client:
            r = await client.post(
                f"{COORDINATOR_BASE}/memory/retrospective",
                json=payload,
                headers=_auth_headers(),
            )
            return _as_json(_reply_json(r, "save_retrospective"))
    except GatewayReplyError as exc:
        return _as_json(exc.payload)
    except Exception as exc:
        return _as_json(await _warn_on_skew(_coordinator_unavailable(exc)))


@mcp.tool()
async def supersede(
    pg_id: RecordId,
    by: RecordIdOrZero = 0,
    acknowledge_standing: dict[str, str] | None = None,
) -> str:
    """Retract or supersede an existing FACT (decision 381/384).

    Returns, as JSON text, the object the CLI prints for its twin: the
    gateway's reply (`status`, `message`, and the ids it echoes). A refusal or
    a transport failure returns the CLI's error object, {"status": "error",
    "message": ...}, with the gateway's `error` code and its other
    machine-readable fields (for example `decisions_needing_answer` on a 409
    `decision_loses_last_ground`) beside it.

    Requires a write-capable agent token: a read-only token receives an
    honest HTTP 403 role refusal from the gateway — expected, do not retry.
    A 403 decision_not_visible is not a role refusal: drop that decision id
    from acknowledge_standing (the caller cannot read it) and ask the operator.

    Soft: the old fact is KEPT for provenance but flagged, hidden from search,
    and excluded from consolidation. Supersession is EXPLICIT; never infer it
    from similarity.

    Decisions and retrospectives are refused with HTTP 400: supersession is the
    fact lifecycle. To overturn a decision call save_retrospective against it
    with rating='reversed' — that marks it superseded as the consequence of a
    verdict that stays in the graph for a successor to ground on. To revise a
    retrospective, save a NEW one against the same decision; the latest live
    verdict is the one that counts.

    Use when a stored fact is wrong or outdated and you are NOT saving a
    replacement in the same call. When the decision already has another standing
    based-on fact, call save_artifact with "supersedes": <old_pg_id> in its
    metadata_json. When it does not, save the new fact first, then a
    retrospective grounded on it as based_on (--grounded-in "NEW_ID:based_on"),
    then supersede.

    If superseding this fact would leave standing decisions with no other
    standing fact grounds, the gateway returns HTTP 409 decision_loses_last_ground.
    Ask the operator about each decision. The body lists them under
    decisions_needing_answer, not under acknowledge_standing: that key is the
    map you send, and a list is refused. If the decision still stands, re-send
    acknowledge_standing as a map of {decision_id: the operator's words}. If the
    new fact supports it or argues for reversal, save the new fact, then a
    retrospective grounded on it as based_on (--grounded-in "NEW_ID:based_on"),
    then supersede.
    ⛔ Refuse a supersession that removes a decision's last based-on fact until
    the operator answers (decision:2802); the operator's words are carried per
    decision (fact:2809).

    Required: pg_id (the fact to retract).
    Optional: by (pg_id of an existing successor fact to point at; 0 = none, any other value is sent as given and the gateway judges it).
    Optional: acknowledge_standing, a map {decision_id: the operator's non-empty
    words}. A list, an empty string, or a placeholder is refused by this tool
    before any call, as an error object.
    """
    payload: dict = {"pg_id": pg_id}
    if by:
        payload["by"] = by
    if acknowledge_standing is not None:
        try:
            payload["acknowledge_standing"] = _normalize_ack(acknowledge_standing)
        except ValueError as exc:
            return _as_json(_error_obj(str(exc)))
    try:
        async with _async_client(30.0) as client:
            r = await client.post(
                f"{COORDINATOR_BASE}/memory/supersede",
                json=payload,
                headers=_auth_headers(),
            )
            return _as_json(_reply_json(r, "supersede"))
    except GatewayReplyError as exc:
        return _as_json(exc.payload)
    except Exception as exc:
        return _as_json(await _warn_on_skew(_coordinator_unavailable(exc)))


@mcp.tool()
async def review_hold(summary_id: RecordId, pg_id: RecordId) -> str:
    """Mark a summary's flagged stale source as reviewed-and-held (decision 384).

    Returns, as JSON text, the object the CLI prints for its twin: the
    gateway's reply (`status`, `message`, and the ids it echoes). A refusal or
    a transport failure returns the CLI's error object, {"status": "error",
    "message": ...}, with the gateway's `error` code and its other
    machine-readable fields beside it.

    Requires a write-capable agent token: a read-only token receives an
    honest HTTP 403 role refusal from the gateway — expected, do not retry.

    When a search result carries a stale_sources warning (a summary/insight was
    synthesised from a since-superseded fact) and you judge the change immaterial,
    call this so the warning stops re-surfacing for that summary. A later
    supersession of a DIFFERENT source still surfaces.

    Required: summary_id (the community_summaries id), pg_id (the superseded
    source fact to acknowledge).
    """
    try:
        async with _async_client(30.0) as client:
            r = await client.post(
                f"{COORDINATOR_BASE}/memory/review_hold",
                json={"summary_id": summary_id, "pg_id": pg_id},
                headers=_auth_headers(),
            )
            return _as_json(_reply_json(r, "review_hold"))
    except GatewayReplyError as exc:
        return _as_json(exc.payload)
    except Exception as exc:
        return _as_json(await _warn_on_skew(_coordinator_unavailable(exc)))


# The gateway only reports agent and role on authenticated /health from here on.
ROLE_REPORTING_MIN_VERSION = "0.9.54"


def _gateway_predates(version: str | None, minimum: str = ROLE_REPORTING_MIN_VERSION) -> bool | None:
    """Whether ``version`` names a gateway release strictly before ``minimum``, returning None when it cannot be parsed, which the caller treats as predating."""
    try:
        parsed = tuple(int(p) for p in str(version).split("."))
        floor = tuple(int(p) for p in minimum.split("."))
    except (TypeError, ValueError, AttributeError):
        return None
    return parsed < floor


def _role_diagnosis(payload: dict) -> str:
    """Tell the three reasons `role` can be missing apart: present, absent because the gateway is too old to send it, or absent because this caller's token was not accepted."""
    if "role" in payload:
        return payload.get("role")
    predates = _gateway_predates(payload.get("version"))
    if predates is False:
        return "not reported (token not accepted — anonymous payload)"
    gw = payload.get("version")
    if gw is not None:
        return f"not reported (gateway {gw} predates {ROLE_REPORTING_MIN_VERSION})"
    return f"not reported (gateway version unknown, predates {ROLE_REPORTING_MIN_VERSION} assumed)"


@mcp.tool()
async def check_memory_health() -> str:
    """
    Full-stack diagnostic for the shared-memory infrastructure, returned as JSON
    text: the gateway's /health body plus `role` and `client` (this is not a
    CLI object; the CLI's `doctor` prints a smaller compatibility summary). A
    503 returns its body, the encoder verdict. A refusal or a transport failure
    returns the CLI's error object, {"status": "error", "message": ...}, with
    the gateway's `error` code beside it when it sent one.

    Reports what the gateway reports rather than opening its own database
    connection to count rows. The gateway is the component that knows whether
    the stack is healthy; asking it is also the only check that exercises the
    path this client actually uses.

    Read `status` (ok | degraded | down) and `dependencies` first: one enum per
    dependency — postgres, neo4j, embedder, reranker, llm_pool, rem_daemon,
    nrem_daemon, outbox, registry — each with a `reason` when it is not ok.
    A consolidation stall alone shows in `dependencies.nrem_daemon` only and
    does not by itself degrade the top `status`.
    `warnings` lists every limit that has been crossed, as
    {key, limit, observed, unit}; the NUMBER behind each one is on
    memory_telemetry.

    ⛔ HTTP 503 MEANS ONE THING: the embedder or the reranker is down, so a save
    cannot produce a vector. Every other verdict — a dead Postgres, a failing
    outbox, a stalled daemon — is served 200 with the enum in the body.

    That full detail requires AGENT_TOKEN to be set (S-10, PR A5): a
    credential-less caller gets liveness only (status/version/api_version) —
    the backend roster and per-backend pool state are operational
    information about this deployment, not something every unauthenticated
    caller should learn.
    """
    try:
        async with _async_client(10.0) as client:
            resp = await client.get(f"{COORDINATOR_BASE}/health",
                                    headers=_auth_headers())
        # A 503 from /health is the encoder verdict, so its body is kept.
        payload = _reply_json(resp, "check_memory_health", accept_status=(503,))
    except GatewayReplyError as exc:
        return _as_json(exc.payload)
    except Exception as exc:
        return _as_json(await _warn_on_skew(_coordinator_unavailable(exc)))
    # Both ride on the authenticated payload: `agent` passes through when
    # present, and `role` always gets a line from the three-way diagnosis.
    payload["role"] = _role_diagnosis(payload)
    payload["client"] = {"tool": "vector-skill", "version": VERSION,
                         "api_version": API_VERSION}
    gw_api = payload.get("api_version")
    if gw_api is not None and gw_api != API_VERSION:
        payload["client"]["version_skew"] = (
            f"this client speaks v{API_VERSION}, gateway speaks v{gw_api} — "
            "upgrade whichever is older")
    return _as_json(payload)


@mcp.tool()
async def memory_telemetry() -> str:
    """Operational telemetry snapshot from the gateway (GET /memory/telemetry),
    returned as the same JSON object the CLI's `status --json` reads as its
    telemetry part; a refusal returns the CLI's error object.

    THE NUMBERS, with the limit stated next to each one: counters, gauges,
    percentiles and censuses over both backends. `encoders` (per-call embed and
    rerank latency), `gateway` (request rate, status split, latency, in-flight,
    load-shed), `outbox` (apply latency, drain rate, and `failed` ALWAYS present
    even at zero), `postgres`/`neo4j` (pool and query latency), `rem`, `nrem`,
    `registry` (row counts and ingress refusals), `llm`, `clients`, plus the
    consolidation, spine, breakdown and compliance rollups.

    Use this for "how bad is it" and check_memory_health for "is it usable".
    `generated_at` is when the payload was BUILT (it is cached briefly) and
    `timestamp` when it was served. Read-only; no direct database access needed.
    The full key-by-key contract is Documentation/telemetry-contract.md.
    """
    try:
        async with _async_client(15.0) as client:
            resp = await client.get(
                f"{COORDINATOR_BASE}/memory/telemetry", headers=_auth_headers()
            )
        return _as_json(_reply_json(resp, "memory_telemetry"))
    except GatewayReplyError as exc:
        return _as_json(exc.payload)
    except Exception as exc:
        return _as_json(_coordinator_unavailable(exc))


# ── Reads ────────────────────────────────────────────────────────────────────

@mcp.tool()
async def record_lineage(ref: str) -> str:
    """It says what happened to one record. Every record entry on search
    `graph_context`, `lineage` and `/memory/graph` is looked up in Postgres on
    each call and carries `text` (never cut), `text_is` (`summary` = a whole
    shorter summary, REM's or a decision's rationale; `full_record` = the whole
    record; `pointer` = no text, the ref is the only context) and `full_record`
    `{ref, chars, read_with}`. A decision's rationale is not the whole
    decision: `read_with` gives its choice and alternatives. Any entry can be
    expanded by its ref, and a `pointer` entry must be. Relations are triples
    `{relation: {from, relation, to, props}, record}`; a null end is a record
    this caller cannot read. A non-record far end is an object `{label, name}`
    and that item has no `record` key. Search never returns superseded or
    reversed records. Explicit reads show them with `obsolete` and
    `superseded_by` when the successor is readable. `retired_grounds` on a
    decision hit means its evidence was retired: read the successor before
    relying on it. Each `retired_grounds` item names a relation, and
    `superseded_by` when that successor is readable. `latest_verdict` on a
    retrospective names the verdict that counts most. `found: false` means
    there is nothing to read. An unprocessed fact or retrospective is a
    `pointer` whose ref must be expanded. Reading is two steps. Step one ranks and
    expands. Step two is hybrid_search_and_rerank(refs=["<ref>"]). `read_with`
    names that call. Those explicit reads are record_lineage,
    hybrid_search_and_rerank(refs=["<ref>"]) and graph_query. An unreadable
    record answers as a missing record.

    Returns, as JSON text, the same object the CLI's `lineage` prints.

    This is a READ — GET /memory/status/{ref} makes no mutation, so it is on
    the gateway's read-role allowlist and a read-only agent token reaches it
    fine, no 403.

    `ref` takes a bare id or a QUALIFIED reference: "fact:816", "decision:840",
    "summary:87". Prefer the qualified form and take it verbatim from a search
    result. A record id is unique only within its table, and facts and summaries
    run independent sequences — so a bare integer lifted off a summary result
    resolves against the facts table and returns a confident, unrelated record.
    """
    ref = str(ref).strip()
    ref = _canonical_ref(ref)
    if ref is None:
        return _as_json({"error": (
            "ref must be a bare id or type:id, where type is one of "
            + ", ".join(RECORD_TYPES))})
    try:
        async with _async_client(CALL_TIMEOUT) as client:
            r = await client.get(f"{COORDINATOR_BASE}/memory/status/{ref}",
                                 headers=_auth_headers())
            return _as_read_json(_reply_json(r, "record_lineage"))
    except GatewayReplyError as exc:
        return _as_read_json(exc.payload)
    except Exception as exc:
        return _as_read_json(await _warn_on_skew(_coordinator_unavailable(exc)))


@mcp.tool()
async def graph_query(cypher: str) -> str:
    """
    Run a READ-ONLY Cypher query against the knowledge graph. Returns, as JSON
    text, the same records list the CLI's `graph` prints.

    Every record entry on search `graph_context`, `lineage` and `/memory/graph`
    is looked up in Postgres on each call and carries `text` (never cut),
    `text_is` (`summary` = a whole shorter summary, REM's or a decision's
    rationale; `full_record` = the whole record; `pointer` = no text, the ref
    is the only context) and `full_record` `{ref, chars, read_with}`. A
    decision's rationale is not the whole decision: `read_with` gives its
    choice and alternatives. Any entry can be expanded by its ref, and a
    `pointer` entry must be. Relations are triples `{relation: {from, relation,
    to, props}, record}`; a null end is a record this caller cannot read. A
    non-record far end is an object `{label, name}` and that item has no
    `record` key. Search never returns superseded or reversed records.
    Explicit reads show them with `obsolete` and `superseded_by` when the
    successor is readable. `retired_grounds` on a decision hit means its
    evidence was retired: read the successor before relying on it. Each
    `retired_grounds` item names a relation, and `superseded_by` when that
    successor is readable. `latest_verdict` on a retrospective names the
    verdict that counts most. `found: false` means there is nothing to read.
    An unprocessed fact or retrospective is a `pointer` whose ref must be expanded.
    Reading is two steps. Step one ranks and expands. Step two is
    hybrid_search_and_rerank(refs=["<ref>"]). `read_with` names that call.
    Those explicit reads are record_lineage,
    hybrid_search_and_rerank(refs=["<ref>"]) and graph_query. On
    `/memory/graph`, nodes inside paths and maps are resolved like any node.
    Only a projected property is not the record. A node this caller cannot
    read is label only.

    Requires a token with full or admin role (read-only tokens receive 403).
    The gateway enforces read-only: CREATE, DELETE, DETACH DELETE, SET, MERGE,
    CALL, LOAD CSV and DROP are rejected there, not here — a client-side check
    would be advisory only. Write-Cypher is blocked for everyone.
    """
    try:
        async with _async_client(CALL_TIMEOUT) as client:
            r = await client.post(f"{COORDINATOR_BASE}/memory/graph",
                                  json={"cypher": cypher, "params": {}},
                                  headers=_auth_headers())
            payload = _reply_json(r, "graph_query")
    except GatewayReplyError as exc:
        return _as_read_json(exc.payload)
    except Exception as exc:
        return _as_read_json(_coordinator_unavailable(exc))
    return _as_read_json(payload.get("records", payload))


if __name__ == "__main__":
    mcp.run()
