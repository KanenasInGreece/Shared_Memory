"""Server-side log hygiene: 0600 files in 0700 directories, an off-event-loop
audit writer, URL credential scrubbing, and a Neo4j notice filter.
hive_mind_proxy (whose process runs the coordinator), rem_loop and
consolidation_loop install the filter; dream_telemetry and check_config import
helpers.

Do not rotate here: logrotate owns this (ops/shared-memory.logrotate and
shared-memory-logrotate.timer), and open-append-close per line lets the next
write open the fresh file logrotate creates. Do not import this module from
memory_bridge.py or mcp/vector-skill.py (each sets 0600 inline): both ship
alone, and consolidation_loop.merge_logs rotates their per-tool logs.
"""
from __future__ import annotations

import ast
import asyncio
import logging
import os
import re
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

FILE_MODE = 0o600
DIR_MODE  = 0o700


def _chmod_created_ancestors(dir_path: Path) -> None:
    """Apply DIR_MODE to every ancestor this call creates, not only the
    immediate parent.

    A multi-segment relocation (a fresh CREDENTIAL_AUDIT_LOG_PATH)
    otherwise leaves every level above that parent at the process umask,
    usually 0755 and world-traversable.
    """
    created = []
    cur = dir_path
    while not cur.exists():
        created.append(cur)
        parent = cur.parent
        if parent == cur:
            break
        cur = parent
    dir_path.mkdir(parents=True, exist_ok=True)
    for d in created:
        try:
            os.chmod(d, DIR_MODE)
        except OSError:
            pass


def secure_path(path: str) -> str:
    """Create each missing ancestor at 0700 and the file at 0600 (os.fchmod on
    the open fd, which also tightens a world-readable file), and return the
    user-expanded path. Idempotent.

    Do not drop O_NOFOLLOW and do not chmod the file by path: a symlink at a
    relocated log must raise OSError (ELOOP) rather than append-and-0600 an
    attacker's file, and a chmod by path reopens a TOCTOU window.
    AsyncLineWriter's drain swallows that OSError; every other caller,
    including write() with no running loop, must handle it.
    """
    p = Path(os.path.expanduser(path))
    _chmod_created_ancestors(p.parent)
    flags = os.O_CREAT | os.O_APPEND | os.O_WRONLY | os.O_NOFOLLOW
    fd = os.open(p, flags, FILE_MODE)
    try:
        os.fchmod(fd, FILE_MODE)  # tightens a pre-existing world-readable file too
    finally:
        os.close(fd)
    return str(p)


def append_secure(path: str, line: str) -> None:
    """Append one line to a permission-secured log file; synchronous, so a
    thread executor can run it. Do not rotate here: logrotate owns rotation.
    """
    real = secure_path(path)
    with open(real, "a", encoding="utf-8") as fh:
        fh.write(line if line.endswith("\n") else line + "\n")


