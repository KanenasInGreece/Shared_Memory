"""Defects in ontology loading, origin loci, the referenced-entity rule, and
the project_of backfill (fact:4066, fact:4064).

Yaml and env cases load ontology through spec_from_file_location under a
private module name. The backfill case stubs the driver and the connection.
"""
import importlib.util
import json
import os
import sys

import pytest

_SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "shared-memory", "scripts")
_ONTOLOGY = os.path.join(_SCRIPTS, "ontology.py")
sys.path.insert(0, _SCRIPTS)

from ontology import (  # noqa: E402
    fact_kind_from_source_ref,
    origin_location,
)

_SECRET = "s3cret-TOKEN"
_SLASH_SECRET = "s3cret/seg"
_seq = 0


def _fresh_name() -> str:
    global _seq
    _seq += 1
    return f"ontology_defects_{_seq}"


def _exec_ontology(module_name: str):
    """Load ontology.py as `module_name`. A failed load is not left cached."""
    sys.modules.pop(module_name, None)
    spec = importlib.util.spec_from_file_location(module_name, _ONTOLOGY)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    return module


def _write_yaml(tmp_path, body: str) -> str:
    path = tmp_path / "ontology.yaml"
    path.write_text(body)
    return str(path)


# ── 1. null section is empty; a non-mapping is refused by name ──────────────

def test_positive_valid_yaml_still_loads(tmp_path, monkeypatch):
    monkeypatch.setenv("SMEM_ONTOLOGY_PATH", _write_yaml(tmp_path, (
        "labels:\n"
        "  component: Widget\n"
        "consolidation:\n"
        "  density_threshold: 4\n"
        "  insight_threshold: 3\n"
    )))
    name = _fresh_name()
    try:
        mod = _exec_ontology(name)
    finally:
        sys.modules.pop(name, None)
    assert mod.ONT.component == "Widget"
    assert mod.ONT.fact == "Fact"
    assert (mod.ONT.density_threshold, mod.ONT.insight_threshold) == (4, 3)


@pytest.mark.parametrize("body", ["", "# comment only\n"])
def test_positive_empty_or_comment_only_file_uses_defaults(tmp_path, monkeypatch, body):
    monkeypatch.setenv("SMEM_ONTOLOGY_PATH", _write_yaml(tmp_path, body))
    name = _fresh_name()
    try:
        mod = _exec_ontology(name)
    finally:
        sys.modules.pop(name, None)
    assert mod.ONT.component == "Component"
    assert (mod.ONT.density_threshold, mod.ONT.insight_threshold) == (3, 2)


def test_defect_null_consolidation_uses_defaults(tmp_path, monkeypatch):
    """A null consolidation: section is empty; thresholds stay the defaults."""
    monkeypatch.setenv("SMEM_ONTOLOGY_PATH", _write_yaml(tmp_path, "consolidation:\n"))
    name = _fresh_name()
    try:
        mod = _exec_ontology(name)
    finally:
        sys.modules.pop(name, None)
    assert mod.ONT.component == "Component"
    assert (mod.ONT.density_threshold, mod.ONT.insight_threshold) == (3, 2)


def test_defect_null_section_uses_defaults(tmp_path, monkeypatch):
    """An empty labels: or consolidation: is YAML null, not a crash."""
    monkeypatch.setenv("SMEM_ONTOLOGY_PATH", _write_yaml(tmp_path, (
        "labels:\n"
        "consolidation:\n"
        "  density_threshold: 4\n"
        "  insight_threshold: 3\n"
    )))
    name = _fresh_name()
    try:
        mod = _exec_ontology(name)
    finally:
        sys.modules.pop(name, None)
    assert mod.ONT.component == "Component"
    assert (mod.ONT.density_threshold, mod.ONT.insight_threshold) == (4, 3)


@pytest.mark.parametrize("body", ["[]\n", "0\n", "false\n", '""\n'])
def test_defect_non_mapping_file_is_refused(tmp_path, monkeypatch, body):
    monkeypatch.setenv("SMEM_ONTOLOGY_PATH", _write_yaml(tmp_path, body))
    name = _fresh_name()
    with pytest.raises(ValueError, match="ontology.yaml is not a mapping"):
        _exec_ontology(name)


