"""A key written twice in the env file: the check judges the line the gateway's loader uses."""
import os
import sys

import pytest

SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "shared-memory", "scripts")
sys.path.insert(0, SCRIPTS)

import secure_env  # noqa: E402
from test_check_config import _LOADED_SHOW, _NOT_FOUND_SHOW, _run, _unit_path  # noqa: E402

_GOOD = '[{"url":"http://127.0.0.1:9","n_ctx":8192,"max_output_tokens":2048}]'
_BAD = '[{"url":"http://127.0.0.1:9"}]'


@pytest.mark.parametrize("show", [_LOADED_SHOW, _NOT_FOUND_SHOW], ids=["loaded", "no-unit"])
@pytest.mark.parametrize("mode", [["--phase-a-only"], []])
@pytest.mark.parametrize("first, second, code", [(_GOOD, _BAD, 0), (_BAD, _GOOD, 1)])
def test_the_first_backends_line_is_the_one_judged(tmp_path, show, mode, first, second, code):
    env_file = tmp_path / "gateway.env"
    env_file.write_text(f"LLM_BACKENDS_JSON={first}\nLLM_BACKENDS_JSON={second}\n")
    proc = _run(mode, env_overrides={
        "PATH": _unit_path(tmp_path, show),
        "SECURE_ENV_FILE": str(env_file),
    }, tmp_path=tmp_path, env_unset=("LLM_BACKENDS_JSON", "AGENT_TOKENS"))
    text = proc.stdout + proc.stderr
    assert proc.returncode == code, text
    assert ("LLM_BACKENDS_JSON is written more than once in this file; "
            "the gateway reads the first line") in proc.stdout


@pytest.mark.parametrize("mode", [["--phase-a-only"], []])
def test_the_repeat_line_names_the_key_and_no_value(tmp_path, mode):
    env_file = tmp_path / "gateway.env"
    env_file.write_text(
        "SM_PROBE_SETTING=marker-one\nSM_PROBE_SETTING=marker-two\n"
        "SM_PROBE_API_KEY=marker-three\nsm_probe_api_key=marker-four\n")
    proc = _run(mode, env_overrides={"SECURE_ENV_FILE": str(env_file)}, tmp_path=tmp_path,
                env_unset=("SM_PROBE_SETTING", "SM_PROBE_API_KEY", "LLM_BACKENDS_JSON"))
    text = proc.stdout + proc.stderr
    assert proc.returncode == 0, text
    assert "SM_PROBE_SETTING is written more than once in this file; the gateway reads the first line" in proc.stdout
    assert "SM_PROBE_API_KEY is written more than once in this file; the gateway reads the last line" in proc.stdout
    assert "marker-" not in text


def test_a_file_without_repeats_prints_no_repeat_line(tmp_path):
    env_file = tmp_path / "gateway.env"
    env_file.write_text("SM_PROBE_SETTING=one\n")
    proc = _run(env_overrides={"SECURE_ENV_FILE": str(env_file)}, tmp_path=tmp_path)
    assert "written more than once" not in proc.stdout


def test_read_env_file_takes_the_same_lines_as_load_split_env(monkeypatch, tmp_path):
    keys = ("SM_PROBE_SETTING", "SM_PROBE_API_KEY")
    for key in keys:
        monkeypatch.setenv(key, "")   # so that teardown removes what the loader adds
        monkeypatch.delenv(key)
    monkeypatch.delenv("LLM_BACKENDS_JSON", raising=False)
    monkeypatch.setattr(secure_env, "_secrets", {})
    monkeypatch.setattr(secure_env, "_dynamic_secret_names", set())
    env_file = tmp_path / "gateway.env"
    env_file.write_text("".join(f"{key}=first\n{key}=second\n" for key in keys))
    monkeypatch.setenv("SECURE_ENV_FILE", str(env_file))

    read = secure_env.read_env_file(env_file)
    secure_env.load_split_env()

    assert os.environ["SM_PROBE_SETTING"] == read["SM_PROBE_SETTING"] == "first"
    assert secure_env.get_secret("SM_PROBE_API_KEY") == read["SM_PROBE_API_KEY"] == "second"
