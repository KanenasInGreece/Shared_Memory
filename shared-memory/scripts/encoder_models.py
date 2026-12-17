"""The embedder and reranker model ids, each typed once.

EMBEDDER_MODEL_ID is not an environment setting. Changing it means every
stored vector is re-embedded (fact:804: embedding and reranking are the
fixed model contract; fact:4079: the embedder id is one constant in code).

reranker_model_id() reads RERANK_MODEL_ID on each call. A module-level
read would freeze the first import (fact:3194: daemon tests reload
coordinator and hive_mind_proxy, and a first import goes stale).
"""
import os

EMBEDDER_MODEL_ID = "bge-m3"

DEFAULT_RERANKER_MODEL_ID = "bge-reranker-v2-m3"


def reranker_model_id() -> str:
    """RERANK_MODEL_ID stripped, or the default when absent or blank.

    Read on each call so a restart or a test that changes the environment
    is seen. An empty id must never reach the probe: endswith("") matches
    every model.
    """
    raw = os.environ.get("RERANK_MODEL_ID")
    if raw is None:
        return DEFAULT_RERANKER_MODEL_ID
    stripped = raw.strip()
    if stripped == "":
        return DEFAULT_RERANKER_MODEL_ID
    return stripped