class AsyncLineWriter:
    """Off-event-loop line writer: write() enqueues and one drain task appends
    in a thread executor, so disk I/O stays off the loop and queued lines never
    interleave; the bounded queue caps memory. With no running loop, write()
    appends inline.

    Eviction is chosen per line. The default drops the oldest line
    (decision:327: audit writes off the loop, drop-oldest when full), which
    fits an event a caller can produce only by doing something real. An
    unauthenticated caller could flood that policy and evict queued security
    events, so those lines pass drop_newest_when_full=True and a flood can
    only evict itself.
    """

    def __init__(self, path: str, *, maxsize: int = 10000) -> None:
        self.path = path
        self._q: asyncio.Queue[str] = asyncio.Queue(maxsize=maxsize)
        self._task: asyncio.Task | None = None
        self.dropped = 0
        # A count that resets on restart cannot say whether drops are still happening. The timestamp is taken where the line is dropped.
        self.last_dropped_ts: str | None = None

    def _ensure_task(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._drain(), name="audit-log-writer")

    def write(self, line: str, *, drop_newest_when_full: bool = False) -> None:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            append_secure(self.path, line)   # no loop (sync caller/test) → inline
            return
        self._ensure_task()
        try:
            self._q.put_nowait(line)
        except asyncio.QueueFull:
            if drop_newest_when_full:
                self.dropped += 1  # THIS line never enqueues — the queue is untouched
                self.last_dropped_ts = datetime.now(timezone.utc).isoformat()
                return
            # get_nowait does not call task_done, so without the call below
            # flush and aclose would wait forever after an eviction
            # (fact:4096). task_done follows put_nowait so the unfinished count
            # never reaches zero in between and wakes a waiting flush early.
            try:
                self._q.get_nowait()          # drop oldest, keep the newest
                try:
                    self._q.put_nowait(line)
                finally:
                    self._q.task_done()
            except Exception:
                pass
            self.dropped += 1
            self.last_dropped_ts = datetime.now(timezone.utc).isoformat()

    async def _drain(self) -> None:
        loop = asyncio.get_running_loop()
        while True:
            line = await self._q.get()
            try:
                await loop.run_in_executor(None, append_secure, self.path, line)
            except Exception:
                pass
            finally:
                self._q.task_done()

    async def flush(self) -> None:
        """Block until everything enqueued so far is written (tests + shutdown)."""
        await self._q.join()

    async def aclose(self) -> None:
        """Flush, then stop the drain task — call on graceful shutdown."""
        try:
            await self.flush()
        finally:
            if self._task is not None:
                self._task.cancel()
                try:
                    await self._task
                except BaseException:
                    pass
                self._task = None


_URL_RE = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://\S+")

# The patterns below catch secrets that _URL_RE cannot see (fact:4101).

# Userinfo whose password holds whitespace, where _URL_RE stops short. The
# password's first whitespace-free run must hold no "@", so a complete credential
# URL never matches and the text after it is kept; the user may hold "@". The
# lookaheads spare ordinary error lines: a dotted or localhost name before ": ",
# and "host:port text", also when punctuation or Markdown closes the port. A user
# stops at a delimiter, so compact JSON and comma-separated URL lists are not read
# as one URL, and at "[", so an IPv6 host and port are never read as user and
# password. The host after "@" may be empty, as in libpq Unix-socket URIs.
_SPACED_HOST_AT = r"@(?=[A-Za-z0-9_\[/?]|:\d|%[0-9A-Fa-f]{2})"
_SPACED_HOST_AT_RE = re.compile(_SPACED_HOST_AT)
_SPACED_USERINFO_RE = re.compile(
    r"(?P<scheme>[A-Za-z][A-Za-z0-9+.-]*://)"
    r"(?!(?:[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+|localhost):[^\S\r\n])"
    r"""[^\s:/?#\[\]"'`,;{}<>|]*:(?!\d+(?:[/?#,;.:)\]}>'"\\`*|]\S*)?[^\S\r\n])"""
    r"[^\s@]*[^\S\r\n][^\r\n]*" + _SPACED_HOST_AT
)

_LINE_RE = re.compile(r"[^\r\n]+")


def _scrub_spaced(m: "re.Match") -> str:
    # Nothing after a line's last host "@" can match, and scanning it is quadratic.
    line = m.group(0)
    last = None
    for at in _SPACED_HOST_AT_RE.finditer(line):
        last = at
    if last is None:
        return line
    end = last.start() + 4  # the host lookahead reads up to three characters past "@"
    return _SPACED_USERINFO_RE.sub(r"\g<scheme>", line[:end]) + line[end:]


# libpq keyword form. "==" is a comparison, not an assignment. The lookahead
# keeps a second pass from reading its own placeholder, plus whatever followed a
# quoted value, as a new value.
_PASSWORD_KEY = r"(?P<key>(?:password|passwd)[ \t]*=(?!=)(?![ \t]*<redacted>)[ \t]*)"

