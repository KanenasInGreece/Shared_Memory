# Operations artifacts (gateway host only)

These files run on the **single gateway host**, alongside the daemons in
`shared-memory/scripts/`. They are **not** part of the thin client and must never
ship with the skill (see ADR-014 / the client-vs-server split in the top-level
`CLAUDE.md`).

## `hive-mind-gateway.service`

A `systemd --user` unit that supervises the Hive-Mind gateway
(`hive_mind_proxy.py 8888`) and the coordinator + consolidation + REM daemons it
spawns.

**Why a service:** started by hand (e.g. a background `&` job in a terminal or an
agent session), the gateway receives `SIGTERM` and shuts down when that session
ends — `nohup` does not help, because it only blocks `SIGHUP`. A user service
decouples the gateway's lifetime from any login session.

### Install

```bash
bash shared-memory/ops/install_service.sh
```

Idempotent — substitutes the unit's `WorkingDirectory`/`Documentation` for this
checkout, `daemon-reload`s, `enable --now`s, and runs `loginctl enable-linger`,
then prints the verify/log commands. `install_framework.sh` also offers this as
a prompt at the end of first-time setup. Safe to re-run any time (e.g. after
moving the repo).

Equivalent by hand, if you'd rather see every step:

```bash
# 1. Edit the unit: set WorkingDirectory to your repo root and the Documentation URL.
cp shared-memory/ops/hive-mind-gateway.service ~/.config/systemd/user/

# 2. Let user services keep running with no active login session (survives logout/reboot).
loginctl enable-linger "$USER"

# 3. Enable + start.
systemctl --user daemon-reload
systemctl --user enable --now hive-mind-gateway.service

# 4. Verify.
systemctl --user status hive-mind-gateway.service
curl -s localhost:8888/health
```

### Operate

```bash
systemctl --user restart hive-mind-gateway.service
journalctl --user -u hive-mind-gateway.service -f
```

`Restart=on-failure` brings it back after a genuine crash; the `enable-linger`
step is what makes it survive logout and reboot.

### Hardening (`LimitCORE`, `ProtectSystem`, `RestrictAddressFamilies`)

All three units in this directory (`hive-mind-gateway.service`,
`shared-memory-backup.service`, `shared-memory-logrotate.service`) ship
`LimitCORE=0` unconditionally. A crash — SIGABRT, a segfault, or the SIGABRT
Fedora's `10-timeout-abort.conf` drop-in raises when a stop runs past its
timeout — must never write a core dump, because a core file captures every
secret the crashing process had loaded into memory (`PG_PASSWORD`,
`NEO4J_PASSWORD`, `BACKUP_ADMIN_TOKEN`, any `LLM_BACKENDS_JSON` API key) in
plaintext, from the process's own environment and heap. This closes a real
incident: the gateway unit had inherited `LimitCORE=infinity`, and 231 core
dumps had accumulated on this workstation before the retention policy
vacuumed them.

**Diagnosing a native crash (temporary lift only — never leave this on):**

```bash
systemctl --user edit <unit>          # opens a drop-in editor
```

```ini
[Service]
LimitCORE=infinity
```

```bash
systemctl --user daemon-reload
systemctl --user restart <unit>
# reproduce the crash, then inspect the core (coredumpctl list, coredumpctl gdb <pid>)
```

Then **remove the drop-in** (`systemctl --user edit <unit>` again, delete the
override block, save empty — or `systemctl --user revert <unit>`) and
`daemon-reload`. A core file written while the lift is active holds every
secret the process had loaded and **must be deleted** once you are done
analysing it — `coredumpctl` retains its own copy under
`/var/lib/systemd/coredump` (or the journal, if configured to store there);
clear that too, not just whatever working directory it landed in.

`ProtectSystem=full` (read-only `/usr`, `/boot`, `/efi`, `/etc` for the
unit — it never touches `/home`, `/run` or `/tmp`, so it says nothing about
what an app writes anywhere in those trees) is applied to **all three**
units:

```ini
ProtectSystem=full
```

`ProtectSystem=strict` stays FORBIDDEN on every unit here — it would mount the
entire filesystem read-only, including `%h`, breaking each unit's own state
writes (the gateway's logs and UDS socket, the backup's dump output, the
logrotate state file).

