import pytest
pytest.importorskip("fastmcp")
import json
import asyncio
import importlib.util
import os
import subprocess
import sys
from unittest.mock import MagicMock, patch, AsyncMock

# Dynamic load of vector-skill.py
def load_vector_skill():
    path = os.path.join(os.path.dirname(__file__), "..", "mcp", "vector-skill.py")
    spec = importlib.util.spec_from_file_location("vector_skill", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["vector_skill"] = module
    spec.loader.exec_module(module)
    return module

vector_skill = load_vector_skill()
# The /health probe is cached per process. Start as "probed, nothing published" so no test
# sends it, and a token with it, to a live gateway.
vector_skill._CAPABILITY_CACHE = {}

# Mock data
MOCK_EMBEDDING = [0.1] * 1024
MOCK_PG_ID = 42
MOCK_CONTENT = "MCP test content"
MOCK_QUERY = "MCP test query"

@pytest.fixture
def no_skew_probe(monkeypatch):
    """A failed POST makes the client GET /health for version skew; answer it here."""
    monkeypatch.setattr(vector_skill, "check_gateway_compat",
                        AsyncMock(return_value={"compat": "ok"}))


@pytest.mark.asyncio
async def test_thin_client_owns_no_database_handles():
    """The whole point of the re-cut. This MCP server used to run its own copy of
    the retrieval chain against Postgres and Neo4j — which meant a second
    implementation of the read path, and therefore a second implementation of its
    ACCESS CONTROL that simply did not have any: the gateway filters every read on
    `visibility` (global / own private / matching scope), a direct
    `SELECT ... WHERE NOT superseded` filters on none. It also drifted, and it
    imported server-side modules into a client.

    If any of these names come back, that whole class of defect comes back with
    them."""
    for name in ("get_pg_conn", "release_pg_conn", "get_neo4j",
                 "_graph_entity_fallback", "get_embedding",
                 "DB_CONN", "NEO4J_URI", "NEO4J_AUTH"):
        assert not hasattr(vector_skill, name), (
            f"{name} is back — vector-skill must reach memory only through the gateway")
    # Scan CODE only — the module docstring narrates the removed design on
    # purpose, and a prose mention of it is the opposite of a regression.
    src = open(os.path.join(os.path.dirname(__file__), "..", "mcp", "vector-skill.py")).read()
    code = "\n".join(l for l in src.splitlines()
                     if l.strip() and not l.startswith(("#", " ", "\t")) or
                     l.lstrip().startswith(("import ", "from ", "sys.path")))
    for banned in ("import psycopg2", "from neo4j import",
                   "from ontology import", "sys.path.insert"):
        assert banned not in code, f"{banned!r} must not appear in a thin client"


@pytest.mark.asyncio
async def test_client_speaks_the_gateway_wire_version():
    """A stale API_VERSION makes the gateway log skew on every single request."""
    bridge = open(os.path.join(os.path.dirname(__file__), "..",
                               "shared-memory", "scripts", "memory_bridge.py")).read()
    expected = int(next(l for l in bridge.splitlines()
                        if l.startswith("API_VERSION")).split("=")[1])
    assert vector_skill.API_VERSION == expected


@pytest.mark.asyncio
async def test_mcp_save_artifact_success():
    """save_artifact routes through the coordinator (POST /memory/save) — no direct
    Postgres/Neo4j writes — and returns the pg_id from the gateway response."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {
        "status": "success", "pg_id": MOCK_PG_ID, "neo4j": "pending",
        "message": f"Artifact stored with ID {MOCK_PG_ID}.",
    }

    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        result = await vector_skill.save_artifact(
            MOCK_CONTENT, '{"source":"qwen3-27b","project":"shared-memory-GitHub","entities":["TestEntity"]}'
        )

    # The reply is the gateway's object as JSON, the same text the CLI prints.
    assert json.loads(result)["pg_id"] == MOCK_PG_ID
    assert json.loads(result)["status"] == "success"
    # Routed to the gateway save endpoint with metadata as an OBJECT (the codec
    # serialises once — a stringified metadata here would double-encode).
    call = mock_post.call_args
    assert call.args[0].endswith("/memory/save")
    payload = call.kwargs["json"]
    assert isinstance(payload["metadata"], dict)
    assert payload["metadata"]["entities"] == ["TestEntity"]
    # Only what the caller supplied: the CLI sends no timestamp and no model.
    assert payload["metadata"] == {
        "source": "qwen3-27b", "project": "shared-memory-GitHub",
        "entities": ["TestEntity"]}


@pytest.mark.asyncio
async def test_mcp_save_artifact_gateway_down():
    """save_artifact returns the CLI's error object when the gateway is unreachable."""
    with patch("httpx.AsyncClient.post", side_effect=Exception("connection refused")), \
         patch.object(vector_skill, "check_gateway_compat",
                      AsyncMock(return_value={"compat": "ok"})):
        result = json.loads(await vector_skill.save_artifact(
            MOCK_CONTENT, '{"source":"qwen3-27b","project":"shared-memory-GitHub"}'
        ))
    assert result["status"] == "error"
    assert "unreachable" in result["message"].lower()
    assert "connection refused" in result["message"]


@pytest.mark.asyncio
async def test_mcp_save_artifact_surfaces_coordinator_error():
    """A 503 (embedder down) or other coordinator rejection is surfaced verbatim."""
    mock_response = MagicMock()
    mock_response.status_code = 503
    mock_response.json = lambda: {
        "status": "error",
        "message": "Embedding service unreachable after 4 attempts.",
    }
    with patch("httpx.AsyncClient.post", return_value=mock_response):
        result = await vector_skill.save_artifact(
            MOCK_CONTENT, '{"source":"qwen3-27b","project":"shared-memory-GitHub"}'
        )
    result = json.loads(result)
    assert result["status"] == "error"
    assert "Embedding service unreachable" in result["message"]


@pytest.mark.asyncio
async def test_mcp_save_artifact_without_source_is_sent_as_the_cli_sends_it():
    """No source is required: the gateway records the verified agent as source. A save without one reaches the gateway with exactly the caller's metadata."""
    mock_response = MagicMock(status_code=200, json=lambda: {"status": "success", "pg_id": 5})
    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        result = json.loads(await vector_skill.save_artifact(
            MOCK_CONTENT, '{"project":"shared-memory-GitHub","model":"qwen3"}'))
    assert result["status"] == "success"
    assert mock_post.call_args.kwargs["json"]["metadata"] == {
        "project": "shared-memory-GitHub", "model": "qwen3"}

@pytest.mark.asyncio
async def test_mcp_hybrid_search_goes_through_the_gateway():
    """Search delegates the entire chain — embedding, vector search, reranking,
    graph expansion AND read authorization — to POST /memory/search, and renders
    what comes back. The qualified `ref` is surfaced verbatim rather than reduced
    to a bare integer, because a bare integer taken off a summary result resolves
    against the facts table (decision 822)."""
    payload = {"results": [
        {"pg_id": 87, "ref": "summary:87", "record_type": "summary", "tier": 3,
         "content": "Global summary text", "source_pg_ids": [1, 2], "score": None},
        {"pg_id": 92, "ref": "insight:92", "record_type": "insight", "tier": 3,
         "content": "Cross-project principle", "source_pg_ids": [3], "score": None},
        {"pg_id": MOCK_PG_ID, "ref": f"fact:{MOCK_PG_ID}", "record_type": "fact",
         "tier": 1, "content": MOCK_CONTENT, "metadata": {"source": "mcp"},
         "score": 0.88, "graph_context": "BELONGS_TO -> SharedMem"},
    ]}
    mock_response = MagicMock(status_code=200, json=lambda: payload)
    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        result = await vector_skill.hybrid_search_and_rerank(MOCK_QUERY)

    call = mock_post.call_args
    assert call.args[0].endswith("/memory/search")
    assert call.kwargs["json"]["query"] == MOCK_QUERY
    # The CLI's record list, verbatim: every field the gateway sent survives.
    assert json.loads(result) == payload["results"]
    # qualified refs surfaced, never a bare id for a summary
    assert "summary:87" in result and f"fact:{MOCK_PG_ID}" in result


@pytest.mark.asyncio
async def test_mcp_search_by_ref_posts_the_list_and_keeps_obsolete_fields():
    """refs as a comma-separated string or a list posts that list and returns found, reason, obsolete, and superseded_by."""
    both = {"results": [
        {"ref": "fact:1", "by_ref": True, "found": False, "reason": "missing"},
        {"ref": "decision:2", "by_ref": True, "obsolete": "superseded",
         "superseded_by": "fact:9"},
    ]}
    one = {"results": [
        {"ref": "fact:1", "by_ref": True, "found": False, "reason": "missing",
         "obsolete": "superseded", "superseded_by": "fact:9"},
    ]}
    responses = [
        MagicMock(status_code=200, json=lambda: both),
        MagicMock(status_code=200, json=lambda: one),
    ]

    async def _quiet():
        return None

    with patch.object(vector_skill, "_gateway_capability", _quiet), \
         patch.object(vector_skill, "_gateway_capacity", _quiet), \
         patch("httpx.AsyncClient.post", side_effect=responses) as mock_post:
        comma = await vector_skill.hybrid_search_and_rerank(refs="fact:1,decision:2")
        listed = await vector_skill.hybrid_search_and_rerank(refs=["fact:1"])

    assert mock_post.call_args_list[0].kwargs["json"] == {"refs": ["fact:1", "decision:2"]}
    assert mock_post.call_args_list[1].kwargs["json"] == {"refs": ["fact:1"]}
    for rendered in (comma, listed):
        assert '"found": false' in rendered
        assert '"reason": "missing"' in rendered
        assert '"obsolete": "superseded"' in rendered
        assert '"superseded_by": "fact:9"' in rendered
    assert json.loads(listed) == one["results"]


@pytest.mark.asyncio
async def test_mcp_empty_refs_runs_a_normal_search():
    """refs of "" or [] sends no refs key. An empty refs with an empty query is the query-required error."""
    payload = {"results": []}
    mock_response = MagicMock(status_code=200, json=lambda: payload)

    async def _quiet():
        return None

    with patch.object(vector_skill, "_gateway_capability", _quiet), \
         patch.object(vector_skill, "_gateway_capacity", _quiet), \
         patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        await vector_skill.hybrid_search_and_rerank(MOCK_QUERY, refs="")
        await vector_skill.hybrid_search_and_rerank(MOCK_QUERY, refs=[])
        missing = await vector_skill.hybrid_search_and_rerank(refs="")

    assert mock_post.call_args_list[0].kwargs["json"]["query"] == MOCK_QUERY
    assert "refs" not in mock_post.call_args_list[0].kwargs["json"]
    assert mock_post.call_args_list[1].kwargs["json"]["query"] == MOCK_QUERY
    assert "refs" not in mock_post.call_args_list[1].kwargs["json"]
    assert json.loads(missing) == {"status": "error", "message": "query is required"}
    assert mock_post.call_count == 2


@pytest.mark.asyncio
async def test_mcp_non_string_ref_is_an_error_and_sends_nothing():
    """refs=[7, "fact:1"] returns the string-type:id error and posts no search."""
    async def _quiet():
        return None

    with patch.object(vector_skill, "_gateway_capability", _quiet), \
         patch.object(vector_skill, "_gateway_capacity", _quiet), \
         patch("httpx.AsyncClient.post") as mock_post:
        rendered = await vector_skill.hybrid_search_and_rerank(refs=[7, "fact:1"])
    assert json.loads(rendered) == {"status": "error",
                                    "message": "every ref must be a string type:id"}
    assert mock_post.call_count == 0


@pytest.mark.asyncio
async def test_mcp_hybrid_search_reports_a_down_gateway_plainly():
    """The gateway is now the only path to memory, so an outage is a hard failure.
    Saying so beats returning an empty result set that reads as 'nothing found'."""
    with patch("httpx.AsyncClient.post", side_effect=RuntimeError("connection refused")), \
         patch.object(vector_skill, "check_gateway_compat",
                      AsyncMock(return_value={"compat": "ok"})):
        result = json.loads(await vector_skill.hybrid_search_and_rerank(MOCK_QUERY))
    assert result["status"] == "error"
    assert "unreachable" in result["message"].lower()


@pytest.mark.asyncio
async def test_mcp_save_decision_success():
    """save_decision routes through coordinator and returns pg_id on success."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {"status": "success", "pg_id": 77}

    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        result = await vector_skill.save_decision(
            title="Use asyncpg over psycopg2",
            decided_by="Operator",
            project="shared-memory",
            rationale="asyncpg does not block the event loop",
            source="qwen3-30b",
            assisted_by="claude-sonnet-4-6",
            confidence="high",
        )

    assert json.loads(result) == {"status": "success", "pg_id": 77}
    call_kwargs = mock_post.call_args
    payload = call_kwargs[1]["json"] if "json" in call_kwargs[1] else call_kwargs.kwargs["json"]
    assert payload["metadata"]["type"] == "decision"
    assert payload["metadata"]["decision"]["decided_by"] == "Operator"
    assert payload["metadata"]["decision"]["confidence"] == "high"
    # A decision names no entities of its own (decision:1664) — the MCP tool
    # no longer accepts the parameter, and the metadata always carries [].
    assert payload["metadata"]["entities"] == []


@pytest.mark.asyncio
async def test_mcp_save_decision_rejects_removed_entities_kwarg():
    """`entities` was removed from the tool's parameter surface (v0.9.69) —
    a caller still passing it must get a TypeError, never a silent no-op."""
    with pytest.raises(TypeError):
        await vector_skill.save_decision(
            title="T", decided_by="X", project="P", rationale="R",
            source="s", entities="asyncpg",
        )


@pytest.mark.asyncio
async def test_mcp_save_decision_grounded_in_and_elicited():
    """save_decision must expose grounded_in/elicited (capture-surface parity
    with memory_bridge.py's build_decision_metadata) — before this fix an LM
    Studio agent had no way to ground a decision in supporting facts or mark
    a field elicited at all, regardless of intent."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {"status": "success", "pg_id": 78}

    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        await vector_skill.save_decision(
            title="T", decided_by="X", project="P", rationale="R", source="qwen3",
            grounded_in="601:considered,602,603:rejected",
            elicited=True,
        )

    call_kwargs = mock_post.call_args
    payload = call_kwargs[1]["json"] if "json" in call_kwargs[1] else call_kwargs.kwargs["json"]
    meta = payload["metadata"]
    assert meta["grounded_in"] == [601, 602, 603]
    assert meta["grounded_roles"] == {"601": "considered", "603": "rejected"}
    assert meta["elicited"] is True


@pytest.mark.asyncio
async def test_mcp_save_decision_omits_grounded_in_and_elicited_when_absent():
    """Defaults stay silent — no empty grounded_in/elicited keys clutter every
    plain decision save."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {"status": "success", "pg_id": 79}

    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        await vector_skill.save_decision(
            title="T", decided_by="X", project="P", rationale="R", source="qwen3",
        )

    call_kwargs = mock_post.call_args
    payload = call_kwargs[1]["json"] if "json" in call_kwargs[1] else call_kwargs.kwargs["json"]
    meta = payload["metadata"]
    assert "grounded_in" not in meta
    assert "grounded_roles" not in meta
    assert "elicited" not in meta


@pytest.mark.asyncio
async def test_mcp_save_decision_stores_an_alternative_containing_a_comma_whole():
    """Group 1 parity: this client carried the SAME `.split(",")` as
    memory_bridge.py, so the shredding was never a CLI defect — both front doors
    fragmented a well-written alternative, in Postgres and in the graph. A
    capture surface must not accept a value it cannot faithfully represent."""
    alt = "use explicit Neo4j transactions for atomicity (APOC not available, auto-commit is the existing pattern)"
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {"status": "success", "pg_id": 80}

    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        await vector_skill.save_decision(
            title="T", decided_by="X", project="P", rationale="R", source="qwen3",
            alternatives=[alt],
        )

    call_kwargs = mock_post.call_args
    payload = call_kwargs[1]["json"] if "json" in call_kwargs[1] else call_kwargs.kwargs["json"]
    assert payload["metadata"]["decision"]["alternatives"] == [alt]


@pytest.mark.asyncio
async def test_mcp_save_decision_treats_a_lone_string_as_one_alternative():
    """Under-splitting is the safe direction — it never invents an option."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {"status": "success", "pg_id": 81}

    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        await vector_skill.save_decision(
            title="T", decided_by="X", project="P", rationale="R", source="qwen3",
            alternatives="psycopg2, aiopg",
        )

    call_kwargs = mock_post.call_args
    payload = call_kwargs[1]["json"] if "json" in call_kwargs[1] else call_kwargs.kwargs["json"]
    assert payload["metadata"]["decision"]["alternatives"] == ["psycopg2, aiopg"]


@pytest.mark.asyncio
async def test_mcp_save_decision_coordinator_down():
    """save_decision returns the CLI's error object when the coordinator is unreachable."""
    with patch("httpx.AsyncClient.post", side_effect=Exception("connection refused")), \
         patch.object(vector_skill, "check_gateway_compat",
                      AsyncMock(return_value={"compat": "ok"})):
        result = json.loads(await vector_skill.save_decision(
            title="T", decided_by="X", project="P",
            rationale="R", source="test-model",
        ))
    assert result["status"] == "error"
    assert "unreachable" in result["message"].lower()


@pytest.mark.asyncio
async def test_mcp_save_decision_coordinator_returns_400():
    """save_decision surfaces coordinator error messages (e.g. missing required fields).

    The status code is now the one this test's name always claimed — 400, not
    the 200 an unset mock attribute silently implied. A validation refusal must
    reach the caller carrying the gateway's own words, whatever the status
    class it arrives under.
    """
    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.json = lambda: {
        "status": "error",
        "message": "decision save missing required fields: ['rationale']",
    }
    with patch("httpx.AsyncClient.post", return_value=mock_response):
        result = json.loads(await vector_skill.save_decision(
            title="T", decided_by="X", project="P",
            rationale="", source="test-model",
        ))
    assert result["status"] == "error"
    assert "rationale" in result["message"]


@pytest.mark.asyncio
async def test_mcp_save_retrospective_success():
    """save_retrospective routes through the coordinator and reports the
    target decision's pg_id plus this record's own pg_id. No prior test
    covered this tool at all."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {"status": "success", "pg_id": 91, "target_pg_id": 43}

    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        result = await vector_skill.save_retrospective(
            pg_id=43, rating="validated", notes="held up in prod", source="qwen3",
            grounded_in="601",
        )

    assert json.loads(result) == {"status": "success", "pg_id": 91, "target_pg_id": 43}
    call_kwargs = mock_post.call_args
    payload = call_kwargs[1]["json"] if "json" in call_kwargs[1] else call_kwargs.kwargs["json"]
    assert payload["pg_id"] == 43
    assert payload["rating"] == "validated"


@pytest.mark.asyncio
async def test_mcp_save_retrospective_grounded_in_and_elicited():
    """save_retrospective must expose grounded_in/elicited too — same capture-
    surface parity gap as save_decision, same fix."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {"status": "success", "pg_id": 92, "target_pg_id": 43}

    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        await vector_skill.save_retrospective(
            pg_id=43, rating="validated", notes="n", source="qwen3",
            grounded_in="601,602:considered",
            elicited=True,
        )

    call_kwargs = mock_post.call_args
    payload = call_kwargs[1]["json"] if "json" in call_kwargs[1] else call_kwargs.kwargs["json"]
    assert payload["grounded_in"] == [601, 602]
    assert payload["grounded_roles"] == {"602": "considered"}
    assert payload["elicited"] is True


@pytest.mark.asyncio
async def test_mcp_check_memory_health_asks_the_gateway():
    """Health is what the gateway reports — daemons, backends, consolidation
    liveness — not a row count from a database handle this client should not
    hold. It is also the only check that exercises the path the client uses."""
    gw = {"status": "ok", "version": "0.7.7", "api_version": vector_skill.API_VERSION,
          "daemon": "running", "rem_daemon": "running", "embedder": "ok"}
    mock_response = MagicMock(status_code=200, json=lambda: gw)
    with patch("httpx.AsyncClient.get", return_value=mock_response) as mock_get:
        result = json.loads(await vector_skill.check_memory_health())

    assert mock_get.call_args.args[0].endswith("/health")
    assert result["status"] == "ok"
    assert result["client"]["version"] == vector_skill.VERSION
    assert "version_skew" not in result["client"]


@pytest.mark.asyncio
async def test_mcp_check_memory_health_names_version_skew():
    gw = {"status": "ok", "api_version": 99}
    mock_response = MagicMock(status_code=200, json=lambda: gw)
    with patch("httpx.AsyncClient.get", return_value=mock_response):
        result = json.loads(await vector_skill.check_memory_health())
    assert "version_skew" in result["client"]


@pytest.mark.asyncio
async def test_mcp_check_memory_health_unreachable_gateway():
    with patch("httpx.AsyncClient.get", side_effect=RuntimeError("refused")), \
         patch.object(vector_skill, "check_gateway_compat",
                      AsyncMock(return_value={"compat": "ok"})):
        result = json.loads(await vector_skill.check_memory_health())
    assert result["status"] == "error"
    assert "unreachable" in result["message"].lower()
    assert "refused" in result["message"]


@pytest.mark.asyncio
async def test_mcp_check_memory_health_timeout_is_not_reported_as_down():
    import httpx
    with patch("httpx.AsyncClient.get", side_effect=httpx.ReadTimeout("")), \
         patch.object(vector_skill, "check_gateway_compat",
                      AsyncMock(return_value={"compat": "ok"})):
        result = json.loads(await vector_skill.check_memory_health())
    assert result["status"] == "error"
    assert "UP and SLOW" in result["message"]
    assert "systemctl" not in result["message"]


@pytest.mark.asyncio
async def test_mcp_check_memory_health_keeps_the_503_verdict():
    body = {"status": "down", "version": "1.0.14", "api_version": 5, "role": "full",
            "dependencies": {"embedder": {"state": "down", "reason": "no vector"}}}
    resp = MagicMock(status_code=503, json=lambda: body)
    with patch("httpx.AsyncClient.get", return_value=resp):
        result = json.loads(await vector_skill.check_memory_health())
    assert result["status"] == "down"
    assert result["dependencies"]["embedder"]["reason"] == "no vector"
    assert result["client"]["tool"] == "vector-skill"


@pytest.mark.asyncio
async def test_mcp_record_lineage_requires_a_valid_ref():
    """A bare id is accepted for compatibility; a malformed or wrongly-typed
    qualified ref is refused before it can resolve against the wrong table."""
    bad = json.loads(await vector_skill.record_lineage("summary:notanumber"))
    assert "type:id" in bad["error"]
    bad2 = json.loads(await vector_skill.record_lineage("widget:12"))
    assert "type:id" in bad2["error"]

    mock_response = MagicMock(status_code=200, json=lambda: {"pg_id": 87, "exists": True})
    with patch("httpx.AsyncClient.get", return_value=mock_response) as mock_get:
        ok = await vector_skill.record_lineage("summary:87")
    assert mock_get.call_args.args[0].endswith("/memory/status/summary:87")
    assert json.loads(ok)["exists"] is True


# ── supersede / review_hold MCP tools (fact supersession, decision 381/384) ──

@pytest.mark.asyncio
async def test_mcp_supersede_bare_retract():
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {
        "status": "success", "superseded": 7, "superseded_by": None,
        "purged_outbox": 1, "message": "Fact 7 superseded (retracted, no replacement).",
    }
    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        result = await vector_skill.supersede(7)
    assert "superseded" in result.lower()
    call = mock_post.call_args
    assert call.args[0].endswith("/memory/supersede")
    assert call.kwargs["json"] == {"pg_id": 7}          # no `by` when omitted


@pytest.mark.asyncio
async def test_mcp_supersede_with_successor():
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {
        "status": "success", "superseded": 7, "superseded_by": 9,
        "purged_outbox": 0, "message": "Fact 7 superseded by 9.",
    }
    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        result = await vector_skill.supersede(7, by=9)
    assert "9" in result
    assert mock_post.call_args.kwargs["json"] == {"pg_id": 7, "by": 9}


@pytest.mark.asyncio
async def test_mcp_supersede_surfaces_coordinator_error():
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {"status": "error", "message": "fact 7 is already superseded"}
    with patch("httpx.AsyncClient.post", return_value=mock_response):
        result = json.loads(await vector_skill.supersede(7))
    assert result == {"status": "error", "message": "fact 7 is already superseded"}


@pytest.mark.asyncio
async def test_mcp_review_hold():
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = lambda: {
        "status": "success", "summary_id": 3, "reviewed": {"old": 5, "by": 6},
        "message": "Summary 3: supersession of 5 marked reviewed-and-held.",
    }
    with patch("httpx.AsyncClient.post", return_value=mock_response) as mock_post:
        result = await vector_skill.review_hold(3, 5)
    assert "reviewed-and-held" in result
    call = mock_post.call_args
    assert call.args[0].endswith("/memory/review_hold")
    assert call.kwargs["json"] == {"summary_id": 3, "pg_id": 5}


# ── Client-scoped env: never load the framework/server env ───────────────────

def _vs_module():
    """Load vector-skill.py fresh (module name has a dash, so import by path)."""
    import importlib.util
    path = os.path.join(os.path.dirname(__file__), "..", "mcp", "vector-skill.py")
    spec = importlib.util.spec_from_file_location("vector_skill_env", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_server_env_is_recognised_and_refused(tmp_path):
    """A client must never inherit the framework env: it carries the whole
    AGENT_TOKENS registry plus both DB passwords, so loading it would hand this
    one client every other agent's credentials and defeat per-origin tokens."""
    vs = _vs_module()
    for key in ("AGENT_TOKENS=claude:tok_a,grok:tok_b",
                "PG_PASSWORD=hunter2",
                "NEO4J_PASSWORD=hunter2"):
        f = tmp_path / f"{key.split('=')[0]}.env"
        f.write_text(f"COORDINATOR_URL=http://localhost:8888\n{key}\n")
        assert vs._looks_like_server_env(str(f)) is True, key


def test_client_env_is_accepted(tmp_path):
    """AGENT_TOKEN (singular) is exactly what a client SHOULD hold."""
    vs = _vs_module()
    f = tmp_path / "client.env"
    f.write_text("AGENT_TOKEN=tok_mine\nCOORDINATOR_URL=http://localhost:8888\n"
                 "AGENT_ID=some_other_host\n")
    assert vs._looks_like_server_env(str(f)) is False


def test_agent_token_singular_is_not_mistaken_for_the_registry(tmp_path):
    """The obvious footgun: AGENT_TOKEN vs AGENT_TOKENS differ by one character,
    and refusing a legitimate client env would break every MCP install."""
    vs = _vs_module()
    f = tmp_path / "singular.env"
    f.write_text("AGENT_TOKEN=tok_mine\n")
    assert vs._looks_like_server_env(str(f)) is False


def test_commented_server_keys_do_not_trigger_the_refusal(tmp_path):
    """.env files are copied from .env.example, which carries commented keys."""
    vs = _vs_module()
    f = tmp_path / "commented.env"
    f.write_text("# AGENT_TOKENS=agent:tok\n# PG_PASSWORD=\nAGENT_TOKEN=tok_mine\n")
    assert vs._looks_like_server_env(str(f)) is False


def test_missing_file_is_not_a_server_env(tmp_path):
    vs = _vs_module()
    assert vs._looks_like_server_env(str(tmp_path / "nope.env")) is False


# ── D.4 (SEC round, ADV1-15): key-parsed, case/whitespace/export-tolerant ───

@pytest.mark.parametrize("line", [
    "agent_tokens=claude:tok_a",
    "Agent_Tokens=claude:tok_a",
    "AGENT_TOKENS =claude:tok_a",
    "export AGENT_TOKENS=claude:tok_a",
    "EXPORT AGENT_TOKENS=claude:tok_a",
])
def test_server_env_recognised_regardless_of_case_whitespace_or_export(tmp_path, line):
    """Fix round F5 (SEC1 HIGH-3 + MED-5): _ENV_KEY_RE's "export " match
    was case-SENSITIVE, so "EXPORT AGENT_TOKENS=..." matched no branch of
    the regex at all — _looks_like_server_env() never even saw a key to
    compare, and an "EXPORT "-prefixed framework .env loaded as if it were
    this client's own."""
    vs = _vs_module()
    f = tmp_path / "variant.env"
    f.write_text(f"COORDINATOR_URL=http://localhost:8888\n{line}\n")
    assert vs._looks_like_server_env(str(f)) is True, line


def test_server_env_not_falsely_triggered_by_a_value_containing_the_substring(tmp_path):
    """The corrected KEY-based check must not fire on a line whose VALUE
    merely contains 'AGENT_TOKENS=' as literal text -- the pre-D.4 substring
    check could have (a false positive in the SAFE direction, but still a
    behaviour worth pinning as the fix's own justification)."""
    vs = _vs_module()
    f = tmp_path / "value_substring.env"
    f.write_text("SOME_NOTE=see AGENT_TOKENS=... in the docs\nAGENT_TOKEN=tok_mine\n")
    assert vs._looks_like_server_env(str(f)) is False


def test_agent_id_is_read_in_exactly_one_place():
    """AGENT_ID is a LOCAL label only — the gateway overwrites metadata["source"]
    with the authenticated token identity (coordinator.py), so per-origin
    differentiation is by TOKEN, server-side, and never by this value. It still
    wants one source: it used to default to "vector_skill" at module level and
    "lm_studio" at three call sites, so logs and the search agent_id field
    disagreed within a single process depending on which tool ran.
    """
    src = open(os.path.join(os.path.dirname(__file__), "..", "mcp", "vector-skill.py"),
               encoding="utf-8").read()
    assert src.count('os.environ.get("AGENT_ID"') == 1, (
        "AGENT_ID is read in more than one place — a second default can diverge "
        "from the first, which is the inconsistency this pins"
    )


def test_every_401_routes_through_the_auth_helper():
    """Six tools — all of them WRITE tools — inlined their own 401 message and so
    never logged the auth failure, which is the worse half to lose from the audit
    trail. Three different message texts had already drifted apart. One helper
    now owns the response, and it is the single place the token-source guidance
    lives, so it cannot go stale in five copies again.
    """
    path = os.path.join(os.path.dirname(__file__), "..", "mcp", "vector-skill.py")
    src = open(path, encoding="utf-8").read()
    lines = src.split("\n")

    checks = [i for i, l in enumerate(lines) if "status_code == 401" in l]
    assert checks, "no 401 handling found at all"
    for i in checks:
        following = lines[i + 1]
        assert "_auth_rejected(" in following, (
            f"line {i + 2} handles a 401 without the helper — it will not log the "
            f"failure: {following.strip()[:70]}"
        )

    assert "rejected token" not in src.lower().replace(
        "rejected this client's token", ""), (
        "an inline 401 message is back; _auth_rejected owns that text"
    )


def test_auth_helper_is_called_with_the_calling_tool_name():
    """The log's `tool` field was the literal "vector_skill" at every site, so it
    never said which call was rejected."""
    path = os.path.join(os.path.dirname(__file__), "..", "mcp", "vector-skill.py")
    src = open(path, encoding="utf-8").read()
    assert '_auth_rejected("vector_skill")' not in src, (
        "the helper is being passed the client name instead of the tool name"
    )


# ── The docs that describe this surface must track it (change Group 1) ────────

def _repo(*parts):
    return os.path.join(os.path.dirname(__file__), "..", *parts)


def _registered_tools() -> list:
    """Tool names actually registered with @mcp.tool, read from the source."""
    import ast
    tree = ast.parse(open(_repo("mcp", "vector-skill.py"), encoding="utf-8").read())
    names = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                target = dec.func if isinstance(dec, ast.Call) else dec
                if isinstance(target, ast.Attribute) and target.attr == "tool":
                    names.append(node.name)
    return names


# Every tool the MCP server registers. EXHAUSTIVE, and a set rather than a
# floor: a tool appearing is a surface an LM-Studio-driven model can call and a
# gateway route that must accept it; a tool disappearing is a documented
# capability that silently stops existing for those models while the CLI keeps
# it. The CLI half of that parity is pinned in
# test_change_group_contracts._CLI_ACTIONS.
_MCP_TOOLS = {
    "hybrid_search_and_rerank", "save_artifact",
    "save_decision", "save_retrospective", "supersede", "review_hold",
    "check_memory_health", "memory_telemetry", "record_lineage", "graph_query",
}


def test_the_mcp_server_registers_exactly_these_tools():
    assert set(_registered_tools()) == _MCP_TOOLS, (
        f"registered MCP tools are {sorted(_registered_tools())}, pinned "
        f"{sorted(_MCP_TOOLS)}. Changing the tool surface is a Group 1 change: "
        "update mcp/system-prompt.md, mcp/README.md's count, SKILL.md's parity "
        "paragraph, and this set."
    )


def test_system_prompt_names_every_registered_mcp_tool():
    """The MCP surface grew while its system prompt described 8 tools — so a
    model driven by it never knew it could trace lineage or query the graph.
    Adding a tool without documenting it makes the tool unreachable in
    practice."""
    tools = _registered_tools()
    assert len(tools) >= 10, f"expected the full tool surface, found {tools}"
    prompt = open(_repo("mcp", "system-prompt.md"), encoding="utf-8").read()
    missing = [t for t in tools if t not in prompt]
    assert not missing, f"system-prompt.md does not mention MCP tool(s): {missing}"


def test_system_prompt_does_not_send_the_model_to_a_database_mcp():
    """It used to list `neo4j-memory` as search step 2. A direct-bolt database MCP
    connects past the gateway, and the gateway is what applies the read-visibility
    predicate — so that fallback pointed at the exact unauthorized path removed
    from this client in v0.8.0."""
    prompt = open(_repo("mcp", "system-prompt.md"), encoding="utf-8").read()
    assert "Never register or reach for a database MCP" in prompt, (
        "the prohibition on database MCPs is missing"
    )
    # BOTH stores, named. Postgres is the more tempting one — a generic SQL MCP
    # looks harmless next to a graph driver, and it reaches the same rows with the
    # same absence of a visibility predicate.
    for store in ("Postgres", "Neo4j"):
        assert store in prompt.split("Never register or reach for a database MCP")[1][:600], (
            f"the prohibition does not name {store} — a reader will assume it is "
            f"about the other store only"
        )
    section = prompt.split("# SEARCH-FIRST MANDATE")[1].split("\n# ", 1)[0]
    # Only the ENUMERATED steps — the prohibition below them names the forbidden
    # servers on purpose, so scanning the whole section would flag its own warning.
    steps = [l for l in section.splitlines()
             if l.lstrip().startswith(("1.", "2.", "3.", "4."))]
    assert steps, "the search hierarchy has no enumerated steps"
    joined = "\n".join(steps).lower()
    for forbidden in ("neo4j-memory", "server-postgres", "postgres-mcp",
                      "mcp-postgres", "server-neo4j"):
        assert forbidden not in joined, (
            f"a direct database MCP ({forbidden}) is back among the recommended "
            f"search steps — it reaches the rows with no visibility predicate"
        )
    assert "graph_query" in joined, (
        "the authorized graph fallback should be the escalation step"
    )


def test_shipped_mcp_config_registers_no_database_server():
    """The config we ship must not itself register the thing the prompt forbids.
    A database MCP alongside rag-orchestrator re-opens read authorization from the
    other side: the gateway filters every read on `visibility`, a raw SQL or Bolt
    connection filters on nothing."""
    import json as _json
    cfg = _json.load(open(_repo("mcp", "mcp.json"), encoding="utf-8"))
    servers = cfg.get("mcpServers") or cfg
    for name, entry in servers.items():
        blob = (name + " " + _json.dumps(entry)).lower()
        for forbidden in ("server-postgres", "postgres-mcp", "mcp-postgres",
                          "neo4j-memory", "server-neo4j", "psycopg", "bolt://"):
            assert forbidden not in blob, (
                f"mcp.json server '{name}' looks like a direct database MCP "
                f"({forbidden}) — memory access goes through the gateway only"
            )


def test_readme_mcp_config_block_carries_the_token():
    """README's rag-orchestrator example had no env block at all, so anyone
    following it built a client with no AGENT_TOKEN — auth has been mandatory
    since v0.3.5, so every call would 401. Broken on arrival, not merely stale."""
    readme = open(_repo("README.md"), encoding="utf-8").read()
    # Anchor on the example itself, not a numbered heading — the 0.9.0 README
    # rewrite renumbered every section (the old pin was "## 16. LM Studio MCP
    # Configuration"), and the contract is about the example's content, which
    # must hold wherever the section lands.
    assert '"rag-orchestrator"' in readme, (
        "the README no longer shows a rag-orchestrator MCP example at all"
    )
    block = readme.split('"rag-orchestrator"')[1].split("```")[0]
    assert '"AGENT_TOKEN"' in block, (
        "the rag-orchestrator example omits AGENT_TOKEN — following it yields a "
        "client that 401s on every call"
    )
    assert '"COORDINATOR_URL"' in block


# ── v0.9.47: MCP-surface review fixes (whole-file review, 2026-08-24) ────────

def test_manual_env_parser_loads_token_without_dotenv(tmp_path, monkeypatch):
    """An env loader must never silently no-op because its parser dependency is
    missing — that class once reported a CREDENTIALS error for a missing
    DEPENDENCY. Mutation target: reverting _load_env_manually's call (or its
    body) to `pass` must kill this test.

    Probe key renamed PROBE_ONLY_KEY -> PROBE_ONLY_VALUE (MCPW-R2-C5 delta
    D1): the ported _CLIENT_SECRET_SUFFIXES now contains "_KEY", so the old
    name was itself secret-shaped and this test would pin the filter working
    (correctly) rather than what it always meant to pin (the parser loads a
    benign value).

    QA build review HIGH-1 (2026-09-01, opus): this test used to assert
    solely on the benign PROBE_ONLY_VALUE, even though its own fixture
    already wrote AGENT_TOKEN=tok_manual_parse and nothing ever checked it.
    Proven by the reviewer: deleting BOTH the AGENT_TOKEN diversion and the
    secret-key skip from _load_env_manually left the FULL SUITE GREEN. The
    three assertions below close that hole — keep them."""
    vs = load_vector_skill()
    env = tmp_path / ".env"
    env.write_text("AGENT_TOKEN=tok_manual_parse\n# comment\nBADLINE\n")
    monkeypatch.delenv("PROBE_ONLY_VALUE", raising=False)
    monkeypatch.delenv("AGENT_TOKEN", raising=False)
    monkeypatch.delenv("FAKE_PROVIDER_SECRET", raising=False)
    env.write_text(env.read_text() + "PROBE_ONLY_VALUE=probe_val\n"
                                      "FAKE_PROVIDER_SECRET=shh\n")
    try:
        vs._load_env_manually(str(env))
        # (a) AGENT_TOKEN diverted to the private var, never exported.
        assert vs._AGENT_TOKEN_FROM_FILE == "tok_manual_parse"
        assert "AGENT_TOKEN" not in os.environ
        # (b) a secret-shaped key (suffix _SECRET) is skipped — never exported.
        assert "FAKE_PROVIDER_SECRET" not in os.environ
        # (c) the benign key still exports normally.
        assert os.environ.get("PROBE_ONLY_VALUE") == "probe_val"
    finally:
        # try/finally with a DIRECT os.environ.pop — not monkeypatch.delenv
        # — for the cleanup. Two separate hazards, both measured:
        #
        # (1) _load_env_manually writes os.environ DIRECTLY (that is the
        #     production behaviour under test), so a defect that makes a
        #     secret-shaped key or AGENT_TOKEN land in os.environ must still
        #     be cleaned up even though the assertion catching it raises
        #     first and skips a trailing (non-finally) cleanup line.
        # (2) monkeypatch.delenv is the WRONG tool for that cleanup, even
        #     inside finally: pytest's monkeypatch fixture restores every
        #     tracked change to its PRE-CALL value at fixture teardown, and
        #     "pre-call value" here is exactly the leaked one this delenv
        #     call would otherwise seem to remove — so the leak reappears
        #     the moment this test function returns, one step later than
        #     expected, and pollutes the NEXT test instead. Reproduced with
        #     a two-line probe (monkeypatch.delenv on a key set by a direct
        #     os.environ write, inside finally, then asserted absent from a
        #     SEPARATE following test — it comes back). os.environ.pop is a
        #     real, permanent removal monkeypatch's own teardown cannot
        #     undo.
        os.environ.pop("PROBE_ONLY_VALUE", None)
        os.environ.pop("AGENT_TOKEN", None)
        os.environ.pop("FAKE_PROVIDER_SECRET", None)


def test_manual_env_parser_strips_export_prefix_before_classifying(tmp_path, monkeypatch):
    """Fix round F5 (SEC1 HIGH-3 + MED-5): before this fix, the stored key
    for an "export AGENT_TOKENS=..." line was the literal string "export
    AGENT_TOKENS" — matching neither the AGENT_TOKEN diversion nor
    _is_client_secret_key's exact-name list (it ends in the plural
    "TOKENS" with "export " still attached) — so this legitimate shell-
    sourceable form exported the registry straight into os.environ. Probed
    with both "export " and "EXPORT " prefixes, mirroring _looks_like_
    server_env's own two forms."""
    vs = load_vector_skill()
    env = tmp_path / ".env"
    env.write_text("export AGENT_TOKENS=claude:tok_a,grok:tok_b\n"
                    "EXPORT PG_PASSWORD=hunter2\n")
    for key in ("AGENT_TOKENS", "export AGENT_TOKENS", "PG_PASSWORD", "EXPORT PG_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    try:
        vs._load_env_manually(str(env))
        assert "export AGENT_TOKENS" not in os.environ
        assert "AGENT_TOKENS" not in os.environ
        assert "EXPORT PG_PASSWORD" not in os.environ
        assert "PG_PASSWORD" not in os.environ
    finally:
        for key in ("AGENT_TOKENS", "export AGENT_TOKENS", "PG_PASSWORD", "EXPORT PG_PASSWORD"):
            os.environ.pop(key, None)


def test_is_client_secret_key_normalises_a_raw_lowercase_key(tmp_path):
    """Fix round F11 (SEC1 MED-7): _is_client_secret_key() now normalises
    INTERNALLY — a raw (un-normalised) lowercase key must still classify
    secret, not rely on every call site pre-normalising it."""
    vs = load_vector_skill()
    assert vs._is_client_secret_key("agent_tokens") is True
    assert vs._is_client_secret_key("Pg_Password") is True
    assert vs._is_client_secret_key("agent_token") is False   # the exemption
    assert vs._is_client_secret_key("﻿ agent_tokens") is True  # BOM+space


def test_manual_env_parser_never_overrides_real_env(tmp_path, monkeypatch):
    """Exported-value-wins semantics, same as migrations/apply.py:
    an externally-set variable wins over the file value. Probe key renamed
    PROBE_ONLY_KEY -> PROBE_ONLY_VALUE for the same reason as the test above —
    "_KEY" is now secret-shaped and would be skipped, making the precedence
    assertion vacuous.

    QA build review MED-2 (2026-09-01, opus): this test was ITSELF still
    vacuous against a no-op parser body — the PROBE_ONLY_VALUE assertion
    passes whether the parser respects precedence, ignores the file
    entirely, or does nothing at all, because monkeypatch.setenv already
    set that exact value before the parser ever ran. A second,
    non-conflicting key in the SAME file makes the test bite: it can only
    read "env_val" (unchanged) for the first AND "second_val" (freshly
    loaded) for the second if the parser actually read the file and left
    the conflicting key alone. Mutation-proven: reverting
    _load_env_manually's body to `pass` kills the PROBE_SECOND_VALUE
    assertion (see HANDOFF's mutation table)."""
    vs = load_vector_skill()
    env = tmp_path / ".env"
    env.write_text("PROBE_ONLY_VALUE=file_val\nPROBE_SECOND_VALUE=second_val\n")
    monkeypatch.setenv("PROBE_ONLY_VALUE", "env_val")
    monkeypatch.delenv("PROBE_SECOND_VALUE", raising=False)
    try:
        vs._load_env_manually(str(env))
        assert os.environ.get("PROBE_ONLY_VALUE") == "env_val"
        assert os.environ.get("PROBE_SECOND_VALUE") == "second_val", (
            "the parser did not actually load the file — this is what makes "
            "the precedence assertion above non-vacuous"
        )
    finally:
        # Direct os.environ.pop, not monkeypatch.delenv — see the detailed
        # note in test_manual_env_parser_loads_token_without_dotenv above:
        # PROBE_SECOND_VALUE is written directly to os.environ by the code
        # under test, and monkeypatch.delenv on a key set that way only
        # defers the leak to this test's own fixture teardown instead of
        # actually removing it.
        os.environ.pop("PROBE_SECOND_VALUE", None)


def test_audit_log_write_is_offloaded_and_ordered(tmp_path, monkeypatch):
    """_append_log must not block the event loop: the disk write goes through
    the single-thread _LOG_EXECUTOR (ordering preserved). Mutation target:
    restoring the inline open/write keeps this green only if the executor is
    still drained — asserting the executor received the work is the guard."""
    vs = load_vector_skill()
    monkeypatch.setenv("MEMORY_LOG_LEVEL", "3")
    monkeypatch.setenv("MEMORY_LOG_PATH", str(tmp_path))
    calls = []
    real_submit = vs._LOG_EXECUTOR.submit
    monkeypatch.setattr(vs._LOG_EXECUTOR, "submit",
                        lambda fn, *a: calls.append(a) or real_submit(fn, *a))
    vs._append_log("probe_tool", 2, "probe_event", {"k": "v"})
    assert calls, "audit write did not go through the executor"
    import concurrent.futures
    vs._LOG_EXECUTOR.submit(lambda: None).result(timeout=5)
    logfile = tmp_path / "probe_tool.log"
    if logfile.exists():
        assert "probe_event" in logfile.read_text()


def test_audit_log_is_created_0600_in_a_0700_directory(tmp_path, monkeypatch):
    vs = load_vector_skill()
    log_dir = tmp_path / "logs"
    monkeypatch.setenv("MEMORY_LOG_LEVEL", "3")
    monkeypatch.setenv("MEMORY_LOG_PATH", str(log_dir))
    old_umask = os.umask(0o022)
    try:
        vs._append_log("probe_tool", 2, "probe_event", {})
        vs._LOG_EXECUTOR.submit(lambda: None).result(timeout=5)
    finally:
        os.umask(old_umask)
    assert log_dir.stat().st_mode & 0o777 == 0o700
    assert (log_dir / "probe_tool.log").stat().st_mode & 0o777 == 0o600


def test_existing_loose_audit_log_is_tightened_before_append(tmp_path):
    vs = load_vector_skill()
    logfile = tmp_path / "probe_tool.log"
    logfile.write_text("old\n")
    logfile.chmod(0o644)
    vs._append_line(str(logfile), "new\n")
    assert logfile.stat().st_mode & 0o777 == 0o600
    assert logfile.read_text() == "old\nnew\n"


def test_loose_audit_log_is_already_0600_when_the_line_is_written(tmp_path, monkeypatch):
    vs = load_vector_skill()
    logfile = tmp_path / "probe_tool.log"
    logfile.write_text("old\n")
    logfile.chmod(0o644)
    real_fdopen = os.fdopen
    modes_at_write = []

    def spying_fdopen(fd, *args, **kwargs):
        handle = real_fdopen(fd, *args, **kwargs)
        real_write = handle.write

        def write(text):
            modes_at_write.append(os.fstat(handle.fileno()).st_mode & 0o777)
            return real_write(text)

        handle.write = write
        return handle

    monkeypatch.setattr(vs.os, "fdopen", spying_fdopen)
    vs._append_line(str(logfile), "new\n")
    assert modes_at_write == [0o600]


# ── MCPW-R2-C5: wall the MCP client's secrets out of os.environ ─────────────
# (MCPW_R2C5_Builder_Brief.md, origin fact:1816) — ports memory_bridge.py's
# reviewed S-18/A2-finding-7/R6 loader shape onto this door.

_VECTOR_SKILL_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "mcp", "vector-skill.py"))


def test_walled_env_secrets_never_reach_os_environ_subprocess(tmp_path):
    """T1 (brief §4) — pins I6' (no secret-shaped file value ever enters
    os.environ) + I7 (loader runs before the first module-level config read).
    SUBPROCESS MANDATORY (Opus M4): the in-process module cache
    (sys.modules["vector_skill"], populated at collection time by
    load_vector_skill()) means a second in-process import proves nothing
    about a real cold start reading a real walled .env.

    ⚠ The two `not in os.environ` assertions are VACUOUS ALONE in this
    checkout — there is no mcp/.env on disk to accidentally load instead
    (Opus L6/M4) — so the header + COORDINATOR_BASE assertions below are
    what actually exercises the new loader end to end.

    Mutation check: reverting the loader to `load_dotenv(_ENV_PATH)` (the
    pre-fix behaviour) makes the token-absence assertions die — subprocess
    isolation means there is no leftover os.environ residue from an earlier
    test to hide behind, unlike an in-process check would have."""
    env_file = tmp_path / "walled.env"
    env_file.write_text(
        "AGENT_TOKEN=tok_wall\n"
        "FAKE_PROVIDER_SECRET=shh\n"
        "COORDINATOR_URL=http://localhost:9\n"
        "PROBE_BENIGN=x\n"
    )
    child_script = f"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("vector_skill_t1", {_VECTOR_SKILL_PATH!r})
vs = importlib.util.module_from_spec(spec)
sys.modules["vector_skill_t1"] = vs
spec.loader.exec_module(vs)
assert "AGENT_TOKEN" not in os.environ, "AGENT_TOKEN leaked into os.environ"
assert "FAKE_PROVIDER_SECRET" not in os.environ, "FAKE_PROVIDER_SECRET leaked into os.environ"
assert os.environ.get("PROBE_BENIGN") == "x", "benign config did not reach os.environ"
assert vs.COORDINATOR_BASE == "http://localhost:9", "loader ran AFTER the COORDINATOR_BASE read"
headers = vs._auth_headers()
assert headers.get("Authorization") == "Bearer tok_wall", headers
print("T1_OK")
"""
    env = dict(os.environ)
    # Strip any ambient value another test in this same pytest session set
    # directly on os.environ (not via monkeypatch, so never auto-reverted —
    # e.g. test_memory_bridge.py's own dotenv tests setdefault a real
    # COORDINATOR_URL). This test's isolation must not depend on suite run
    # order; only VECTOR_SKILL_ENV + the walled file drive the assertions.
    env.pop("COORDINATOR_URL", None)
    env.pop("AGENT_TOKEN", None)
    env["VECTOR_SKILL_ENV"] = str(env_file)
    result = subprocess.run([sys.executable, "-c", child_script],
                            capture_output=True, text=True, env=env, timeout=30)
    assert result.returncode == 0, f"stdout={result.stdout!r} stderr={result.stderr!r}"
    assert "T1_OK" in result.stdout


def test_real_env_agent_token_beats_file_token(monkeypatch):
    """T2 (brief §4) — I1: real env wins over file, exactly as before."""
    vs = load_vector_skill()
    monkeypatch.setattr(vs, "_AGENT_TOKEN_FROM_FILE", "tok_wall")
    monkeypatch.setenv("AGENT_TOKEN", "tok_real")
    assert vs._auth_headers().get("Authorization") == "Bearer tok_real"


def test_exported_empty_agent_token_falls_back_to_file_token(monkeypatch):
    """T2 (brief §4) — the named §2.4 deliberate behaviour change: an
    exported AGENT_TOKEN="" used to suppress the header even when the file
    held a real token; under the ported truthiness form the file token is
    used instead, for parity with the CLI door (memory_bridge.py:494). This
    is the test the comment at _auth_headers's token-read line names — do not
    rename it without updating that comment too."""
    vs = load_vector_skill()
    monkeypatch.setattr(vs, "_AGENT_TOKEN_FROM_FILE", "tok_wall")
    monkeypatch.setenv("AGENT_TOKEN", "")
    assert vs._auth_headers().get("Authorization") == "Bearer tok_wall"


def test_missing_walled_env_file_imports_cleanly(tmp_path, monkeypatch):
    """T4 (brief §4) — I3: an absent client .env is silent, import does not
    raise, and defaults hold. VECTOR_SKILL_ENV is pointed at a REAL tmp path
    that happens not to exist yet — never the empty string (Delta D2: unlike
    memory_bridge's SECURE_ENV_FILE contract, an empty VECTOR_SKILL_ENV does
    NOT mean load-nothing here — `:85` falls back to the script-adjacent
    default on empty string, which is real on a gateway host).

    Also delenv's COORDINATOR_URL/AGENT_TOKEN: another test earlier in this
    same pytest session may have set one directly on os.environ (not via
    monkeypatch, so never auto-reverted — see test_memory_bridge.py's own
    dotenv tests), and this test's job is specifically to pin the DEFAULT
    that applies when nothing — file or real env — supplies a value."""
    missing = tmp_path / "does_not_exist.env"
    monkeypatch.setenv("VECTOR_SKILL_ENV", str(missing))
    monkeypatch.delenv("COORDINATOR_URL", raising=False)
    monkeypatch.delenv("AGENT_TOKEN", raising=False)
    vs = load_vector_skill()
    assert vs.COORDINATOR_BASE == "http://localhost:8888"
    assert vs._AGENT_TOKEN_FROM_FILE == ""
    assert vs._auth_headers().get("Authorization") is None


def test_server_shaped_env_end_to_end_refusal_subprocess(tmp_path):
    """T5 (brief §4, Opus M3 — "the most valuable test in the change") —
    pins I2 END TO END. test_server_env_is_recognised_and_refused (above)
    pins only the pure `_looks_like_server_env` predicate; this exercises the
    whole refusal branch: nothing from a refused file — not the token, not a
    server key, not benign config — reaches this process. Subprocess for the
    same cold-start reason as T1."""
    env_file = tmp_path / "server.env"
    env_file.write_text(
        "AGENT_TOKEN=tok_should_not_load\n"
        "AGENT_TOKENS=claude:tok_a,grok:tok_b\n"
        "PG_PASSWORD=hunter2\n"
        "NEO4J_PASSWORD=hunter2\n"
        "COORDINATOR_URL=http://localhost:9\n"
    )
    child_script = f"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("vector_skill_t5", {_VECTOR_SKILL_PATH!r})
vs = importlib.util.module_from_spec(spec)
sys.modules["vector_skill_t5"] = vs
spec.loader.exec_module(vs)
assert vs._AGENT_TOKEN_FROM_FILE == "", "AGENT_TOKEN from a refused server env still loaded"
assert "AGENT_TOKEN" not in os.environ
assert "AGENT_TOKENS" not in os.environ
assert "PG_PASSWORD" not in os.environ
assert "NEO4J_PASSWORD" not in os.environ
assert vs.COORDINATOR_BASE == "http://localhost:8888", "the refused file's COORDINATOR_URL leaked through"
print("T5_OK")
"""
    env = dict(os.environ)
    # Same isolation note as T1 above, widened: this test's assertions cover
    # AGENT_TOKENS/PG_PASSWORD/NEO4J_PASSWORD too, and several OTHER test
    # modules in this suite (test_auth.py, test_backup_quiesce.py,
    # test_credential_audit_trail.py, etc.) set those directly on
    # os.environ, not via monkeypatch, so they are never auto-reverted and
    # can still be sitting in this parent process's environment from an
    # earlier test in the same session. Strip them from the CHILD's env so
    # "not in os.environ" inside the subprocess unambiguously tests what
    # THIS import of vector-skill.py did with THIS walled file, not
    # leftover state from unrelated tests this PR does not own.
    for _leak_key in ("COORDINATOR_URL", "AGENT_TOKEN", "AGENT_TOKENS",
                      "PG_PASSWORD", "NEO4J_PASSWORD"):
        env.pop(_leak_key, None)
    env["VECTOR_SKILL_ENV"] = str(env_file)
    result = subprocess.run([sys.executable, "-c", child_script],
                            capture_output=True, text=True, env=env, timeout=30)
    assert result.returncode == 0, f"stdout={result.stdout!r} stderr={result.stderr!r}"
    assert "T5_OK" in result.stdout
    assert "refusing to load" in result.stderr, result.stderr


# ── A slow gateway is not a down gateway, on the write tools too ─────────────

@pytest.mark.usefixtures("no_skew_probe")
@pytest.mark.asyncio
async def test_write_tool_timeout_says_slow_not_unreachable():
    """The write tools inlined their own 'unreachable' string, so a timed-out
    save told the operator to start a gateway that was already running — the
    fact:1112 class, closed on the CLI door and left open here."""
    import httpx
    with patch("httpx.AsyncClient.post", side_effect=httpx.ReadTimeout("slow")):
        saved = await vector_skill.save_artifact(
            "content", json.dumps({"source": "test", "project": "shared-memory-GitHub"}))
        decided = await vector_skill.save_decision(
            title="t", decided_by="x", project="shared-memory-GitHub",
            rationale="r", source="test")
        retro = await vector_skill.save_retrospective(
            pg_id=1, rating="validated", notes="n", source="test", grounded_in="2")
        superseded = await vector_skill.supersede(pg_id=1)
        held = await vector_skill.review_hold(summary_id=1, pg_id=1)
    for result in (saved, decided, retro, superseded, held):
        assert "UP and SLOW" in result, result
        assert "unreachable" not in result.lower(), result


@pytest.mark.usefixtures("no_skew_probe")
@pytest.mark.asyncio
async def test_write_tool_connect_error_still_says_unreachable():
    """The other half of the split: a refused connection is still a down gateway."""
    import httpx
    with patch("httpx.AsyncClient.post", side_effect=httpx.ConnectError("refused")):
        saved = await vector_skill.save_artifact(
            "content", json.dumps({"source": "test", "project": "shared-memory-GitHub"}))
        superseded = await vector_skill.supersede(pg_id=1)
    for result in (saved, superseded):
        assert "unreachable" in result.lower(), result
        assert "UP and SLOW" not in result, result


@pytest.mark.asyncio
async def test_telemetry_timeout_says_slow_not_unreachable():
    import httpx
    with patch("httpx.AsyncClient.get", side_effect=httpx.ReadTimeout("slow")):
        result = await vector_skill.memory_telemetry()
    assert "UP and SLOW" in result, result
    assert "unreachable" not in result.lower(), result


def test_every_tool_docstring_leads_with_what_the_tool_does():
    """An MCP host shows the docstring's first line as the tool description, so a
    docstring that opens on the token caveat describes the refusal rather than
    the tool."""
    import ast
    src = open(os.path.join(os.path.dirname(__file__), "..", "mcp", "vector-skill.py"),
               encoding="utf-8").read()
    offenders = []
    for node in ast.parse(src).body:
        if not isinstance(node, ast.AsyncFunctionDef):
            continue
        if not any((d.func if isinstance(d, ast.Call) else d).attr == "tool"
                   for d in node.decorator_list
                   if isinstance((d.func if isinstance(d, ast.Call) else d), ast.Attribute)):
            continue
        doc = ast.get_docstring(node) or ""
        first = doc.strip().split("\n", 1)[0].strip()
        if not first or first.startswith("Requires") or first.startswith("This is a READ"):
            offenders.append(f"{node.name}: {first!r}")
    assert not offenders, f"tool docstrings do not open on what the tool does: {offenders}"


@pytest.mark.asyncio
async def test_mcp_save_retrospective_schema_requires_grounded_in():
    """The gateway refuses a retrospective without grounding, so the tool schema
    a host reads must list it as required."""
    tools = await vector_skill.mcp.list_tools()
    schema = next(t for t in tools if t.name == "save_retrospective").parameters
    assert "grounded_in" in schema["required"]
    assert "source_ref" not in schema["required"]