@pytest.mark.parametrize("body,section", [
    ("labels: []\n", "labels"),
    ("labels: 0\n", "labels"),
    ("labels: false\n", "labels"),
    ('labels: ""\n', "labels"),
    ("consolidation: []\n", "consolidation"),
    ("consolidation: 0\n", "consolidation"),
    ("consolidation: false\n", "consolidation"),
    ('consolidation: ""\n', "consolidation"),
])
def test_defect_non_mapping_section_is_refused(tmp_path, monkeypatch, body, section):
    monkeypatch.setenv("SMEM_ONTOLOGY_PATH", _write_yaml(tmp_path, body))
    name = _fresh_name()
    with pytest.raises(ValueError, match=f"{section} is not a mapping"):
        _exec_ontology(name)


# ── 2. every label field is an identifier string ─────────────────────────────

@pytest.mark.parametrize("body", [
    "labels:\n  component:\n",
    "labels:\n  component: 5\n",
])
def test_defect_non_string_label_is_refused(tmp_path, monkeypatch, body):
    monkeypatch.setenv("SMEM_ONTOLOGY_PATH", _write_yaml(tmp_path, body))
    name = _fresh_name()
    with pytest.raises(ValueError, match="component="):
        _exec_ontology(name)


def test_positive_valid_label_still_loads(tmp_path, monkeypatch):
    monkeypatch.setenv("SMEM_ONTOLOGY_PATH", _write_yaml(tmp_path, (
        "labels:\n  component: Widget\n"
    )))
    name = _fresh_name()
    try:
        mod = _exec_ontology(name)
    finally:
        sys.modules.pop(name, None)
    assert mod.ONT.component == "Widget"
    assert mod._validate(mod.OntologyConfig()) is not None


# ── 3. origin_location does not return credentials ───────────────────────────

_Q = "SEKRET1"

@pytest.mark.parametrize("ref,expected", [
    (
        f"postgresql://user:{_SECRET}@localhost:5432/agent_data",
        "postgresql://localhost:5432/agent_data",
    ),
    (
        f"live:postgresql://user:{_SECRET}@localhost:5432/agent_data",
        "postgresql://localhost:5432/agent_data",
    ),
    (
        f"redis://:{_SECRET}@localhost:6379/0",
        "redis://localhost:6379/0",
    ),
    (
        f"postgresql://postgres:{_SLASH_SECRET}@localhost:5432/agent_data",
        "",
    ),
    (
        f"live:https://user:{_SECRET}@example.com/watch?token={_SECRET}",
        "https://example.com/watch",
    ),
    (
        f"https://user:{_SECRET}@arxiv.org/abs/1",
        "arxiv.org",
    ),
    (
        f"live:host=db.internal password={_SECRET}",
        "host=db.internal",
    ),
    (
        f"dbname=agent password={_SECRET}",
        "dbname=agent",
    ),
    ("https://medium.com/@author/title", "medium.com"),
    ("https://youtu.be/x@00:04", "youtu.be"),
    (f"https://h.example/a password={_Q}", "h.example"),
    (f"postgresql://localhost/db password={_Q}", "postgresql://localhost/db"),
    (f"live:https://h.example/api/token={_Q}", "https://h.example/api/"),
    (f"postgresql://user:{_Q}?x@localhost/db", ""),
    (f"postgresql://user:{_Q}#x@localhost/db", ""),
    (f"postgresql://user:{_Q} x@localhost/db", ""),
    (f"postgresql://user:{_Q}/x@localhost/db", ""),
    (f"postgresql://user:a@{_Q}/x@localhost/db", ""),
    ("https://user:a@s3cr.et/x@example.com/a", ""),
    ("https://alice.smith:987654?x@example.com/a", ""),
    ("postgresql://user:a@MYSEKRET?token=x@localhost/db", ""),
    ("postgresql://user:987654password=x@localhost/db", "postgresql://localhost/db"),
    (f"live:psql u:{_Q}@host:5432/db", ""),
    (f"notes u:{_Q}@host/db", ""),
    (f"https://user:{_Q}?x@h.example/a", ""),
    (f"https://user:{_Q}#x@h.example/a", ""),
    (f"https://user:{_Q} x@h.example/a", ""),
    (f"https://user:{_Q}/x@h.example/a", ""),
    (f"https://user:a@{_Q}/x@h.example/a", ""),
    (f"://user:{_Q}@localhost/db", ""),
    (f"live:u:{_Q}@host:5432/db", ""),
    (f"user:{_Q}@host/db", ""),
    ("video@00:04", "video"),
    ("coordinator.py@c517dfe", "coordinator.py"),
    ("git@github.com:org/repo", "git"),
    (f"live:psql user:{_Q}@127.0.0.1:5432/agent_data", ""),
    (f"user:{_Q}@127.0.0.1:5432/agent_data", ""),
    (f"live:psql user:{_Q}@[::1]:5432/db", ""),
    (f"postgresql://localhost/db user:{_Q}@replica/db", ""),
    (f"live:https://example.com/status psql user:{_Q}@db.internal:5432/app", ""),
    ("live:https://MYSEKRET/seg@api.example.com/v1", ""),
    ("https://MYSEKRET?x@api.example.com/v1", ""),
    (f'live:http_proxy="user:{_Q}@proxy.internal:8080"', ""),
    ("docs/guide.md#L10 password=x", "docs/guide.md"),
    ("http:///path", ""),
])
def test_defect_origin_drops_credentials(ref, expected):
    got = origin_location(ref)
    for secret in (_SECRET, _SLASH_SECRET, _Q, "s3cr.et", "987654", "MYSEKRET"):
        if secret in ref:
            assert secret not in got
    assert "<url-redacted>" not in got
    assert got == expected
    assert "scrub_url_credentials" not in open(_ONTOLOGY, encoding="utf-8").read()


