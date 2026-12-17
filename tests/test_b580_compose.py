"""The Arc B580 file is packaged and is not the default encoder image.

Failure this names: an install that sees a B580 is pointed at llama.cpp, or
the default compose file silently becomes the vLLM image.
"""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT = os.path.join(ROOT, "shared-memory", "ops", "postgres_neo4j_limits.yaml")
B580 = os.path.join(ROOT, "shared-memory", "ops", "intel-arc-b580.yaml")
sys.path.insert(0, os.path.join(ROOT, "shared-memory", "scripts"))
from encoder_models import (  # noqa: E402
    DEFAULT_RERANKER_MODEL_ID,
    EMBEDDER_MODEL_ID,
)


def _render(path, tmp_path, extra=None):
    env = {
        "NEO4J_HOST_DIR": str(tmp_path / "neo4j"),
        "PG_DATA_DIR": str(tmp_path / "pg"),
        "NEO4J_PASSWORD": "x",
        "PG_PASSWORD": "x",
        "GPU_RENDER_GID": "105",
        "GPU_VIDEO_GID": "39",
        "B580_EMBED_MODEL_DIR": str(tmp_path / "bge-m3"),
        "B580_RERANK_MODEL_DIR": str(tmp_path / "bge-reranker"),
    }
    if extra:
        env.update(extra)
    env_file = tmp_path / "compose.env"
    env_file.write_text("".join(f"{k}={v}\n" for k, v in env.items()))
    # The shell overrides --env-file. Drop the variable here so an unset
    # render is the file's default, not this process's environment.
    run_env = os.environ.copy()
    run_env.pop("RERANK_MODEL_ID", None)
    if extra:
        run_env.update(extra)
    proc = subprocess.run(
        ["docker", "compose", "-f", path, "--env-file", str(env_file),
         "config", "--format", "json"],
        capture_output=True, text=True, timeout=30, env=run_env,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.skipif(subprocess.call(["docker", "compose", "version"],
                                    stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL) != 0,
                    reason="docker compose is not available")
def test_b580_file_is_vllm_with_the_shim_and_the_default_is_not(tmp_path):
    default = _render(DEFAULT, tmp_path)
    for name in ("retriever-api", "reranker-api", "retriever-api-gpu", "reranker-api-gpu"):
        assert "intel/vllm" not in default["services"][name]["image"]
    assert "b580-rerank-shim" not in default["services"]

    doc = _render(B580, tmp_path)
    assert doc["services"]["b580-embed"]["image"] == "intel/vllm:0.21.0-xpu"
    assert doc["services"]["b580-rerank"]["image"] == "intel/vllm:0.21.0-xpu"
    assert "8192" in doc["services"]["b580-embed"]["command"]
    assert "8192" in doc["services"]["b580-rerank"]["command"]
    shim = doc["services"]["b580-rerank-shim"]
    assert "rerank_shim.py" in " ".join(shim["command"])
    assert shim["environment"]["SHIM_VLLM_URL"] == "http://b580-rerank:8000"
    ports = {
        "b580-embed": ("8091", 8000),
        "b580-rerank": ("8090", 8000),
        "b580-rerank-shim": ("8092", 8092),
    }
    for name, (published, target) in ports.items():
        got = doc["services"][name]["ports"]
        assert got[0]["host_ip"] == "127.0.0.1"
        assert got[0]["published"] == published
        assert got[0]["target"] == target
    # vLLM refuses to start an engine unless total x this value is free; at 0.6 the reranker cannot
    # restart once another tenant holds about half the card, so both encoders ship at 0.3.
    for name in ("b580-embed", "b580-rerank"):
        cmd = doc["services"][name]["command"]
        assert cmd[cmd.index("--gpu-memory-utilization") + 1] == "0.3"


def _source_served_name(service):
    """The command element after --served-model-name in one service."""
    with open(B580, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(f"  {service}:"))
    for j in range(start + 1, len(lines)):
        line = lines[j]
        if (line.startswith("  ") and not line.startswith("    ")
                and line.strip().endswith(":")):
            break
        if line.strip() == "- --served-model-name":
            token = lines[j + 1].strip()
            assert token.startswith("- ")
            return token[2:].strip()
    raise AssertionError(service)


def _rendered_served_name(doc, service):
    cmd = doc["services"][service]["command"]
    return cmd[cmd.index("--served-model-name") + 1]


def test_served_model_names_in_the_source_are_the_single_definition():
    """The embedder token is the constant; the reranker token is the variable.

    A changed constant or a typo in the variable name fails here, without
    docker (fact:1309: assert the value, not only that two expressions match).
    """
    assert EMBEDDER_MODEL_ID == "bge-m3"
    assert _source_served_name("b580-embed") == EMBEDDER_MODEL_ID
    assert _source_served_name("b580-rerank") == (
        "${RERANK_MODEL_ID:-" + DEFAULT_RERANKER_MODEL_ID + "}"
    )


@pytest.mark.skipif(subprocess.call(["docker", "compose", "version"],
                                    stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL) != 0,
                    reason="docker compose is not available")
def test_served_model_names_render_from_the_variable(tmp_path):
    """Unset gives the defaults; a set variable reaches only the reranker."""
    unset = _render(B580, tmp_path)
    assert _rendered_served_name(unset, "b580-embed") == "bge-m3"
    assert _rendered_served_name(unset, "b580-rerank") == "bge-reranker-v2-m3"
    custom = _render(B580, tmp_path, extra={"RERANK_MODEL_ID": "custom"})
    assert _rendered_served_name(custom, "b580-rerank") == "custom"
    assert _rendered_served_name(custom, "b580-embed") == "bge-m3"
