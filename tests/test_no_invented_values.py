"""Nothing unknown is written as if it were known (decision:4063).

Hermetic: Postgres, Neo4j, and the embedder are mocked. Each refusal or
omission below fails on the pre-change tree, which filled the gap with
"unknown", "coordinator", or "observation".
"""
import importlib.util
import inspect
import json
import logging
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

_SCRIPTS = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "shared-memory", "scripts"))
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

def _load(name, filename):
    path = os.path.join(_SCRIPTS, filename)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

coordinator_mod = _load("coordinator", "coordinator.py")
MemoryCoordinator = coordinator_mod.MemoryCoordinator
import consolidation_loop as cl
from project_axis import SENTINEL, project_for_graph

_AGENT_MSG = (
    "agent_id is required. Send agent_id (the shipped clients "
    "take it from AGENT_ID, which must not be empty)."
)


class _Ctx:
    def __init__(self, val):
        self._val = val

    async def __aenter__(self):
        return self._val

    async def __aexit__(self, *_):
        return False


def _request(body, authenticated_agent=None):
    state = {"authenticated_agent": authenticated_agent, "principal": None}
    req = MagicMock()
    req.json = AsyncMock(return_value=body)
    req.rel_url.query.get = MagicMock(return_value=None)
    req.get = MagicMock(side_effect=lambda k, d=None: state.get(k, d))
    req.__getitem__ = MagicMock(side_effect=lambda k: state.get(k))
    return req


def _coordinator():
    c = MemoryCoordinator()
    conn = AsyncMock()
    conn.fetchrow = AsyncMock(
        side_effect=lambda sql, *args: None
        if "content_hash = $1 FOR UPDATE" in sql else {"id": 99})
    conn.execute = AsyncMock(return_value="DELETE 0")
    conn.fetch = AsyncMock(return_value=[])
    conn.fetchval = AsyncMock(return_value=1)
    conn.transaction = MagicMock(return_value=_Ctx(None))
    pool = MagicMock()
    pool.acquire = MagicMock(return_value=_Ctx(conn))
    c._pool = pool
    session = AsyncMock()
    session.run = AsyncMock()
    neo = MagicMock()
    neo.session = MagicMock(return_value=_Ctx(session))
    c._neo4j = neo
    c._entity_vocab_resolve_many = AsyncMock(side_effect=lambda names: {n: n for n in names})
    return c, conn, session


def _decision(**fields):
    base = {"decided_by": "xenofon", "project": "shared-memory-GitHub", "rationale": "because"}
    base.update(fields)
    return base


async def _fail_decision(caplog, decision, pg_id=42):
    c, conn, session = _coordinator()
    caplog.clear()
    with caplog.at_level(logging.ERROR, logger="coordinator"):
        await c._apply_decision_outbox_row(
            1, pg_id, {"decision": decision, "domains": ["development"]})
    session.run.assert_not_awaited()
    sql = conn.execute.await_args.args[0]
    assert "status='failed'" in sql
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(errors) == 1
    assert f"pg_id={pg_id}" in errors[0].getMessage()
    return errors[0].getMessage()


# ── A. Decision graph write ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_missing_decided_by_writes_no_cypher_and_fails_the_row(caplog):
    for decision in (
        {"project": "shared-memory-GitHub", "rationale": "because"},
        {"decided_by": "  ", "project": "shared-memory-GitHub"},
        {"decided_by": 3, "project": "shared-memory-GitHub"},
    ):
        message = await _fail_decision(caplog, decision)
        assert "decided_by" in message


@pytest.mark.asyncio
async def test_missing_project_writes_no_cypher_and_fails_the_row(caplog):
    for decision in (
        {"decided_by": "xenofon", "rationale": "because"},
        {"decided_by": "xenofon", "project": "   "},
        {"decided_by": "xenofon", "project": 7},
    ):
        message = await _fail_decision(caplog, decision)
        assert "project" in message
        assert "decided_by" not in message.split("missing", 1)[1].split("—")[0]


@pytest.mark.asyncio
async def test_non_dict_decision_is_all_missing(caplog):
    for bad in (None, "decision", ["decided_by"]):
        message = await _fail_decision(caplog, bad)
        assert "decided_by" in message and "project" in message


@pytest.mark.asyncio
async def test_sentinel_decision_merges_no_project_and_skips_identity():
    for project in (SENTINEL, " general_discussion "):
        c, conn, session = _coordinator()

        async def _called(*_a, **_k):
            raise AssertionError("identity lookup called for the sentinel")

        c._project_identity = _called
        c._domain_identities = _called
        await c._apply_decision_outbox_row(1, 42, {
            "decision": _decision(
                project=project, assisted_by=["grok"], title="Park it"),
            "domains": ["development"],
            "source": "grok",
            "grounded": [{
                "pg_id": 1, "rel": "GROUNDED_IN",
                "asserted_by": "operator", "label": "Fact",
            }],
        })
        cypher = "\n".join(call.args[0] for call in session.run.await_args_list)
        assert "Decision" in cypher
        assert "Human" in cypher
        assert "AIAgent" in cypher
        assert "GROUNDED_IN" in cypher or "apoc.merge.relationship" in cypher
        assert "Project" not in cypher
        assert "PROJECT_OF" not in cypher
        assert "Domain" not in cypher
        assert "applied" in conn.execute.await_args.args[0]