# A quoted value holding whitespace is replaced before the URL pass, which would
# otherwise cut it at the space and leave the rest in the line.
_SPACED_PASSWORD_KEYWORD_RE = re.compile(
    _PASSWORD_KEY +
    r"""(?:"(?:\\\S|[^"\\\s])*\\?[^\S\r\n](?:\\.|[^"\\\r\n])*\""""
    r"""|'(?:\\\S|[^'\\\s])*\\?[^\S\r\n](?:\\.|[^'\\\r\n])*')""",
    re.IGNORECASE,
)

# Every other value is replaced after the URL pass, so that an "@" in it still
# makes the URL pass redact the whole match (decision:4105).
_PASSWORD_KEYWORD_RE = re.compile(
    _PASSWORD_KEY +
    r"""(?:"(?:\\.|[^"\\\r\n])*"|'(?:\\.|[^'\\\r\n])*'|[^\s;]+)""",
    re.IGNORECASE,
)

# user:password@host with no scheme. It works one token at a time because the
# gateway scrubs whole model output, and a single regex that rescans the rest of
# the token from every "name:" is quadratic. The user starts after a delimiter,
# so it never starts inside a URL, path or image reference. It must not fire on
# "mailto:", on "name:tag@sha256:...", or on "host:port/path" that holds an "@".
_TOKEN_RE = re.compile(r"""[^\s'"]+""")
_HOST_AT_RE = re.compile(r"@(?=[A-Za-z0-9_\[])(?!sha\d+:[0-9a-f]{6})", re.I)
_BARE_USER_RE = re.compile(
    r"(?<![A-Za-z0-9._%+\-/:@\\])(?!mailto:)"
    r"[A-Za-z0-9_][A-Za-z0-9._%+-]*:(?!\d+[/?#,;])",
    re.I,
)


def _scrub_bare(m: "re.Match") -> str:
    token = m.group(0)
    if "@" not in token:
        return token
    last = None
    for at in _HOST_AT_RE.finditer(token):
        last = at
    if last is None:
        return token
    user = _BARE_USER_RE.search(token, 0, last.start())
    if user is None or user.end() >= last.start():
        return token
    return token[:user.start()] + "<redacted>" + token[last.start():]


