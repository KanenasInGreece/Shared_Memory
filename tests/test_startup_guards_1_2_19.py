"""check_config.py judges boot through the gateway's ONE list of startup refusals (run_startup_guards).

Part 1 proves the plaintext-AGENT_TOKENS gap is closed on the shipped entry point in both
directions (refusal fires, a clean config still reports "would boot", exit 0) and that each of
the six guards is in the list. Part 2 covers the small check_config.py defects; each test name
says which one. The uninstall test runs the script's dry-run path only.
"""
import ast
import builtins
import importlib
import os
import shutil
import subprocess
import sys

import pytest

SCRIPTS = os.path.join(os.path.dirname(__file__), "..", "shared-memory", "scripts")
sys.path.insert(0, SCRIPTS)

import check_config  # noqa: E402
import framework_defaults  # noqa: E402
import secure_env  # noqa: E402

CHECK_CONFIG_PATH = os.path.join(SCRIPTS, "check_config.py")
PROXY_PATH = os.path.join(SCRIPTS, "hive_mind_proxy.py")
UNINSTALL_PATH = os.path.join(SCRIPTS, "uninstall_framework.sh")

GUARDS_IN_ORDER = (
    "require_no_plaintext_agent_tokens",
    "require_reserved_daemon_names",
    "require_llm_backends_json_parses",
    "require_no_backend_url_credentials",
    "require_auth_when_provider_keys_configured",
    "require_valid_llm_routing_config",
)
_DIGEST = "sha256:" + "a" * 64
_KEYED_BACKEND = ('[{"url":"http://127.0.0.1:9","token_env":"SG_PROV_KEY",'
                  '"n_ctx":8192,"max_output_tokens":2048}]')
_ENV_KEYS = ("AGENT_TOKENS", "LLM_BACKENDS_JSON", "LLM_BACKENDS", "SG_PROV_KEY",
             "ALLOW_UNAUTHENTICATED_PROVIDER_KEYS")


def _function_source(path, name):
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    raise AssertionError(f"{name} not found in {path}")


def _called_names(func_node):
    names = []
    for node in ast.walk(func_node):
        if isinstance(node, ast.Call):
            f = node.func
            names.append(f.id if isinstance(f, ast.Name) else getattr(f, "attr", ""))
    return names


# ── Part 1: the one list ─────────────────────────────────────────────────

@pytest.fixture
def load_proxy(monkeypatch):
    """Sets env, then reloads coordinator (it fills the plaintext and reserved lists at import) and the proxy."""
    def _load(**env):
        monkeypatch.delenv("AGENT_TOKENS_FILE", raising=False)
        monkeypatch.setenv("SECURE_ENV_FILE", "")
        for key in _ENV_KEYS:
            monkeypatch.delenv(key, raising=False)
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        import coordinator
        importlib.reload(coordinator)
        import hive_mind_proxy
        return importlib.reload(hive_mind_proxy)
    yield _load
    monkeypatch.undo()
    import coordinator
    importlib.reload(coordinator)
    import hive_mind_proxy
    importlib.reload(hive_mind_proxy)


def _refusal(proxy):
    with pytest.raises(SystemExit) as info:
        proxy.run_startup_guards()
    assert info.value.code == 78
    return str(info.value)


def test_run_startup_guards_calls_the_six_guards_in_the_gateways_order():
    """Deleting or reordering any one of the six calls fails here (mutation proof for every guard)."""
    node = _function_source(PROXY_PATH, "run_startup_guards")
    assert tuple(_called_names(node)) == GUARDS_IN_ORDER


def test_main_calls_run_startup_guards_and_no_individual_guard():
    """main() keeps the router check, which needs the app, and nothing else from the list."""
    names = _called_names(_function_source(PROXY_PATH, "main"))
    assert "run_startup_guards" in names
    assert "require_unprotected_paths_are_plain_routes" in names
    assert not set(GUARDS_IN_ORDER) & set(names)


def test_check_config_names_no_individual_guard():
    with open(CHECK_CONFIG_PATH, encoding="utf-8") as fh:
        source = fh.read()
    for name in GUARDS_IN_ORDER:
        assert name not in source


def test_plaintext_agent_tokens_is_refused_by_the_guard_list(load_proxy):
    proxy = load_proxy(AGENT_TOKENS="claude:tok_plaintext_1")
    assert "plaintext" in _refusal(proxy)


def test_reserved_daemon_name_is_refused_by_the_guard_list(load_proxy):
    proxy = load_proxy(AGENT_TOKENS=f"rem_daemon:{_DIGEST}")
    assert "rem_daemon" in _refusal(proxy)