def test_positive_origin_of_a_clean_ref_is_unchanged():
    assert origin_location("https://arxiv.org/abs/2401.00001") == "arxiv.org"
    assert origin_location("http://example.com/a/b?c=d") == "example.com"
    assert origin_location("shared-memory/scripts/coordinator.py#L1061") == (
        "shared-memory/scripts/coordinator.py"
    )
    assert origin_location("lecture.mp4@00:04") == "lecture.mp4"
    assert origin_location("file:///home/user/video@00:04") == "file:///home/user/video"
    assert origin_location("test_foo.py::test_bar[video@00:04]") == (
        "test_foo.py::test_bar[video"
    )
    assert origin_location("http://home-thx:8888/status") == "home-thx:8888"
    assert origin_location("live:neo4j/census") == "neo4j/census"
    assert origin_location("discussion_context") == ""
    assert origin_location("observation_context") == ""
    assert origin_location(None) == ""
    assert fact_kind_from_source_ref(
        f"postgresql://user:{_SECRET}@localhost/db") == "tested"
    assert fact_kind_from_source_ref(
        f"redis://:{_SECRET}@localhost:6379/0") == "researched"
    assert fact_kind_from_source_ref("https://arxiv.org/x") == "researched"
    assert fact_kind_from_source_ref("ontology.py") == "measured"


# ── 4. the referenced-entity rule is a comment, not a dangling constant ─────

def test_defect_referenced_entity_rule_is_a_comment():
    ontology_src = open(_ONTOLOGY, encoding="utf-8").read()
    coordinator_src = open(
        os.path.join(_SCRIPTS, "coordinator.py"), encoding="utf-8").read()
    assert "GENUINELY_REFERENCED_ENTITY_RULE" not in ontology_src
    assert "GENUINELY_REFERENCED_ENTITY_RULE" not in coordinator_src
    assert "non-superseded MENTIONS edge (decision:890)" in ontology_src
    assert "non-superseded MENTIONS edge (decision:890)" in coordinator_src


def test_positive_referenced_count_still_requires_an_incoming_edge():
    coordinator_src = open(
        os.path.join(_SCRIPTS, "coordinator.py"), encoding="utf-8").read()
    assert "mentions >= 1" in coordinator_src
    assert "genuinely_referenced" in coordinator_src


# ── 5. a bad MIN_ENTITY_NAME_LEN names the variable ──────────────────────────

def _load_with_min_len(monkeypatch, raw):
    if raw is None:
        monkeypatch.delenv("MIN_ENTITY_NAME_LEN", raising=False)
    else:
        monkeypatch.setenv("MIN_ENTITY_NAME_LEN", raw)
    name = _fresh_name()
    try:
        return _exec_ontology(name)
    finally:
        sys.modules.pop(name, None)


@pytest.mark.parametrize("raw", ["", "   ", "nope", "2.5"])
def test_defect_bad_min_entity_name_len_names_the_variable(monkeypatch, raw):
    if raw.strip() == "":
        mod = _load_with_min_len(monkeypatch, raw)
        assert mod.MIN_ENTITY_NAME_LEN == 2
        return
    with pytest.raises(ValueError, match="MIN_ENTITY_NAME_LEN") as caught:
        _load_with_min_len(monkeypatch, raw)
    assert raw in str(caught.value)