def scrub_url_credentials(text: str) -> str:
    """Strip userinfo from any scheme:// URL in `text`, and drop its query and
    fragment, before it reaches a client-visible body or a log. Also redact
    `password=` / `passwd=` values and bare `user:password@host`.

    An exception `__str__` can render the full request URL (aiohttp's
    InvalidURL and httpx's HTTPStatusError both do), and a credential may
    sit in userinfo or a `?key=` query, so echoing that text leaks a key.
    The gateway and the coordinator both render those errors, and the
    coordinator cannot import the gateway, so the scrub lives here.
    decision:1904: backend URL query strings are scrubbed, not refused;
    refusing userinfo at startup is the caller's job, not this function's.

    Match every scheme, not only http(s), including postgresql, bolt and
    redis DSNs and mixed-case schemes such as `HTTP://`. Take the scheme
    from `raw[:raw.index("://")]` because `parsed.scheme` lowercases, and
    the regex scheme class excludes `:` and `/` so the first `://` is the
    separator. Keep the original netloc after its last `@` verbatim (host
    case, IPv6 brackets, port). Do not use `parsed.hostname` (it lowercases
    the host and strips IPv6 brackets) or `urlunsplit` (it drops the `//`
    of a netloc-less DSN such as `postgresql:///agent_data`). The kept form
    is `f"{scheme}://{netloc}{path}"`, so only scheme, host, port and path
    survive. Query and fragment are always dropped. A second pass is a no-op
    on ordinary input. Never raises: a match urlsplit cannot parse is replaced
    with `<url-redacted>`, not echoed.

    When an `@` sits anywhere after the netloc (path, query or fragment),
    replace the whole match with `<url-redacted>`. urlsplit ends the netloc at
    the first `/`, `?` or `#`, so a password holding any of those leaves its
    `@` outside the netloc; redact even when the netloc also holds an `@`
    (fact:4068, fact:4096: passwords with `?`, `#`, or an `@` before a `/`
    leaked). A harmless URL with `@` after the netloc, and text glued to a URL
    up to the next whitespace when it holds an `@`, are redacted whole. Do not
    widen `_URL_RE`: a wider match redacts more surrounding text.

    The spaced-userinfo pass runs first, because the URL pass would cut such a
    URL at the space. It fires only when the password's first word, after the
    user's `:`, holds no `@`, so a complete credential URL is left to the URL
    pass. It reaches to the last `@` on the line that a host, or a socket URI's
    empty host, follows, so ordinary text before a later `@` can be lost with
    it. A quoted `password=` value holding whitespace is replaced next, because
    the URL pass would cut it too. Other values wait until after the URL pass,
    so that it cannot consume an `@` that makes the URL pass redact a whole
    match.

    Still shown:
    - a CR or LF inside a password;
    - in a URL, a password with whitespace whose first word is digits, alone or
      followed by punctuation or a path (it reads as a port);
    - a spaced password whose first word contains `@` (`u:ab@cd ef@h`), or one
      that starts with a space under a dotted or `localhost` user name;
    - a spaced password under a user name holding a space, `/`, `?`, `#`, `[`
      or `]`;
    - a spaced password under a user name holding a quote, comma, semicolon,
      brace, angle bracket or `|`;
    - a spaced URL password with nothing after its closing `@`;
    - a spaced password in a URL whose scheme has no letter after its last `_`;
    - the rest of a URL query value after whitespace;
    - non-ASCII user or host starts;
    - `"password": "x"` (JSON), `password: x`, `pwd=`, `--password x`, and
      other keys such as `token=`;
    - the rest of an unquoted `password=` value after a space or `;`, or of a
      quoted one with no closing quote or with doubled-quote escapes;
    - a `password=` value quoted with backslash-escaped quotes
      (`password=\\"a b\\"`);
    - a `password=` value starting with `=` (it reads as a comparison);
    - text glued after `<redacted>` or after a closing quote;
    - a bare `user:password@host` whose password holds whitespace or a quote,
      or starts with digits then `/`, `?`, `#`, `,` or `;`, or whose user is
      empty (`:pw@host`), is `mailto`, or follows `/`, `:`, `@`, `.`, `-`, `+`,
      `%` or `\\`;
    - a bare user ending in `$` or another character outside `A-Za-z0-9._%+-`.

    Over-redacted: in `password= host=x` the next keyword is read as the value
    and hidden.
    """
    def _scrub(m: "re.Match") -> str:
        raw = m.group(0)
        try:
            scheme = raw[: raw.index("://")]
            parsed = urllib.parse.urlsplit(raw)
            if "@" in parsed.path or "@" in parsed.query or "@" in parsed.fragment:
                return "<url-redacted>"
            netloc = parsed.netloc.rpartition("@")[2]
            return f"{scheme}://{netloc}{parsed.path}"
        except Exception:
            return "<url-redacted>"
    text = _LINE_RE.sub(_scrub_spaced, text)
    text = _SPACED_PASSWORD_KEYWORD_RE.sub(r"\g<key><redacted>", text)
    text = _URL_RE.sub(_scrub, text)
    text = _PASSWORD_KEYWORD_RE.sub(r"\g<key><redacted>", text)
    return _TOKEN_RE.sub(_scrub_bare, text)


# Readiness and walk queries name properties and relationship types a healthy
# graph can lack, and the Neo4j driver logs every such notice, so expected-absent
# names flood the journal (fact:3775: optional properties and relations in
# recurring Cypher produce tens of thousands of 01N51/01N52 notices a day across
# the gateway, REM and NREM journals). Only those notices, for the names below,
# are dropped, and a deprecation or an absent name not listed here (a misspelt
# label, type or property) still reaches the journal.