def test_malformed_backends_json_is_refused_by_the_guard_list(load_proxy):
    proxy = load_proxy(LLM_BACKENDS_JSON="{not json")
    assert "not valid JSON" in _refusal(proxy)


def test_provider_key_with_auth_off_is_refused_by_the_guard_list(load_proxy):
    proxy = load_proxy(LLM_BACKENDS_JSON=_KEYED_BACKEND, SG_PROV_KEY="sk-test-marker")
    assert "AGENT_TOKENS is unset" in _refusal(proxy)


def test_unusable_declaration_is_refused_by_the_guard_list(load_proxy):
    proxy = load_proxy(LLM_BACKENDS_JSON='[{"url":"http://127.0.0.1:9"}]', AGENT_TOKENS=f"claude:{_DIGEST}")
    assert "not a usable declaration" in _refusal(proxy)


def test_the_guard_list_passes_a_clean_config(load_proxy):
    proxy = load_proxy(AGENT_TOKENS=f"claude:{_DIGEST}")
    proxy.run_startup_guards()


def test_reserved_name_message_comes_before_the_json_message(load_proxy):
    """The gateway's order puts the reserved-name refusal first, so the first refusal check_config prints is that one (the entry-point test below runs the real script)."""
    proxy = load_proxy(AGENT_TOKENS=f"rem_daemon:{_DIGEST}", LLM_BACKENDS_JSON="{not json")
    message = _refusal(proxy)
    assert "reserved daemon identities" in message
    assert "not valid JSON" not in message


def test_importing_the_proxy_with_a_bad_config_raises_nothing(load_proxy):
    """decision:1824 item 9 (import stays quiet so check_config can report a bad file; refusal happens at startup)."""
    load_proxy(AGENT_TOKENS="claude:tok_plain,rem_daemon:tok_x", LLM_BACKENDS_JSON="{not json")


class _FakeProxyBase:
    LLM_BACKENDS = []
    LLM_BACKENDS_EXCLUDED = []
    LLM_BACKEND_MODELS = {}
    LLM_BACKEND_NCTX = {}
    LLM_BACKEND_MAX_OUTPUT = {}
    LLM_BACKEND_PRIORITY = {}
    LLM_BACKEND_TOKENS = {}


def _use_fake_proxy(monkeypatch, fake):
    monkeypatch.setitem(sys.modules, "hive_mind_proxy", fake)
    monkeypatch.setenv("GATEWAY_UNIT", "sm-test-nonexistent-gateway.service")
    monkeypatch.setenv("SECURE_ENV_FILE", "")


def test_guard_text_with_a_credentialed_url_prints_scrubbed(monkeypatch):
    class _Fake(_FakeProxyBase):
        @staticmethod
        def run_startup_guards():
            secure_env.config_fatal("FATAL: bad backend http://operator:sekretpw@host:9/v1")

    _use_fake_proxy(monkeypatch, _Fake)
    lines, code = check_config.phase_b_render()
    body = "\n".join(lines)
    assert code == 1
    assert "WOULD REFUSE TO START" in body
    assert "FATAL: bad backend" in body
    assert "sekretpw" not in body
    assert "operator" not in body


def test_missing_run_startup_guards_is_exit_2_with_the_unknown_text(monkeypatch):
    _use_fake_proxy(monkeypatch, _FakeProxyBase)
    lines, code = check_config.phase_b_render()
    body = "\n".join(lines)
    assert code == 2
    assert "UNKNOWN — hive_mind_proxy no longer exposes run_startup_guards" in body


def _run_check_config(tmp_path, env_overrides):
    env = dict(os.environ)
    for key in (*_ENV_KEYS, "AGENT_TOKENS_FILE"):
        env.pop(key, None)
    env.update({"SECURE_ENV_FILE": "", "GATEWAY_UNIT": "sm-test-nonexistent-gateway.service",
                "CREDENTIAL_AUDIT_LOG_PATH": str(tmp_path / "audit.jsonl"),
                "CAPACITY_LOG_PATH": str(tmp_path / "capacity.jsonl")})
    env.update(env_overrides)
    return subprocess.run([sys.executable, CHECK_CONFIG_PATH], capture_output=True,
                          text=True, timeout=60, env=env)


