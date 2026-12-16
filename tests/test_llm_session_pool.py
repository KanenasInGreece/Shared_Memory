"""Chat calls must not sit in aiohttp's connection queue.

The shipped walk is start_session() plus handle_proxy, the chat route. A stub
with no max_inflight holds each request until 150 are open. The library default
of 100 never lets the 101st through, so the peak stays 100 and this test dies.
"""
import asyncio
import importlib
import json
import os
import sys
import time
from pathlib import Path

import pytest
from aiohttp import web
from yarl import URL

pytestmark = pytest.mark.usefixtures("chat_caller_is_consolidation")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared-memory" / "scripts"))


@pytest.fixture(autouse=True)
def _restore_gateway_module_state():
    yield
    os.environ.pop("LLM_BACKENDS_JSON", None)
    os.environ.pop("AGENT_TOKENS", None)
    import secure_env
    secure_env._secrets.pop("AGENT_TOKENS", None)
    import coordinator
    import hive_mind_proxy
    importlib.reload(coordinator)
    importlib.reload(hive_mind_proxy)


def _load(monkeypatch, url):
    monkeypatch.delenv("AGENT_TOKENS", raising=False)
    monkeypatch.delenv("LLM_BACKENDS", raising=False)
    monkeypatch.setenv("LLM_BACKENDS_JSON", json.dumps([{
        "url": url,
        "model": "stub-model",
        "n_ctx": 8192,
        "max_output_tokens": 2048,
    }]))
    import secure_env
    secure_env._secrets.pop("AGENT_TOKENS", None)
    import coordinator
    importlib.reload(coordinator)
    import hive_mind_proxy as g
    importlib.reload(g)
    return g


def _req():
    raw = json.dumps({
        "model": "local-model",
        "messages": [{"role": "user", "content": "hi"}],
    }).encode()

    class _R(dict):
        method = "POST"
        path = "/v1/chat/completions"
        rel_url = URL("/v1/chat/completions", encoded=True)
        headers = {}
        can_read_body = True

        async def read(self):
            return raw

    return _R()


@pytest.mark.asyncio
async def test_one_hundred_fifty_chat_calls_are_open_together(monkeypatch):
    """150 calls, no max_inflight. The stub's peak is 150, or the library cap is back."""
    state = {"open": 0, "arrived": 0, "peak": 0}
    release = asyncio.Event()

    async def chat(request):
        await request.read()
        state["open"] += 1
        state["arrived"] += 1
        if state["open"] > state["peak"]:
            state["peak"] = state["open"]
        if state["arrived"] == 150:
            release.set()
        try:
            await release.wait()
        finally:
            state["open"] -= 1
        return web.json_response({
            "id": "c1",
            "model": "stub-model",
            "choices": [{
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": "ok"},
            }],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1},
        })

    app = web.Application()
    app.router.add_post("/v1/chat/completions", chat)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0, backlog=256)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    g = _load(monkeypatch, f"http://127.0.0.1:{port}")
    proxy = g.AsyncHiveMindProxy()
    await proxy.start_session()
    tasks = []
    try:
        tasks = [asyncio.create_task(proxy.handle_proxy(_req())) for _ in range(150)]
        deadline = time.monotonic() + 8
        while state["arrived"] < 150 and time.monotonic() < deadline:
            await asyncio.sleep(0.01)
        assert state["peak"] == 150
        connector = proxy.llm_session.connector
        assert connector.limit == 0
        assert connector.limit_per_host == 0
        assert connector.force_close is True
    finally:
        release.set()
        if tasks:
            try:
                await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), 10)
            except TimeoutError:
                for task in tasks:
                    task.cancel()
        await proxy.cleanup()
        await runner.cleanup()
