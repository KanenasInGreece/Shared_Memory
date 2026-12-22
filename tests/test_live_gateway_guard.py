"""The suite-wide guard in conftest.py: no test reaches a live gateway on a loopback :8888."""
import asyncio
import errno
import socket

import pytest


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