NOTIFICATION_LOGGER = "neo4j.notifications"

# Property keys a graph can lack. rem_loop.py sets both, and only when REM
# marks a node invalid, so a graph with no invalid node has neither.
EXPECTED_ABSENT_PROPERTIES = frozenset({
    "rem_invalid",
    "rem_invalid_reason",
})

# Relationship types a graph can lack.
EXPECTED_ABSENT_RELATIONSHIPS = frozenset({
    # These three exist only once a decision is saved with the matching
    # grounding role word (ontology.GROUNDING_ROLES maps role word to relation).
    "CONSIDERED",
    "REJECTED",
    "UNDER_CONDITIONS",
    # coordinator.py queries ALIASES, but no writer creates it, so it is absent
    # on every graph. Remove ALIASES from this set once a writer creates the
    # relationship or the query drops it.
    "ALIASES",
})

# A name leaves its set when a writer guarantees it on every graph. ⛔ These sets
# are NOT a configuration knob: no env variable, no timer, no limit
# (decision:3101: a timer or fixed limit enters only once shown needed and no
# limit-free design works).

# The driver logs each notice lazily as "Received notification from DBMS
# server: <GqlStatusObject …> for query: …" at the notice's severity. Read
# record.getMessage(), never record.msg (msg is only the template and would
# keep every notice), and match() anchors at the start, so it reads
# the notice's fields and never the query text that follows.
_NOTICE_RE = re.compile(
    r"Received notification from DBMS server: <GqlStatusObject "
    r"gql_status='(?P<gql_status>[^'\\]*)', "
    r"""status_description=(?P<description>'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"), """
    r"position=(?:None|<SummaryInputPosition [^<>]*>), "
    r"raw_classification='(?P<raw_classification>[^'\\]*)', "
)

# One row per kind: its GQL status, the description that status carries, and
# the set its names are checked against. A name is only checked in its own kind.
_ABSENT_NAME_KINDS = (
    ("01N52",
     re.compile(r"warn: property key does not exist\. "
                r"The property `(?P<name>[^`]+)` does not exist\."
                r"(?: Verify that the spelling is correct\.)?"),
     EXPECTED_ABSENT_PROPERTIES),
    ("01N51",
     re.compile(r"warn: relationship type does not exist\. "
                r"The relationship type `(?P<name>[^`]+)` does not exist\."
                r"(?: Verify that the spelling is correct\.)?"),
     EXPECTED_ABSENT_RELATIONSHIPS),
)


def _is_expected_absent_name(message: str) -> bool:
    """True only for an UNRECOGNIZED absent-name notice naming an expected name of its own kind."""
    head = _NOTICE_RE.match(message)
    if head is None or head.group("raw_classification") != "UNRECOGNIZED":
        return False
    description = ast.literal_eval(head.group("description"))
    for gql_status, description_re, expected in _ABSENT_NAME_KINDS:
        if head.group("gql_status") == gql_status:
            found = description_re.fullmatch(description)
            return found is not None and found.group("name") in expected
    return False


class NotificationFilter(logging.Filter):
    """Drop the driver's notices for expected-absent names and keep every other record.

    Fails open: a record that does not parse, or any exception, is kept.
    """

    # Marks the filter this module owns: a second install adds none, and other
    # filters on the same logger are left alone.
    shared_memory_owned = True

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            return not _is_expected_absent_name(record.getMessage())
        except Exception:
            return True


def install_notification_filter() -> NotificationFilter:
    """Attach the notification filter to the driver's notification logger, once.

    A second call adds nothing and returns the filter already attached.
    """
    target = logging.getLogger(NOTIFICATION_LOGGER)
    for existing in target.filters:
        if getattr(existing, "shared_memory_owned", False):
            return existing
    owned = NotificationFilter()
    target.addFilter(owned)
    return owned