def test_entry_point_refuses_plaintext_agent_tokens_and_passes_a_clean_config(tmp_path):
    """Both directions on the shipped entry point. On 1.2.18 the first run printed 'would boot' and exited 0."""
    refused = _run_check_config(tmp_path, {"AGENT_TOKENS": "claude:tok_plaintext_marker"})
    text = refused.stdout + refused.stderr
    assert refused.returncode == 1, text
    assert "WOULD REFUSE TO START" in refused.stdout
    assert "plaintext" in refused.stdout
    assert "tok_plaintext_marker" not in text

    clean = _run_check_config(tmp_path, {"AGENT_TOKENS": f"claude:{_DIGEST}"})
    assert clean.returncode == 0, clean.stdout + clean.stderr
    assert "the gateway would boot with this configuration" in clean.stdout
    assert "WOULD REFUSE TO START" not in clean.stdout


# ── Part 2: small defects ────────────────────────────────────────────────

def _record_unit_query(monkeypatch):
    import migrate_env
    seen = []

    def _query(unit):
        seen.append(unit)
        raise RuntimeError("stop here")

    monkeypatch.setattr(migrate_env, "query_gateway_unit", _query)
    return migrate_env, seen


def test_defect_a_empty_gateway_unit_means_the_default_in_the_unit_query(monkeypatch):
    migrate_env, seen = _record_unit_query(monkeypatch)
    monkeypatch.setenv("GATEWAY_UNIT", "")
    check_config._unit_loaded_picture()
    assert seen == [migrate_env.DEFAULT_GATEWAY_UNIT]


def test_defect_a_pin_empty_gateway_unit_means_the_default_in_the_restart_line(monkeypatch):
    """A regression pin: the restart line already used the default; this keeps it on the shared rule."""
    import migrate_env
    seen = []
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/systemctl")

    def _run(cmd, **kw):
        seen.append(cmd)
        raise OSError("stop here")

    monkeypatch.setattr(subprocess, "run", _run)
    monkeypatch.setenv("GATEWAY_UNIT", "")
    check_config._restart_prevent_line()
    assert seen and migrate_env.DEFAULT_GATEWAY_UNIT in seen[0]


def test_defect_a_gateway_unit_is_read_in_one_place():
    with open(CHECK_CONFIG_PATH, encoding="utf-8") as fh:
        assert fh.read().count('os.environ.get("GATEWAY_UNIT"') == 1


def test_defect_b_a_failed_migrate_env_import_returns_none_instead_of_crashing(monkeypatch):
    real_import = builtins.__import__

    def _fake(name, *a, **kw):
        if name == "migrate_env":
            raise ImportError("migrate_env is gone")
        return real_import(name, *a, **kw)

    monkeypatch.setattr(builtins, "__import__", _fake)
    assert check_config._unit_loaded_picture() is None


def _boom(*a, **kw):
    raise RuntimeError("secret-looking-detail")


def test_defect_c_injected_exception_in_phase_a_picture_push_is_reported(monkeypatch):
    monkeypatch.setattr(check_config, "_push_gateway_picture", _boom)
    lines, ok = check_config.phase_a_render()
    body = "\n".join(lines)
    assert ok is False
    assert "RuntimeError" in body
    assert "secret-looking-detail" not in body


def test_defect_c_injected_exception_in_the_declaration_lines_is_reported(monkeypatch):
    monkeypatch.setenv("SECURE_ENV_FILE", "")
    monkeypatch.setattr(check_config, "_phase_a_declaration_lines", _boom)
    lines, ok = check_config.phase_a_render()
    body = "\n".join(lines)
    assert ok is False
    assert "RuntimeError" in body
    assert "secret-looking-detail" not in body


def test_defect_c_injected_exception_in_the_phase_a_only_picture_is_exit_2(monkeypatch, capsys):
    monkeypatch.setenv("SECURE_ENV_FILE", "")
    calls = []

    def _picture():
        calls.append(1)
        if len(calls) > 1:
            raise RuntimeError("secret-looking-detail")
        return {}

    monkeypatch.setattr(check_config, "_gateway_picture", _picture)
    assert check_config.main(["--phase-a-only"]) == 2
    assert "secret-looking-detail" not in capsys.readouterr().out


def test_defect_c_injected_exception_in_phase_b_picture_push_is_exit_2(monkeypatch):
    monkeypatch.setattr(check_config, "_push_gateway_picture", _boom)
    lines, code = check_config.phase_b_render()
    body = "\n".join(lines)
    assert code == 2
    assert "RuntimeError" in body
    assert "secret-looking-detail" not in body


