"""The encoder ids are typed once, and the reranker id is read at call time.

The scan test dies if a request site types either id again. The call-time
test dies if reranker_model_id() captured the environment at import. The
clamp tests die if _embed or _embed_many passes dream_telemetry's values
instead of the coordinator's own names.
"""
import ast
import asyncio
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "shared-memory" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import encoder_models  # noqa: E402

_FORBIDDEN = ("bge-m3", "bge-reranker-v2-m3")
_SCANNED = (
    "coordinator.py",
    "consolidation_loop.py",
    "hive_mind_proxy.py",
    "encoder_window.py",
)


def _docstring_ids(tree):
    found = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.FunctionDef,
                                 ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        body = node.body
        if not body or not isinstance(body[0], ast.Expr):
            continue
        value = body[0].value
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            found.add(id(value))
    return found


def test_both_ids_are_constants_only_in_encoder_models():
    """An empty script glob cannot pass: the four request files are scanned."""
    scanned = []
    hits = []
    for path in sorted(SCRIPTS.glob("*.py")):
        if path.name == "encoder_models.py":
            continue
        scanned.append(path.name)
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        docs = _docstring_ids(tree)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant):
                continue
            if not isinstance(node.value, str) or node.value not in _FORBIDDEN:
                continue
            if id(node) in docs:
                continue
            hits.append(f"{path.name}:{node.lineno}")
    assert set(_SCANNED) <= set(scanned)
    assert hits == []


def test_rerank_model_id_template_stays_commented():
    """The coverage gate needs a commented line; the block above it says the failure."""
    text = (REPO / "shared-memory" / ".env.example").read_text(encoding="utf-8")
    template = "# RERANK_MODEL_ID=bge-reranker-v2-m3"
    assert template in text
    block = text[:text.index(template)].rsplit("\n\n", 1)[-1]
    assert "full_payload_ok" in block
    assert "served-model-name" in block
    assert not any(
        line.startswith("RERANK_MODEL_ID=") for line in text.splitlines()
    )


def test_reranker_model_id_reads_the_environment_at_call_time(monkeypatch):
    """One process, no reload: a later environment value changes the probe."""
    import encoder_window

    monkeypatch.delenv("RERANK_MODEL_ID", raising=False)
    assert encoder_models.reranker_model_id() == "bge-reranker-v2-m3"
    assert encoder_models.DEFAULT_RERANKER_MODEL_ID == "bge-reranker-v2-m3"

    monkeypatch.setenv("RERANK_MODEL_ID", "custom-reranker")
    assert encoder_models.reranker_model_id() == "custom-reranker"

    class _Response:
        def __init__(self, status, data):
            self.status = status
            self._data = data

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def json(self):
            return self._data

        async def read(self):
            return b""

    class _Session:
        def __init__(self):
            self.posts = []

        def get(self, url, timeout=None, **kwargs):
            if str(url).endswith("/v1/models"):
                return _Response(200, {"data": [
                    {"id": "bge-m3", "max_model_len": 8192},
                    {"id": "bge-reranker-v2-m3", "max_model_len": 1111},
                    {"id": "custom-reranker", "max_model_len": 2222},
                ]})
            return _Response(404, {})

        def post(self, url, json=None, **kwargs):
            self.posts.append(json)
            return _Response(200, {})

    encoder_window.reset_encoder_window_cache()
    session = _Session()
    snap = asyncio.run(encoder_window.probe_encoder_window(
        session, "http://embed.invalid", "http://rerank.invalid"))
    assert snap["reranker"]["advertised_tokens"] == 2222
    assert snap["reranker"]["source"] == "v1_models"
    rerank_posts = [body for body in session.posts if "documents" in body]
    embed_posts = [body for body in session.posts if "input" in body]
    assert len(rerank_posts) == 1
    assert rerank_posts[0]["model"] == "custom-reranker"
    assert len(embed_posts) == 1
    assert embed_posts[0]["model"] == "bge-m3"

    monkeypatch.setenv("RERANK_MODEL_ID", "  custom-reranker  ")
    assert encoder_models.reranker_model_id() == "custom-reranker"
    monkeypatch.setenv("RERANK_MODEL_ID", "")
    assert encoder_models.reranker_model_id() == "bge-reranker-v2-m3"
    monkeypatch.setenv("RERANK_MODEL_ID", " \t")
    assert encoder_models.reranker_model_id() == "bge-reranker-v2-m3"


def test_reserved_chars_computes_a_zero_instead_of_replacing_it():
    """A 0 reserve or a 0 per-token value is the answer, not a missing one."""
    from dream_telemetry import reserved_chars
    assert reserved_chars(10, 0, 1) == 10
    assert reserved_chars(10, 2, 0) == 0
    assert reserved_chars(8192, 2, 3.0) == 24570


def _load_coordinator(monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "coordinator", SCRIPTS / "coordinator.py")
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "coordinator", mod)
    spec.loader.exec_module(mod)
    return mod


class _Resp:
    def __init__(self, status, text="", payload=None):
        self.status_code = status
        self.text = text
        self._payload = payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError("err")

    def json(self):
        return self._payload


class _Client:
    def __init__(self, answers):
        self.answers = list(answers)
        self.posts = []

    async def post(self, url, json=None, timeout=None, **kwargs):
        self.posts.append(json)
        if len(self.answers) > 1:
            return self.answers.pop(0)
        return self.answers[0]


def _over(requested, advertised=8192):
    body = (f"This model's maximum context length is {advertised} tokens. "
            f"However, you requested {requested} tokens in the messages.")
    return _Resp(400, body)


def _patch_coordinator_names(monkeypatch, coord):
    monkeypatch.setattr(coord, "EMBED_SPECIAL_TOKEN_RESERVE", 0)
    monkeypatch.setattr(coord, "EMBED_MAX_CONTEXT_TOKENS", 10)
    monkeypatch.setattr(coord, "EMBED_CHARS_PER_TOKEN", 1)
    monkeypatch.setattr(coord, "EMBED_MAX_CHARS", 1000)


def test_embed_clamp_uses_the_coordinator_names(monkeypatch):
    """Patching the coordinator's three names changes _embed's snap length."""
    coord = _load_coordinator(monkeypatch)
    _patch_coordinator_names(monkeypatch, coord)
    client = _Client([
        _over(9000),
        _Resp(200, payload={"data": [{"embedding": [1.0]}]}),
    ])
    assert asyncio.run(
        coord.MemoryCoordinator._embed(None, "x" * 100, client)) == [1.0]
    assert client.posts[0]["model"] == "bge-m3"
    assert len(client.posts[1]["input"]) == 10


def test_embed_many_clamp_uses_the_coordinator_names(monkeypatch):
    """Patching the coordinator's three names changes _embed_many's snap."""
    coord = _load_coordinator(monkeypatch)
    _patch_coordinator_names(monkeypatch, coord)
    client = _Client([
        _over(9000),
        _Resp(200, payload={"data": [
            {"embedding": [1.0], "index": 0},
            {"embedding": [2.0], "index": 1},
        ]}),
    ])
    asyncio.run(coord.MemoryCoordinator._embed_many(
        None, ["short", "x" * 100], client))
    assert client.posts[0]["model"] == "bge-m3"
    assert client.posts[1]["input"][0] == "short"
    assert len(client.posts[1]["input"][1]) == 10