# ── B / B2. Ingress identity ──────────────────────────────────────────────────

def _save_body(**extra):
    body = {
        "content": "a fact with a source and a project",
        "metadata": {
            "source": "grok",
            "project": "shared-memory-GitHub",
            "entities": [],
        },
    }
    body.update(extra)
    return body


@pytest.mark.asyncio
async def test_retrospective_without_identity_returns_400_and_writes_nothing():
    for agent in (None, "", "  ", 5):
        c, conn, _ = _coordinator()
        body = {
            "pg_id": 42, "rating": "validated", "notes": "held",
            "grounded_in": [7],
        }
        if agent is not None:
            body["agent_id"] = agent
        with patch.object(c, "_embed", new=AsyncMock(return_value=[0.1])) as embed:
            resp = await c.handle_retrospective(_request(body))
        assert resp.status == 400
        payload = json.loads(resp.text)
        assert payload == {"status": "error", "message": _AGENT_MSG}
        assert "error" not in payload
        embed.assert_not_awaited()
        conn.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_retrospective_with_authenticated_agent_and_no_body_agent_id():
    c, conn, _ = _coordinator()
    conn.fetchrow = AsyncMock(side_effect=[
        {"id": 42, "type": "decision", "project": "shared-memory-GitHub"},
        None,
        {"id": 900},
    ])
    with patch.object(c, "_embed", new=AsyncMock(return_value=[0.1] * 4)):
        resp = await c.handle_retrospective(_request({
            "pg_id": 42, "rating": "validated", "notes": "held",
            "grounded_in": [7],
        }, authenticated_agent="grok"))
    assert resp.status == 200, resp.text
    assert json.loads(resp.text)["status"] == "success"


@pytest.mark.asyncio
async def test_save_without_identity_returns_400_before_embed():
    for agent in (None, "", "   ", ["grok"]):
        c, conn, _ = _coordinator()
        body = _save_body()
        if agent is not None:
            body["agent_id"] = agent
        axis = AsyncMock()
        mints = AsyncMock()
        with (
            patch.object(c, "_embed", new=AsyncMock(return_value=[0.1])) as embed,
            patch.object(c, "_commit_axis_registrations", new=axis),
            patch.object(c, "_entity_commit_mints", new=mints),
        ):
            resp = await c.handle_save(_request(body))
        assert resp.status == 400
        payload = json.loads(resp.text)
        assert payload == {"status": "error", "message": _AGENT_MSG}
        embed.assert_not_awaited()
        axis.assert_not_awaited()
        mints.assert_not_awaited()
        written = " ".join(
            call.args[0] for call in conn.execute.await_args_list if call.args)
        assert "INSERT" not in written


@pytest.mark.asyncio
async def test_save_with_authenticated_agent_and_no_body_agent_id():
    c, conn, _ = _coordinator()
    with patch.object(c, "_embed", new=AsyncMock(return_value=[0.1] * 4)):
        resp = await c.handle_save(_request(
            {
                "content": "a fact from a verified token",
                "metadata": {"project": "shared-memory-GitHub", "entities": []},
            },
            authenticated_agent="grok",
        ))
    assert resp.status == 200, resp.text
    outbox = next(
        call.args[2] for call in conn.execute.await_args_list
        if call.args and "neo4j_outbox" in call.args[0])
    assert outbox["source"] == "grok"
    insert = next(
        call for call in conn.fetchrow.await_args_list
        if "INSERT INTO technical_docs" in call.args[0])
    assert insert.args[5] == "grok"


@pytest.mark.asyncio
async def test_save_source_must_be_a_nonblank_string():
    for source in ("  ", ["grok"], 1, None):
        c, _, _ = _coordinator()
        body = _save_body(agent_id="grok")
        body["metadata"] = dict(body["metadata"], source=source)
        with patch.object(c, "_embed", new=AsyncMock(return_value=[0.1])) as embed:
            resp = await c.handle_save(_request(body))
        assert resp.status == 400
        assert "metadata.source" in json.loads(resp.text)["message"]
        embed.assert_not_awaited()


# ── C. Absent source and fact_kind stay absent ───────────────────────────────

@pytest.mark.asyncio
async def test_each_graph_writer_binds_absent_source_and_fact_kind_as_none():
    c, _, session = _coordinator()
    await c._apply_outbox_row(1, 10, {"entities": []}, retries=0)
    fact = session.run.await_args_list[0].kwargs
    assert fact["source"] is None
    assert fact["fact_kind"] is None

    c, _, session = _coordinator()
    await c._apply_decision_outbox_row(2, 11, {"decision": _decision()})
    decision = session.run.await_args.kwargs
    assert decision["source"] is None
    assert decision.get("fact_kind") is None

    c, _, session = _coordinator()
    await c._apply_retrospective_outbox_row(3, 12, {
        "v": 2,
        "retrospective": {"rating": "validated", "date": "2026-12-16"},
    })
    retro = session.run.await_args_list[0].kwargs
    assert retro["source"] is None
    assert retro["fact_kind"] is None