Two of the three units have a write path that lands outside `%h` by default,
recorded here as an observation, not a reason to withhold the directive
(`full` doesn't reach either path, so neither is actually protected or put at
risk by it either way):

- **`hive-mind-gateway.service`** — the default `GATEWAY_UDS_PATH`
  (`_default_uds_path()` in `hive_mind_proxy.py`) is
  `$XDG_RUNTIME_DIR/shared-memory-gw.sock`, falling back to `/tmp` when
  `XDG_RUNTIME_DIR` is unset — neither is under `%h`.
- **`shared-memory-backup.service`** — `backup.sh`'s `init_secrets_dir()`
  creates a `mktemp -d` directory (default location `/tmp`) to hold the curl
  auth header and the Postgres/Neo4j `--env-file`s for the run's duration.
- **`shared-memory-logrotate.service`** has no such exception — every write
  path (the `--state` file, the rotated `*-audit.jsonl` files, and their
  `.gz` siblings) is under `%h`.

See the v0.9.89 CHANGELOG entry for the full
detail and the ruling that resolved this.

`RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6 AF_NETLINK` is applied to
**`hive-mind-gateway.service` only**. Those are the four families its
processes were traced to use: `AF_UNIX` for the UDS listener, asyncio
socketpairs and journald; `AF_INET`/`AF_INET6` for the aiohttp server and
client, asyncpg, the neo4j driver and httpx to the encoders; `AF_NETLINK` for
glibc's `getaddrinfo` interface enumeration and for `nvtop`'s device
enumeration behind `gpu_load.py`. The backup and logrotate units carry no such
line — the trace that justifies a value covers the gateway only.

The unit under `~/.config/systemd/user/` is a **copy** written by
`install_service.sh`, not a link to this directory: the installer substitutes
the repo path, the repo URL, the resolved `uv` path and `Environment=PATH`,
then runs `daemon-reload` and `enable --now`. `update_framework.sh` never
touches it. So after a release that changes a directive, re-run
`install_service.sh` (its own `daemon-reload` picks the new file up), then
`systemctl --user restart hive-mind-gateway.service` — `enable --now` does not
restart a unit that is already active — and then check `/health` shows
`inference_busy` as something other than `unknown`, which is what proves the
`AF_NETLINK` consumer still works. A hand edit to the installed copy (an
uncommented `LoadCredential=` line, for example) is overwritten by that re-run
and has to be re-applied.

### Audit-log rotation

