"""A repeated key in one env file is a misconfiguration with one predictable result.

Every reader takes the key's last line, and the gateway says so when it starts.
An exported value still beats the file.
"""
from __future__ import annotations

import asyncio
import importlib
import importlib.util
import logging
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS = _ROOT / "shared-memory" / "scripts"
sys.path.insert(0, str(_SCRIPTS))
sys.path.insert(0, str(_ROOT / "shared-memory" / "migrations"))

import secure_env  # noqa: E402

_REPEATED = (
    "PROBE_SETTING=first\n"
    "PG_PASSWORD=secret-first\n"
    "export probe_setting=last\n"
    "export pg_password=secret-last\n"
)
_KEYS = ("PROBE_SETTING", "probe_setting", "PG_PASSWORD", "pg_password")


@pytest.fixture
def clean_env(monkeypatch):
    """The loaders write os.environ directly; setenv first makes monkeypatch undo that."""
    for key in _KEYS:
        monkeypatch.setenv(key, "x")
        monkeypatch.delenv(key)
    monkeypatch.setattr(secure_env, "_secrets", {})
    monkeypatch.setattr(secure_env, "_dynamic_secret_names", set())
    monkeypatch.setattr(secure_env, "_unexported_names", set())


def _env_file(tmp_path, monkeypatch, text=_REPEATED):
    path = tmp_path / "gateway.env"
    path.write_text(text)
    monkeypatch.setenv("SECURE_ENV_FILE", str(path))
    return path


def test_gateway_loader_takes_the_last_line(clean_env, tmp_path, monkeypatch):
    path = _env_file(tmp_path, monkeypatch)
    secure_env.load_split_env()
    assert os.environ["PROBE_SETTING"] == "last"
    assert secure_env.get_secret("PG_PASSWORD") == "secret-last"
    assert "PG_PASSWORD" not in os.environ
    assert secure_env.read_env_file(path)["PROBE_SETTING"] == "last"


def test_an_exported_value_still_beats_the_file(clean_env, tmp_path, monkeypatch):
    _env_file(tmp_path, monkeypatch)
    monkeypatch.setenv("PROBE_SETTING", "exported")
    secure_env.load_split_env()
    assert os.environ["PROBE_SETTING"] == "exported"


def test_migration_loader_takes_the_last_line(clean_env, tmp_path, monkeypatch):
    apply = importlib.import_module("apply")
    (tmp_path / ".env").write_text(_REPEATED)
    monkeypatch.setattr(apply, "MIGRATIONS_DIR", tmp_path / "migrations")
    apply._load_env()
    assert os.environ["PROBE_SETTING"] == "last"
    assert os.environ["PG_PASSWORD"] == "secret-last"


def test_client_loader_takes_the_last_line(clean_env, tmp_path, monkeypatch):
    monkeypatch.setenv("SECURE_ENV_FILE", "")
    spec = importlib.util.spec_from_file_location("bridge_repeats", _SCRIPTS / "memory_bridge.py")
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    env = tmp_path / ".env"
    env.write_text("AGENT_TOKEN=tok_first\nPROBE_SETTING=first\n"
                   "AGENT_TOKEN=tok_last\nPROBE_SETTING=last\n")
    bridge._read_env_file(str(env))
    assert os.environ["PROBE_SETTING"] == "last"
    assert bridge._AGENT_TOKEN_FROM_FILE == "tok_last"
    assert "AGENT_TOKEN" not in os.environ


def test_token_tool_reader_takes_the_last_line(tmp_path):
    import generate_tokens
    env = tmp_path / ".env"
    env.write_text("AGENT_ROLES=a:read\nexport agent_roles=a:full\n")
    assert generate_tokens._read_env_raw_value(str(env), "AGENT_ROLES") == "a:full"


@pytest.mark.parametrize("script", ["backup.sh", "restore.sh"])
def test_backup_and_restore_take_the_last_line(script, tmp_path):
    source = (_ROOT / "shared-memory" / "ops" / script).read_text()
    function = re.search(r"^load_env\(\) \{\n.*?^\}", source, re.M | re.S).group(0)
    env = tmp_path / ".env"
    env.write_text('PROBE_SETTING=first\nKEPT=file\nexport probe_setting="last one"\n')
    proc = subprocess.run(
        ["bash", "-c", f'set -euo pipefail\n{function}\nload_env "{env}"\n'
                       'printf "%s|%s" "$PROBE_SETTING" "$KEPT"'],
        capture_output=True, text=True, timeout=30,
        env={"PATH": os.environ["PATH"], "KEPT": "exported"},
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "last one|exported"


class _Stop(Exception):
    pass


@pytest.mark.parametrize("text, expected", [(_REPEATED, 2), ("PG_PASSWORD=only\n", 0)])
def test_gateway_start_logs_the_note_once_per_repeated_key(
        text, expected, clean_env, tmp_path, monkeypatch, caplog):
    import hive_mind_proxy as gateway
    _env_file(tmp_path, monkeypatch, text)

    def _stop():
        raise _Stop

    monkeypatch.setattr(gateway, "run_startup_guards", _stop)
    with caplog.at_level(logging.WARNING), pytest.raises(_Stop):
        asyncio.run(gateway.main())
    notes = [r.getMessage() for r in caplog.records
             if "set more than once" in r.getMessage()]
    assert len(notes) == expected
    assert all("Repeated lines are not supported." in n for n in notes)
    assert "secret-" not in caplog.text


def test_a_file_pointer_does_not_withhold_a_known_config_name(monkeypatch):
    import check_config
    env = check_config.secure_env
    monkeypatch.setattr(env, "_dynamic_secret_names", set())
    monkeypatch.setattr(env, "_unexported_names", set())
    check_config._remember_picture_secrets(
        {"EMBED_CHARS_PER_TOKEN_FILE": "/nowhere", "SSL_CERT_FILE": "/nowhere"})
    assert not check_config._never_copied("EMBED_CHARS_PER_TOKEN")
    assert check_config._never_copied("SSL_CERT")