def test_save_outbox_row_has_no_coordinator_source_default():
    src = inspect.getsource(MemoryCoordinator.handle_save)
    assert 'get("source", "coordinator")' not in src
    assert "get('source', 'coordinator')" not in src
    writers = inspect.getsource(MemoryCoordinator._apply_outbox_row)
    writers += inspect.getsource(MemoryCoordinator._apply_decision_outbox_row)
    writers += inspect.getsource(MemoryCoordinator._apply_retrospective_outbox_row)
    assert 'get("source", "coordinator")' not in writers
    assert 'or "observation"' not in writers


# ── D. Insight fold counts only a real project ───────────────────────────────

class _Cursor:
    def __init__(self, script, executed):
        self._script = script
        self.executed = executed
        self._current = {"rows": []}

    def execute(self, sql, params=None):
        self.executed.append((" ".join(sql.split()), params))
        self._current = self._script.pop(0) if self._script else {"rows": []}

    def fetchall(self):
        return self._current["rows"]

    def fetchone(self):
        rows = self._current["rows"]
        return rows[0] if rows else None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class _Conn:
    def __init__(self, script):
        self._script = script
        self.executed = []

    def cursor(self):
        return _Cursor(self._script, self.executed)

    def commit(self):
        return None

    def rollback(self):
        return None


class _Session:
    async def run(self, *_a, **_k):
        return None


async def _folded_project(rows, project=None):
    daemon = cl.ConsolidationDaemon()
    daemon.driver = MagicMock()
    daemon.driver.session = MagicMock(return_value=_Ctx(_Session()))
    daemon.generate_insight_slots = AsyncMock(
        return_value={int(r[0]): "why." for r in rows} | {"PRINCIPLE": "the principle."})
    daemon.get_embedding = AsyncMock(return_value=[0.1])
    conn = _Conn([
        {"rows": rows},
        {"rows": []},
        {"rows": [(77,)]},
        {"rows": []},
    ])
    with patch.object(cl.llm_backlog, "delete", lambda *_a, **_k: None):
        assert await daemon._fold_insight(
            conn, "OutboxPattern", [int(r[0]) for r in rows], project=project) is True
    return json.loads(conn.executed[2][1][1])["project"]


def _judgement(pg_id, project):
    return (pg_id, f"Decision {pg_id}", project, "decision", {})


@pytest.mark.asyncio
async def test_fold_with_no_project_stores_empty_string():
    stored = await _folded_project(
        [
            _judgement(1, ""),
            _judgement(2, None),
            _judgement(3, "   "),
            _judgement(4, SENTINEL),
            _judgement(5, " general_discussion "),
        ],
        project=None)
    assert stored == ""


@pytest.mark.asyncio
async def test_fold_mode_counts_only_members_with_a_project():
    # Two sentinel members against one real project: a non-blank check
    # counts general_discussion and the mode is no longer the real project.
    stored = await _folded_project(
        [
            _judgement(1, SENTINEL),
            _judgement(2, " general_discussion "),
            _judgement(3, "shared-memory-GitHub"),
        ],
        project=None)
    assert stored == "shared-memory-GitHub"


@pytest.mark.asyncio
async def test_passed_unknown_project_is_rederived():
    stored = await _folded_project(
        [_judgement(1, ""), _judgement(2, "shared-memory-GitHub")],
        project="unknown")
    assert stored == "shared-memory-GitHub"


def test_legacy_unknown_insight_is_superseded_by_any_covering_project():
    conn = _Conn([{"rows": [
        (70, [245], "entity", "insight", "unknown", ""),
        (71, [1, 2, 3], "entity", "insight", "unknown", ""),
        (72, [245], "entity", "insight", "beta", ""),
        (73, [245], "entity", "insight", "alpha", ""),
    ]}])
    assert cl.supersede_covered_summaries(
        conn, 77, [245, 267], kind="insight", project="alpha") == [70, 73]


def test_unknown_thematic_is_not_superseded_across_projects():
    conn = _Conn([{"rows": [
        (80, [1], "domain", "thematic", "unknown", "architecture"),
        (81, [1], "domain", "thematic", "alpha", "architecture"),
    ]}])
    assert cl.supersede_covered_summaries(
        conn, 99, [1, 2], level="domain", kind="thematic",
        project="alpha", domain="architecture") == [81]


# ── E. Padded sentinel ────────────────────────────────────────────────────────

def test_padded_sentinel_makes_no_project_node():
    assert project_for_graph({"project": " general_discussion "}) is None
    assert project_for_graph({"decision": {"project": " general_discussion "}}) is None
    assert project_for_graph({"project": "\tgeneral_discussion\n"}) is None
    assert project_for_graph({"project": "shared-memory-GitHub"}) == "shared-memory-GitHub"
    assert project_for_graph({"project": SENTINEL}) is None
