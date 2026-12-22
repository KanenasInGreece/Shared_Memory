"""The suite-wide guard in conftest.py: no test reaches a live gateway on a loopback :8888."""
import asyncio
import errno
import os
import socket
import subprocess
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)


def test_loopback_8888_is_refused_recorded_and_fails_the_test(live_gateway_guard):
    with socket.socket() as sock:
        with pytest.raises(ConnectionRefusedError):
            sock.connect(("127.0.0.1", 8888))
        assert sock.connect_ex(("localhost", 8888)) == errno.ECONNREFUSED
    with socket.socket(socket.AF_INET6) as sock:
        with pytest.raises(ConnectionRefusedError):
            sock.connect(("::1", 8888, 0, 0))

    async def _open():
        await asyncio.open_connection("127.0.0.1", 8888)

    with pytest.raises(ConnectionRefusedError):
        asyncio.run(_open())

    assert len(live_gateway_guard.recorded) == 4
    with pytest.raises(AssertionError, match="live gateway"):
        live_gateway_guard.check(live_gateway_guard.recorded)
    assert live_gateway_guard.recorded == []


def test_a_tests_own_ephemeral_port_still_works(live_gateway_guard):
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        with socket.socket() as client:
            client.connect(server.getsockname())
    assert live_gateway_guard.recorded == []


_PIN_PROBE = """
import importlib.util, runpy, sys
runpy.run_path(sys.argv[1])
for index, path in enumerate(sys.argv[2:]):
    spec = importlib.util.spec_from_file_location(f"pin_probe_{index}", path)
    client = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(client)
    headers = getattr(client, "_auth_headers", None) or client._request_headers
    assert "Authorization" not in headers(), path
    assert client.COORDINATOR_BASE == "http://localhost:8888", path
print("PINNED")
"""


def test_conftest_drops_a_real_token_url_and_client_env(tmp_path):
    """A shell that exports all three: after conftest, neither client holds the token or the URL."""
    pytest.importorskip("fastmcp")
    client_env = tmp_path / "client.env"
    client_env.write_text("AGENT_TOKEN=tok_from_client_file\nCOORDINATOR_URL=http://gateway.example:9\n")
    env = dict(os.environ, AGENT_TOKEN="tok_from_shell",
               COORDINATOR_URL="http://gateway.example:9", VECTOR_SKILL_ENV=str(client_env))
    proc = subprocess.run(
        [sys.executable, "-c", _PIN_PROBE, os.path.join(_HERE, "conftest.py"),
         os.path.join(_ROOT, "mcp", "vector-skill.py"),
         os.path.join(_ROOT, "shared-memory", "scripts", "memory_bridge.py")],
        capture_output=True, text=True, timeout=60, env=env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "PINNED" in proc.stdout