`shared-memory-logrotate.{service,timer}` + `shared-memory.logrotate` (install steps
in that file's own header comment) rotate every `*-audit.jsonl` in the log directory —
the gateway audit log, the REM audit log, and the credential-events log
(`credential-audit.jsonl`, `CREDENTIAL_AUDIT_LOG_PATH`) are all covered by that one glob,
with nothing further to configure per file.

## Reasoning-LLM backends (`LLM_BACKENDS_JSON`) — credentials, never in a file

> **Local backends that need a key use the same mechanism.** A llama-server or vLLM on your LAN or tailnet that sits behind a token is configured exactly like a cloud API below — a JSON entry with `token_env`, the key delivered through `$CREDENTIALS_DIRECTORY` or a `<NAME>_FILE` pointer, default location **`~/.shared-memory/creds/<name>`** (mode 600). The only difference is transport: plaintext `http` is accepted to a private path, refused to a public one (see `plaintext_ok`).

```bash
bash shared-memory/ops/install_llm_backends.sh
```

Interactive, per backend: URL, whether this machine should supervise it as a
systemd service (takes *your* launch command — it won't construct one, GPUs
and models vary too much), and whether it needs a credential — if so, it takes
**only** the env-var name, with a shape check that rejects anything that looks
like a pasted literal key rather than a name. It queries the URL for context
and asks you to confirm `n_ctx`; if the URL does not say, it asks and does not
guess. It also asks `max_output_tokens`. It writes no `roles` or `private_ok`.
It warns, without printing the credential, if `AGENT_TOKENS` is unset (the
gateway refuses to start with a provider key and no auth, S-05, until you mint
tokens or set the documented override). Writes `LLM_BACKENDS_JSON`. Safe to
re-run. `install_framework.sh` offers this at the end of first-time setup.

By hand: `LLM_BACKENDS_JSON` (see `shared-memory/.env.example`) lets the
gateway route to more than one reasoning LLM, local or remote, including a
paid cloud API. Each entry is a URL plus an optional `token_env` — the
**name** of an env var, never a literal key:

**Per-entry parameters** (`url`, `n_ctx` and `max_output_tokens` are required):

| field | type | default | what it does |
|---|---|---|---|
| `url` | string | *(required)* | The backend's API base. Trailing `/` is stripped; a base ending in `/v1` is probed without doubling it. The JSON key is `url`, not OpenAI SDK's `base_url` — that alias is ignored and the entry is excluded (logged). |
| `token_env` | string | none | **Name** of the env var holding the API key — never the key itself. Resolved once at startup, sent as `Authorization` only to this backend. An unresolvable name excludes the backend (logged). |
| `model` | string | none | Model id rewritten into every request body routed here — a cloud endpoint needs its real id, not the `local-model` clients send. |
| `extra_body` | object | none | Merged into every chat payload routed here. It cannot set `max_tokens` or `max_completion_tokens`: the gateway writes `max_tokens` after the merge. It is part of the pool id. A non-object is FATAL: the gateway exits 78. |
| `weight` | float | ignored | Deprecated and ignored with one warning. Affects no routing decision. Order is priority, then `n_ctx`, then self-hosted, then least in flight, then cache affinity. |
| `n_ctx` | int ≥ 1 | *(required)* | The model's usable context. A request that cannot fit is not sent here. A missing or invalid value stops the gateway (exit 78) and names the field. |
| `max_output_tokens` | int ≥ 1 | *(required)* | Spending cap on the reply: `max_tokens` is the minimum of this and the context room. It does not decide whether the backend qualifies. A bool or a non-positive value stops the gateway and names the field. |
| `priority` | int ≥ 1 | `1` | First sort key. Lower is tried first. |
| `plaintext_ok` | bool | `false` | **Transport assertion.** A credentialed entry is accepted over `https`, or over plaintext `http` to a private path (loopback, RFC1918, Tailscale CGNAT, link-local, ULA, an unqualified name, `.local`/`.lan`/`.internal`/`.home`/`.ts.net`). Over plaintext to a **public** address or FQDN it is **excluded at startup** unless you set this `true` — you asserting the path is private (VPN, reverse tunnel). The gateway never sends a provider key in the clear across the internet; the `/health` probe follows the same rule. |
| `max_inflight` | int ≥ 1 | absent = unbounded | Per-backend concurrency ceiling. At cap the backend counts busy; a sole-eligible capped backend makes requests wait, never overrides the cap. A declared backend serves both daemons. A leftover `roles` or `private_ok` key is ignored, with a deprecation warning. The warning that a restricted entry now serves both daemons fires only for `private_ok: false` or a `roles` list that omits extract or judge. An omitted `private_ok` does not warn: declaring means trusting. |
| `price_per_mtok_in` / `price_per_mtok_out` | float | none | Operator-maintained prices surfaced on the authenticated `/health` for a dashboard to multiply against the per-backend token counters. Never read by routing. |

### Installing a provider API key, start to finish

The key itself belongs in an **encrypted store** — `pass`, a GPG-encrypted
file, or systemd's `systemd-creds encrypt`. A plaintext file on disk, even
mode 600, is the *minimum* the framework accepts, not the recommendation —
the framework's own files never hold the key either way.

1. **Store the key encrypted.** With systemd: `systemd-creds encrypt` and a
   `LoadCredential=`/`LoadCredentialEncrypted=` line on the gateway unit —
   the key then appears only in `$CREDENTIALS_DIRECTORY`, never at rest in
   plaintext. Without systemd credentials: keep it in `pass`/GPG and emit it
   at boot to a **runtime** file (e.g. under `/run/user/<uid>/`, tmpfs), or —
   the floor — `install -m 600 /dev/null <keyfile>` and paste the key in
   with an editor (never `echo`; shell history keeps it). The conventional
   location for that file is **`~/.shared-memory/creds/<name>`** (mode 600,
   in a 0700 directory), beside the framework's other per-host state.
   ⚠ **A runtime/tmpfs path is erased on reboot.** Unless something re-emits
   it at every boot, the gateway restarts with that backend excluded — and if
   it is the only backend, the dreaming passes stop with no error anywhere.
   Choose the persistent path or automate the re-emit; do not leave it to
   memory.
   ⚠ **Write the file with `printf '%s' '<key>' > <path>`** — no trailing
   newline needed. Trailing CR/LF are tolerated (stripped on read), but any
   *other* control character in the file — an embedded `\r`, a stray tab, a
   NUL — refuses the key at load with one journal line naming the file, and
   the backend is excluded from the pool rather than failing every request.
2. **Point the gateway at it** — one line in `shared-memory/.env`:
   `DEEPSEEK_API_KEY_FILE=/absolute/path/to/keyfile` — the pointer is used
   verbatim, so `~` is **not** expanded here even though other path settings
   in `.env` do expand it (skip this line entirely when
   using `LoadCredential=` — the credentials directory is checked first;
   resolution order is `$CREDENTIALS_DIRECTORY` > `<NAME>_FILE` > a plain
   env var, which is advisory-warned).
3. **Write the backend entry** in `LLM_BACKENDS_JSON` with
   `"url"` (not OpenAI SDK's `base_url`), `"token_env"` as the var **name**
   from step 2, and required `n_ctx` and `max_output_tokens`. A defined backend
   with no `n_ctx` stops the gateway. Query the URL; if it does not say, ask
   the operator. Never guess. A declared backend serves both daemons.
4. **Restart and verify:** `systemctl --user restart hive-mind-gateway.service`,
   then the authenticated `/health` — the backend reads `ok` in
   `llm_backends` (a bare-probe 401/403 from a credentialed backend counts
   as alive) and its roster entry shows `has_credential: true`.

### Routing and sizing knobs (the long version of `.env.example`'s one-liners)

**Dispatch** walks one order: `priority` ascending (default 1), then `n_ctx`
ascending, then self-hosted before paid, then least in flight, then cache
affinity as the last tie-break. A try moves only forward. `weight` is now
ignored with one warning.

**Fit check** (`LLM_CHARS_PER_TOKEN_RATIO`, `FIT_MARGIN`) — a backend qualifies
only when `n_ctx` is declared and `n_ctx × (1 − FIT_MARGIN) − estimate` is at
least the estimate. The estimate is the request body's byte length divided by
the ratio. The shipped `2.7` is the lowest real record measured. A ratio that
is not greater than 0 makes the estimate 0. `max_output_tokens` caps what the
reply may spend; it does not decide whether the backend qualifies. No backend
qualifies as `422` backlog `no_context`. `LLM_MOVE_ON_DOWN` (default true)
moves on a refused connection, a connect timeout, a 429, a 502, a 504, or a
503 from a backend that is not self-hosted. A self-hosted 503 queues for the
next cycle and does not move. Every other 5xx, including 500, 501 and 520–524,
stays and queues. `false` stays put on those moves too. A reply that carries
usage is paid even when it is the only reply: a 500, a 503 or a 429 with usage
is backlogged `connection_lost`. After any other paid reply, a later ending
that would have queued is `connection_lost` as well. A free 429, a free 503,
or a context refusal with no usage does not count as paid.

**Capacity wait** (`LLM_MAX_INFLIGHT_POLL_S`) — a busy backend is waited for.
A free self-hosted backend at the same priority is used instead of waiting.
Busy work does not move to a paid backend while that peer is free. A busy
paid backend gives way to that peer too, and otherwise waits. There is no
deadline and no waiter cap. The poll interval is the pause between checks.
Entering a wait logs `Waiting for model X: at capacity` once. A backend that
never answers holds the daemon's backup lock for the whole cycle, so backups
and thematic folds wait with it, until busy signals ship as v1.0.45.

**Framework chat callers** (`LLM_FRAMEWORK_AGENT_NAMES`) — with auth on, a
name in this list is admitted to the chat route in addition to the spawned
daemons. A listed non-daemon identity is not held to one request at a time.
Because a capacity wait has no deadline and no waiter cap, that caller's
concurrent requests can hold unlimited waiters.

**Token accounting** (`LLM_USAGE_CAPTURE_CAP_BYTES`,
`TOKEN_LIFECYCLE_SUM_INTERVAL_S`) — always on: per-backend prompt/completion
counters with paired last-event timestamps on the authenticated `/health`.
**Counters reset on every gateway restart** — compute dashboard deltas
restart-aware via the timestamps. One summable lifecycle line per backend is
written to the journal (and the gateway audit JSONL, if configured) on
graceful shutdown; a nonzero interval adds periodic lines for bounded loss
on a hard kill. The chat path reads the whole reply and forces a
non-streaming body. A compressed reply is decompressed under the caps. The
byte cap applies to compressed bodies only. A plain reply has no limit. A
compressed body over the cap is dropped and backlogged.

**Releasing a withheld item.** The row is deleted when the item succeeds.
An operator releases rows of one reason with:

```sql
DELETE FROM llm_backlog WHERE reason = 'no_context';
```

Left in place, a row waits for one change: `no_context` waits until
`SM_LLM_LARGEST_CTX` grows; `cut_off` waits until `SM_LLM_LARGEST_REPLY`
grows; `loop`, `unparseable` and `unrecognised` wait until `SM_LLM_POOL_ID`
changes; `connection_lost` and `write_failed` wait until
`SM_GATEWAY_BOOT_ID` changes, which a gateway restart does. A withhold that
never got a row lives only in that daemon process and is gone when the
process exits.

```json
LLM_BACKENDS_JSON=[{"url":"http://localhost:5000","n_ctx":8192,"max_output_tokens":2048},
                    {"url":"https://api.example/v1","token_env":"EXAMPLE_API_KEY",
                     "n_ctx":8192,"max_output_tokens":2048}]
```

The second entry is an example. Check your provider's published limits.

An optional `extra_body` object is merged into every chat payload routed to
that backend, overriding the caller's fields except `stream`, `max_tokens`
and `max_completion_tokens`, which the gateway always sets — the place for
provider-specific request switches the daemons don't know to send, such as
disabling a hybrid reasoning model's thinking mode. A non-object
`extra_body` is FATAL: the gateway exits 78. For a metered backend, being
reached without its configured overrides is exactly the misconfiguration to
prevent. A key belongs in `token_env`. A literal key in `extra_body` reaches
the daemon environments, the pool hash, and specimens, and it is not redacted.

`n_ctx`, `max_output_tokens`, `max_inflight` and the price fields are in the table above. `priority` is shown. `max_wait_s` is optional per backend (positive number, seconds from request dispatch to complete reply; absent = no limit). An expired request is logged with limit and elapsed, counted under `llm.pool.*.max_wait_expired`, and backlogged as `connection_lost` until gateway restart.

The gateway resolves `token_env` once at startup from its **own process
environment** and sends it as `Authorization` only to that backend — the
client's own gateway auth token is never forwarded anywhere past the gateway
(`hive_mind_proxy.py`, `_filter_headers`). If the named var isn't actually set,
that one backend is dropped from the pool with a loud startup warning, not
silently sent a doomed request.

**Never put the raw key in `.env`, in the unit file, or in any file this
framework writes for you** — that defeats the point of keeping it in an
encrypted store in the first place. `token_env` names an env var the gateway
process reads at startup; `secure_env.get_secret()` (SEC-06, PR A4) resolves
that var through three tiers, **RECOMMENDED for a systemd deployment, highest
precedence first:**

```bash
# 1. systemd LoadCredential= — never in argv/environ for any OTHER process,
#    never inherited by another user unit, and survives a headless boot.
#    ⚠ Corrected (fix round 1, R3): NOT root-mediated for a --user unit —
#    the per-user service manager reads $XDG_CONFIG_HOME/credstore/ etc.,
#    owned by YOUR OWN account (verified: `systemd-path
#    user-credential-store`). See server-setup.md, "Credential delivery",
#    for exactly what this tier does and does not isolate. Uncomment + adapt
#    the commented BARE-ID example already in hive-mind-gateway.service (no
#    ":PATH" — an absolute path into /etc/credstore is the SYSTEM store and
#    fails a --user unit's start outright). No <VAR_NAME>_FILE line needed
#    alongside it — secure_env reads $CREDENTIALS_DIRECTORY/<var_name,
#    lowercased> directly. Put the file at
#    ~/.config/credstore/deepseek_api_key, mode 600:
#    LoadCredential=deepseek_api_key

# 2. <VAR_NAME>_FILE (Docker official-images convention) — point the var at
#    a file instead of a literal value. Works with any secret store that can
#    write a file (pass, a mounted Docker/K8s secret, vault agent template).
echo "DEEPSEEK_API_KEY_FILE=/run/secrets/deepseek_api_key" >> shared-memory/.env
systemctl --user restart hive-mind-gateway.service
```

**Deprecated: `systemctl --user import-environment`.** It still works — a
value it lands in the gateway's own exec environment is honoured (an
operator-exported value always wins, ahead of `LoadCredential=`/`_FILE`; see
`secure_env.py`'s precedence statement) and SEC-06 (ii) logs one advisory
line naming the key, never the value, when it detects this — but it is no
longer the recommended path, precisely BECAUSE it wins unconditionally and is
the most exposed of the three (`/proc/<pid>/environ`, `show-environment`,
every later user unit):

```bash
# ~/.bashrc — decrypt once per login, never touches disk in plaintext
export DEEPSEEK_API_KEY=$(pass show api/deepseek)

# DEPRECATED — readable by ANY same-uid process via `systemctl --user
# show-environment` (not just the gateway) and inherited by EVERY user unit
# started afterward, not only this one. Prefer the two tiers above.
systemctl --user import-environment DEEPSEEK_API_KEY
systemctl --user try-restart hive-mind-gateway.service
```

**`EnvironmentFile=` in the unit is likewise an anti-pattern for a secret
key** — the same class of exposure as `import-environment` (the whole file's
contents land in the unit's exec environment, visible to
`/proc/<pid>/environ` and to a child that inherits the environment
wholesale), for a mechanism designed for cleartext config, not credentials.
Use `LoadCredential=` for a secret; `EnvironmentFile=` is fine for a
`shared-memory/.env` containing ONLY non-secret keys, but this framework's
`.env` mixes both, so in practice `EnvironmentFile=` should not point at it
at all — the gateway reads `shared-memory/.env` itself via `secure_env`,
which is the whole reason `ExecStart=` needs no `EnvironmentFile=` line
today.

**Known tradeoff of the `import-environment` path, by design (unchanged
since it is still a supported fallback):** `hive-mind-gateway.service`
survives a headless reboot via `loginctl enable-linger` (see above) with **no
login required** — but `import-environment` only ever runs from an
interactive shell. So on a headless boot, a backend whose `token_env` is
ONLY ever delivered that way is dropped (logged, not fatal) until you next
log in and re-export/re-import. **A `token_env` delivered via
`LoadCredential=` or `_FILE` has no such gap — it survives a headless boot
like any other systemd-managed secret.** Backends with no `token_env` (local
hardware) are unaffected either way.

## `check_config.py` — audit the effective config without starting the gateway

Standalone; renders the framework's effective configuration and what the gateway will DO with it,
without ever booting it. Two phases:

- **Phase A (environment half)** — STDLIB ONLY, never imports a daemon module. Loads
  `shared-memory/.env` (or reports "environment-only" honestly when there is none — a legitimate
  headless state, not an error) and renders a three-valued state per env-overridable setting:
  `declared` (present, non-empty) · `present-but-empty` (present but empty — whether that falls
  back to the default depends on the SITE'S OWN idiom; both the state and the true effective value
  are always shown) · `inherited default` (absent entirely). Every secret-classified key
  (`PG_PASSWORD`, `NEO4J_PASSWORD`, `AGENT_TOKENS`, `PG_CONN`, ...) is answered ONLY as a boolean
  `has_credential` — the value itself is never rendered, matching the same discipline the
  authenticated `/health` payload already applies.
- **Phase B (backend half)** — `import hive_mind_proxy` inside `except Exception`, so a
  misconfiguration (a bad encoder URL, or the daemon
  dependencies simply not being installed under whatever python ran this) degrades to "Phase A
  printed, Phase B unavailable, exit 2" rather than a raw traceback. On success, renders one line
  per configured LLM backend (url — credential-scrubbed, model, `n_ctx`,
  `max_output_tokens`, `priority`, `has_credential`) and then calls the gateway's own startup
  refusals through `run_startup_guards()`, the one list `hive_mind_proxy.main()` also calls.
  It also checks that the two advisory lock keys differ, which the coordinator's start refuses otherwise.
  The route check on the app is not covered. A malformed
  `LLM_BACKENDS_JSON` does not fail the import; it is reported as a refusal (exit 1). A `token_env` the unit supplies and this process cannot see is excluded
  with reason `token_missing`. Trust authenticated `/memory/telemetry` for the
  process roster. The note follows an excluded entry with that reason: it asks
  `systemctl --user`, and `busctl --user` when present. No note when the
  `systemctl` query fails; without `busctl`, credential-directive ids are not
  seen, but a secret `Environment=` value still produces the note.

**Which values are judged.** It asks `systemctl --user` for the gateway unit (`GATEWAY_UNIT`, default `hive-mind-gateway.service`).

- **Loaded unit:** the unit's environment and the env file. Backend settings that exist only in your shell are ignored.
- **No such user unit, or no `systemctl`:** your shell first, then the env file, as a gateway started from that shell reads them. A missing unit is named in the output. A system-scope unit is not queried, so on such a host the check judges your shell and the env file, not the unit (a known limit).
- **The unit query fails:** the env file is judged over your shell, because a unit may exist.

A key written more than once in the env file is named in the output (never its value), with the line the gateway reads: the first for a setting, the last for a secret.

```bash
# Phase A only — plain python3, no third-party packages needed at all:
python3 shared-memory/scripts/check_config.py --phase-a-only

# Both phases — needs the daemon dependencies:
uv run --with aiohttp --with asyncpg --with httpx --with neo4j \
    python3 shared-memory/scripts/check_config.py
```

**Exit codes** (a renderer, never an enforcer):

| Code | Meaning |
|---|---|
| `0` | Full run: config readable, none of the refusals in `run_startup_guards()` would fire, and the two advisory lock keys differ. With `--phase-a-only`: config readable and no FATAL declaration was found. The other startup refusals and the lock keys are not checked. |
| `1` | Readable, but the gateway WILL refuse to start. Full run: a startup refusal fires, or the two advisory lock keys are equal. With `--phase-a-only`: a FATAL declaration (`LLM_BACKENDS_JSON`, or a reserved daemon name in `AGENT_TOKENS`). A malformed `LLM_BACKENDS_JSON` is exit 1, not 2. A full run reaches this verdict only when Phase B imports; an import failure is exit 2. |
| `2` | Could not read/render at all — an unreadable-but-PRESENT `.env`, a Phase-B import crash (a bad encoder URL, a missing daemon dependency), a unit file that is not UTF-8, `hive_mind_proxy` no longer exposing `run_startup_guards`, or `coordinator` no longer exposing `require_distinct_advisory_lock_keys`. An ABSENT `.env` is NOT exit 2. |

A defined declaration that is unusable (bad JSON, a non-list, a missing or invalid `n_ctx` or `max_output_tokens`, or any other FATAL class) makes the gateway exit 78. This check reports the same class as exit 1, with `--phase-a-only` as well. There is no fallback pool. An absent key or `[]` is not FATAL: the gateway stays up and `llm_pool` is degraded with reason `no_backend_declared`.

When an excluded entry's reason is `token_missing` and the unit supplies that name, a note follows the line. `migrate_env.py` prints the same note. The roster is on authenticated `/memory/telemetry`.

⛔ **Not wired into `preflight.sh`.** preflight's exit contract is 0/1 (hard requirements only) and
it deliberately runs before `shared-memory/.env` is expected to exist — this script's 0/1/2
contract is different on purpose, and it has nothing useful to say that early. Run it any time after
Phase 1 has written the `.env`, especially before a restart when you have just hand-edited it.

## `backup.sh` / `restore.sh` (+ `shared-memory-backup.{service,timer}`)

Consistent backup of **both** stores (Postgres + Neo4j — the latter holds the
non-derivable `HAD_OUTCOME` retrospective edges) and a ground-up restore. The
scripts ship the mechanism; **policy (schedule/retention/destination/encryption)
is yours**, set in the private `.env`. Full reference: [README §20 — Backups &
Disaster Recovery](../../README.md#20-backups--disaster-recovery).

Before dumping, `backup.sh` quiesces the gateway over `POST /admin/backup`
(needs a `backup:admin` token — see `.env.example`): client writes shed
(`503 + Retry-After`), the REM/NREM daemons are fenced by a Postgres advisory
lock, and the outbox drains. The drain gate polls `GET /admin/outbox` with the
same admin token, live, until `pending` is 0 or the timeout. A `trap` resumes
on any exit; the gateway's TTL auto-resumes if the script dies.

### Quiesce generation and fence verification

`/admin/outbox` and `/admin/backup` return `quiesce_generation`, formatted on the wire as `<process-token>-<fence-acquisitions>`, where the process token is an 8-byte hex string (`secrets.token_hex(8)`) generated once per gateway process.
`backup.sh` reads `quiesce_generation` and `lock_held` after the drain (before the re-arm) and again after the dumps.
- **`mode: full` (`quiesced: true`)**: Literal `true` in both readings with one unbroken generation.
- **`mode: lost_during_dump` (`quiesced: false`)**: Generation changed, lock lost, or re-arm returned non-200.
- **`mode: fence_unknown` (`quiesced: false`)**: A reading was empty, missing, or failed.

### Quiesce backend signal check

When backup quiesce begins (at `POST /admin/backup` where `started_here` is true), the
gateway launches one background check task to inspect self-hosted backends with requests
in flight, logged under the fixed prefix `quiesce-backend-check`.

The check reads the backend's signal once:
- **llama.cpp**: `GET /slots` (counts slots with `is_processing: true`), base stripped of trailing `/v1`, with `_probe_headers`
- **vLLM**: `GET /metrics` (reads running requests metric)
- **Endpoint absent or refused**: logs `signal=no_signal`
- **Paid backends**: logged as `signal=not_checked` with no network request made
- **Idle backup** (no requests in flight): logs `quiesce-backend-check: no_request_in_flight`

Each entry is logged under `quiesce-backend-check`:
- Idle: `quiesce-backend-check: no_request_in_flight`
- llama.cpp: `quiesce-backend-check backend=<url> model=<model> signal=slots reading=processing=<n>/<total> time_to_answer=<elapsed>s inflight=<cnt> oldest_age=<age>`
- vLLM: `quiesce-backend-check backend=<url> model=<model> signal=metrics reading=running=<n> time_to_answer=<elapsed>s inflight=<cnt> oldest_age=<age>`
- Absent / refused: `quiesce-backend-check backend=<url> model=<model> signal=no_signal time_to_answer=<elapsed>s inflight=<cnt> oldest_age=<age>`
- Paid: `quiesce-backend-check backend=<url> model=<model> signal=not_checked inflight=<cnt> oldest_age=<age>`
- Ended before answer: `quiesce-backend-check backend=<url> model=<model>: no answer before quiesce ended (elapsed=<elapsed>s)`

The read uses `ClientTimeout(total=None, connect=None)` so it is bounded solely by the caller-chosen quiesce duration. If the quiesce ends before an upstream answers, the check task is cancelled, any open response is closed, and it logs `no answer before quiesce ended (elapsed=...)`. Nothing is ended or interrupted by this check, and its failure never affects the quiesce.

```bash
bash shared-memory/ops/backup.sh             # full quiesced backup
bash shared-memory/ops/backup.sh --dry-run   # sizes / space / retention, no writes
bash shared-memory/ops/backup.sh --verify    # integrity-check the latest set
systemctl --user stop hive-mind-gateway.service  # stop gateway before restore
bash shared-memory/ops/restore.sh --force    # ground-up restore (see README §22)
```

### Schedule — cron or the timer (pick one)

```bash
# Option A — systemd --user timer (mirrors the gateway/logrotate units):
cp shared-memory/ops/shared-memory-backup.{service,timer} ~/.config/systemd/user/
# edit WorkingDirectory in the .service to your repo root, then:
systemctl --user daemon-reload
systemctl --user enable --now shared-memory-backup.timer
systemctl --user list-timers shared-memory-backup.timer

# Option B — cron:
#   30 3 * * *  cd /path/to/shared-memory-GitHub && bash shared-memory/ops/backup.sh >> ~/.shared-memory/logs/backup.log 2>&1
```
