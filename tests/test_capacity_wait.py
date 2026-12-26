"""The wait at a model's max_inflight wakes when a slot is released, never on a timer."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared-memory" / "scripts"))

_URL = "http://waiter.test:1"


@pytest.mark.parametrize("waiting", [1, 3])
def test_a_release_wakes_every_waiter_but_the_cancelled_one(waiting, monkeypatch):
    """MUTATION: replace the event wait with a sleep loop and asyncio.sleep raises."""
    import hive_mind_proxy as g
    monkeypatch.setitem(g.LLM_BACKEND_MAX_INFLIGHT, _URL, 1)
    monkeypatch.setitem(g._llm_inflight, _URL, 1)
    monkeypatch.setattr(g, "_llm_slot_waiters", {})
    real_sleep = asyncio.sleep

    async def no_sleep(*args, **kwargs):
        raise AssertionError("the capacity wait polls")

    async def go():
        monkeypatch.setattr(g.asyncio, "sleep", no_sleep)
        tasks = [asyncio.create_task(g._wait_until_under_cap(_URL)) for _ in range(waiting)]
        await real_sleep(0)
        assert len(g._llm_slot_waiters[_URL]) == waiting
        if waiting > 1:
            gone = tasks.pop(0)
            gone.cancel()
            with pytest.raises(asyncio.CancelledError):
                await gone
        assert not any(task.done() for task in tasks)
        g._release_llm_slot(_URL, 0.0, False, record=False)
        assert await asyncio.wait_for(asyncio.gather(*tasks), 1) == [False] * len(tasks)
        assert g._llm_slot_waiters == {}

    asyncio.run(go())