@pytest.mark.parametrize("raw,expected", [
    (None, 2),
    ("2", 2),
    ("4", 4),
    ("0", 0),
    ("-1", -1),
])
def test_positive_min_entity_name_len_keeps_integers(monkeypatch, raw, expected):
    src = open(_ONTOLOGY, encoding="utf-8").read()
    assert 'os.environ.get("MIN_ENTITY_NAME_LEN", "2")' in src
    mod = _load_with_min_len(monkeypatch, raw)
    assert mod.MIN_ENTITY_NAME_LEN == expected


# ── 7. a parked fact is not queued, and is not counted twice ────────────────

class _Session:
    def __init__(self, ids):
        self._ids = ids

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def run(self, _query):
        return self

    def data(self):
        return [{"ids": list(self._ids), "total": len(self._ids)}]


class _Driver:
    def __init__(self, ids):
        self._ids = ids

    def session(self):
        return _Session(self._ids)

    def close(self):
        return None


class _Cursor:
    def __init__(self, conn):
        self._conn = conn
        self._rows = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql, params=None):
        if "INSERT INTO neo4j_outbox" in sql:
            self._conn.inserts.append(params)
        elif "technical_docs" in sql:
            self._rows = list(self._conn.rows.items())
        elif "neo4j_outbox" in sql:
            self._rows = [(i,) for i in self._conn.pending]
        else:
            raise AssertionError(sql)

    def fetchall(self):
        return self._rows


class _Conn:
    def __init__(self, rows, pending):
        self.rows = rows
        self.pending = set(pending)
        self.inserts = []

    def cursor(self):
        return _Cursor(self)

    def rollback(self):
        return None

    def commit(self):
        return None

    def close(self):
        return None


def _backfill(monkeypatch, apply: bool):
    import backfill_project_of as bf

    rows = {
        1: "shared-memory-GitHub",
        2: "general_discussion",
        3: " general_discussion ",
        4: None,
        6: "shared-memory-GitHub",
    }
    # 5 is absent from Postgres. 3 is parked and already queued. 6 is queued.
    ids = [1, 2, 3, 4, 5, 6]
    conn = _Conn(rows, pending={3, 6})
    monkeypatch.setattr(bf, "NEO4J_PASS", "not-a-real-password")
    monkeypatch.setattr(bf.GraphDatabase, "driver", lambda *a, **k: _Driver(ids))
    monkeypatch.setattr(bf.psycopg2, "connect", lambda *a, **k: conn)
    monkeypatch.setattr(bf, "gateway_version", lambda: ("9.9.9", (9, 9, 9)))
    argv = ["backfill_project_of.py"]
    if apply:
        argv.append("--apply")
    monkeypatch.setattr(sys, "argv", argv)
    return bf, conn


def _count(text: str, label: str) -> int:
    for line in text.splitlines():
        if label in line:
            return int(line.rsplit(":", 1)[1].strip())
    raise AssertionError(label)


def test_positive_real_project_is_still_queued(monkeypatch, capsys):
    bf, conn = _backfill(monkeypatch, apply=False)
    assert bf.main() == 0
    out = capsys.readouterr().out
    assert "shared-memory-GitHub" in out
    assert _count(out, "TO BACKFILL") >= 1
    assert conn.inserts == []


def test_defect_parked_sentinel_is_excluded_and_not_double_counted(monkeypatch, capsys):
    bf, conn = _backfill(monkeypatch, apply=True)
    assert bf.main() == 0
    out = capsys.readouterr().out
    assert _count(out, "parked (general_discussion)") == 2
    assert _count(out, "already queued for repair") == 1
    assert _count(out, "no resolvable project") == 1
    assert _count(out, "TO BACKFILL") == 1
    assert _count(out, "absent from Postgres") == 1
    # The six facts partition across the five lines. A shared id would sum to 7.
    assert (
        _count(out, "parked (general_discussion)")
        + _count(out, "already queued for repair")
        + _count(out, "no resolvable project")
        + _count(out, "TO BACKFILL")
        + _count(out, "absent from Postgres")
    ) == 6
    projects = [json.loads(params[1])["project"] for params in conn.inserts]
    assert projects == ["shared-memory-GitHub"]
    assert not any(line.strip().endswith("general_discussion") for line in out.splitlines())
