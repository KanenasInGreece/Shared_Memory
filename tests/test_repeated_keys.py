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


_LOADERS = ["gateway", "apply", "generate_schema_init", "verify_schema_init",
            "verify_neo4j_init", "memory_bridge", "vector_skill"]


def _load(kind, env_file, monkeypatch):
    """Run one Python loader over env_file."""
    if kind == "gateway":
        monkeypatch.setenv("SECURE_ENV_FILE", str(env_file))
        secure_env.load_split_env()
    elif kind in ("memory_bridge", "vector_skill"):
        monkeypatch.setenv("SECURE_ENV_FILE", "")
        monkeypatch.setenv("VECTOR_SKILL_ENV", str(env_file.parent / "absent.env"))
        path = (_SCRIPTS / "memory_bridge.py" if kind == "memory_bridge"
                else _ROOT / "mcp" / "vector-skill.py")
        spec = importlib.util.spec_from_file_location(f"{kind}_casings", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        load = module._read_env_file if kind == "memory_bridge" else module._load_env_manually
        load(str(env_file))
    else:
        module = importlib.import_module(kind)
        attr = "HERE" if kind.startswith("verify") else "MIGRATIONS_DIR"
        monkeypatch.setattr(module, attr, env_file.parent / "migrations")
        module._load_env()


@pytest.mark.parametrize("kind", _LOADERS)
@pytest.mark.parametrize("exported", [False, True])
def test_two_casings_reach_the_environment_once(kind, exported, clean_env, tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text(_REPEATED)
    if exported:
        monkeypatch.setenv("PROBE_SETTING", "shell")
    _load(kind, env, monkeypatch)
    assert os.environ["PROBE_SETTING"] == ("shell" if exported else "last")
    assert "probe_setting" not in os.environ
    assert "pg_password" not in os.environ


def test_a_single_lowercase_line_keeps_its_spelling(clean_env, tmp_path, monkeypatch):
    env = _env_file(tmp_path, monkeypatch, "probe_setting=one\n")
    secure_env.load_split_env()
    assert os.environ["probe_setting"] == "one"
    assert "PROBE_SETTING" not in os.environ
    assert list(secure_env.read_env_file(env)) == ["probe_setting"]


@pytest.mark.parametrize("script", ["backup.sh", "restore.sh"])
def test_shell_loaders_add_no_second_spelling_beside_an_export(script, tmp_path):
    source = (_ROOT / "shared-memory" / "ops" / script).read_text()
    function = re.search(r"^load_env\(\) \{\n.*?^\}", source, re.M | re.S).group(0)
    env = tmp_path / ".env"
    env.write_text(_REPEATED)
    out = _bash(f'{function}\nload_env "{env}"\n'
                'printf "%s|%s|%s" "$PG_PASSWORD" "${pg_password-unset}" "${probe_setting-unset}"',
                env={"PG_PASSWORD": "shell"})
    assert out == "shell|unset|unset"


# ── Writers: every spelling a reader takes is one a writer sees ─────────────


def _bash(script, env=None):
    proc = subprocess.run(
        ["bash", "-c", "set -euo pipefail\n" + script], capture_output=True, text=True,
        timeout=30, env={"PATH": os.environ["PATH"], **(env or {})})
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _between(relpath, start, end):
    """A shipped script's text from start up to end, so the test runs the real lines."""
    source = (_ROOT / relpath).read_text()
    begin = source.index(start)
    return source[begin:source.index(end, begin)]


def _assignments(path, key):
    pattern = re.compile(rf"\s*(export\s+)?{key}\s*=", re.I)
    return [line for line in path.read_text().splitlines() if pattern.match(line)]


@pytest.mark.parametrize("copy", ["shared-memory", "shared-memory-skill/shared-memory"])
def test_the_skill_merge_adds_no_placeholder_token_beside_a_real_one(copy, tmp_path):
    env = tmp_path / ".env"
    env.write_text("export AGENT_TOKEN=tok_real\n")
    example = _ROOT / "shared-memory-skill" / "shared-memory" / ".env.example"
    block = _between(f"{copy}/scripts/update_skill.sh",
                     "# Add new .env keys from the example.", "# The client .env holds")
    _bash(f'ENV_FILE="{env}"\nENV_EXAMPLE_STAGE="{example}"\n{block}\ntrue')
    assert _assignments(env, "AGENT_TOKEN") == ["export AGENT_TOKEN=tok_real"]


def test_the_backend_installer_leaves_exactly_one_line(tmp_path):
    env = tmp_path / ".env"
    env.write_text("LLM_BACKENDS_JSON=[1]\nKEEP=1\n  export llm_backends_json=[2]\n")
    block = _between("shared-memory/ops/install_llm_backends.sh",
                     "# Every spelling a reader accepts", 'grn "✓ Wrote LLM_BACKENDS_JSON')
    _bash(f'ENV_FILE="{env}"\njson_array="[3]"\n{block}')
    assert env.read_text() == "LLM_BACKENDS_JSON=[3]\nKEEP=1\n"


def test_the_installer_appends_no_encoder_url_that_exists(tmp_path):
    env = tmp_path / ".env"
    env.write_text("export reranker_url=http://custom:8071\n")
    block = _between("shared-memory/scripts/install_framework.sh",
                     "# A key counts as present", "mkdir -p \"$NEO4J_HOST_DIR\"")
    _bash(f'ENV_FILE="{env}"\nEMBEDDER_DEVICE=cpu\nRERANKER_DEVICE=cpu\n'
          '_embedder_url_default=http://localhost:8070\n'
          f'_reranker_url_default=http://localhost:8071\n{block}')
    assert _assignments(env, "RERANKER_URL") == ["export reranker_url=http://custom:8071"]
    assert _assignments(env, "EMBEDDER_URL") == ["EMBEDDER_URL=http://localhost:8070"]


@pytest.mark.parametrize("text, refuses", [
    ("export AGENT_TOKENS=a:sha256:1\n", True),
    ("agent_tokens=a:sha256:1\n", True),
    ("OTHER=1\n", False),
])
def test_the_mint_refusal_judges_the_line_readers_take(text, refuses, tmp_path):
    """Only the guard's own lines run. bootstrap_tokens.sh is never executed (fact:1471)."""
    env = tmp_path / ".env"
    env.write_text(text)
    guard = _between("shared-memory/scripts/bootstrap_tokens.sh",
                     "# Judged on the line the readers take", "\n    ylw ")
    out = _bash(f'ENV_FILE="{env}"\nforce=0\n{guard}\n    echo refused\nfi')
    assert (out == "refused\n") is refuses


def test_the_registry_writer_replaces_every_spelling(tmp_path):
    """Only the writer function runs. bootstrap_tokens.sh is never executed (fact:1471)."""
    env = tmp_path / ".env"
    env.write_text("export AGENT_TOKENS=old\n# agent_tokens=\nKEEP=1\n")
    function = _between("shared-memory/scripts/bootstrap_tokens.sh",
                        "replace_registry_lines() {", "\n}\n") + "\n}"
    _bash(f'ENV_FILE="{env}"\n_CLEANUP_PATHS=()\n{function}\n'
          'replace_registry_lines AGENT_TOKENS AGENT_TOKENS=new')
    assert env.read_text() == "KEEP=1\nAGENT_TOKENS=new\n"


@pytest.mark.parametrize("line, sets", [
    ("AGENT_TOKEN=x", True), ("  export agent_token=x", True),
    ("# AGENT_TOKEN=x", False), ("AGENT_TOKENS=x", False), ("AGENT_TOKEN", False),
])
def test_the_token_tool_recognises_every_spelling(line, sets):
    import generate_tokens
    assert generate_tokens._assigns(line, "AGENT_TOKEN") is sets


def test_the_digest_conversion_refuses_two_registry_lines(tmp_path, capsys):
    """convert_digests writes only the path it is given. Neither line may be dropped."""
    import generate_tokens
    env = tmp_path / ".env"
    text = "AGENT_TOKENS=a:tok_marker_one\nexport agent_tokens=b:tok_marker_two\n"
    env.write_text(text)
    assert generate_tokens.convert_digests(str(env)) == 1
    assert env.read_text() == text
    out = capsys.readouterr()
    assert "lines 1, 2" in out.err
    assert "tok_marker" not in out.out + out.err


@pytest.mark.parametrize("force, text, refuses", [
    (0, "AGENT_TOKENS=a:sha256:marker\nKEEP=1\n  export agent_tokens = b:sha256:marker\n", "AGENT_TOKENS"),
    (0, "AGENT_TOKENS=a:sha256:marker\nKEEP=1\nAGENT_TOKENS=\n", "AGENT_TOKENS"),
    (1, "AGENT_TOKENS=a:sha256:marker\nKEEP=1\nAGENT_TOKENS=\n", None),
    (0, "AGENT_ROLES=marker:read\nKEEP=1\nagent_roles = marker:full\n", "AGENT_ROLES"),
    (1, "AGENT_ROLES=marker:read\nKEEP=1\nAGENT_ROLES=marker:full\n", "AGENT_ROLES"),
    (1, "AGENT_INSTALLS=a:/marker\nKEEP=1\nexport AGENT_INSTALLS=b:/marker\n", "AGENT_INSTALLS"),
    (0, "# AGENT_TOKENS=\nAGENT_TOKENS=a:sha256:marker\nAGENT_ROLES=a:read\n", None),
    (0, "OTHER=1\n", None),
])
def test_the_registry_is_not_rewritten_from_two_lines(force, text, refuses, tmp_path):
    """Only the guard's own lines run. bootstrap_tokens.sh is never executed (fact:1471)."""
    env = tmp_path / ".env"
    env.write_text(text)
    guard = _between("shared-memory/scripts/bootstrap_tokens.sh",
                     "# Each line may hold agents", "# Name a missing uv")
    proc = subprocess.run(
        ["bash", "-c", "set -euo pipefail\nred() { echo \"$*\"; }\n"
                       f'ENV_FILE="{env}"\nforce={force}\n{guard}\necho passed'],
        capture_output=True, text=True, timeout=30, env={"PATH": os.environ["PATH"]})
    assert env.read_text() == text
    if refuses:
        assert proc.returncode == 1, proc.stderr
        assert f"{refuses} is set on lines 1, 3 of" in proc.stdout
        assert "marker" not in proc.stdout
    else:
        assert (proc.returncode, proc.stdout) == (0, "passed\n"), proc.stderr


def test_the_two_line_guard_comes_before_every_mint():
    source = (_ROOT / "shared-memory" / "scripts" / "bootstrap_tokens.sh").read_text()
    assert source.index("# Each line may hold agents") < source.index('out="$(cd "$REPO_ROOT"')


# ── Every shell matcher, against every spelling a Python reader accepts ────

_SPELLINGS = [
    "{key}=v", "export {key}=v", "{lower}=v", "  {key}=v", "{key} = v",
    "\texport {lower}\t=\tv",
]
# Patterns that read something other than an operator's env file.
# In order: the mint's output, the installer's template, .env.example, compose YAML, version strings, systemd.
_NOT_ENV_LINES = ('<<<"$out"', 'put("', '"$line" | sed', "POSTGRES_DB", "VERSION",
                  "RestartPreventExitStatus")
_PATTERN = re.compile(r"""(["'])((?:s/)?\^[^"'\n]*=[^"'\n]*)\1|/(\^[^/\n]*=)/""")


def _shell_matchers():
    """(where, pattern, grep flags or awk) for each env-line pattern in a shipped script."""
    found = []
    scripts = sorted((_ROOT / "shared-memory").rglob("*.sh")) + sorted(
        (_ROOT / "shared-memory-skill").rglob("*.sh"))
    for script in scripts:
        for number, line in enumerate(script.read_text().splitlines(), 1):
            if line.lstrip().startswith("#") or any(mark in line for mark in _NOT_ENV_LINES):
                continue
            for match in _PATTERN.finditer(line):
                pattern = match.group(2) or match.group(3)
                if match.group(3):
                    tool = "awk-lower" if "tolower($0)" in line else "awk"
                else:
                    flags = re.search(r"grep\s+-([a-zA-Z]+)", line)
                    tool = "-iE" if flags and "i" in flags.group(1) else "-E"
                where = f"{script.relative_to(_ROOT)}:{number}"
                found.append(pytest.param(pattern, tool, id=where))
    return found


def test_the_shell_matchers_are_found():
    """A change of shell style must not leave the table below with nothing to check."""
    assert len(_shell_matchers()) >= 12


@pytest.mark.parametrize("pattern, tool", _shell_matchers())
def test_every_shell_matcher_takes_every_spelling(pattern, tool):
    named = re.search(r"(AGENT_TOKENS|AGENT_TOKEN|AGENT_INSTALLS|LLM_BACKENDS_JSON)", pattern, re.I)
    key = named.group(1).upper() if named else "AGENT_ROLES"
    # The shell variable the script fills in with the key.
    pattern = re.sub(r"\$\{(key|k|_key)\}|\$[12]", key, pattern)
    for spelling in _SPELLINGS:
        line = spelling.format(key=key, lower=key.lower())
        if tool.startswith("awk"):
            text = "tolower($0)" if tool == "awk-lower" else "$0"
            command = ["awk", f"{text} ~ /{pattern}/ {{ found = 1 }} END {{ exit !found }}"]
        else:
            command = ["grep", tool, "-q", "--", pattern]
        proc = subprocess.run(command, input=line + "\n", capture_output=True, text=True, timeout=30)
        assert proc.returncode == 0, f"{pattern!r} misses {line!r} {proc.stderr}"


# ── The value taken from a matched line ignores the space around "=" ───────


@pytest.mark.parametrize("script", ["backup.sh", "restore.sh"])
@pytest.mark.parametrize("spelling", _SPELLINGS)
def test_backup_and_restore_read_every_spelling(script, spelling, tmp_path):
    source = (_ROOT / "shared-memory" / "ops" / script).read_text()
    function = re.search(r"^load_env\(\) \{\n.*?^\}", source, re.M | re.S).group(0)
    env = tmp_path / ".env"
    env.write_text(spelling.format(key="PROBE_SETTING", lower="probe_setting") + "\n")
    name = "probe_setting" if "{lower}" in spelling else "PROBE_SETTING"
    assert _bash(f'{function}\nload_env "{env}"\nprintf "%s" "${name}"') == "v"


def test_the_uninstaller_reads_a_spaced_value(tmp_path):
    env = tmp_path / ".env"
    env.write_text('  export backup_dir = "/srv/b" \n')
    function = _between("shared-memory/scripts/uninstall_framework.sh", "env_get() {", "\n}\n") + "\n}"
    assert _bash(f'ENV_FILE="{env}"\n{function}\nenv_get BACKUP_DIR') == "/srv/b"


@pytest.mark.parametrize("copy", ["shared-memory", "shared-memory-skill/shared-memory"])
def test_a_spaced_placeholder_token_is_still_reported(copy, tmp_path):
    env = tmp_path / ".env"
    env.write_text("AGENT_TOKEN = tok_change_me_abc123\n")
    block = _between(f"{copy}/scripts/update_skill.sh",
                     "# A repeated key takes its last line", '    echo "✓ AGENT_TOKEN is set."')
    out = _bash(f'ENV_FILE="{env}"\n{block}    :\nfi')
    assert "still the placeholder" in out


@pytest.mark.parametrize("text, refuses", [
    ("AGENT_TOKENS = a:sha256:1\n", True), ("AGENT_TOKENS =   \n", False),
])
def test_the_mint_refusal_reads_a_spaced_value(text, refuses, tmp_path):
    """Only the guard's own lines run. bootstrap_tokens.sh is never executed (fact:1471)."""
    env = tmp_path / ".env"
    env.write_text(text)
    guard = _between("shared-memory/scripts/bootstrap_tokens.sh",
                     "# Judged on the line the readers take", "\n    ylw ")
    out = _bash(f'ENV_FILE="{env}"\nforce=0\n{guard}\n    echo refused\nfi')
    assert (out == "refused\n") is refuses


@pytest.mark.parametrize("copy", ["shared-memory", "shared-memory-skill/shared-memory"])
def test_the_skill_merge_never_appends_a_token(copy, tmp_path):
    env = tmp_path / ".env"
    env.write_text("AGENT_TOKEN=tok_real\n", encoding="utf-8-sig")
    example = _ROOT / "shared-memory-skill" / "shared-memory" / ".env.example"
    block = _between(f"{copy}/scripts/update_skill.sh",
                     "# Add new .env keys from the example.", "# The client .env holds")
    _bash(f'ENV_FILE="{env}"\nENV_EXAMPLE_STAGE="{example}"\n{block}\ntrue')
    text = env.read_text(encoding="utf-8-sig")
    assert text.count("AGENT_TOKEN=") == 1 and "tok_change_me" not in text