def test_defect_d_the_encoder_window_fallback_equals_the_table_value(monkeypatch):
    real_import = builtins.__import__

    def _fake(name, *a, **kw):
        if name == "dream_telemetry":
            raise ImportError("gone")
        return real_import(name, *a, **kw)

    class _Fake(_FakeProxyBase):
        @staticmethod
        def run_startup_guards():
            return None

    _use_fake_proxy(monkeypatch, _Fake)
    monkeypatch.setattr(builtins, "__import__", _fake)
    sentinel = {**framework_defaults.FRAMEWORK_DEFAULTS, "EMBED_MAX_CONTEXT_TOKENS": {**framework_defaults.FRAMEWORK_DEFAULTS["EMBED_MAX_CONTEXT_TOKENS"], "default": 4321}}
    monkeypatch.setattr(check_config, "FRAMEWORK_DEFAULTS", sentinel)
    lines, code = check_config.phase_b_render()
    default = 4321
    assert f"  required: {default} tokens (EMBED_MAX_CONTEXT_TOKENS)" in lines
    assert code == 0


# ── Part 3: uninstall_framework.sh with USER unset ───────────────────────

@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
def test_uninstall_dry_run_with_user_unset_has_no_unbound_variable(tmp_path):
    """Dry-run path only: HOME, XDG and unit names point at empty temp paths; nothing is removed."""
    home = tmp_path / "home"
    (tmp_path / "xdg").mkdir()
    home.mkdir()
    me = subprocess.run(["id", "-un"], capture_output=True, text=True).stdout.strip()
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "XDG_RUNTIME_DIR": str(tmp_path / "xdg"),
           "XDG_CONFIG_HOME": str(tmp_path / "cfg"), "GATEWAY_UNIT": "sm-test-nonexistent.service"}
    assert "USER" not in env
    proc = subprocess.run(["bash", UNINSTALL_PATH, "--level", "service", "--dry-run"],
                          capture_output=True, text=True, timeout=60, env=env)
    text = proc.stdout + proc.stderr
    assert "unbound variable" not in text, text
    assert proc.returncode == 0, text
    assert f"disabled for {me} (re-enable" in proc.stdout


# ── Findings closed after the review: the lock-key refusal and migrate_env's unit default ──

def test_equal_advisory_lock_keys_report_would_refuse_to_start(monkeypatch):
    """MemoryCoordinator.start() refuses when the supersede lock equals the backup lock; check_config must say so."""
    import coordinator

    class _Fake(_FakeProxyBase):
        @staticmethod
        def run_startup_guards():
            return None

    _use_fake_proxy(monkeypatch, _Fake)
    monkeypatch.setattr(coordinator, "SUPERSEDE_LOCK_KEY", coordinator.BACKUP_ADVISORY_LOCK_KEY)
    lines, code = check_config.phase_b_render()
    body = "\n".join(lines)
    assert code == 1
    assert "WOULD REFUSE TO START" in body and "SUPERSEDE_LOCK_KEY" in body


def test_migrate_env_empty_gateway_unit_means_the_default(monkeypatch):
    """The --gateway-unit default uses the same 'empty means default' rule as check_config."""
    import migrate_env
    seen = []
    monkeypatch.setenv("GATEWAY_UNIT", "")
    monkeypatch.setattr(migrate_env, "do_capture", lambda out, unit: seen.append(unit) or 0)
    migrate_env.main(["--capture-preimage", "/nonexistent/out.json"])
    assert seen == [migrate_env.DEFAULT_GATEWAY_UNIT]


def test_a_renamed_lock_key_guard_is_exit_2_with_the_unknown_text(monkeypatch):
    import coordinator

    class _Fake(_FakeProxyBase):
        @staticmethod
        def run_startup_guards():
            return None

    _use_fake_proxy(monkeypatch, _Fake)
    monkeypatch.delattr(coordinator, "require_distinct_advisory_lock_keys")
    lines, code = check_config.phase_b_render()
    body = "\n".join(lines)
    assert code == 2
    assert "UNKNOWN — coordinator no longer exposes require_distinct_advisory_lock_keys" in body
    assert "would boot" not in body


@pytest.mark.parametrize("exported", [None, "project-a.service"])
def test_migrate_env_empty_gateway_unit_flag_is_as_if_absent(monkeypatch, exported):
    import migrate_env
    seen = []
    if exported is None:
        monkeypatch.delenv("GATEWAY_UNIT", raising=False)
    else:
        monkeypatch.setenv("GATEWAY_UNIT", exported)
    monkeypatch.setattr(migrate_env, "do_apply", lambda unit: seen.append(unit) or 0)
    migrate_env.main(["--apply", "--gateway-unit", ""])
    assert seen == [exported or migrate_env.DEFAULT_GATEWAY_UNIT]
