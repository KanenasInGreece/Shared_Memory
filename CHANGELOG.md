# Changelog

All notable changes to the Shared Memory Framework are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [Unreleased]

## [1.2.23] - 2026-12-26

This release changes no API: `API_VERSION` stays 7. Logs and error messages now hide more forms of password, and the MCP server's log files are readable by their owner only.

### Fixed

- A password that holds a space in a connection URL is now hidden, and so is one written as `password=` or as `user:password@host` without `://`. Some harmless text of the same shape is now hidden too. Some forms are still shown, such as a password in JSON or after `--password`, and a `token=` value; `scrub_url_credentials` in `shared-memory/scripts/log_hygiene.py` lists them.
- The MCP server now creates its log files with owner-only permissions, and it makes an existing log file owner-only the next time it writes to it.
- The operations README no longer tells you to write a provider key with `printf`, which leaves the key in your shell history.

### Security

- Security dependencies were reviewed.

## [1.2.22] - 2026-12-26

This release changes no API: `API_VERSION` stays 7. Two waits now wake on an event, and every script reads a repeated setting the same way. Before you update, run `check_config.py`: it names each setting that your env file holds more than once.

### Changed

- A setting written more than once in an env file is not recommended. Every script now uses its last line, and the gateway prints a note at startup that names the line. Before this release the gateway used the first line for ordinary settings and the last line for secrets, so an ordinary setting can change value when you update.
- A save that waits for the graph, and a model call that waits for a free backend, now wake as soon as the other work finishes. They no longer check on a timer.
- `LLM_MAX_INFLIGHT_POLL_S` is removed and no longer read. You can delete it from your env file.
- The env readers accept a setting written with `export`, in lower case, indented, or with spaces around the equals sign.
- `bootstrap_tokens.sh` refuses to rewrite `AGENT_TOKENS`, `AGENT_ROLES` or `AGENT_INSTALLS` when one of them is on more than one line. `--force` overrides this for `AGENT_TOKENS` only. Converting tokens to digests also refuses a repeated `AGENT_TOKENS`.
- `install_llm_backends.sh` replaces every form of `LLM_BACKENDS_JSON`, such as with `export`, in lower case or with spaces, with one line.
- The gateway and client `.env.example` files are rewritten in shorter, plainer English with the same settings.

### Fixed

- `update_skill.sh` no longer adds a placeholder `AGENT_TOKEN` to a client env file. If an earlier update added one below your real token, delete the placeholder line, or the client fails to authenticate after this update.
- `check_config.py` now classifies `*_FILE` settings as the gateway does.
- The warning about control characters in a key file no longer suggests a command that overwrites the file.
- The README reads the agent token with `read_env_key.py`, and no longer says that `.env.example` shows how to download the models.

### Security

- Security dependencies were reviewed.

## [1.2.21] - 2026-12-23

The gateway API does not change: `API_VERSION` stays 7. This release shortens and reorganises the text that agents read, updates the MCP server, and gives the Neo4j and PostgreSQL containers safer settings.

### Added

- The MCP `save_retrospective` tool accepts `source_ref`, which says what measured the outcome. The CLI already had it as `--source-ref`.
- The MCP server now tells an MCP host what the memory store is and when to use it.

### Changed

- The MCP `save_retrospective` tool now lists `grounded_in` as a required argument, because the gateway already refuses a retrospective without it.
- `SKILL.md` is shorter and is organised around worked examples: find, save, ask the operator, common mistakes, and refusal codes. The description of each reply field moved to `USAGE.md`.
- `SKILL.md`, `USAGE.md`, the MCP tool descriptions, `mcp/README.md` and the LM Studio system prompt are rewritten in simpler English. Commands and refusal codes are unchanged.
- The LM Studio system prompt is much shorter and the MCP tool descriptions are a little shorter.
- `SKILL.md` and the three MCP save tools now ask agents to write new records in Simplified Technical English. The gateway does not refuse a record for its wording.
- The shipped Neo4j and PostgreSQL containers get more time to stop (120 seconds for Neo4j and 60 seconds for PostgreSQL). Each container now keeps at most five 20 MB log files.
- PostgreSQL gets 256 MB for index builds, with matching shared memory.
- Neo4j's initial heap size now matches its maximum, and Neo4j exits when it runs out of memory so Docker restarts it.
- Existing installations do not get the new container settings from `reconcile_stack.sh`. Back up your data, then recreate both containers with `docker compose -f shared-memory/ops/postgres_neo4j_limits.yaml --env-file shared-memory/.env up -d -t 120 neo4j postgres`. The `-t 120` option gives the old containers time to stop.

### Security

- Security dependencies were reviewed.

## [1.2.20] - 2026-12-22

This release changes no API: `API_VERSION` stays 7. It fixes faults found while testing and reviewing the 1.2.19 release.

### Fixed
- On a host with no gateway user unit, `check_config.py` could say the gateway would boot when it would refuse, and the reverse. It now reads the shell and the env file in the gateway's order. A gateway installed as a system unit is not detected.
- `check_config.py` and `migrate_env.py --apply` now warn when a setting is written more than once in the env file, because the gateway does not treat repeated lines consistently. The warning prints no value and does not change the result.
- With `SECURE_ENV_FILE` set, `check_config.py` read the env file as if it were a secret, and could advise overwriting it. It no longer does this.
- The telemetry record-type breakdown counted a record saved without a type as "(untagged)". Such a record now counts as a fact.
- An empty `migrate_env.py --gateway-unit` now means the same as leaving the option out.
- The test suite sent requests to a gateway running on the same machine, and could use a real token from the shell. A test that connects to the local gateway port now fails, and the suite ignores `AGENT_TOKEN` from the shell. Programs started by a test are not covered by the port check.
- The exit codes described in `shared-memory/ops/README.md` now match `check_config.py`.

### Changed
- The shipped Neo4j image moves from `5.26.34-community` to `5.26.35-community`. An installed host keeps its running image until its operator moves it.

### Security
- Security dependencies were reviewed.

## [1.2.19] - 2026-12-21

This release changes no API: `API_VERSION` stays 7. It fixes a fault found while cleaning up `check_config.py`.

### Fixed
- `check_config.py` could say the gateway would boot when it would refuse. A plaintext entry in `AGENT_TOKENS` was not checked. The gateway and `check_config.py` now run one shared list of startup checks, `run_startup_guards()`, so a check added later cannot be missed by either.
- `check_config.py` now reports an error instead of a traceback when it cannot build the gateway environment picture or the backend declaration check, and an empty `GATEWAY_UNIT` now means the default unit everywhere in it.
- `check_config.py` also reports the refusal for equal `SUPERSEDE_LOCK_KEY` and `BACKUP_ADVISORY_LOCK_KEY`, and `migrate_env.py` treats an empty `GATEWAY_UNIT` as the default unit.
- `uninstall_framework.sh` no longer stops with "USER: unbound variable" when `USER` is unset.
- `shared-memory/ops/README.md` described `check_config.py` wrongly in two places; `THIRD_PARTY.md` now lists PostgreSQL 17.12.

### Security
- Security dependencies were reviewed.

## [1.2.18] - 2026-12-20

This release changes no API: `API_VERSION` stays 7.

### Changed
- The shipped Neo4j image moves from `5.26.32-community` to `5.26.34-community`, for security fixes; see `SECURITY.md`. An installed host keeps its running image until its operator moves it.
- Comments and docstrings in `check_config.py` are shorter and match the code. Unused code is removed. It prints the same text and returns the same exit codes.

### Security
- Security dependencies were reviewed.

## [1.2.17] - 2026-12-19

This release changes no API: `API_VERSION` stays 7. It fixes two faults in the server's log handling.

### Fixed
- After the log writer's queue overflowed and dropped an old line, the writer could never finish closing, so a gateway shutdown waited on it without end. It now closes.
- A logged URL could show part of a password that contained `?` or `#`, or an `@` before a `/`. A URL with `@` in its path, query or fragment is now written as `<url-redacted>`, which also hides harmless URLs with `@` in those parts. A password containing a space, and a string with no `://`, are still not covered.

### Changed
- Comments and docstrings in `log_hygiene.py` are shorter and match what the code does.

Security dependencies were reviewed.

## [1.2.16] - 2026-12-18

This release changes no API and no code behaviour: `API_VERSION` stays 7. It tells agents what a `source_ref` is.

### Changed
- `SKILL.md`, the CLI and MCP constitution snippets (now v8 and v10) and `mcp/system-prompt.md` say that a `source_ref` never carries a secret and is support for a record, not a fetch order. If a cited source is gone, the agent says so, offers the operator three choices (supersede the fact, trust it anyway, search again) and keeps using the fact as unverified. It does not supersede the fact or save about the missing source until the operator chooses.
- `SKILL.md` and `mcp/system-prompt.md` give a right and a wrong `source_ref` example.
- Tests pin the rule's wording and snippet markers across every surface.

Installed constitution blocks are not rewritten: compare the block's version marker and replace it if you want the new rule.

## [1.2.15] - 2026-12-17

This release changes no API and, with `RERANK_MODEL_ID` unset or blank, no behaviour: `API_VERSION` stays 7. The embedder and reranker model names now live in one place.

### Added
- Optional `RERANK_MODEL_ID` (default `bge-reranker-v2-m3`; blank or whitespace-only uses the default; documented in `.env.example` and `OPERATE.md`). The encoder window probe sends it and matches the reranker's model list with it, and `intel-arc-b580.yaml` serves the reranker under it. Set the same value in the gateway `.env` and in the Docker Compose environment; if they differ, the probe cannot read the reranker's window while reranking still works. Gateway rerank requests send no model name, as before.

### Changed
- `shared-memory/scripts/encoder_models.py` holds the embedder id (`bge-m3`, a constant because changing the embedder requires re-embedding every stored vector) and the reranker default (`bge-reranker-v2-m3`). Embedding requests in the coordinator, the consolidation loop and the gateway proxy use the embedder constant; the window probe uses both.
- The token-to-character input clamp, written three times, is written once in `dream_telemetry.reserved_chars`.
- `encoder_window.py` loses an unused logger and a redundant `endswith` clause, imports `datetime` at the top, and uses one helper for the embed-or-rerank route check.
- New tests fail if either model name is typed again in the scripts, if the compose served names drift from `encoder_models.py`, or if the clamp stops using the coordinator's own settings.

Security dependencies were reviewed.

## [1.2.14] - 2026-12-17

This release changes no API and no behaviour: `API_VERSION` stays 7. It adds missing explanations to the encoder window module.

### Changed
- The docstrings and comments in `encoder_window.py`, which clamps inputs, probes encoder windows, and classifies rejected inputs, now explain what the probe reads, sends, and reports as true, false, or unknown. They also note that error-pattern order matters and that probing while the embedder loads reports false, a known open issue.

## [1.2.13] - 2026-12-16

`API_VERSION` stays 7. This release fixes defects in the ontology module and a one-time backfill script.

### Security
- Cited origins in folded summaries now leave out credentials from URLs, connection strings and key-value pairs, or leave out the origin when it is unclear where a credential ends. The stored `source_ref` is unchanged and other forms may still appear, so never put credentials in it.

### Fixed
- An empty `labels:` or `consolidation:` section in `ontology.yaml` now uses the defaults instead of stopping the gateway with an unclear error.
- A label in `ontology.yaml` with no value, or one that is not text, is now refused at start.
- A `MIN_ENTITY_NAME_LEN` that is not a whole number is refused with a message that names it; a blank one counts as unset.
- `backfill_project_of.py` no longer queues facts filed under `general_discussion`, which could only fail.

## [1.2.12] - 2026-12-16

This release changes no API and no behaviour: `API_VERSION` stays 7. It corrects comments in the ontology module and removes a matching quote in `coordinator.py`.

### Changed
- The comments in `ontology.py`, which defines the graph's labels and relations and checks entity names, now match the code. For example, they now state that saving facts runs the entity-name check and that the coordinator writes the grounding relations.

## [1.2.11] - 2026-12-16

`API_VERSION` stays 7. The gateway no longer fills in a value nobody gave when storing it would look like information.

### Changed
- `POST /memory/save` and `POST /memory/retrospective` return HTTP 400 when there is no token identity and no non-blank `agent_id`. Before, the record was stored as written by "unknown". The shipped clients always send `agent_id`; if you set `AGENT_ID` to an empty string, unset it.
- `metadata.source` on a save must be a non-blank string.
- A queued decision with no decider or no project is marked failed in the outbox instead of creating a person or project named "unknown". It shows in the outbox's `failed` count.
- A queued record with no source or fact kind leaves those graph properties unset instead of writing "coordinator" or "observation". Replaying such an old row also removes those filled-in values.

### Fixed
- A decision filed under `general_discussion` is now written to the graph, without a project node. Before, its graph write failed.
- An insight takes its project only from source records with a real project, ignores an old "unknown" project, and stores an empty project when no record has one. A new covering insight can now replace one stored as "unknown".
- `general_discussion` with surrounding spaces no longer counts as a project name in the graph.

## [1.2.10] - 2026-12-16

This release changes no API and no behaviour: `API_VERSION` stays 7. It corrects and shortens the comments in one gateway module and documents one `.env.example` setting.

### Changed
- The comments in `project_axis.py`, which reads, checks and writes a record's project, now say what the code does. They no longer call the SQL copy of the name-key rule a functional index (it fills a stored column that must be unique, through a trigger), or claim that reading a project in SQL and in Python skips the same values.
- The `PROJECT_CONFUSABLE_SIMILARITY` entry in `shared-memory/.env.example` now says what the value does, its similarity scale (0 to 1, not range-checked) and which file reads it.

## [1.2.9] - 2026-12-16

This release changes no API and no behaviour: `API_VERSION` stays 7. It corrects the comments in one gateway module.

### Changed
- The comments in `project_promotion.py`, which moves a record with no project onto a real one, now say what the code does. They no longer describe an operator repair caller that does not exist, or call the rule for a retrospective's project undecided. They say that only facts should be promoted, and that a project rename rewrites the name stored in the promotion ledger. The unused constant `METHOD_OPERATOR` is removed.

## [1.2.8] - 2026-12-16

This release does not change the API (`API_VERSION` stays 7). It removes a connection limit on chat requests that came from the HTTP library.

### Fixed
- The gateway no longer limits chat requests to 100 open connections. That limit was the HTTP library's default, shared across all backends, so a backend with a higher `max_inflight` could not reach it and extra requests waited with no log line. A backend's `max_inflight` is now its only limit, and a backend that declares none has no connection limit in the gateway.
- Time a request spent waiting for one of those connections no longer counts against a backend's `max_wait_s`.

### Notes
- Each open chat request uses two file descriptors. The shipped service starts through `uv run`, which raises the open-file limit; a gateway started another way under a low limit can run out of descriptors.
- A backend with no `max_inflight` now receives a burst of requests directly. If it cannot accept them all, the gateway may mark it unhealthy for a while.

## [1.2.7] - 2026-11-23

This release changes no API and no behaviour: `API_VERSION` stays 7. It adds one paragraph to the README.

### Changed
- The README section on databases now says that the one-time maintenance scripts wait without a limit (`backfill_promote_grounded.py` connects through asyncpg, which gives up after 60 seconds), that `backfill_domain_of.py` keeps its limits, how to bound a Postgres connect with `PGCONNECT_TIMEOUT=<seconds>` (inside the remote command over ssh), and that Ctrl-C does not stop a Postgres connect. This documents the change in 1.2.6.

### Security
- Security dependencies were reviewed; no pin moved. The detail is in `SECURITY.md`.

## [1.2.6] - 2026-11-23

This release changes no API: `API_VERSION` stays 7. It ships two clean-ups merged since 1.2.5, a change to how long the one-time scripts wait, and two dependency pin moves.

### Fixed
- The decision readiness query used a `CALL { WITH pid … }` subquery, which Neo4j 5.26 reports as deprecated, so every run of it by the gateway or the NREM daemon put a deprecation notice in the journal. The query now uses the scoped form `CALL (pid) { … }`. It returns the same rows; only the deprecation notice disappears.
- The gateway, REM and NREM journals carried tens of thousands of Neo4j "does not exist" notices a day, so a real warning was hard to find. They came from six names a healthy graph can lack: the properties `rem_invalid` and `rem_invalid_reason`, and the relationship types `CONSIDERED`, `REJECTED`, `UNDER_CONDITIONS` and `ALIASES`. A log filter in the three processes now drops those notices and nothing else. Every other notice still appears, including any deprecation notice and a "does not exist" notice for any other name, such as a misspelt one. No query result changes, and `/health` and `/memory/telemetry` are unchanged.

### Changed
- `backfill_project_of.py`, `normalize_projects.py`, `reconcile_project_edges.py` and `sync_project_registry.py` no longer give up on a Postgres connect after 5 seconds. To set a bound, put `PGCONNECT_TIMEOUT=<seconds>` in front of the command; each script's header says how. Ctrl-C does not stop a Postgres connect, so kill the process.
- `backfill_project_of.py`, `backfill_promote_grounded.py` and `reconcile_project_edges.py` no longer give up on the gateway version check after 10 seconds. Ctrl-C stops that wait; press it twice for `backfill_promote_grounded.py`. `backfill_domain_of.py` keeps both limits, because `update_framework.sh --domain-backfill` runs it unattended over ssh.
- Under `--apply`, `backfill_project_of.py` and `reconcile_project_edges.py` end their Postgres read transaction before asking the gateway for its version, so a gateway that never answers cannot hold read locks open.
- Comments and documents now say what the code does, with no behaviour change. In `shared-memory/.env.example` they say who reads each setting and from where, which lines have no effect when written in the framework `.env`, and that the backup values must be uncommented as bare values. The same kind of correction is made to comments in `hive_mind_proxy.py`, `coordinator.py` and `postflight.sh`, to `shared-memory/Documentation/server-setup.md` and `shared-memory/Documentation/postflight.md`, and to the wording pinned by `tests/test_server_setup_doc_matches_the_shipped_scripts.py`.

### Security
- `dnspython` 2.9.0 → 2.9.2 and `opentelemetry-api` 1.45.1 → 1.45.2 in `requirements.lock` and `requirements-mcp.lock`. No other pin moved. Security dependencies were reviewed; the detail is in `SECURITY.md`.

## [1.2.5] - 2026-11-19

This release changes no API: `API_VERSION` stays 7. It removes one key from the `/pool/status` response, described under Changed.

### Fixed
- The REM and NREM daemons ask `/pool/status` whether a backend is free. A reply whose `free_slots` is not a whole number of zero or more (`null`, a string, a float, a boolean or a negative number) used to be accepted, and a `null` beside an empty backend list read as "empty", so the daemons went ahead. Such a reply now reads as "unreachable", which also lets the daemons go ahead, but it is logged.
- A pool status that could not be read left no trace in the log, so a wrong token or a failing gateway went unnoticed. The helper now logs one warning with a fixed reason code (for example `http_401` or `timeout`) when the status first becomes unreadable, and one info line when it reads again. It never logs the URL, the headers or the error text.
- `/pool/status` used to probe each backend for a wedged inference server before it answered. With one wedged backend that took four seconds, longer than the daemons' three-second wait, so they read "unreachable" when the true answer was "busy". The route now probes nothing and answers in milliseconds.

### Changed
- The per-backend `suspect_wedged` key is gone from `/pool/status`. The same diagnostic is served at `/memory/telemetry` under `llm.suspect_wedged`. The telemetry contract lists the removal, and a monitor that read the old key must read the new place.

### Security
- Security dependencies were reviewed. No pin moved in this release.

## [1.2.4] - 2026-11-19

This release changes no API: `API_VERSION` stays 7, and it changes no behaviour.

### Changed
- The comments and docstrings of `pool_status.py` now say what the helper does. It asks the gateway whether the LLM pool has a free backend before a REM or NREM dream cycle, and it returns one of four words, documented in the module in the order the rules apply. An empty pool is not busy, and an unreachable gateway lets the daemons carry on.
- The `POOL_STATUS_URL` comment in `.env.example` now says the daemons' own LLM calls always go to `http://localhost:8888`, so this setting must name the same gateway.
- A new test starts a real HTTP server and checks every answer the helper returns, including a non-200 reply, a body that is not JSON, an anonymous reply and a refused connection.

### Security
- Security dependencies were reviewed. No pin moved in this release.

## [1.2.3] - 2026-11-19

This release changes no API: `API_VERSION` stays 7.

### Fixed
- A mistyped `NVTOP_TIMEOUT_SEC` or `GPU_BUSY_PERCENT` no longer makes the GPU-busy probe raise. Before, the exception reached the coordinator's health refresher, which marked the whole health snapshot stale on every cycle, so one typo in a telemetry setting made a healthy system read as stale. The probe now falls back to the default (5.0 seconds and 50 percent), warns once per setting, and keeps working.

### Changed
- The comments and docstrings of `gpu_load.py` now describe the probe as it is: a display signal for the monitor that nothing gates on, used only by the coordinator's health refresher and the hardware fingerprint. They state when the busy state reads `unknown` (the probe was unavailable before the call) and when it reads `idle` (including a probe that failed during the call). The `nvtop` block in `.env.example` was rewritten to match. No default, timeout or log message changed.

### Security
- Security dependencies were reviewed.

## [1.2.2] - 2026-11-19

This release changes no API: `API_VERSION` stays 7.

### Fixed
- `check_config.py` now reports an encoder keepalive setting as invalid and names the default the gateway will use when the operating system rejects the value (such as `ENCODER_TCP_KEEPALIVE_IDLE_S=1000000000000`). Before, it called that value valid while the gateway fell back to its default and logged a warning.
- `check_config.py` now also says when the platform has no socket option for a keepalive setting, because the gateway leaves that option out whatever the value.

### Changed
- The test of which keepalive values the platform accepts moved into a new module, `shared-memory/scripts/keepalive_probe.py`, that the gateway and `check_config.py` both use. The gateway's behaviour is unchanged.

### Security
- Security dependencies were reviewed. No pin moved in this release.

## [1.2.1] - 2026-11-19

This release closes three gaps left open by 1.2.0 and changes no API: `API_VERSION` stays 7.

### Fixed
- A call to the raw `/v1/embeddings` or `/v1/reranking` route now ends on the gateway side when its caller hangs up, whether that happens before the encoder answers or while the response is being read. The gateway stops waiting or reading and closes its connection to the encoder. If the caller leaves before the encoder answers, the gateway ends the request with HTTP 499. Whether the encoder stops its own work depends on its server and build: measured, one llama.cpp embedder build and the vLLM embedder stopped, while one older llama.cpp embedder build and every reranker measured finished the abandoned call.
- Raw passthrough calls are now counted in the embedder and reranker `outstanding_count` and `oldest_outstanding_age_s` on `/health`, next to the calls the coordinator makes. No key was added, so the monitor needs no change; the two figures now cover every call waiting on that encoder.
- The CLI skill and the MCP server now send `wait_s` when they save a retrospective, as they already do for other saves. A late embedder now gives the 503 `embed_deadline_exceeded` instead of making the caller wait out a fixed 60 seconds. The client timeout is `wait_s` plus 15 seconds, at least 45 seconds, where it was a fixed 60 seconds.
- An encoder keepalive setting that the operating system rejects, for example `ENCODER_TCP_KEEPALIVE_IDLE_S=1000000000000`, now falls back to its default and logs one warning. Before, the gateway failed when it opened a connection to the encoder.

### Changed
- The gateway's client-disconnect count now also includes encoder callers who leave before the response headers arrive.

### Security
- Security dependencies were reviewed. No pin moved in this release.

## [1.2.0] - 2026-11-19

This release raises `API_VERSION` from 6 to 7, so the minor version rises with it. Update every client to 1.2.0: an older client works but sends no deadline, so its calls wait without a limit.

### Changed
- The caller now decides how long an embed or rerank call may take. The clients send `wait_s` on a save and `encoder_wait_s` on a search (the save wait minus 15 seconds), and the gateway cancels the one encoder call when that deadline passes or the client disconnects (HTTP 499). A late reranker returns the vector order with `ranked: false`. A late embedder on a search falls back to keyword search. A late embedder on a save returns 503 with reason `embed_deadline_exceeded` and writes nothing. A plain HTTP caller that sends no deadline is served without a limit.
- The gateway no longer chooses a timeout for any embed or rerank call: the timeouts that were derived from payload size are gone from the coordinator, the consolidation daemon, the capability probe and the encoder-window probe.
- Encoder connections now carry TCP keepalive, so a half-open connection to a remote encoder is detected. The defaults (idle 60 s, interval 15 s, 4 probes, about two minutes to detect a dead peer) are unmeasured and can be changed with `ENCODER_TCP_KEEPALIVE_IDLE_S`, `ENCODER_TCP_KEEPALIVE_INTERVAL_S` and `ENCODER_TCP_KEEPALIVE_COUNT`.
- The postflight A9 check waits `A9_WAIT_S` seconds (default 60) for the first capability reading. This bounds only how long the script waits; no encoder call is cut.

### Added
- `/health` shows, for the embedder and the reranker, `outstanding_count`, `oldest_outstanding_age_s`, `last_completed_at` and `last_deadline_cancelled_at`, so a hung encoder call is visible by its age. The age never changes the health state.
- `/health` adds `backend_capability.<encoder>.probe_outstanding_age_s` to report how long an in-flight capability probe has been waiting. When a capability probe has waited longer than the probe interval, `projection_stale` reads true.
- The `embed_deadline_exceeded` refusal is documented in `SKILL.md`.

### Security
- Security dependencies were reviewed. No pin moved in this release.

### Removed
- `embed_ceiling`, `rerank_ceiling` and the settings `EMBED_MIN_TOK_S`, `EMBED_SAFETY_FACTOR`, `EMBED_TIMEOUT_FLOOR_S`, `RERANK_MIN_CHARS_S`, `RERANK_SAFETY_FACTOR`, `RERANK_TIMEOUT_FLOOR_S` and `ENCODER_LATENCY_WARN_MS` are removed. If a deployment still sets them, the gateway ignores them.
- The capability status `too_slow`, the `/health` keys `backend_capability.*.ceiling_s`, `backend_capability.*.serves_full_payload` and `encoders.limit_ms`, and the `encoder_*_projected_ms` warning are removed. A slow encoder now reads `ok`, and its measured `projected_full_payload_s` stays. The three keys are retired in the telemetry contract with `removed_in` 1.2.0. This changes what the monitor receives.

## [1.1.7] - 2026-11-16

### Changed
- Comments and docstrings in `shared-memory/scripts/dream_telemetry.py`: the module docstring now names everything the file does (call telemetry, per-call REM timing, grounding record, and the embed and rerank timeout ceilings callers apply), every record id carries a short statement of what it says, and the grounding docstring drops the history of the gate change. No code changed.

## [1.1.6] - 2026-11-16

### Changed
- The `LLM_BACKENDS_JSON` comment in `shared-memory/.env.example` now states the order in which the gateway tries backends: only backends whose context room covers the prompt estimate qualify, they are tried by priority ascending, then `n_ctx` ascending, self-hosted first, in-flight count and cache affinity, a failed backend hands the walk to the next one, and every new query starts at the lowest tier. The example shows a self-hosted tier 1 and a hosted tier 2. Only comments changed, so behaviour is unchanged.

## [1.1.5] - 2026-11-16

### Changed
- Docstrings in `shared-memory/scripts/telemetry_instruments.py`: the `Counter` docstring now says the credential counters gave it its count-and-timestamp pairing, and the private `_r` helper has a docstring. Only docstrings changed, so behaviour is unchanged.

## [1.1.4] - 2026-11-15

### Removed
- The `LLM_AFFINITY_MAX_INFLIGHT` setting and its `config.llm_affinity.max_inflight` health key. Nothing read the setting for routing; it was copied to telemetry only. Removed from `hive_mind_proxy.py`, the telemetry contract, `Documentation/telemetry-contract.md` and `.env.example`. A deployment that still sets the variable has it ignored.

## [1.1.3] - 2026-11-13

A saved record's citations now live in Postgres, not in the graph, so the graph holds only relations an operator declared or the framework derives. On every save the gateway stores the records the text cites as `metadata.references`, using one fixed rule: `fact:N`, `decision:N` or `retrospective:N`, checked against the whole corpus, without the record's own id. A client cannot set the list, a reader never sees a cited record it cannot read, and keyword search does not match it. The `REFERENCES` relationship leaves the ontology, and its writer and `resolve_references.py` are removed. Each install upgrades by running the new `backfill_references.py` once, as `OPERATE.md` describes. It first records every value it will change in an owner-only file it can resume from, then fills the list on existing records and removes legacy `REFERENCES` edges and undeclared decision-to-decision `INFORMED_BY` edges written from text. Until it runs, leftover `REFERENCES` edges count as non-compliant in telemetry's `compliance` section, search still skips them, and `cleanup_foreign_schema.py` keeps them. The removed `INFORMED_BY` edges can split insight groups at the next consolidation. The gateway, the ontology files, the citation resolver, the cleanup script, `.env.example`, the skill, the MCP system prompt, the schema and operator documents, the version pins, the telemetry contract and the tests change, `API_VERSION` stays 6, and security dependencies were reviewed.

## [1.1.2] - 2026-11-09

Fact and retrospective nodes in the graph now hold only their summary, not a copy of the record's text. The REM daemon writes that summary for every live fact and retrospective, with a prompt per record kind, and keeps it only when it is shorter than the record. Until then, every read surface shows the record as a pointer to its full text in Postgres. Decision nodes keep their title and rationale, and a decision joins an insight only once its facts and retrospectives are processed. Existing summaries are rewritten once in the background while consolidation keeps running, and `REM_SUMMARY_THRESHOLD` is removed. `migrate_retro_edges.py` is removed too, so an install with unconverted legacy retrospectives must run it from 1.1.1 before upgrading. The gateway, both daemons and their gate and backlog helpers, the backfill scripts, the CLI, the MCP connector and system prompt, `.env.example`, the skill, usage, setup, schema and telemetry documents, the changelog and the tests change, and telemetry gains four keys under `API_VERSION` 6. This release cannot be rolled back to 1.1.1, and security dependencies were reviewed.

## [1.1.1] - 2026-11-05

The skill now tells an agent what a search returns and when it has what it needs. This is a documentation change to SKILL.md, USAGE.md and the MCP search tool's description. The code and the API are unchanged (`API_VERSION` stays 6).

- **When to stop.** Read each hit's `content` and each neighbour's `text` first, and stop when they already answer. A `pointer` entry has no text, so it must be expanded before its relevance can be judged. Whether to expand a summary is the reader's call. Lifecycle marks (`stale_sources`, `retired_summaries`, `retired_grounds`) are still checked before relying on anything.
- **When the answer is not there.** Near-zero `score_normalized` on a ranked, unfiltered search means nothing relevant came back. For a question inside the store's subject the score ranks topic, not answerability, so it cannot prove absence: the agent rephrases once, drops any filter once, and only then answers "not found", naming the searches it ran. No score threshold is given, because none has been measured to hold across stores.
- **Thematic hits.** An `insight_summary` or `community_summary` hit answers questions about a pattern or principle. For a specific fact, the agent opens the refs in its `graph_context`, or runs `lineage` with the hit's own ref (`summary:N` or `insight:N`).
- **Both doors alike.** The MCP tool `hybrid_search_and_rerank` carries the same rules in MCP terms.
- **Hooks and length.** The skill description names when to use the skill and when not to. SKILL.md is shorter than before (18,057 → 17,953 characters), and detail moved to USAGE.md. USAGE.md now says that keyword-fallback rows carry `score` 0.0 and `score_normalized` 0.5.
- **How it was made.** agy Gemini 4 Argon refined the text over seven iterations of one fixed prompt. Each iteration was scored by cold Claude Haiku agents answering six fixed questions through a read-only client on the testbed. Codex Sol 6.1 and an Opus 5.5 agent reviewed the brief and two rounds of the diff. The retrieval ceiling was measured first, so the text was not tuned to questions retrieval cannot serve.

### Dependency sweep, 2026-11-05

No pin moved. OSV over the 100 pinned (package, version) pairs: 0 with advisories.

## [1.1.0] - 2026-11-05

Every read surface now tells the model what it is reading. A search result's graph neighbours, a lineage reply and the nodes of a graph query used to show a 120-character snippet cut from whatever the graph node held, so a model could not tell whether it had the whole record. From 1.1.0 every record entry is looked up in Postgres on each call and carries its whole text and says what that text is.

**`API_VERSION` 5 → 6: a breaking read contract.** This is why the release raises the minor version. A client or monitor built for API 5 reads the gateway as incompatible until it updates.

- **The record entry.** `text` is never cut. `text_is` says what it is: `summary` is a whole shorter summary (REM's, or a decision's rationale, which is not the whole decision); `full_record` is the whole record; `pointer` has no text, and the model must expand it. `full_record` is `{ref, chars, read_with}`. On the CLI `read_with` is `search --ref <ref>`; on the MCP door it is the `hybrid_search_and_rerank(refs=[...])` call.
- **Relations are triples** `{relation: {from, relation, to, props}, record}`, in the stored edge direction. A `null` end is a record this caller cannot read. Search expansion no longer follows `REFERENCES` edges; lineage and graph queries still show them.
- **Superseded and reversed records never appear in search.** Search by ref, lineage and graph queries return them marked `obsolete`, with `superseded_by` when the successor is readable; a reversed decision points to its reversing retrospective.
- **Two marks computed on read, never stored.** A decision hit lists its superseded grounding facts in `retired_grounds`, one relation per item. A retrospective that a later one on the same decision replaced carries `latest_verdict`. `lifecycle` names the latest readable verdict.
- **Visibility everywhere.** No reply names or quotes a record the caller cannot read: entries, relation ends, successors, marks, lifecycle, supersession acknowledgements, stale sources, retired summaries, hit metadata id lists and stored cypher queries. Lineage checks visibility before it reveals a record's type. A private retrospective's text no longer reaches another agent's decision hit through `lifecycle`, a leak fixed by this release.
- **`/memory/graph`** resolves every record node in paths, maps and lists, and no longer cuts at a distinct-node count; the row cap stays. An unreadable node is reduced to its label. Stored `content`, `rem_summary`, `rationale` and `notes` leave hydrated nodes; decision titles stay. A graph query can now return much more text; no cap was added.
- **Removed keys:** `snippet`, `content_truncated`, `content_chars`, `rel_type`/`direction`, `rel`/`dir`, `adr_props`. SKILL.md, USAGE.md, the MCP docstrings, the system prompt and the constitution snippets describe only the new keys. Snippet markers: CLI v7, MCP v9, so each install re-splices its constitution block.
- **Proof on real stores.** Every changed SQL and Cypher query ran against throwaway Postgres 17.11 and Neo4j 5.26.32. Visibility was checked both ways through the real CLI and MCP doors, and six mutations were each caught. None of it touched an installed system.
- **Monitor:** it must update for API 6 before it reads this gateway as compatible.

### Dependency sweep, 2026-11-05

No pin moved. OSV over the 100 pinned (package, version) pairs: 0 with advisories. pip-audit over `requirements.lock`, `requirements-gateway.lock` and `requirements-mcp.lock`: no known vulnerabilities. Images: `neo4j:5.26.32-community` is past every published 5.26 fix; `pgvector/pgvector:0.8.7-pg17` ships PostgreSQL 17.11, past the 2026-05 security release.

## [1.0.46] - 2026-11-03

NREM now folds only what REM has processed. Until now a fold could take a record REM had not reached yet; that never happened in practice only because REM was always ahead. It is now a rule, and a fold that has to wait says why.

- **Thematic seed.** A grounding fact counts toward a (project, domain) group only once REM has processed it. A superseded fact never needs REM and is still left out of the seed, as before.
- **Insight readiness, checked twice per cycle.** An insight is folded only when every non-superseded record its prompt carries is REM-processed. The check runs once before the refolds and once after the walk, in today's order; check 1 runs even when there is nothing to refold. A failed check stops every later fold that cycle. A set that waits is logged once per cycle with the ids that block it, and is folded on a later sweep once REM has reached them. There is no timer and no cap.
- **Superseded and pass-through records never hold a fold back.** Supersession is read from the graph's own flag, as the walk already does. More than one graph node for one record id holds that id back with an ERROR; none exists today.
- **The reversal context is read once per distinct set** and passed into the fold, so a reversing retrospective is checked like every other carried record.
- **REM can no longer leave a node it marked invalid unprocessed.** The two paths that reset `rem_processed` skip invalid nodes, and `rem_daemon` on `/health` reports `degraded invalid_nodes:N` when any exist.
- **Telemetry (additive, `API_VERSION` stays 5).** `consolidation.insight.rem_pending_clusters` (int or null) counts the sets the latest finished insight cycle held back; `consolidation.insight.rem_pending_incomplete` (bool or null) is true when that cycle stopped before checking every set, so the count is a lower bound. Both are null when the first readiness check could not be read. The notes on `nrem.fact_cycles`, `nrem.decision_cycles` and `consolidation.*.eligible_clusters` now say they count REM-processed seeds only; `nrem.decision_cycles` does not run the readiness check, so it can count a set that is waiting. **Monitor:** show null as "readiness not read", and a count with the flag true as "at least N".

### Dependency sweep, 2026-11-03

No pin moved. OSV over the 100 pinned (package, version) pairs in the locks and the connector block: 0 with advisories. pip-audit over `requirements.lock`, `requirements-gateway.lock` and `requirements-mcp.lock`: no known vulnerabilities.

## [1.0.45] - 2026-11-03

A backup no longer waits for an LLM call, and its manifest says truthfully whether the daemons were fenced for the whole dump. `API_VERSION` is 5: the telemetry contract drops keys, so the monitor must be updated first.

- **The daemons release the backup lock during a chat call.** REM and NREM give up the shared advisory lock just before each chat request and take it back, blocking, before any further store read or write. A reply that arrives during a dump waits for the dump to end. If the lock's connection died during the call, the daemon reconnects; if that fails it writes nothing and withholds the item in memory with no paid row. One lock holder per cycle owns the connection, so later helpers use the replacement. REM's recovery write for failed writes now runs under the lock. Chat wall time no longer includes the wait for a dump.
- **Fence truth in `backup.sh`.** The script reads `lock_held` and a fence identity from `/admin/outbox` after the drain and after the dumps, and re-arms the dead-man timer before dumping. The manifest's `quiesce_mode` is `full` only when the same fence held throughout; `lost_during_dump` when it lapsed, was replaced or the re-arm was a new quiesce; `fence_unknown` when a reading failed. `--verify` prints the mode on the false branch. With `BACKUP_QUIESCE_REQUIRED=1` a failed set is not promoted, and only the newest failed pair is kept, as `sm-backup-failed-latest.*`. A failed resume no longer skips the clean-up of the token files. `/admin/outbox` and `/admin/backup` return `quiesce_generation`, a per-process token and an acquisition count.
- **One logged backend check per backup.** At the start of a quiesce, each self-hosted backend with a request in flight is read once: `/slots` (llama.cpp) or `/metrics` (vLLM), and the log line `quiesce-backend-check` records the signal, the derived counts and the time to answer. Nothing is ended, no prompt text is logged, a paid backend is not contacted, and an idle backup logs `no_request_in_flight`. A busy real llama-server answered in 0.037 s.
- **Optional `max_wait_s` per backend** in `LLM_BACKENDS_JSON`, in seconds from sending the request to the complete reply. Absent means no limit, the default. On expiry the call is backlogged as `connection_lost` and does not move to the next backend; `llm.pool.*.max_wait_expired` and its timestamp count it. It is unmeasured and meant for paid backends; a long local generation should not carry one. An invalid value stops the gateway (exit 78), and `check_config` and `migrate_env` refuse the same values.
- **Removed:** the `weight` field (ignored with one warning if a config still has it, never refused; `install_llm_backends.sh` no longer asks for it), and the always-zero `rem.failing`, `rem.max_attempts`, `neo4j.rem_failing`, `neo4j.rem_max_attempts`. `llm.pool.*.weight` and `config.llm_backends[].weight` are dropped from both endpoints.
- **`API_VERSION` 5.** A client still on 4 reads incompatible in `doctor` (exit 1); search and writes keep working and the gateway logs the skew. Update every client in one pass. The skill text now says pausing writes is an instruction to the agent, not a guard.
- **A fold set is bought at most once per cycle** across the refold and fresh paths.
- **Restore warns** with the PID and the stop command when this install's gateway or daemons are running. It does not refuse.

### Dependency sweep, 2026-11-03

fastmcp moves to 4.1.2 in `mcp/vector-skill.py`, `requirements-mcp.txt` and `requirements-mcp.lock`, and to 3.4.10 in `requirements.txt` and `requirements.lock`, for GHSA-7xgj-8392-5q4r and GHSA-vqqp-x5qm-5qp4; both fixes passed the 14-day floor today. openapi-pydantic follows to 0.6.0 in `requirements-mcp.lock`. The scan of 100 pinned pairs finds no advisory. `requirements-gateway.lock` is unchanged.

## [1.0.44] - 2026-11-02

A dream request now goes to the cheapest backend that can hold it, moves up only on fixed signals, is tried once per backend, and never stores a cut-off reply. A paid reply that cannot be used ends in a row instead of being bought again.

- **Routing.** Order is priority, then `n_ctx`, then self-hosted, then least in flight, then cache affinity. The gateway sets `max_tokens` per try: the smaller of `max_output_tokens` and `n_ctx × 0.9` minus the prompt estimate. A backend qualifies only if that room is at least the estimate. Moves go forward only: a context refusal to a larger `n_ctx`, a cut-off to more room, and 429, 502, 504, a paid 503 or a refused connection to the next backend when `LLM_MOVE_ON_DOWN` is true (the default). A busy backend gives way to a free self-hosted backend at the same priority, otherwise it waits. The default `LLM_CHARS_PER_TOKEN_RATIO` is now 2.7, the lowest measured.
- **New table `llm_backlog` (migration 045).** Run `apply.py` before restarting. If the table is missing or unreadable the gateway stays up, both daemons stay stopped, and `/health` says `llm_backlog unreadable`; they start when the table appears. Each reason waits for its own change: `no_context` for a larger context, `cut_off` for a larger reply cap, `loop` and `unparseable` for a changed pool, `connection_lost` and `write_failed` for a gateway restart. `shared-memory/ops/README.md` shows how to release rows by hand.
- **Free faults queue.** A 4xx with no usage other than a context refusal, a 3xx with no usage, and a 2xx declared `text/html` log an error, write no row, and come back next cycle. After such a 4xx on a REM batch, its facts go alone from the next cycle.
- **No timers on the LLM path.** The daemons' chat timeout, the capacity wait deadline and waiter cap, and the 5-second connect limit are gone. A backend that accepts and never answers stalls its daemon. It also holds the backup lock, which stops backups and thematic folds until the backend answers or the daemon restarts; busy signals in the next release address this. Each wait logs one line.
- **Settings removed:** `REM_MAX_TOKENS_SOLO`, `REM_MAX_TOKENS_PER_FACT`, `REM_MAX_TOKENS_PER_SUMMARY`, `NREM_MAX_TOKENS_INSIGHT`, `REM_TRUNCATION_RETRY_FACTOR`, `NREM_TRUNCATION_RETRY_FACTOR`, `FIT_DEFAULT_OUTPUT_TOKENS`, `LLM_CEILING_FLOOR`, `LLM_MIN_TOK_S`, `REM_MAX_ATTEMPTS`, `NREM_FOLD_FAIL_CAP`, `NREM_FOLD_FAIL_WINDOW`, `LLM_MAX_INFLIGHT_WAIT_S`, `LLM_MAX_CAPACITY_WAITERS`.
- **Monitor contract.** `rem.dead_lettered`, `neo4j.rem_dead_lettered`, `rem.failing`, `rem.max_attempts`, `dead_lettered_clusters` and `dependencies.rem_daemon.reason` change meaning; see `MEANING_CHANGES`. Shapes do not change.
- **Security.** Provider error labels are redacted before they are cut, on the LLM and encoder paths. Retained usage keeps only numbers, and a reply's `model` is redacted.

### Dependency sweep, 2026-11-02

joserfc moves to 1.7.6 in `requirements.lock` and `requirements-mcp.lock` for GHSA-9pg5-8c7x-5hfx and GHSA-jpxq-7h8p-2q76; the fix passed the 14-day floor. Not moved: fastmcp GHSA-7xgj-8392-5q4r and GHSA-vqqp-x5qm-5qp4 in `requirements.lock` and the MCP connector, whose fixes are 13 days old. None is in `requirements-gateway.lock`, which is clean.



A second clean-up pass on the files 1.0.42 touched. No behaviour changes: requests, statuses and messages are as in 1.0.42, proved by the same end-to-end run.

- **Simplified.** The encoder key helpers built several times in 1.0.42 are now one each, and the provider and encoder forwards share one route refusal.
- **Comments.** `secure_env.py`, `encoder_window.py`, `rerank_shim.py`, `telemetry_contract.py`, `.env.example` and the encoder sections of the gateway and coordinator lose review-round labels and repetition. Prohibitions and their reasons stay. `.env.example` comments no longer claim a range check on `PROJECT_CONFUSABLE_SIMILARITY`.

### Dependency sweep, 2026-11-01

No pin moved, and the advisories are those listed in 1.0.42.

## [1.0.42] - 2026-11-01

An embedder and a reranker can now take an API key, for encoders on another machine. With no key configured, requests and statuses are unchanged. `API_VERSION` stays 4.

### Added

- `EMBEDDER_API_KEY` and `RERANKER_API_KEY`, resolved like a cloud LLM key: the value, a `*_FILE` pointer, or `$CREDENTIALS_DIRECTORY`. Read at start, so restart after changing one. Each goes only to its own encoder, on framework routes. `rerank_shim.py` forwards the header it receives and accepts an https `SHIM_VLLM_URL`.
- A key the encoder refuses shows `auth_failed`: the embedder is `down` (HTTP 503 on `/health`), the reranker `degraded` (HTTP 200). The gateway keeps running. A missing or empty key file is logged and the request goes without a key, so the encoder's answer decides.
- `ENCODER_PLAINTEXT_OK`, default true. Plain HTTP is allowed, and an encrypted tunnel (SSH or Tailscale) is expected, the same way a remote client reaches the gateway. A key on plain HTTP is readable on the path. Set false, the key is withheld from a public plain-HTTP address.
- `/health` config gains `embedder_key_configured` and `reranker_key_configured`, which the monitor can see. They are booleans, never the value.

### Changed

- With a key attached, a query string on an encoder route is refused with 403, as for credentialed LLM backends.
- An embed that fails past its fixed retries now logs an ERROR line, for every cause. The retries are unchanged.

### Dependency sweep, 2026-11-01

No pin moved. Not moved, as in 1.0.41: joserfc GHSA-9pg5-8c7x-5hfx (the fix is under the 14-day floor) and GHSA-jpxq-7h8p-2q76 in `requirements.lock`; fastmcp GHSA-7xgj-8392-5q4r and GHSA-vqqp-x5qm-5qp4 in `requirements.lock` and the MCP connector. None is in `requirements-gateway.lock`.

## [1.0.41] - 2026-11-01

Reasoning backends are declared in one place and the gateway serves the framework only. `API_VERSION` stays 4. Read "Before you update" first: an update stops if a declaration is incomplete, and the gateway no longer answers outside clients on the chat route.

### Before you update

- Every entry in `LLM_BACKENDS_JSON` now needs `url`, `n_ctx` and `max_output_tokens`. The update stops before any schema step and names the field if one is missing. Use the provider's published limit, or for a self-hosted server its context size. Query the URL; if it does not say, ask the operator. Never guess.
- The script that runs this first update is the previous one, whose message recommends `--skip-env-migration`. Do not follow it: the gateway would refuse the file and exit 78.
- That previous script does not install the new restart guard either. Add `RestartPreventExitStatus=78` by hand, as `OPERATE.md` shows. Without it, a refused file restarts in a loop.

### Changed

- A declared backend serves both daemons. Declaring means trusting. `roles` and `private_ok` are ignored with a deprecation warning, and later versions will not accept them. A backend that served nothing for lack of `private_ok` now receives corpus text; `migrate_env.py --apply` lists every off-host backend at each update so you can remove one you do not trust.
- `LLM_BACKENDS` and `LLM_DEFAULT_TARGET` are no longer read. With no declaration, memory keeps working, including Tier 3, and `/health` is degraded with `no_backend_declared`. NREM's folds and lineage pass no longer wait on an empty pool.
- A defined backend with bad fields stops the gateway with exit 78. A backend whose key is missing is excluded and named in `llm_backends_excluded` on `/health` and `/memory/telemetry`.
- The catch-all forward is gone. `POST /v1/chat/completions` admits spawned daemons, plus names in `LLM_FRAMEWORK_AGENT_NAMES` when `AGENT_TOKENS` is set. Anyone else gets 403 `framework_only`, and an encoded path or a query string is refused before any credential. Other unknown paths are 404 after auth. Call your model directly for chat. `LLM_STEER_EXTRA_AGENT_NAMES` is renamed; the old name warns for one release.
- Daemon tokens are always minted, auth off included, so daemons keep working with no configuration.
- Postflight A8 now reports the last daemon chat instead of posting a completion, and it no longer decides the exit code. Exit 0 no longer means a completion was posted.
- `install_llm_backends.sh` asks the backend for its context size, stays loud when the backend does not say, and no longer asks for roles.
- `migrate_env.py` no longer rewrites `.env`. It validates what the gateway will read, and `check_config.py` uses the same picture.
- `shared-memory/.env.example` went from about 70 KB to about 30 KB. Defaults did not change.

### Telemetry

Monitor contract change. Removed: `llm.routing.routed_role_*`, `config.llm_backends[].roles` and `.private_ok`, `/pool/status` `serves_all` and `counts_free_slot`, refusal keys `role` and `declaration`. Added: `llm_backends_excluded`, `llm.backends_excluded`, `priority`, `llm.pool.*.last_call` with `ts`, `status` and `origin`.

### Dependency sweep, 2026-11-01

No pin moved. Not moved: joserfc GHSA-9pg5-8c7x-5hfx (moderate, published 2026-10-30; the fix is under the 14-day floor) and GHSA-jpxq-7h8p-2q76 in `requirements.lock`; fastmcp GHSA-7xgj-8392-5q4r and GHSA-vqqp-x5qm-5qp4 in `requirements.lock` and the MCP connector. None is in `requirements-gateway.lock`.

## [1.0.40] - 2026-10-31

Fix round, batch I: when a save names an unknown section, the suggestions now also come from words in section descriptions. `API_VERSION` stays 4. Restart the gateway. Update the skills for the version pins.

### Fixed
- **Section suggestions match description words.** The description half of the `domain_unknown` proposal query compared one typed word with a whole sentence using `similarity()`, which never reached its floor, so it had never fired. It now uses `strict_word_similarity` at its own floor of 0.40 (`DOMAIN_DESCRIPTION_PROPOSAL_SIMILARITY`, a constant); the name half keeps 0.25. A section's better score ranks first, and on equal scores a name match comes before a description match, so a typed name is not pushed out of the list by sections that merely mention it.
- **Documentation of reasoning-request sizing.** `.env.example`: a truncated REM batch is not retried; `REM_TRUNCATION_RETRY_FACTOR` applies to an honest solo retry; the insight paragraph no longer describes the retired cumulative prompt and preservation gate, and says that 8192 has no measured basis and can both truncate a large cluster and be refused by the fit check on a small context. `.env.example` and `ops/README.md`: the fit estimate divides the body's UTF-8 bytes, not characters. `Documentation/server-setup.md` lists `request_sizing.py`; `Documentation/schema.md` names `strict_word_similarity()` as a reason `pg_trgm` stays.
- **Monitor:** none. No telemetry key, type or `/health` field changed.

### Security
- Dependency scan: no new advisory on an exercised path. `fastmcp` stays the recorded residual: its fixed release is under the 14-day floor until 2026-11-03.

## [1.0.39] - 2026-10-30

Fix round, batch H: one module, `request_sizing.py`, now decides how large every reasoning request is. No behaviour change. `API_VERSION` stays 4. Restart the gateway. Update the skills for the version.

### Changed
- **`shared-memory/scripts/request_sizing.py` is the one place that sizes a reasoning request** (the operator's 2026-10-23 instruction; the next step, backend-aware sizing, is fact:2983). It owns the REM solo bound, its retry rule (an honest truncation widens once by `REM_TRUNCATION_RETRY_FACTOR`; a repetition loop retries at the same bound), the REM batch budget, the NREM insight bounds and the cut on each judgement body before the insight prompt, and the gateway's fit estimate (request bytes ÷ `LLM_CHARS_PER_TOKEN_RATIO`, the caller's `max_tokens` or `FIT_DEFAULT_OUTPUT_TOKENS`, `n_ctx × (1 − FIT_MARGIN)`). `rem_loop.py`, `consolidation_loop.py` and `hive_mind_proxy.py` call it instead of keeping their own copies. Every variable keeps its name, default and parse, and every value is the same. Each process still refuses to start on a malformed value it reads, and only on those (the gateway on the fit values, REM on its bounds, NREM on its own). Prompt text that is still sent whole (full record text, decision titles, the previous insight, reversal lines) is listed in the module as the next thing to bring there.
- **Monitor:** none. No telemetry key, type or `/health` field changed, and log lines keep their wording.

### Removed
- `NREM_MAX_TOKENS_SUMMARY`. It was never read (the thematic fold makes no LLM call), so an install that set it is unaffected. Removed from `consolidation_loop.py` and `.env.example`.

### Fixed
- The hidden-credential note (v1.0.38) pointed at `/health` `dependencies.llm_pool` for the fleet the gateway serves; that field is only a state and a reason. It now points at the authenticated `/memory/telemetry` `config.llm_backends`, where `has_credential` per backend lives since 0.9.90.
- Docs for the v1.0.38 change (register fact:3324): `.env.example` says `update_framework.sh` reads `GATEWAY_UNIT`, `GATEWAY_URL` and `GATEWAY_RESTART_CMD` from the shell, not from that file; `shared-memory/ops/README.md` says when the note appears, that `migrate_env.py` prints it too, and how Phase B sees a backend whose token comes through `LoadCredential=`.
- The [1.0.38] entry said that if busctl is missing or fails, the note never appears. Not quite: a secret `Environment=` value on the unit can still produce it, and a property older systemd lacks counts as empty rather than failing the query.

## [1.0.38] - 2026-10-30

Fix round, batch G2: the update checks now ask systemd which credentials the gateway's unit holds, and they name a hidden credential as the cause only when it is the one the fleet needs. This release also carries the 2026-10-30 dependency sweep and the B580 reranker setting. `API_VERSION` stays 4. Restart the gateway. Update the skills for the version.

### Fixed
- **`migrate_env.py` could hide a real missing token behind its note** (register fact:3280). v1.0.37 decided whether the gateway's unit supplies a credential by reading `systemctl show -p LoadCredential`. On systemd 257 and 259 that prints `[unprintable]` even when the unit declares none, measured on three hosts. So the detector was always true: whenever the captured image had a fallback reason, including a token that really was missing, the fallback reason was replaced by a sentence saying the running gateway was unaffected. Both checks now ask systemd over D-Bus (`busctl --user --json=short get-property`, one call per property: LoadCredential, LoadCredentialEncrypted, SetCredential, SetCredentialEncrypted, ImportCredential, ImportCredentialEx), on the unit's canonical name as `systemctl show -p Id` reports it. That returns the credential ids of the LOADED unit, after drop-ins and resets. A property older systemd does not have (ImportCredentialEx arrived in 257) counts as empty. The ids stay in memory: no id, path or credential byte is printed or logged. If busctl is missing or fails, the answer counts as "no credential", which gives the old report, never the note.
- **The note fires only when it is true.** The loader subprocess now reports which `token_env` names it could not resolve (names only, after reading `.env`, `<NAME>_FILE` and the unit's environment exactly as the gateway's loader does). The note appears only when one of those names is supplied by the unit: its lowercased form is a credential id (the name `secure_env` reads from `$CREDENTIALS_DIRECTORY`, including an ImportCredentialEx rename), or it is a secret `Environment=` key the check withheld. A unit that loads, for example, only `pg_password` no longer explains away a missing provider key. The note now FOLLOWS the fallback reason instead of replacing it. It names the variable, says the check cannot see it, and points to the full `/health` (`dependencies.llm_pool`) for the fleet the gateway really serves. On the update's apply path the report uses the pre-image captured before the pull; a pre-image from v1.0.37 or older lacks the new field, so the first update to this version shows no note there (check_config, which runs after the restart, does).
- **`check_config.py` gives the same answer** (register fact:3279). During an update on a host whose unit supplies the provider token through `LoadCredential=`, it printed the gateway's "LLM_BACKENDS_JSON produced no usable backend" ERROR log line, and its `⚠ DECLARED FLEET NOT USABLE` line had no explanation. The gateway's log line is now dropped while check_config imports the gateway's loader; the DECLARED FLEET line, unchanged, still carries the same reason. When the unit supplies the missing `token_env`, the same note follows that line. The per-backend `token_env … did not resolve` warning stays.
- `tests/test_deployer_file_secrets.py`: the fstat fake in `test_s_isreg_guard_isolated_via_mocked_fstat` is now a full `os.stat_result` with only `st_mode` changed (register fact:3315). On Python 3.14.8 pytest's capture teardown read `st_size` through the patched `os.fstat` and the test errored outside the guard it tests.
- `update_framework.sh` exports `GATEWAY_UNIT`, so `migrate_env.py` and `check_config.py` query the same unit the update restarts. Before, a custom unit name reached only the restart command.

### Changed
- **Arc B580 encoders: the reranker ships at `--gpu-memory-utilization 0.3`** (was 0.6; the embedder was already 0.3) in `shared-memory/ops/intel-arc-b580.yaml`. For a pooling model the flag does not set how much VRAM the engine holds; it sets vLLM's start-up check that the card's total times this value is free. On the B580 (11.93 GiB) that is 7.16 GiB at 0.6 and 3.58 GiB at 0.3. Measured: the maximum-size rerank took 3.17–3.19 s median at 0.3 against 3.21 s at 0.6, VRAM stayed flat across 40 of them with nothing moving to host memory, and the reranker restarted with a 3.6 GB speech-to-text model resident (6.3 GiB free: enough for 0.3, short of 0.6). README and the compose file now say this, and what to set with two Intel GPUs in one host, where each unmasked engine also held 191 MiB of device memory and 1.8–2.1 GiB of GTT on the other card. A test now pins 0.3 on both encoders. To apply: `docker compose -f shared-memory/ops/intel-arc-b580.yaml up -d --no-deps b580-rerank` (a plain restart keeps the old command).

### Security
- **authlib 1.7.2/1.8.0 → 1.9.1** in `requirements.lock` and `requirements-mcp.lock`: eight advisories, including GHSA-6v38-4h7w-rj9h (critical: empty signatures accepted in JWS JSON deserialization), GHSA-7vr2-2fgp-9w7p and GHSA-8m4g-j4wp-wgcg (high: HMAC forgery). authlib comes in through fastmcp-slim's OAuth providers, which no shipped surface configures, so none is reachable. The locks move so that an install from them lands clean.
- **dnspython 2.8.0 → 2.9.0** in the same two locks: GHSA-45c3-73f7-pv4m (high, CPU use in `from_wire_parser`). It comes in through email-validator, which the framework does not call.
- Both new pins passed the 14-day floor (authlib 1.9.1 published 2026-10-14, dnspython 2.9.0 2026-10-09; dnspython 2.9.1 of 2026-10-29 is too young). The locks were resolved with `uv pip compile --exclude-newer 2026-10-16 --exclude-newer-package certifi=2026-10-30`. Container images were checked against their vendors: neo4j 5.26.32 and pgvector 0.8.7-pg17 remain current, so no pin moves.

### Not changed, and why
- **fastmcp** stays at 3.4.7 / 4.0.3 for the reason given in 1.0.36: its fixed releases (2026-10-20) pass the 14-day floor on 2026-11-03.
- **intel/vllm:0.21.0-xpu** stays: Intel has published no newer XPU image.

## [1.0.37] - 2026-10-25

Fix round, batch G: the embed overflow band and the update's credential report. `API_VERSION` stays 4. Restart the gateway. Update the skills for the version.

### Removed
- **`OVERFLOW_TOKEN_SLACK` is gone** (operator ruling decision:3258, measured in fact:3250). This knob set a fixed 16-token band on the save/search path: when the encoder rejected an input as too long for a window that was big enough, the gateway retried only an overshoot inside the band. NREM's `get_embedding` already shortened and retried any overshoot that was not a window mismatch. The band was never used: no real overflow event appears in the workstation's journal since 2026-09-01, or in G9400's and glxvm's since 2026-10-01. The variable is no longer read, so an install that set it is unaffected, and the entry is removed from `.env.example`, `framework_defaults.py` and `check_config.py`.

### Changed
- When the encoder answers 400 with a parsed "requested N tokens, window W" and the window is big enough, the gateway (`_embed`, `_embed_many`) now shrinks and retries **every** overshoot (`N > W`). The input shrinks in proportion: `len × W ÷ N`, never above the reserved clamp, and at least one character shorter than before. If that proportional length would be 0, `_embed` raises its overrun error at once and posts no shorter string. Before, an overshoot of more than 16 tokens failed the attempt with an "exceeds slack" error. An overshoot within 16 tokens was cut to the smaller of the reserved clamp and one character less than its length, then one character per later retry. The retries stay bounded by `EMBED_RETRIES`. In a batch, the longest item and every item at or above the reserved clamp shrink; the other items stay whole. If a shrinking item's proportional length would be 0, the batch overrun error is raised and the shrunk batch is not posted. The final error now also names `EMBED_CHARS_PER_TOKEN`.
- A parsed 400 that is **not** an overshoot (`N ≤ W`) on a big-enough window used to be classified as an overrun and cut to the smaller of the reserved clamp and one character less than its length. It is now an ordinary HTTP error and takes the normal error path. A window smaller than the framework's is still a mismatch and raises the mismatch error, as before.
- **Monitor:** `encoders.embed_window_overruns_total` counts the overrun classifications in the gateway's own `_embed` and `_embed_many`. It now counts every overshoot they shrink and retry, including one larger than 16 tokens, which used to fail uncounted. A parsed non-overshoot on a big-enough window is no longer counted; a mismatch was never counted. Key, type and family are unchanged; the telemetry contract's note now reads "every overshoot the gateway snapped and retried". NREM's `get_embedding` (in the consolidation daemon) now also classifies a large overshoot such as 9000 requested on an 8192 window as `overrun`. Its own counter is local to that process and does not reach this key.

### Fixed
- `migrate_env.py` (run by `update_framework.sh`) no longer shows the gateway's "no usable backend" fallback reason when the unit supplies a provider token through `LoadCredential=` or a secret `Environment=` value (register fact:3251). The check runs the gateway's backend loader in a subprocess that cannot see such a credential, so it saw the provider backend as uncredentialed although the running gateway has its token. It now prints one plain sentence instead: such a credential is not visible to this check, so it sees the provider backend as uncredentialed; the running gateway is unaffected and nothing was changed. It prints no credential id, path or value. Its writes still decline on that image, exactly as before. The loader subprocess drops only the gateway's "LLM_BACKENDS_JSON produced no usable backend" log line; every other import-time warning stays in the captured output. The stale comment saying `LoadCredential=` is invisible to `systemctl show` is corrected.

## [1.0.36] - 2026-10-25

Security release: the dependency sweep of 2026-10-25. Every pinned package in the three locks and the MCP connector's inline block was checked against OSV and against PyPI's advisory database (the two agree), and every container image against its vendor's advisories. `API_VERSION` stays 4. No request-handling code changed. Update every install; the gateway and the daemons pick up the new locks on their next start. The two image pins move only when the operator runs `reconcile_stack.sh`.

### Security
- **aiohttp 3.14.3 → 3.14.5** in `requirements.lock` and `requirements-gateway.lock`, with a floor `aiohttp>=3.14.4` in `requirements.txt` and `requirements-gateway.txt` (pinned by `tests/test_requirements_floors.py`). The gateway (`hive_mind_proxy.py`) is an aiohttp server, so this is a path the framework exercises. 3.14.4 fixes eight advisories published in 2026-10: no deadline on a connection's first request (GHSA-5wr8-gcqf-gqf3, high), file-descriptor exhaustion in multipart requests (GHSA-9xw5-w5jj-pvcg, high), unbounded memory/CPU use (GHSA-2g87-pp6c-29x5, high), request smuggling in the pure-Python parser (GHSA-pqxq-w44r-73xw), `Request.scheme` spoofed by an absolute-form target (GHSA-f9xw-jh8m-3mwq), connector pool exhaustion (GHSA-6cjc-53gc-5rqm) and two client cookie-scope issues (GHSA-494j-54xm-rwp3, GHSA-gx76-c99x-2c96). The changelog delta was read against the gateway's usage: the new first-request deadline is aiohttp's existing keep-alive default (3630 s), and the new `client_max_fields` cap (1000) applies only to `request.post()` form parsing, which the gateway never calls. multidict moves 6.7.1 → 6.9.1 (GHSA-54p9-h82j-f925, a reference leak in multidict's set operations; held below the 7.x major) and yarl 1.24.5 → 1.25.1 with it.
- **pyjwt 2.13.0 → 2.15.1, opentelemetry-api 1.44.0 → 1.45.1** in `requirements.lock` and `requirements-mcp.lock`, and **mcp 1.29.0 → 1.30.0** in `requirements.lock`. They are transitive dependencies of fastmcp. pyjwt carries fifteen advisories (one critical, GHSA-ffc3-869f-jxw9, a public-key/HMAC confusion), opentelemetry-api one (GHSA-xcq7-p3pf-p88h, unbounded tracestate parsing) and mcp one (GHSA-84m7-p3x7-pcfv, session accumulation in the StreamableHTTP transport). The connector talks MCP over stdio and uses neither JWT nor tracing nor that transport, so none of them is reachable through it. The locks move so that an install from them lands clean.
- **Neo4j image `5.26.31-community` → `5.26.32-community`** on the same 5.26 LTS (released 2026-10-09): Jackson 2.22.3 (CVE-2026-89407, CVE-2026-89425, CVE-2026-91776, CVE-2026-91777), Parquet 1.18.1 (CVE-2026-73334) and Netty 4.1.138. The release notes list no breaking change.
- **pgvector image `0.8.6-pg17` → `0.8.7-pg17`**: pgvector 0.8.7 (2026-10-01) fixes a buffer overflow in IVFFlat index builds (CVE-2026-103484; it needs CREATE INDEX privilege). Migration `000` builds an IVFFlat index before `010` replaces it. PostgreSQL stays at 17.11, still the current 17.x minor.
- Every newly pinned version was published at least 14 days before the sweep: the locks were resolved with `uv pip compile --exclude-newer 2026-10-12` (certifi keeps 2026.10.23 from v1.0.35). Re-running a lock's documented `uv pip compile` command, which has no age cutoff, reproduces it, because uv keeps the existing pins. The cutoff is not part of that command.

### Not changed, and why
- **fastmcp** (and `fastmcp-slim`, which carries the same two advisories) stays at 3.4.7 (`requirements.lock`) and 4.0.3 (`requirements-mcp.lock` and the connector's inline block). Its two advisories (GHSA-7xgj-8392-5q4r: component authorization skipped after a transform; GHSA-vqqp-x5qm-5qp4: the OAuth M2M client wrapper does not bind the issuer) concern server-side auth transforms and the OAuth client, and the connector uses neither. The fixed releases (3.4.10, 4.1.2) are from 2026-10-20, younger than the 14-day floor; they move at the first release on or after 2026-11-03.
- **intel/vllm:0.21.0-xpu** (B580 encoder compose file) has 40+ vLLM advisories fixed in vLLM 0.22–0.27, including an API-key bypass (GHSA-94f4-hr76-p5j6). Intel has published no newer XPU image (latest 0.21.0, 2026-08-06), so there is nothing to move to. Exposure: the encoders serve embeddings and reranking only, the compose file publishes them on loopback, and they hold no API key. The pin moves when Intel ships a newer image.
- **llama.cpp images** remain floating, as already recorded. The 2026 llama.cpp CVEs are in the RPC server, which the shipped services do not start.
- OSV lists CVE-2026-1337 against Neo4j 5.26.31. That is the calendar-version range: 5.26.31 already carries the fix, and this release moves past it anyway.

## [1.0.35] - 2026-10-23

Security release: the eMudhra / emSign certificate-authority compromise. `API_VERSION` stays 4. Update every install now (framework and skills), and on each host also update the packaging tools and the system trust store — see *Operator actions* below.

### Security
- **certifi raised from 2026.7.22 to 2026.10.23 in all three locks** (`requirements.lock`, `requirements-gateway.lock`, `requirements-mcp.lock`), a floor `certifi>=2026.10.19` added to `requirements.txt`, `requirements-gateway.txt` and `requirements-mcp.txt` (all three pinned by `tests/test_requirements_floors.py`), and `certifi==2026.10.23` added to the MCP connector's own inline dependency block in `mcp/vector-skill.py`, which is what its spawn line actually installs (pinned by `tests/test_mcp_spawn_lines_pinned.py`). On 2026-10-20 eMudhra disclosed that eight intermediate CAs under its `emSign ECC Root CA - G3` root had private keys generated with too little randomness; whoever recovers one can issue a certificate for any hostname. certifi before 2026.10.18 trusts that root, so an attacker who can also intercept the connection could impersonate any HTTPS endpoint reached through `httpx` — both clients, the coordinator's embed calls and the REM/NREM daemons all build `httpx` clients that trust certifi's bundle (advisory GHSA-6q48-6c7w-9gw2, critical, CVSS 9.1). The gateway's proxy to an online LLM backend uses aiohttp, which trusts the HOST store instead: for that path the trust-store step below is the fix, not this pin. certifi 2026.10.18 removed every emSign root and 2026.10.19, the patched release, restored the unaffected ones; 2026.10.23 is the current release and keeps the fix. The gateway process and the daemons pick the new bundle up for their `httpx` calls on their next start, because their lock changed. The skill client (`uv run --with httpx`) resolves certifi freshly only once uv's cached environment is gone — see the cache step below. Both clients build httpx with `trust_env=False`, so they trust certifi's bundle, not the host store; this matters for an `https://` gateway, not a loopback `http://` one. No request-handling logic changed — only the build strings (1.0.35) and the connector's inline pin. Hashes were checked against both PyPI's JSON API and an uncached `uv pip compile` run with uv 0.13.4.
- The same day, `litellm==1.107.0` on PyPI shipped a credential stealer (2026-10-21). The framework does not depend on litellm, and no lock in this repository names it.

### Operator actions (not done by this release)
- **pip ≥ 26.2.2** in every Python and every virtual environment that has its own pip (pip always loads its vendored certifi in addition to the system store). Distribution-packaged pip that is patched to use the system store is fixed by the trust-store step below instead.
- **uv ≥ 0.13.4** (uv's default bundled roots trusted the root). With an older uv, `UV_SYSTEM_CERTS=true` makes it use the host store, which is only safe once that store is fixed.
- **The system trust store**: update `ca-certificates` (Fedora's `2026.2.92_v9.0.319-1` removes `emSign ECC Root CA - G3` from TLS trust; the `-2` rebuild of 2026-10-22 also drops the code-signing `emSign Root CS CA - G3`). Check with `grep -c "emSign ECC Root CA - G3"` on the extracted bundle (`/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem` on Fedora, `/etc/ssl/certs/ca-certificates.crt` on Debian/Ubuntu) — expect 0. Where the update has not landed, distrust it locally with the certificate's PEM: on Fedora copy it into `/etc/pki/ca-trust/source/blocklist/` and run `update-ca-trust`; on Debian/Ubuntu put `!` before its line in `/etc/ca-certificates.conf` and run `update-ca-certificates --fresh`.
- **Clear uv's cache** (`uv cache clean`, the whole cache, as the user who runs the gateway and the agents) so every cached `uv run --with …` environment rebuilds with the new bundle; `uv cache clean certifi` alone removes the downloaded package, not the environments built from it. Re-sync any persistent venv (`uv pip sync`). Updating `ca-certificates` does not refresh these environments.
- CPython 3.15.1, 3.14.9 and 3.13.17 bundle pip 26.2.2 for `ensurepip`; existing installs and venvs still need the pip step above.


## [1.0.34] - 2026-10-23

Fix round, batch F: record ids in both clients. `API_VERSION` stays 4. Update the skills, and restart every MCP host (LM Studio, opencode's MCP server) so it loads the new connector.

### Fixed
- Every record id a client takes — `grounded_in` tokens, `acknowledge_standing` keys, the CLI's `--supersedes`, `supersede --pg-id/--by`, `review-hold --summary-id/--pg-id` and `save_retrospective --pg-id`, and the MCP tools `supersede`, `save_retrospective` and `review_hold` — now follows the gateway's rule: whole ASCII digits from 1 to 2**63-1. Before, values such as `1_6`, `+5`, `-5`, `0`, `٣` (an Arabic digit) or `１２` could be turned into a different, real record id: an MCP tool call with the string `"1_6"` superseded record 16, and a grounded-in token `٣` grounded the record on record 3. Such values are now refused (a CLI flag exits with "invalid record id value"; an MCP tool raises before it runs), and an invalid grounded-in token is skipped as non-numeric tokens already were. Valid ids, including space- or zero-padded ones, behave as before, and the MCP `supersede` tool's `by=0` still means "no successor".

## [1.0.33] - 2026-10-22

Fix round, batch E: the two client front doors. `API_VERSION` stays 4. Update the skills (and restart MCP hosts) for the version.

### Fixed
- `memory_bridge.py lineage` and the MCP `record_lineage` tool check a record reference with exactly the gateway's rules and send it in its canonical form. A negative, zero, non-ASCII or oversized id (`-5`, `fact:0`, `fact:٣`) used to pass the client and be refused by the gateway; one with spaces around its parts (`fact : 12`) was refused by the client although the gateway accepts it; and a ref with leading zeros was sent as typed. A digit string too long for Python to convert now gets the usual refusal instead of a traceback. Refusal messages are unchanged.

## [1.0.32] - 2026-10-22

Fix round, batch D: operator tooling. `API_VERSION` stays 4. Restart the gateway; update the skills for the version.

### Fixed
- `sync_project_registry.py` no longer lists as NEW a folder that is only a spelling of a name already settled: a spelling of a registered project (`Foo_Bar` against `foo-bar`), a retired spelling (an active alias), or a second folder in the same run that the registry would treat as the same project (`foo.bar` and `foobar`). It asks the database's own normalisation and lists those folders with the name to rename them to. `--apply` registers each new name separately, so one name the registry refuses no longer aborts the whole run with a traceback and nothing registered.
- `update_framework.sh` restarts the optional rerank shim after the gateway when it runs as the `rerank-shim.service` user unit; a failure there warns and the update continues. When the shim runs as the `b580-rerank-shim` container it prints the `docker restart` command instead, because an update never restarts containers.

### Removed
- `shared-memory/scripts/diagnostic_proxy.py`, an unreferenced debugging relay. It listened on port 8888 on every network interface and forwarded requests to the embedder and the LLM without authentication.

## [1.0.31] - 2026-10-22

Fix round, batch C. `API_VERSION` stays 4. Restart the gateway; update the skills for the version. ⚠ The gateway lock gains one package (PyYAML), so the first start after the update resolves it.

### Changed
- PyYAML 6.0.3 is now a declared gateway dependency, so `shared-memory/ontology.yaml` is read on every install. The loader silently fell back to built-in defaults when PyYAML could not be imported, and nothing declared it: an install whose operating system ships PyYAML read the file, and one that does not (for example Debian without `python3-yaml`) ignored it without a word. The shipped file equals the defaults, so nothing changes until it is edited.
- `nrem.decision_cycles` (and so `nrem.total_cycles`) counts a section's insight work only when the walk reaches at least one group of two or more related judgements that includes a decision — the only work the consolidation daemon can fold. It used to count every section that passed the insight gate, including ones whose judgements were all retrospectives or all unconnected singles, which the daemon skips every time, so the pending figure on `/health`, `/memory/telemetry`, the status command and the monitor stayed high for work that would never run.

### Fixed
- `consolidation.density_threshold` and `consolidation.insight_threshold` in `ontology.yaml` must be whole numbers of at least 1, or the gateway and the daemons stop at startup with a message naming the key. A float was silently truncated (`3.5` became 3), `true` became 1, and `0` or a negative value was accepted.
- The description of an insight's `cypher_query` (docstring and `schema.md`) says what it is: one hop from each member over the closed relation set, not a re-run of the walk.

## [1.0.30] - 2026-10-22

Fix round, batch B: `check_config.py`'s Phase A report now shows what the gateway really resolves. `API_VERSION` stays 4. No change to the gateway's own behaviour or to check_config's exit codes. Restart the gateway; update the skills for the version.

### Fixed
- `EMBED_MAX_CHARS`, when unset, is shown as the value the gateway derives from `EMBED_MAX_CONTEXT_TOKENS`, `EMBED_SPECIAL_TOKEN_RESERVE` and `EMBED_CHARS_PER_TOKEN` (state `derived`). It always showed 24570, even when `EMBED_MAX_CONTEXT_TOKENS=16384` made the gateway use 49146.
- An invalid `EMBED_SPECIAL_TOKEN_RESERVE` is shown with the value the gateway falls back to (2) and a note. It used to be printed as if it were used.
- A value the gateway cannot parse (`EMBED_MAX_CONTEXT_TOKENS=abc`, `EMBED_CHARS_PER_TOKEN=nan`, `OVERFLOW_TOKEN_SLACK=x`, or any other number the embed sizing reads) is flagged "the gateway would not start". It used to be printed as an ordinary value.
- A whitespace-only `PROXY_BIND` is shown as `127.0.0.1`, the address the gateway binds, and a surrounding space is trimmed as the gateway trims it. An `EMBEDDER_URL` or `RERANKER_URL` the gateway would refuse (empty, no `http(s)://` scheme, a query string or fragment) is flagged.
- check_config reads the embed sizing from a private copy of the gateway's own `dream_telemetry.py`, so its report cannot drift from the gateway again, and the copy the running modules share is never reloaded.

## [1.0.29] - 2026-10-22

Fix round, batch A: four defects from the clean-up campaign's fix register. `API_VERSION` stays 4. Restart the gateway; update the skills for the version.

### Fixed
- When `PG_CONN` is unset, every built-in Postgres connection string now percent-encodes `PG_PASSWORD` correctly (`secure_env.pg_dsn`, used by the gateway, both daemons and eight maintenance scripts; the three migration tools do the same inline). The gateway, NREM and the maintenance scripts inserted the password raw, so a password containing `@ / % # ? [ ]` or a tab could not connect; REM and the migration tools used `quote_plus`, which turned a space into a literal `+`. A password made only of letters, digits and `_ . ~ -` produces the same string as before, and an explicit `PG_CONN` is unchanged.
- Two saves registering spellings of the same new project at the same moment (`MyProj` and `myproj`) no longer fail with a 500. The losing save gets `project_spelling_variant`, the answer it would get a moment later, or `registry_unavailable` (503) when nothing visible explains the miss, as sections already do.
- `ENTITY_CONFUSABLE_SIMILARITY` must be a number greater than 0 and at most 1, or the gateway stops at startup with a message naming it. `nan`, `inf` or a value above 1 used to switch the entity confusable check off silently, `0` held every entity as confusable, and a non-number stopped the import without naming the variable.
- The check that decides whether a caller may send `X-SM-LLM-*` steering headers now uses the same effective role as the rest of the gateway (a read-only roster name is never admin; `maintenance-admin` is). No caller could reach the disagreement before, because admin tokens are confined to `/admin/*` and read tokens never reach the LLM route.

## [1.0.28] - 2026-10-21

Clean-up of `shared-memory/scripts/framework_defaults.py`, the table of built-in defaults that `check_config.py` reports from, and the tenth file of the backend clean-up campaign: comment, refactoring. `API_VERSION` stays 4. No behaviour change. Restart the gateway; update the skills for the version.

### Changed
- `dream_telemetry.py` and `encoder_window.py` take the fallback values of `EMBED_MAX_CONTEXT_TOKENS`, `EMBED_CHARS_PER_TOKEN`, `EMBED_SPECIAL_TOKEN_RESERVE` and `OVERFLOW_TOKEN_SLACK` from the defaults table instead of their own copies, so the value `check_config.py` reports and the value the gateway uses cannot drift apart. The values are unchanged (8192, 3.0, 2, 16).
- The defaults table's notes now say what each setting really does: which processes read `NEO4J_URI` (the gateway and both daemons do not), when the single-backend `LLM_DEFAULT_TARGET` fallback is used, how `PROXY_BIND` keeps an empty value on loopback, and what the `or` and `get` idioms mean.

### Fixed
- `.env.example`: `LLM_DEFAULT_TARGET` is used only when `LLM_BACKENDS_JSON` gives no usable fleet and the `LLM_BACKENDS` list yields no URL (it said "only when LLM_BACKENDS is unset"); the embedder's refusal of an oversized input is handled as HTTP 400/413 (it said 500); and an overshoot beyond `OVERFLOW_TOKEN_SLACK` fails the attempt on the save and search path, while consolidation still shortens and retries.

## [1.0.27] - 2026-10-21

Clean-up of `shared-memory/scripts/agent_roles.py`, the read-only roster and role rules shared by the token minter and the gateway, and the ninth file of the backend clean-up campaign: comment, debugging, simplification. `API_VERSION` stays 4. Restart the gateway; update the skills for the version.

### Fixed
- The bulk token mint (`generate_tokens.py`, run by `bootstrap_tokens.sh`) refuses before minting or writing anything when a read-only roster name, built in or from `SHARED_MEMORY_READ_ONLY_AGENTS`, still contains `:`, a newline or a carriage return after trimming. It used to print such a name into the `AGENT_ROLES=` line, so `evil\nINJECTED=1` forged a second `.env` assignment and `backup:admin` became `backup:admin:read`. It now exits 1 with a message naming the variable and the character. The gateway's confinement is unchanged: every roster name it is given is still read-only.
- The gateway's warning for an `AGENT_ROLES` entry with an unknown role no longer says the agent keeps full access. It says the pair is not stored, and, when no valid pair for that name remains, names the role the agent really gets: `read` for a roster name, `admin` for `maintenance-admin`, `full` otherwise.
- The `--role` help of `generate_tokens.py`, and the `AGENT_ROLES` entry of `.env.example`, now describe how an omitted role is decided, including `admin` and `maintenance-admin`. The `SHARED_MEMORY_READ_ONLY_AGENTS` entry moved next to `AGENT_ROLES`.

## [1.0.26] - 2026-10-21

Clean-up of `shared-memory/scripts/insight_gate.py`, the walk and checks that decide whether a section's decisions and retrospectives are folded into an insight, and the eighth file of the backend clean-up campaign: comment and debugging. `API_VERSION` stays 4. Restart the gateway; update the skills for the version.

### Fixed
- When the insight cycle matches a walked set of judgements against the active insights, the result no longer depends on the order Postgres returns them. An insight with exactly the same judgements is preferred over one that covers more of them, so the triggering section is always added to the equal insight as a reference. Before, a covering insight from another project returned first meant nothing was added. Among several equal or several covering insights, the smallest id is chosen.
- `consolidation.insight_threshold` in `ontology.yaml`, the rank used by the insight coverage-debt gauge, must be a whole number of at least 1, or the gateway and the consolidation daemon stop at startup with a message naming it. `0` used to make the gauge report the newest judgement's age, and a negative value gave a wrong age or skipped every fresh insight fold in a pass.
- The `ontology.yaml` comment on `insight_threshold` described it as the number of unconsolidated judgements the gate requires. The gate needs only one; the value is the gauge's rank.

## [1.0.25] - 2026-10-20

Clean-up of `shared-memory/scripts/domain_axis.py`, the rules and SQL for a record's section (domain) within its project, and the seventh file of the backend clean-up campaign: comment and debugging. `API_VERSION` stays 4. Restart the gateway; update the skills for the version.

### Fixed
- Section proposals return one row per section, at its best score. A section matched by both its name and its description used to fill two of the five proposal slots and push another section out.
- The confusable check for a new section now reads every existing section at or above `DOMAIN_CONFUSABLE_SIMILARITY`. It used to read only the closest five, so a save naming those five in `confirm_distinct_from` registered the new section without being asked about a sixth.
- `DOMAIN_CONFUSABLE_SIMILARITY` must be a number greater than 0 and at most 1, or the gateway stops at startup with a message naming it. `nan`, `inf` or a value above 1 used to switch the confusable check off silently, `0` held every section as confusable, and a non-number stopped the import without naming the variable.
- Two saves registering spellings of the same new section at the same moment (`ops` and `Ops`), or one save naming both, no longer fail with a 500. The losing save gets `domain_spelling_variant`, the same answer it would get a moment later, and a save naming both spellings registers neither. A section that cannot be registered for any other visible reason answers `registry_unavailable` (503).
- The `.env.example` entry for `DOMAIN_CONFUSABLE_SIMILARITY` described a cosine reconciliation threshold; it is the trigram floor checked when a save declares a new section.

## [1.0.24] - 2026-10-20

Clean-up of `shared-memory/scripts/rerank_shim.py`, the optional path translator that lets the gateway use a reranker served by vLLM, and the sixth file of the backend clean-up campaign: comment and debugging. `API_VERSION` stays 4. Restart the gateway; update the skills for the version. ⚠ The shim is its own process: on a host that runs it, restart it too (for example `systemctl --user restart rerank-shim.service`), or it keeps the old code.

### Fixed
- The gateway's window probe could not see a vLLM reranker's context window through the shim: `GET /v1/models` was refused with 404, so `advertised_tokens` stayed null and a short window passed `/health` and postflight A9. The shim now forwards it unchanged.
- The shim no longer has a 900-second default upstream deadline, which was shorter than the gateway's own wait for the largest rerank (about 921 s) and could cut it short into a vector-order fallback. The gateway's per-call wait now governs. A request the gateway abandons is released when it hangs up, and the shim then closes its connection to vLLM. `SHIM_TIMEOUT_S` remains an optional, caller-chosen deadline.
- A bad `SHIM_TIMEOUT_S`, `SHIM_PORT` or `SHIM_VLLM_URL` (nan, inf, zero, negative, not a number, not `http://`) is refused at startup with exit status 2, naming the variable, instead of answering 502 to every call.
- Upstream redirects are no longer followed and `http_proxy` is no longer consulted, matching how the gateway talks to a reranker directly.
- A POST without a usable `Content-Length` is refused (411 when missing or chunked, 400 when invalid), and an error response closes the connection so unread body bytes are never read as a next request.

## [1.0.23] - 2026-10-20

Clean-up of `shared-memory/scripts/project_alias.py`, the module holding the SQL that resolves a retired project name to its current one, and the fifth file of the backend clean-up campaign: comment and simplification. No behaviour change. `API_VERSION` stays 4. Restart the gateway; update the skills for the version.

### Removed
- `alias_refusal` and `canonical_or_self`. Nothing called either. The database and `normalize_projects.py` already refuse a bad alias (and `alias_refusal` had drifted from them), and the gateway resolves names through `project_axis.resolve_axis_value`, of which `canonical_or_self` was a partial copy.

### Fixed
- Two comments that described behaviour the code does not have. A rename does re-point the alias row, and a collapsed chain is not kept in superseded rows: the re-point overwrites the active row, and nothing supersedes an alias row.

## [1.0.22] - 2026-10-19

Clean-up of `shared-memory/scripts/resolve_references.py`, the operator-run backfill that writes a record's textual citations ("refines decision 381") as graph edges, and the fourth file of the backend clean-up campaign: comment, debugging, refactoring and simplification. `API_VERSION` stays 4. Restart the gateway; update the skills for the version. Nothing in the graph changes until the operator runs the backfill with `--apply`; run it without `--apply` first to see what it would write and re-type.

### Changed
- Every citation is written as `REFERENCES`, whatever the two record types. A decision citing another decision used to be written as `INFORMED_BY`, the edge the insight gate and the section walk count as grounding, so a passing mention became grounding. Grounding is now only what the operator declares (decision:3135, refining decision:474).
- `--apply` re-types the `INFORMED_BY` edges earlier versions of the backfill wrote (stamped `resolved_from='content'`) to `REFERENCES`, keeping their cue and date and marking each `retyped_from='INFORMED_BY'`. An edge that also carries `asserted_by` is the operator's grounding and is left alone. Insight grouping can change at the next NREM run where it rested on those edges.
- All writes happen in one transaction, so a failed run writes nothing; the report says how many edges were new, already present, or not written. The dry-run lists every planned edge (it stopped at 30) and how many edges `--apply` would re-type.
- The script connects with `PG_HOST`, `PG_PORT`, `PG_USER`, `PG_DATABASE`, `NEO4J_URI` and `NEO4J_USER` like the other maintenance scripts (defaults unchanged); it ignored them before.
- `reference_resolver.classify_relation` and `deterministic_relation` are removed: with one edge type there is nothing to choose.

### Fixed
- A citation with a retrospective at either end is counted and reported as skipped. It used to be listed as a Fact edge and then silently not written. A record whose type is stored as `Decision` in another letter case is now read as a decision.
- The type of each record and its content are read in one statement, so they come from the same snapshot.

## [1.0.21] - 2026-10-18

Clean-up of `shared-memory/scripts/reference_resolver.py`, the third file of the backend clean-up campaign: comment, debugging and simplification. `API_VERSION` stays 4. Restart the gateway; update the skills for the version. Only the operator-run `resolve_references.py` backfill uses this module; nothing changes until that is run with `--apply`.

### Fixed
- A textual citation needs a whole-word cue (`decision`, `fact`, `pg_id`, `refines` ...) followed by a space, `:` or `#`. "artifact 257", "indecision 381" and "decision381" are no longer read as citations.
- The cited id is the whole number. The old pattern took two to four digits, so "decision 31250" was cut to 3125 — a different, existing record — and ids above 9999 or below 10 could never be cited. Whether a number is a record is now decided only by the existing-id check. Non-ASCII digits are not an id, as for record refs since 1.0.20.

## [1.0.20] - 2026-10-18

Clean-up of `shared-memory/scripts/record_ref.py`, the second file of the backend clean-up campaign: comment, debugging, refactoring and simplification. `API_VERSION` stays 4. Restart the gateway; update the skills for the version.

### Fixed
- A record reference's id must be ASCII digits from 1 to 2^63-1. `search --ref fact:1_6` used to return record 16 and `fact:+5` record 5; those, `0`, negatives, oversize ids and non-ASCII digits are now refused with 400 on `GET /memory/status` and by `search --ref`.
- `GET /memory/status/decision:N` (or `retrospective:N`) for an id known only to the outbox answers `exists: false` instead of a 404 claiming the id is a fact. `fact:N` and a bare `N` keep the outbox-only answer they gave before.
- A stored record type or summary kind in another letter case or with spaces (for example `Decision`) now reads as that type everywhere — its ref, the decision lifecycle on a search hit, the insight tier, the status `form`, and REM enrichment — matching the graph label. Saves already store the type in lowercase.

### Changed
- REM enrichment and the status `form` use the shared record-type functions instead of their own copies.

## [1.0.19] - 2026-10-18

Clean-up of `shared-memory/scripts/nrem_gate.py`, the first file of the backend clean-up campaign: comment, debugging, refactoring and simplification. `API_VERSION` stays 4. Restart the gateway; update the skills for the version.

### Fixed
- The NREM partitioner looks a section name up exactly as stored, so a registered name with surrounding spaces forms its group instead of never folding, and a fact listed twice in one group counts once toward the density threshold. Section names are stored trimmed, so no existing count moves.

### Changed
- The discovery query and the row-to-map fold that the consolidation daemon and the `/memory/telemetry` NREM gauge both used are now one copy each in `nrem_gate.py` (`grounded_fact_groups_cypher`, `project_domain_maps`), so the gauge cannot drift from the fold. The executed queries are unchanged byte for byte.
- The gauge partitions once; `fact_cycles` is documented as the `(project, section)` groups at or above the density threshold, not cycles the daemon will certainly run. Telemetry shape and values are unchanged.

## [1.0.18] - 2026-10-17

The container check, gateway half: a backup or reconcile quiesce now sees every write, cannot strand its lock, imposes no fixed time limit, and also works on an install without auth. `API_VERSION` stays 4. Restart the gateway; update the skills for the version. `ops/backup.sh` is unchanged and keeps working; the scripts that use the new replies come in the next release.

### Changed
- `POST /admin/backup {"state":"quiesce"}` answers 200 only when no client write is between admission and completion, no outbox or alternative-vector batch is running, and REM and NREM are fenced by the exclusive advisory lock on a live connection. A write is counted from the moment its body has arrived; a write that arrives during a quiesce is refused with 503 before its body is read.
- The quiesce waits as long as its caller stays connected and imposes no fixed limit. A resume, the caller leaving, or the caller-chosen dead-man timer (`max_seconds`) ends it. Resume terminates the lock connection instead of waiting on an unlock. The lock connection sets `client_connection_check_interval` so Postgres drops a queued lock request whose client is gone.
- Replies: 202 now means `lock_connection_failed` (client writes drained to 0, daemons not fenced) — it no longer means a drain timeout. New 409 `resumed_during_wait` carries `ended_by` (`resume`, `timer` or `caller_gone`); 409 `caller_gone` carries `ended_by` only when that call ended the quiesce. New 400 `max_seconds_invalid`: `max_seconds` must be a finite number above 0 and is no longer silently replaced. `daemons` is now `fenced` / `not_fenced`; `ttl_seconds` is the time remaining. New keys `lock_held`, `writes_in_flight`, `oldest_write_age_s`, `worker_batches_in_flight`, `quiesced` on the quiesce replies and on `GET /admin/outbox`; the resume reply adds `lock_held`.
- On an install without auth, writes are now refused while quiesced (they were not before). Admin routes there stay open to any local caller for this release; the next release restricts them to the gateway's own account over the unix socket. Until then a local process on an auth-off install can keep saves paused by quiescing repeatedly — accepted by the operator for one release.
- During a quiesce the outbox worker keeps applying already-saved rows to Neo4j (its batches are counted); the alternative-vector worker pauses.
- The agent name `maintenance-admin` is reserved: it always resolves to the `admin` role unless it is declared `read`, so a lost `AGENT_ROLES` entry cannot turn the maintenance credential into a full-access token. A pre-existing agent of that name gains `/admin/*` and loses saves.
- Telemetry contract: `MEANING_CHANGES` entries for `gateway.by_status.503` (auth-off quiesce sheds) and `gateway.by_status.403` (principal refusals during a quiesce).

### Removed
- `BACKUP_DAEMON_DRAIN_TIMEOUT`: the quiesce no longer gives up on its own.
- `INSIGHT_HUB_DEGREE_CAP` from `.env.example`: nothing has read it since the insight gate was rebuilt. A new test fails on any `.env.example` variable that nothing reads.

## [1.0.17] - 2026-10-15

A stalled insight or thematic-summary cycle no longer turns the top `/health` status to `degraded`. `API_VERSION` stays 4. Restart the gateway; update the skills for the version.

### Changed
- The top-level `status` on `GET /health` now answers whether facts, decisions and retrospectives can be saved and found. When the only thing wrong is a consolidation stall — `dependencies.nrem_daemon` degraded with reason exactly `stalled:insight`, `stalled:fact_consolidation` or both — `status` stays `ok` and the stall shows on `nrem_daemon` only, with its reason unchanged. A stall with the dream-slot reason appended, a stopped NREM daemon, any other degraded or down dependency and any warning still degrade `status` as before. The HTTP code and the anonymous `{status, version, api_version}` body are unchanged. On the reference install a failing insight fold had turned `status` degraded ten times in ten days while saves and search worked.
- Telemetry contract: a `MEANING_CHANGES` entry for `health.status` (1.0.17). A monitor or script that alerted on a consolidation stall through `status` must read `dependencies.nrem_daemon.reason` instead.

### Fixed
- `CHANGELOG.md`: the `[1.0.15]` heading, lost when the 1.0.16 entry was added, is restored.

## [1.0.16] - 2026-10-14

Ingress hardening: general save rejects retrospectives and facts carrying decision objects. `API_VERSION` stays 4.

### Fixed
- Calling `POST /memory/save` with `metadata.type == "retrospective"` previously allowed storing a detached retrospective row without a target decision or `HAD_OUTCOME` graph edge, and permitted registering a new project axis. The save route now strictly rejects any retrospective with HTTP 400 `use_retrospective_endpoint`, directing the caller to `POST /memory/retrospective` (or `save_retrospective`).
- Facts and decisions are distinct record types. A fact (`metadata.type != "decision"`) carrying a `decision` object in metadata previously stored ambiguous or conflicting project axes. The save route now rejects any non-decision record carrying a non-null `decision` object (both populated dictionaries and `{}`) with HTTP 400 `fact_cannot_carry_decision`.

### Changed
- Refusal codes `use_retrospective_endpoint` and `fact_cannot_carry_decision` added to client skill documentation and usage indexes.

## [1.0.15] - 2026-10-13

A fact's sections are stored in one place and found by the section filter; a save can no longer go around the project check through its record type; the MCP server gives the same outcome as the CLI skill. `API_VERSION` stays 4. Migration 044 runs on update. Update the gateway and the skills together.

### Fixed
- A fact saved with its section as `"domain"` inside the metadata JSON was filed in the graph under that section but not returned by `search --domain`, because the filter reads `metadata.domains` only. The gateway now stores every record's sections under `domains` only, in the registered spelling, and removes the singular key; a re-save can no longer strip a section. Both clients send `domains`, and the documents teach one form: the `--domain` flag on the CLI, `"domains": [...]` in MCP metadata. A `"domain"` key is still accepted.
- A record type that differed from `decision` or `retrospective` only by letter case or surrounding spaces skipped the checks made on the exact spelling. The type is normalised once, before any check reads it.
- A retrospective sent through `POST /memory/save` that named a project skipped the project check. It now faces the same registry and alias check as any other record; a project value that does not resolve is refused with `project_required`. A retrospective that names no project is accepted as before.
- Both clients dropped the gateway's refusal code on a 400. A 4xx whose body carries `error` now reaches the caller with `"error": <code>` and the gateway's other machine-readable fields (for example the proposals of `domain_unknown`).

### Added
- Migration `044_fact_domains_plural_key.sql`. For facts only: it moves a singular section key to `domains`, drops a singular copy that `domains` already contains, and counts, without changing, rows whose two keys disagree. It prints `044: N moved, N repaired in place, N left for the operator`. `apply.py` now prints the notices a migration raises.
- `update_framework.sh` step "count facts still carrying a top-level domain key (read only)", after the restart. When the count is not zero it prints the repair command (`apply.py 044_fact_domains_plural_key.sql --force`) and `count_singular_domain.py --list`, which shows the ids. It rewrites nothing.
- Refusal `domain_shape_invalid` (400): a section value that is not a string or a list of strings, at the top level or inside a `decision` blob. It is counted under `new_domain_refused`.
- `COORDINATOR_UDS` for the MCP server: it connects over the gateway's Unix socket by the CLI's rule, so the gateway records the same verified caller for both doors. The socket attests the MCP server process's account, not the person in the chat.

### Changed
- `POST /memory/save` accepts only `fact`, `decision` and `retrospective` as `metadata.type`. Any other string, including the internal row types `supersede`, `project_of` and `domain_of`, is refused with `unknown_type`. The gateway's own supersede path and the operator scripts that write those rows are unchanged.
- The MCP tools return the JSON the CLI prints for the same action, in place of prose. A search that would make the CLI print a warning returns `{"warnings": [...], "results": [...]}`, because an MCP host does not show the model the server's error stream. `mcp/README.md` lists the remaining deliberate differences from the CLI.
- An MCP save no longer adds `timestamp` and `model` to the metadata and no longer requires `source`; the gateway records the verified agent as `source`. A string section in an MCP call is one name and is no longer split on commas. MCP search and telemetry wait as long as the CLI does.
- Both clients use the default gateway socket only when it is a socket owned by the current user; otherwise they use TCP. A socket that cannot be used is reported by its path, with the way to switch to TCP.
- An empty `domains` sent by a client is not stored.

### Monitor
- `breakdown.domains` and `records_with_domains` in telemetry step up after migration 044; the key names do not change. `new_domain_refused` now also counts `domain_shape_invalid`.

## [1.0.14] - 2026-10-07

Reading is two steps: an index first, then the records an agent chooses, whole, by ref. `API_VERSION` stays 4. No migration. Update the gateway and the skills together: a 1.0.13 skill tells agents to read text with `lineage`, which no longer returns it.

### Added
- Search by ref. `search --ref fact:N [--ref decision:M]` (`refs` on `POST /memory/search`; `refs=` on the MCP search tool) skips embedding and reranking and returns exactly the named records whole from Postgres, in the order asked, each with its graph expansion. Entries carry `by_ref: true`. One that is not returned says why: `found: false` with `reason` `missing`, `wrong_type` (with `actual_ref`) or `not_visible`.
- Search by ref returns superseded and reversed records, which a ranked search hides. They carry `obsolete` (`superseded` or `reversed`) and a pointer: `superseded_by` as a qualified ref, or the reversing retrospective in `lifecycle.ref`.
- A ref reads exactly one table, chosen by its type; a bare integer is a `technical_docs` id. `refs_invalid` (400) refuses a malformed list. `SEARCH_REFS_CAP` in `.env.example` (default 16).
- `lineage` returns `related`: every record this one directly affects or is affected by, each with `ref`, `rel`, `dir` and a 120-character copy. `LINEAGE_RELATED_CAP` in `.env.example` (default 50); `related_more` marks a cut list.
- `lineage` returns `snippet` and `content_chars` for a record the caller can read.
- A summary or insight hit carries `summary_refs`, its `summary_ids` as qualified refs, and each `retired_summaries` entry carries `ref` and `superseded_by_ref`. A bare summary id passed to search by ref would read an unrelated record.

### Changed
- `graph` returns index entries only. A record node keeps its stored properties and gains `ref`, `content_chars` and `content_truncated`; a summary node gains a 120-character `snippet`. It no longer fills `content` from Postgres.

### Removed
- Released in 1.0.13 and withdrawn here: `content`, `content_truncated` and `content_withheld` on `lineage`; `content_source` on graph nodes; `READ_FULL_TEXT_BUDGET_CHARS`. Read a record's text with search by ref.

## [1.0.13] - 2026-10-06

Every read surface now returns a record's text from Postgres, or says that what it returned is the graph's capped copy. `API_VERSION` stays 4. No migration.

### Added
- `lineage <ref>` (`GET /memory/status/{ref}`) returns `content`, `content_chars` and `content_truncated`. A fact, decision or retrospective is returned whole. A summary or insight is cut at `READ_FULL_TEXT_BUDGET_CHARS` and flagged. A record the caller cannot read returns `content: null` with `content_withheld: "not_visible"`.
- `graph` (`POST /memory/graph`) fills `content` from Postgres on a record node returned as a row value or inside a returned list, whole while the budget lasts. Every such node carries `content_source` (`postgres` or `graph`). A node left on its graph copy also carries `content_chars`, `content_truncated` and `ref`, so `lineage <ref>` reads it whole. A projected property (`RETURN n.content`), a path, a relationship and a map value are unchanged.
- A `graph_context` neighbour in a search hit carries `ref` and `content_chars` when the caller can read the record.
- `READ_FULL_TEXT_BUDGET_CHARS` in `.env.example` (default 16000): the whole-text budget of one graph response, and the cut applied to a summary on `lineage`.

### Changed
- A summary neighbour in `graph_context` takes its snippet from Postgres. A summary neighbour whose row is retired or missing is no longer returned; it used to arrive with a null snippet.

### Fixed
- A known record could not be read in full by id: `lineage` returned no text, and a graph node holds at most 2,000 characters of a fact, 200 of a retrospective, and no `content` for a decision.

## [1.0.12] - 2026-09-29

Superseding a fact that is the last support of a decision now stops and asks. `API_VERSION` stays 4. No migration.

### Added
- A supersession that would leave a standing decision with no standing `based_on` fact is refused with `decision_loses_last_ground` (409). The refusal quotes each such decision and nothing is written. Answer per decision:
  - It still stands: re-send with `acknowledge_standing`, a map of decision id to the operator's own words (CLI: `--acknowledge-standing ID "words"`). The words are stored with the caller on the superseded fact and shown by `lineage`.
  - The new fact supports it, or argues for reversal: save the new fact, then a retrospective grounded on it as `NEW_ID:based_on`, then retry. The supersession then passes with no question.
- `fact_already_superseded` (409): a fact that is already superseded cannot be superseded again.
- `decision_not_visible` (403): an acknowledgement names a decision the caller cannot read. It is not a role refusal; drop that id and ask the operator.
- `SUPERSEDE_LOCK_KEY` in `.env.example`: the advisory lock the check takes while superseding. It must differ from the other advisory lock ids.

### Changed
- Both clients and the MCP server show the full refusal for `decision_loses_last_ground` so the quoted decisions reach the agent.
- A decision's support counts only facts it is `based_on`; an `informed_by` fact does not hold it up.

## [1.0.11] - 2026-09-29

A new retrospective is folded into its insight once, and only a fold that contains it closes its outbox row. `API_VERSION` stays 4. No migration.

### Fixed
- A new-style retrospective no longer re-folds its decision's insight on the unchanged judgement set, which cost a second full fold and left the insight briefly without the retrospective. The fresh path folds the grown set in the same sweep.
- An insight fold closes an outbox row only when that row's own record is in the fold. Before, a retrospective's row was closed through its target decision even though the retrospective was not folded. A retrospective that no fold picks up now stays visible as `outbox.rem_reviewed` instead of disappearing.

## [1.0.10] - 2026-09-29

A superseded fact now retires the thematic summaries that hold it, and insights follow the new summary only when it still supports their decisions. `API_VERSION` stays 4. **Run `migrations/apply.py` before restarting** (migration 043).

### Added
- Migration 043: `community_summaries.superseded_by`, a pointer from a retired summary to the one that replaced it (self foreign key, `ON DELETE SET NULL`; set only on a superseded row).
- Search and `lineage` show `retired_summaries` on an insight: each retired thematic summary it still cites, with the reason, its successor, and `unsupported` — the decisions that lost thematic support, with the superseded fact and the fact that replaced it. Restore support with a retrospective on that decision grounded on the new fact, or reverse the decision.

### Changed
- When a fact that a thematic summary holds is superseded, the next fact run retires that summary and writes a new one that points back to it, instead of rewriting it in place. If the group no longer has enough facts, the summary is retired without a successor. When a group qualifies again, its new summary links back to the one retired without a successor.
- An insight is repointed to the new summary only if every decision it had thematic support for keeps support across the summaries it cites. Otherwise it keeps the retired id, and each ledger sweep re-checks it and repoints it once support is back.
- The retired summary's graph node is marked superseded, and search graph context no longer shows retired summaries. The first sweep after upgrading marks every summary retired earlier.
- `stale_summaries` on an insight is replaced by `retired_summaries`.
- The hourly ledger sweep always scans, instead of skipping when fewer than three facts are waiting.

## [1.0.9] - 2026-09-29

The dreaming cycle stops rewriting what has not changed. `API_VERSION` stays 4. The telemetry contract keeps its keys, but two counts change meaning; see below.

### Fixed
- A thematic summary's lines are written in ascending record order. Before, they followed an unordered graph scan, so a summary could be rewritten, re-embedded and pushed into its history with nothing changed but line order (33 of 204 live refolds). The first sweep after upgrading rewrites each summary once into the new order; after that an unchanged summary is skipped, as intended.
- When a walked insight component matches an existing insight exactly, nothing is written unless a new thematic summary id or domain is actually added. Before, every sweep rewrote every matching insight. That write no longer touches `updated_at`, which again means "last folded", so an insight's refold-ledger row closes only on a real fold.
- A failing insight component is attempted once per sweep. Before, it was retried once for every group that reached it, so one truncating fold could run four times in a sweep.

### Changed
- Because repeats in a sweep are no longer counted, the insight run's attempted and failed counts are lower, and `NREM_FOLD_FAIL_CAP` now counts failing sweeps rather than the groups that reached the component. A component that keeps failing is dead-lettered after three sweeps instead of within one.

## [1.0.8] - 2026-09-28

The dreaming-cycle code says what it does. Behaviour is unchanged. `API_VERSION` stays 4, and the telemetry contract has no additions, moves, removals or meaning changes.

### Changed
- Comments in `consolidation_loop.py`, `insight_gate.py`, `coordinator.py`, `rem_loop.py` and `dream_telemetry.py` that had drifted from the code are corrected. The thematic fold's row order follows an unordered graph scan. A superseded constituent changes the fold's computed content. Insight components can span projects. Community summaries are written `global` and do not inherit their sources' visibility. Insights are retired by the lineage pass, not by a re-fold. REM also expands a fact's first-write snippet to its text and records its own counters. The telemetry ceiling includes the `max_tokens` term, and the rerank example uses the real default cap.
- `mcp/system-prompt.md` describes REM the same way. No tool name changes.
- Review-round history that no longer explains anything is removed from these files. Every rule and prohibition stays.
- Small refactors with identical behaviour: one helper each for REM's kind-to-label map and counter bumps, for the fold discovery maps, and for the six latest-recorded telemetry roll-up keys; the insight provenance query reuses the walk's relation list; the rerank prefix helpers reuse the module's pair budget; the unused `DEFAULT_DOMAIN` constant is gone.

## [1.0.7] - 2026-09-25

The graph-shape view comes back to `/memory/telemetry` for a read-only client. `API_VERSION` stays 4.

### Added
- `compliance.label_distribution`: every node label in the graph with its count. The compliance build already counted these on every snapshot but published only the labels outside the ontology. A node with several labels counts once under each.
- `compliance.top_paths`: the 15 most frequent (label set, relationship type, label set) triples, with `compliance.top_paths_as_of`. A label set is the node's labels sorted and joined with `:`, because nodes commonly carry several labels and their order is not guaranteed. This is a scan of every relationship, so it never runs on a request: the background refresher recomputes it every `GRAPH_TOP_PATHS_REFRESH_S` (default 300, unmeasured; `0` turns it off). A failed refresh keeps the previous rows, leaves `top_paths_as_of` at the last success, and adds `compliance.top_paths_error`. The refresh has its own step in the refresher loop, so a dead Postgres earlier in the loop does not freeze it.
- Relationships by type were already served as `compliance.predicate_distribution`. With these two additions, a read-role client such as the monitor can draw the graph's shape without the raw Cypher that route has refused it since 0.9.102.

## [1.0.6] - 2026-09-25

Every recovery command the mint prints now leaves a working agent. `API_VERSION` stays 4.

### Fixed
- The write-through recovery commands named the direct `generate_tokens.py --add/--remint NAME --install-path PATH`. That call writes the agent's new token into its `.env` but only prints the gateway's registry line, so the gateway kept the old digest and the agent, which had been working, started failing auth. The commands printed when a skill directory is missing, when `--add` meets a name already registered, and for a remote agent that has a local directory now name `bootstrap_tokens.sh`, which writes the registry line too. The 1.0.5 reveal recovery commands were already changed the same way.
- README's recovery for an `UNDELIVERABLE` agent names `bootstrap_tokens.sh --remint NAME --reveal NAME`.
- `generate_tokens.py`'s own help says that run directly it only prints the registry lines.
- The command printed when an MCP connector's directory is missing kept `--mcp`, so following it no longer re-registers the connector as a CLI skill install.
- Every printed recovery command is spelled `bash shared-memory/scripts/bootstrap_tokens.sh …`, so it runs when pasted at the repository root.

## [1.0.5] - 2026-09-25

`bootstrap_tokens.sh --reveal` works again from your own terminal. `API_VERSION` stays 4.

### Fixed
- At 1.0.4 every `--reveal` through `bootstrap_tokens.sh` was refused, even from an interactive terminal: the wrapper runs the mint inside `$(…)` to read the registry lines back, and there the mint's stdout is always a pipe. `--add NAME --reveal NAME`, `--remint NAME --reveal NAME` and `--force --reveal NAME` were all dead, and no remote agent (the monitor, an MCP host on another machine) could be issued a token by the documented path. The refusal came before any mint, so nothing was rotated or written. The wrapper now hands the mint a copy of its own stdout as a separate file descriptor, and only the reveal block goes there. The token never enters the output the wrapper captures, so `bash -x bootstrap_tokens.sh … 2>debug.log` cannot write it into a trace. The guard judges that descriptor, so a wrapper whose own output is piped, redirected or captured still refuses exactly as before. On the terminal the revealed token now appears above the rest of the report rather than below it.
- `bootstrap_tokens.sh` had discarded its own stderr since 0.9.35. The line that opens the mint lock was a bare `exec … 2>/dev/null`, which silences stderr for the rest of the script, so a bulk mint's refusals and any Python traceback never reached the operator. The redirect is now scoped to that one command.
- `--add/--remint NAME --reveal OTHER` is refused before the mint. It used to be refused after, when the new token was already in the agent's `.env`, leaving that agent holding a token the gateway did not know while the wrapper said nothing had been written.
- `--reveal-fd` that names a descriptor which is not open for writing is refused before the mint, including when the override is set.
- The recovery commands the mint prints for an undeliverable remote agent now name `bootstrap_tokens.sh --remint NAME --reveal NAME`. The direct `generate_tokens.py` form they used to name mints and reveals a token but only prints the registry line, so the gateway keeps rejecting the new token until that line is copied into `.env` by hand.

### Added
- `generate_tokens.py --reveal-fd FD` writes the reveal block to an already-open descriptor instead of stdout. It must be a terminal, as stdout would have to be.

### Changed
- `.env.example` says that `SHARED_MEMORY_ALLOW_REVEAL_WITHOUT_TTY` is read from the shell environment only; setting it in the `.env` file does nothing.

### Not covered
- A terminal logger (`script`, tmux `pipe-pane`, asciinema) records what the terminal shows, and a pty-allocating harness looks like a terminal. The guard stops accidents, not a caller that wants the token.

## [1.0.4] - 2026-09-25

The install path stops being able to leak a token by accident. `API_VERSION` stays 4.

### Fixed
- `--reveal` refuses when stdout is not a terminal. A pipe, a redirect, a log or an agent's captured output is where a token must never land, and the refusal happens before anything is minted, revealed or written. This had been measured twice: following the published install path put a live bearer token into an agent transcript, and the same token then sat in a world-readable log for sixteen hours, which provoked an installing agent into scanning the filesystem for credentials. Every surface already said reveal was operator-only, in prose, in three places. The guard is conditioned on `--reveal` alone, so the write-through mint every local agent install uses is untouched: local agents are minted with `--install-path`, which writes the token into that agent's own `.env` and prints only the path.
- The refusal does not name its own override. A refusal that prints its bypass is one an agent satisfies by setting the bypass, which is why `gitguard`'s refusal never names its marker either.
- A value of exactly 64 hexadecimal characters offered where a plaintext token belongs is refused as digest-shaped, because a client `.env` was once given the digest from the gateway's registry and failed later as an opaque rejection. `--force-hex` registers one anyway, for a token an operator genuinely generated as hex.
- `--role` accepts `write` as an alias for `full`. `GET /health` renders that role as `write`, so a role read off a live gateway and passed back was refused for using the framework's own word. It lands in the registry as `full`; `write` is not a registry role.
- An undeliverable mint prints the `mkdir` and the per-agent `--remint` that fix it, instead of saying only that something went wrong.

### Added
- `SHARED_MEMORY_ALLOW_REVEAL_WITHOUT_TTY`, documented in `.env.example` as something whose output should be treated as disclosed. No install needs it.
- `OPERATE.md` gains what to capture before an uninstall removes the `.env` — the backend entry and the separate key-file pointer, whose absence loads a backend with `has_credential=False` while looking correctly restored — and a note that a non-login ssh shell cannot see a user-local `uv`.

### Verification
- Proved on a deliberate full uninstall and clean reinstall of the d9400 test host: the bulk mint ran over ssh with no terminal and was never refused, the undeliverable report named each recovery command, `--role write` landed as `opencode:full`, and postflight returned exit 0 in CANARY mode with 21 assertions passed. Suite 4199 passed, 1 skipped.

## [1.0.3] - 2026-09-24

Postflight's fresh-install parity assertion passes again on an existing install. `API_VERSION` stays 4.

### Fixed
- Postflight A3 (Postgres fresh-install parity) failed on every install older than v0.9.113, because that release shortened comments inside three plpgsql function bodies by editing the migrations that create them. Those migrations were already recorded in `schema_migrations`, and `apply.py` never re-runs a recorded migration, so the live bodies stayed frozen with the old comments while the migration files and `schema_init.sql` moved on. A fresh install was never affected; it builds from the current files and matches them. `042_function_comment_parity.sql` re-creates `notify_new_artifact`, `entity_vocab_aliases_before_write` and `assert_domain_alias_namespaces_disjoint` with `CREATE OR REPLACE`, so an existing install converges on what a fresh one installs. A migration is immutable once applied, which is why this is a new file rather than another edit to the originals.

### Verification
- Measured against a live database: `verify_schema_init.py` exited 1 before applying the migration and exits 0 after, reporting `functions 132/132 - tables 16/16 - triggers 9/9 - indexes 61/61`. After the migration, `pg_get_functiondef` for each of the three functions is byte-identical to the definition `schema_init.sql` installs, modulo the trailing semicolon `pg_get_functiondef` does not emit. Suite 4152 passed, 1 skipped.
- `apply.py` resumes from `SELECT max(filename)` rather than from the set of applied filenames, so a database already past a repair migration's number would skip it permanently. Every host was checked before this landed: two were at `041_outbox_type_check.sql` and 041 was the highest file on `main`.

### Known, not fixed here
- `schema_init.sql` is auto-generated but has been hand-edited: regenerating it produces a 40-line diff from a shortened header and one reformatted `CHECK` constraint, so the file is not currently reproducible from its own generator. It does not affect A3 and is left for its own change.

## [1.0.2] — 2026-09-24

The reasoning pool serves an external OpenAI-compatible provider as a fleet rather than as one busy card. `API_VERSION` stays 4.

### Fixed
- `/pool/status` reports a backend available when it has spare capacity, not only when it is idle. `available` compared the in-flight count against zero and never read the backend's declared `max_inflight`, so a provider offering 32 slots reported unavailable with 31 of them free and the dream daemons deferred for the length of every request. A backend that declares no `max_inflight` is unchanged: the default of one reproduces the old test exactly.
- An upstream 429 or 5xx counts toward a backend's cooldown. Only transport-level errors did before, and a hosted provider reports its faults as an HTTP status, so a backend answering 429 to everything kept a clean fail streak and stayed in rotation. It was worse than staying in: a fast error returns its slot immediately, so least-in-flight selection actively preferred the failing backend over a healthy one mid-generation. Every 4xx other than 429 never counts, because a rejected key or a wrong path does not heal on a cooldown timer.
- The liveness probe no longer reports a rate-limited provider as a dead pool. A 429 on `GET /v1/models` read as not-ok, which drove `llm_pool` and the top-level status to `down` while the provider would serve real traffic; 401 and 403 still surface, because a rejected key is a real fault. A 404 stays not-ok on purpose: the probe asks for one path only, so a mistyped URL has no other evidence behind it, and calling it alive would leave that backend healthy-looking and never cooling down.

### Added
- `LLM_HTTP_FAIL_THRESHOLD` (default 5, unmeasured), the threshold an upstream 429 or 5xx counts against. A success clears the streak, so it counts consecutive failures rather than a rate. Published on `/memory/telemetry` as `config.llm_pool_tuning.http_fail_threshold`.
- `LLM_PROBE_INTERVAL_S` (default 3.0) and `LLM_PROBE_INTERVAL_CREDENTIALED_S` (default 30.0, both unmeasured). The probe cadence was a hardcoded 3 s for every backend, which cost a hosted provider roughly 28,800 authenticated `GET /v1/models` a day and could spend a request quota on liveness alone. A credentialed backend's `/health` status can now be up to the credentialed interval stale.
- `tests/test_external_backend_e2e.py`, an end-to-end suite that drives a real aiohttp upstream on a real port through the real proxy over real sockets, with the upstream's behaviour switchable per route. Each run writes a JSON transcript naming the fleet, the observations and the upstream's own hit counters; `SM_E2E_ARTIFACT_DIR` makes it durable.

### Changed
- Comments in `hive_mind_proxy.py`, `rem_loop.py` and `nrem_gate.py` are one or two sentences, and every record id they cite carries a short gloss of what that record says. Comments that were already a single clear line are untouched. Code and control flow are unchanged: each file parses to an identical syntax tree once docstrings are blanked.

## [1.0.1] — 2026-09-23

The MCP connector loses a tool that could never succeed, and reports a slow gateway as slow. `API_VERSION` stays 4.

### Removed
- `archive_reasoning_trace`. It posted `type` `reasoning_trace`, which ingress refuses with `unknown_type`, so every call failed. The connector now registers ten tools. `ReasoningTrace` and `ReasoningStep` stay defined in `ontology.py` and are documented in `schema.md` as having no writer in shipped code.

### Fixed
- `save_artifact`, `save_decision`, `save_retrospective`, `supersede`, `review_hold` and `memory_telemetry` report a timeout as a slow gateway. Each inlined its own unreachable string, so a read timeout told the operator to start a gateway that was already running. They now use the same split as search.
- Seven tool docstrings opened on the write-token caveat rather than on what the tool does, and an MCP host renders that first line as the tool description. `supersede` also had a sentence split mid-clause.

### Changed
- `CONSTITUTION_SNIPPET_MCP.md` is v8. A host that mounts the connector directly carries this block and never reads `system-prompt.md`, so four rules that lived only there are now in the block: filters are arguments rather than query text, files confirm an answer but do not supply one, a save needs a registered project because this host has no working directory to derive one from, and a `ranked: false` row is keyword fallback. `save_retrospective` is named as an action instead of only in the 403 list. The role sentence names MCP tools rather than the CLI's action names; the two doors keep their own spellings on purpose.
- `system-prompt.md` no longer tells an MCP agent that the CLI's named `query` templates are role-gated. There is no tool for them on this surface.
- The three-surface snippet checks read the marker-delimited block instead of the whole file. The index-pointer rule was in the MCP snippet's HTML version-history comment, which is not pasted into a constitution, and the check passed on it anyway.
- Comments in `mcp/vector-skill.py` are one sentence. A citation names what that record says.
- `mcp/README.md`, `mcp/system-prompt.md` and `Documentation/vscode-copilot-mcp.md` name ten tools.

## [1.0.0] — 2026-09-23

The operator declared 1.0.0. `API_VERSION` stays 4.

### Fixed
- `save_retrospective` and `lineage` report a timeout as a slow gateway. A refused connection is still unreachable. Those two commands used to let the timeout escape.

### Changed
- Comments in both `memory_bridge.py` copies are one sentence. A citation names what that record says. The REM fairness line cites `decision 894`. The project field is written in both places and does not cite `fact:1757`.

## [0.9.114] — 2026-09-23

### Fixed
- A `domain_of` repair with an unresolved name, an empty list, or no spine node no longer deletes `DOMAIN_OF` edges and drops the outbox row. A complete repair is one statement that merges the Domain node, then writes the edges.
- Thematic coverage supersession stays inside one project and one domain, including a blank section against a named one. An insight still supersedes across domains inside one project, and not across projects.
- An embedding that returns nothing is counted as `embed_failed` and dead-letters after the existing fold cap.
- An insight group that fails the gate is logged. `consolidation.*.insight_gate_skips` is on `/memory/telemetry`. It is not backlog and does not move the stall verdict.
- Keyword search, used when the embedder is down, returns `pg_id`, `ref`, `record_type`, and `ranked: false`. `%` and `_` are literal. A requested `scope` filters the same way the vector path does.
- `?consistency=neo4j` returns `neo4j: "failed"` when the dream-cycle outbox row has failed. Only the wait deadline returns `"timeout"`.
- The judgement-entities 400 no longer includes a private store id.

## [0.9.113] — 2026-09-23

### Changed
- Arc B580 encoders ship as `shared-memory/ops/intel-arc-b580.yaml`: two `intel/vllm:0.21.0-xpu` services and `rerank_shim.py`. The default image stays llama.cpp. An agent that sees PCI `8086:e20b` may use that file. Set `EMBEDDER_URL=http://127.0.0.1:8091` and `RERANKER_URL=http://127.0.0.1:8092`, and leave the llama.cpp encoder replicas at 0.
- Comments under `shared-memory` are one or two sentences. `fact:`, `decision:`, and `retrospective:` ids stay, each with one sentence. Code is unchanged.

## [0.9.112] — 2026-09-23

### Security
- Neo4j image pin `5.26.30-community` → `5.26.31-community` on the same 5.26 LTS. The query log escapes the unicode in CVE-2026-1337, and Jackson is 2.22.2 (CVE-2026-68497, CVE-2026-19032, CVE-2026-83557). Cypher and the store format are unchanged. The running container moves when `reconcile_stack.sh` recreates it.

### Changed
- GPU encoder services pass `--flash-attn on`. If that server exits with a status other than 0, SIGINT, or SIGTERM, `encoder_gpu_or_cpu.sh` restarts it in the same container on CPU, with the flag removed and layer offload 0. The CPU encoder services do not set the flag.
- The README names the measured layouts and their latencies: Main workstation configurations 1–3, glxvm (8 GB RX 580, both encoders, 20 GB RAM, online LLM), and d9400 (embedder on a 4 GB card, reranker on CPU).

## [0.9.111] — 2026-09-23

### Changed
- `USAGE.md` and the CLI constitution snippet (v6) teach with commands. The MCP chapter left the CLI package.
- `system-prompt.md` leads with one call per connector tool. `CONSTITUTION_SNIPPET_MCP.md` is v7. `archive_reasoning_trace`'s docstring names the `unknown_type` refusal. `tests/test_vector_skill_current.py` fails when the connector version, that docstring, or a missing call drifts.

## [0.9.110] — 2026-09-22

### Changed
- `SKILL.md` description is the load hook: every memory search, a past decision, a `fact:N` / `decision:N`, lineage, and status. Patterns A–C are commands to copy. The MCP tool catalogue left this file; MCP installs do not receive it.

## [0.9.109] — 2026-09-22

### Changed
- `SKILL.md` is an agent-sized index (commands, Always / Ask / Never, capture pins, patterns A–C). The essays live in `USAGE.md`, which is on the skill manifest.
- Install, update, and uninstall moved from the auto-loaded `AGENTS.md` into `OPERATE.md`. `AGENTS.md` is the coding constitution. Paste fences do not chain a restore after an upgrade, or an irreversible uninstall after `service`.

### Fixed
- An `LLM_BACKENDS_JSON` entry with no `url` (including OpenAI SDK's `base_url` used by mistake) is now logged and excluded instead of skipped silently. The pool still falls back; dreaming looks down until the key is renamed to `url`. Saves and search do not use this pool. A non-object JSON entry (a bare URL string) is excluded the same way instead of crashing import.
- `check_config.py --phase-a-only` names a missing `url` / OpenAI `base_url` key without printing the URL value, so an installing agent can see the trap before restarting the gateway.

### Changed
- Install docs name the OpenCode 1.18 MCP config shape (`mcp.shared-memory`, `command` as one array, `environment`, absolute `uv`, `timeout` 180000) and warn against copying `mcp.json` or nesting under `mcp.servers`. `install_llm_backends.sh` prompt and `.env.example` say the JSON field is `url`, not `base_url`.
- Phase 8b no longer assumes OpenCode's constitution is `~/.config/opencode/AGENTS.md`. A first install launched from `$HOME` commonly uses `~/AGENTS.md` (project file, not hidden); splice the file the session actually loaded.
- Phase 0 asks whether other machines will reach `:8888` (`PROXY_BIND`). Phase 4 says the GPU pair already uses `llama.cpp:server-vulkan` — do not custom-build unless that tag fails, and do not treat "I'll write Dockerfiles" as Q2 existing-endpoint. After writing `LLM_BACKENDS_JSON`, run `check_config.py --phase-a-only`.

## [0.9.108] — 2026-09-17

### Fixed
- Unknown `neo4j_outbox` types no longer fall through to Fact MERGE (which could blank `content`). Apply marks them `failed` immediately with no retries. `handle_save` returns 400 `unknown_type` before embed or INSERT. A Postgres CHECK (`041_outbox_type_check.sql`) and an INSERT whitelist are the other half. A MERGE onto a `pg_id` that already exists under a different spine label also fails the row instead of reporting `applied`.
- `?consistency=neo4j` wait treats `applied` / `rem_reviewed` / `consolidated`, a row that vanished after it was seen, and a first poll with no row (fast worker) as success; a `failed` dream-cycle row returns immediately. Latest-row `domain_of` / `project_of` one-shots no longer starve the wait.
- `domain_of` apply is one Cypher (`OPTIONAL MATCH` delete + `UNWIND` `MATCH` existing Domain nodes). Domain registry read errors raise like project identity (retry, no stripped edges). `:Retrospective.pg_id` is unique. Repair `already_queued` ignores `failed` rows so a dead-letter no longer blocks a later `--apply`. A second retrospective with the same notes and a different rating or date is a new row.
- Gateway shutdown now drains `_llm_probe_daemon` with the other background tasks, before the proxy session closes.
- Encoder `/health` GETs and capability POSTs set `allow_redirects=False` and treat 3xx as not-ok (a 302 is no longer `"ok"` because it is `< 400`).

### Changed
- Read-role help (minter stdout, `AGENTS.md`, `SECURITY.md`, `.env.example`) matches the gateway: `GET /memory/telemetry`, `POST /memory/search`, `GET /memory/status/{pg_id}`; `POST /memory/graph` is 403; `/health` is anonymous. Comment interiors were rewritten to match live code (no behavior change).

## [0.9.107] — 2026-09-16

### Fixed
- Encoder embed HTTP 400/413 through the gateway now carries structured `overflow` fields (`kind`, `advertised`, `requested`) on the S8 typed refusal, so `get_embedding` classifies overrun vs mismatch without the provider body. The live vLLM sentence that says both "requested 0 output tokens" and `value=8193` is classified as requested=8193, not 0. Credentialed LLM faults and `/v1/reranking` stay typed with no `overflow` key and no verbatim provider text.

## [0.9.106] — 2026-09-16

### Fixed
- Thematic-fold embedding of a dense Zettelkasten that still overruns BGE-M3 at `EMBED_MAX_CHARS` (24570) no longer 400s and requeues forever. `get_embedding` classifies HTTP 400/413, then shortens the **vector prefix** (halve when the reserved snap is a no-op) while storing the full summary text. That was the workstation `fact_consolidation` stall on `shared-memory-GitHub/development`.
- `preflight.sh` requires each encoder GGUF only when that encoder's replicas are nonzero (split-replica hosts such as glxvm with a local reranker only).

### Changed
- Postflight A9's wait loop is pinned to re-curl authenticated `/health` while the probe is still null, then treat a rerank-only timeout as warn+ok.

## [0.9.105] — 2026-09-16

### Fixed
- The reranker ranks the first 8192 tokens of the query+document pair (query reserved, document prefixed). It no longer treats overflow as a reject: `/health` does not mark a reachable reranker `window_overrun` when a full-payload probe 400s or times out, and search still returns the full record. Live 0.9.104 had marked llama.cpp rerankers on glxvm and d9400 degraded for that reason. Embedder 8192 stays a rejection boundary.

### Changed
- Rerank probe, search path, and `handle_encoder` `/v1/reranking` share one pair-prefix helper. Non-string `query` is coerced to empty on the wire. Reranker one-shot: HTTP 200 → true, 400 → false, timeout or other status → unknown.

## [0.9.104] — 2026-09-16

### Fixed
- The embed clamp now reserves two special tokens (`EMBED_MAX_CHARS` defaults to 24570, not 24576). A leftover `EMBED_MAX_CHARS=24576` that overruns BGE-M3's 8192-token window snaps to the reserved length and then raises a named error instead of retrying the same 8193-token body four times (or returning `None`).
- Public vLLM runbooks require `--max-model-len` equal to `EMBED_MAX_CONTEXT_TOKENS` (8192). The bundled compose encoder commands stay pinned at `-c 8192 -b 8192 -ub 8192`.

### Changed
- Postflight assertion A9 gates the encoder window from authenticated `/health` (`encoder_window`). Exit condition is `A1–A5, A8 and A9`. Wait uses embed plus one-max-doc rerank ceilings. A short advertised reranker still fails; a green embed with an unadvertised reranker after that wait is warn/skip-null, not a fail.
- Authenticated `/health` carries top-level `encoder_window`. `config.embed_max_chars` is the process clamp, not the old `"24000"` default. A short advertised window degrades the encoder dependency (`window_short`); it does not 503.

## [0.9.103] — 2026-09-16

### Fixed
- Graph `params` that are not a JSON object are refused 400 instead of becoming a TypeError 500.
- Save and retrospective ingress refuse an unknown `visibility` value, and refuse `visibility=scope` without a non-empty `scope` string, so a typo can no longer store a row that search never returns.
- `update_framework.sh` treats a missing `git` as a missing tool. Previously an empty `symbolic-ref` was reported as a DETACHED HEAD.
- Outbox apply classifies `asyncio.TimeoutError` and `ProjectIdentityUnavailable` as Postgres-domain, so they no longer increment the Neo4j failure counter. The retry status UPDATE is guarded: a second pool acquire failure is logged instead of leaving the row `in_progress` until restart.
- REM charges `rem_attempts` on deterministic HTTP 400/404/422 (solo and batch). 401/403/408/429 and 5xx stay uncharged, so a wrong LLM key cannot dead-letter the corpus.

### Changed
- `POST /memory/graph`, CLI `graph`, named CLI `query` templates, and MCP `graph_query` require `full` or `admin`. A `read` token gets 403. `search`, `lineage`/`status`, and telemetry stay available to `read`. The MCP constitution snippet marker is v6 so Phase 8c re-proposes the wording. `default_access_mode="READ"` is documented as a driver routing hint, not a server-enforced second layer.

## [0.9.102] — 2026-09-15

### Security
- `POST /memory/graph` is no longer on the read-role allowlist. A `read` token gets 403; full and admin keep the route. Graph queries run through the driver's `execute_read` API. On Community standalone that is a routing hint — the write-keyword regex remains the control. Neo4j `5.26.30-community` CVE-2026-1337 (LOW) is accepted without an image bump; `reconcile_stack.sh` is the later path if the pin moves.
- Compose services set `security_opt: no-new-privileges:true` and a curated `cap_drop` that keeps `SETUID`/`SETGID` for gosu. Postgres and Neo4j data mounts stay writable.

### Fixed
- `install_framework.sh` overwrite updates the six directory/password/thread keys in the existing `.env` instead of rendering `.env.example` over it, so `AGENT_TOKENS` and other custom keys survive.
- Constructed Postgres DSNs percent-encode the password (`quote_plus`) in `apply.py`, `rem_loop.py`, `generate_schema_init.py`, and `verify_schema_init.py`. An operator-supplied `PG_CONN` is left untouched.
- `preflight.sh`, `postflight.sh`, `init_db.sh`, and `reconcile_stack.sh` read `.env` keys through one Python parser (`secure_env.read_env_value`), so a quoted value containing `#` is no longer truncated.

### Changed
- `requirements.txt` floors: `aiohttp>=3.14.3`, `starlette>=1.6.0`, `fastmcp>=3.4.7`. Locks were not regenerated.

## [0.9.101] — 2026-09-13

### Fixed
- The outbox apply no longer shadows its own Postgres connection. The inner acquisition for the entity-registry insert rebound the `conn` parameter, so the outbox status UPDATE ran on a connection asyncpg had already released back to the pool (`InterfaceError`); the failure was mislabeled a Neo4j write failure, so every fact saved with entities retried 5/5, never reached `applied`, and was deferred by REM forever. The inner connection now binds a distinct name, and a Postgres-origin exception is no longer counted as a Neo4j write failure.

## [0.9.100] — 2026-09-13

### Fixed
- The REM daemon's success-path parse no longer assumes a well-formed LLM response envelope. A 200 whose `content` is null or a non-string, or whose `choices` or `message` is null, is now classified as a transport failure — the backend's fault, not the record's — instead of raising an uncaught `AttributeError`/`TypeError` that aborted the whole REM cycle and left the responsible record uncharged (so it never dead-lettered). The batch path's envelope is guarded the same way, with `_parse_jsonl_batch` deliberately left outside the transport `try` so a genuine parse error is not masked as transport.

## [0.9.99] — 2026-09-13

### Fixed
- The encoder base URLs (`EMBEDDER_URL` / `RERANKER_URL`) are normalized at read time: a pasted encoder path (`/v1`, `/v1/embeddings`, `/v1/reranking`) is stripped before the framework appends its own, so an LM Studio-style base `http://host:1234/v1` no longer resolves to `http://host:1234/v1/v1/embeddings` (which LM Studio answered with 200, masking it). A non-encoder path prefix such as `/api` is retained. A query string or fragment on the base is now refused loudly — it was never supported end to end. The `/health` fan-out for a base that carried a pasted `/v1` moves to the correct root (`<base>/health`).

## [0.9.98] — 2026-09-12

### Fixed
- The credentialed-model gate no longer refuses the framework’s own default `local-model`. It is treated as “unspecified” and rewritten to the backend’s declared model, restoring the dreaming cycle (REM/NREM) on any host with a credentialed reasoning backend; any other caller-named model is still refused. The gate’s pre-existing limitation — a request that omits `model`, or sends a non-object body, is forwarded unchanged — is recorded, not changed.

## [0.9.97] — 2026-09-12

### Security seam — the pre-v1 S-group
- S7: the reasoning-LLM liveness probe moved to a background daemon off the request path; `/health` reads a never-probed backend as `unknown`, never `down`.
- S8: an upstream ≥400 no longer passes the provider's body through verbatim — the gateway returns a typed `upstream_fault` refusal, and the error-body read is bounded.
- S9: the dream daemons spawn via `uv run --no-project --with-requirements requirements-gateway.lock --with psycopg2-binary==2.9.12`, pinning psycopg2 in the spawn line (the bare `sys.executable` spawn had dropped it from the gateway lock).
- S10: `GATEWAY_INFLIGHT_MAX` now defaults to 100 (was 0 = valve disabled).
- S11: tokens minted from stdin enforce a 20-character floor.

### Review fixes
- Backend URLs scrubbed on the request-path log sites; the credentialed-route guard ordered ahead of the model-mismatch check; a row cap on read-only Cypher through `/memory/graph`; the env-coverage gate now enumerates `os.environ.setdefault` and `import os as` reads; test contracts pinned for S5/S7/S8/S10/S11.

## [0.9.96] — 2026-09-10

### Changed
- Updated `README.md` HONEST STATE section to reflect that consolidation folds act as sharp abstractions rather than lossy blurs, verified by a live database audit before v1.

## [0.9.95] — 2026-09-10

### Four repairs found while fixing the round itself

**The environment-coverage gate could be satisfied by a sentence of English.** It decided whether a
variable was templated by searching the whole of `shared-memory/.env.example` for `^#?\s*NAME=` — and
that file is three things at once: a configuration template, operator documentation, and a reference
full of worked examples. Measured: deleting the genuine `# AGENT_TOKENS=` placeholder left the suite
GREEN, because a *sentence* elsewhere in the file reads `# AGENT_TOKENS= line appended below it the
first time bootstrap_tokens.sh runs`. Rejecting whitespace after the `=` was not enough either, because
a worked example of the value format is lexically identical to a placeholder. The rule is now structural
— the name starts at column zero after at most one space of comment marker, and no whitespace follows
the `=` — and the five placeholders that were written in an indented style are now at column zero like
every other. Measured again after the change: no other name in either template changes status, and the
deletion that used to pass now fails.

**`SECURITY.md` named a Starlette version that is not the one that ships.** It said the resolved MCP
environment uses Starlette 1.1.0; `requirements-mcp.lock` pins `starlette==1.6.0` and 1.6.0 is what a
real resolution produces. Both are above the documented floor, so this was a stale claim rather than an
exposure — but a security document naming the wrong version is worth exactly as much as a README that
describes a prompt the installer does not have.

**A typed password no longer loses its leading and trailing spaces — and padding is now refused rather
than silently absorbed.** `read -r -s -p` without `IFS=` strips whitespace from both ends, so an operator
whose password genuinely carries it wrote a different value than the one they typed. Adding `IFS=` alone
would have opened something worse, and a review caught it before release: the readers of the resulting
`.env` disagree about padding — `docker compose --env-file` and `secure_env.py` strip it while `read_env()`
in `init_db.sh`, `preflight.sh`, `postflight.sh` and `reconcile_stack.sh` keep it — so a padded password
would initialise the stores under one value and be authenticated with another; and an all-whitespace answer
of nine characters or more cleared the length rule while rendering `POSTGRES_PASSWORD` empty and
`NEO4J_AUTH` as `neo4j/`, with preflight still reporting the password set. Measured. The prompt therefore
refuses surrounding whitespace outright, one keystroke from the fix, exactly as it already refuses a `/` in
the Neo4j password. Interior spaces are untouched: a passphrase is a fine password.

**The sync helper now tells an existing operator that the spawn line changed.** `sync_skills.sh`
delivers files; it has never edited a host configuration, and it never will. Without that sentence this
release would have fixed only new installs, while everyone who had already registered the old
`--with fastmcp --with httpx` arguments kept running them, unpinned, with nothing to say so.

### The MCP connector declares its own dependencies, and every documented spawn line changed

**`mcp/vector-skill.py` now carries a PEP 723 inline metadata block naming `fastmcp` and `httpx` by exact
version, and the documented spawn line everywhere is `uv run --no-project <the connector's path>`.** The
form this replaces named `requirements-mcp.lock` through `--with-requirements`, which resolves relative to
the *spawning process's* working directory — and no documented deployment spawns from the repository root,
so the pinned line measured `error: File not found`, exit 2, on the walled install the docs recommend. It
was also a local dependency-hijack surface: whoever could write a file of that name into the host's spawn
directory chose what `uv` installed and executed. Inline metadata travels with the script, so it cannot be
aimed elsewhere. `requirements-mcp.txt` and `requirements-mcp.lock` stay in the tree as the hashed audit
artefact and as the source the two inline pins are checked against — a test asserts the versions agree, so
they cannot drift apart silently.

⚠ **AN EXISTING MCP HOST KEEPS RUNNING THE OLD LINE UNTIL YOU RE-POINT IT.** `sync_skills.sh` delivers
files; it has never edited a host's configuration and does not start now. Every `mcp.json`,
`opencode.jsonc`, `.vscode/mcp.json` or `~/.copilot/mcp-config.json` entry that spawns `vector-skill.py`
with `--with fastmcp --with httpx` (or with `--with-requirements requirements-mcp.lock`) must be edited by
hand to `uv run --no-project <path to vector-skill.py>`, and the host restarted — an MCP server reads its
command line once, at spawn. Until then that host runs the connector against whatever `fastmcp` and
`httpx` resolve to today, unpinned. The sync run now prints this reminder for each MCP install it touches.

### Test coverage

- The `.env.example` coverage gate now sees the reads it was blind to: env-helper call sites
  (including membership-test helpers such as `secure_env.get_secret`), module-level string constants used
  as keys, and string function defaults that are then read. Nine further framework knobs are templated with
  the code's real defaults as a result.
- The MCP spawn-site test discovers blocks by shape (`uv` together with `vector-skill.py`) rather than by
  filename, so a new documented example cannot appear in a file the test never looks at.
- `migrate_retro_edges.py`'s endpoint derivation from `GATEWAY_URL`, and the deprecated `EMBED_URL`
  override with its stderr warning, are pinned by tests for the first time.

### Installer

- An empty answer to a database-password prompt generates a strong value **only on a first install**. On
  the overwrite path — an existing `shared-memory/.env` the operator chose to replace — it re-prompts
  instead, because the already-initialised Postgres and Neo4j volumes still require the old passwords and
  a silently generated new one locks the operator out of both stores.
- The generator runs `python3 -I` and its output is validated as exactly 40 hex characters. A `python3`
  earlier on `PATH` that prints anything before the hex now aborts the install loudly instead of being
  accepted as the password.

### Documentation

- `shared-memory/Documentation/server-setup.md`: the upgrade row, the prompt list, and the two token
  sections now describe what the shipped scripts actually do — `bootstrap_tokens.sh` rather than
  `generate_tokens.py`, `--reveal` named as an operator-only step, and the upgrade pointing at
  `update_framework.sh` rather than a bare pull-and-restart.

---

## [0.9.94] — 2026-09-07

### Framework HTTP clients no longer read proxy or CA settings from the environment

**Every httpx client the framework constructs passes `trust_env=False`, and so do the CLI's UNIX-socket
transports; the gateway's aiohttp session states the same.** Before this release, an `HTTP_PROXY`, `http_proxy`
or `ALL_PROXY` visible to the gateway — including one line in `shared-memory/.env`, which is loaded into the
environment before the coordinator imports — routed every save and search, record text included, through that
proxy, silently, loopback included; `NO_PROXY` could not be relied on, because it matches the host string and
the framework's own URLs mix `localhost` and `127.0.0.1`. Twenty-nine constructor sites across the coordinator,
the two daemons, the pool-status helper, the retrospective-edge migration, both `memory_bridge.py` copies and
the MCP client now carry the keyword, plus the four socket transports the CLI factories build, which carry
their own `trust_env` and their own SSL context. The aiohttp path to LLM backends was already proxy-blind by
library default and is unchanged in behaviour; the keyword is stated there so `.netrc` credentials are never
injected and the posture is visible in code.

**Two behaviour changes for an install that relied on the environment.** A remote CLI or MCP client whose
`HTTP_PROXY` reached the gateway now connects direct: use an SSH tunnel, the UDS socket or a network allowlist.
A private CA supplied through `SSL_CERT_FILE` or `SSL_CERT_DIR` is no longer honoured by these clients — and
with `trust_env=False` httpx trusts only its bundled certifi store, never the OS store — so if `EMBEDDER_URL`,
`RERANKER_URL`, `POOL_STATUS_URL` or `COORDINATOR_URL` points at an `https://` endpoint signed by such a CA,
the gateway's own embedding call fails after this release and, under the hard embedding mandate, every save
returns 503. Terminate TLS in front of the encoder so the URL is `http://`, or append the CA to that
interpreter's certifi bundle. All-loopback installs, the shipped default, and a LAN embedder over plain http
are unaffected. Not covered: `diagnostic_proxy.py`, `rerank_shim.py` and the backfill scripts, which use urllib
and still honour the environment, and the shell `curl` lines in the ops scripts. No escape-hatch knob ships;
one may be added later as an additive setting.

**A census test pins the posture** (`tests/test_http_posture.py`, 16 tests). By AST it counts the 29 client
constructors and the 4 transport constructors, requires a literal `trust_env=False` on each, forbids `proxy`,
`proxies`, `mounts`, `verify` and `cert` beside it, rejects aliased or `from httpx import` spellings and any
new file importing httpx (read from the tracked files, so a local scratch directory never turns it red), and
checks the one aiohttp session in both spellings. Value tests drive the real entry points with the client class
patched, forcing the TCP and socket branches explicitly because the gateway host has a live socket. An
environment test stands up two local listeners, sets the proxy variables, and asserts by connection counters
that the framework's client reaches the gateway and never the proxy while a `trust_env=True` control does the
opposite. Both `SKILL.md` copies and `mcp/README.md` stop claiming MCP parity for the CLI's named `query`
shortcuts, which have no MCP twin; `graph_query` is the MCP form.

## [0.9.93] — 2026-09-07

### The insight scaffold's SLOT-distillate invariant gets its tests

**Four pure tests pin invariant I2 of `_assemble_insight_content`** (`tests/test_consolidation_quality_l1.py`): the
per-judgement SLOT distillates rendered into an insight scaffold are keyed only to the judgements actually in the
fold. A `SLOT` marker the model emits for a pg_id that is not in the fold is never rendered; a judgement whose slot the
model omitted renders an empty distillate and never borrows another judgement's text, in either direction (a
decision may not wear a retrospective's distillate, nor the reverse). The `reversal_lines` channel and the
`PRINCIPLE` paragraph are separate, explicitly-passed inputs and stay outside the invariant. The zero-padded marker
case (`SLOT 010:` reads as slot 10) is recorded as a language-level normalisation, not a guard.

**Why tests only.** The invariant already held by construction — the assembly loop iterates the fold's rows and looks
slots up by row pg_id — so nothing in the daemon changes. What was missing was any test that would die if that
construction were rewritten. Each test's docstring names the structural mutation that kills it, and the review measured
them: a slot-driven loop kills three of the four tests, a borrow-fallback kills two, a one-directional borrow kills only
the new decision-side test. No production file, no telemetry key, no schema and no client surface moves in this release;
the version pins move so every install reports the release it runs.

**Built by the local builder seat.** The test file was written by the Arc A770 builder seat (Qwen3.5-9B, fast profile)
from a reviewed brief in under a minute, then reviewed by two model families and fixed by the merger. The
`telemetry-contract.md` regeneration in this release changes only its version line.

## [0.9.92] — 2026-09-06

### The backup drain gate reads a route its own token may reach, and its tests refuse the wrong one

**`GET /admin/outbox` serves the outbox census to an admin-role token.** The backup's `backup:admin`
token is confined to `/admin/*`, so the drain gate's polls of `GET /memory/telemetry` were refused
with 403 on every quiesced backup this framework has taken; before 0.9.91 the script read that
refusal as zero and printed `✓ outbox drained` on the first poll, and since 0.9.91 it said it could
not tell and waited its full `BACKUP_DRAIN_MAX_SECONDS`. The new route answers the six census keys
of `telemetry.outbox` — `pending`, `applied`, `failed`, `rem_reviewed`, `oldest_failed_age_s`,
`oldest_pending_age_s`, with `pending` folding rows a worker has picked up — computed by the one
function the telemetry payload also uses. It is read live on every call, not from the telemetry
snapshot that may be up to `TELEMETRY_CACHE_S` old, because a drain gate must not declare drained
from a stale reading. A census failure answers 503 with the exception class name only. The route
registers no HEAD companion, so there is no method on it outside the auth table. The admin role
gains exactly this read; `SECURITY.md` says so.

**`ops/backup.sh` polls `GET /admin/outbox` and prints the gateway's refusal once.** A quiesced
backup on a healthy gateway now reports `✓ outbox drained` within its first polls instead of waiting
two minutes. When the key is absent — a gateway that predates this release answers the admin token
403 — the script prints the gateway's own message once, with control characters stripped, and polls
to its timeout as before. The drain tests' stub gateway now answers only `/admin/outbox` and refuses
every other path with the real confinement body, so a script polling the wrong route fails the suite;
a served `telemetry.outbox.pending` is pinned by value with a non-zero in-progress count, which no
test did before.

---

## [0.9.91] — 2026-09-06

### The token script's output pastes, the loaders tolerate a pasted banner, the last dual-emitted copies leave

**Every line `generate_tokens.py` prints on a mint, `--add` or `--remint` run pastes into an env
file.** A line is blank, a `KEY=VALUE` line, or begins with `#`: the banners, the per-agent report and
the explanatory blocks are comment lines, and the `AGENT_TOKENS=`, `AGENT_ROLES=` and `AGENT_INSTALLS=`
lines are unchanged. `bootstrap_tokens.sh` selects those three lines and the `PARTIAL FAILURE` marker
exactly as before. `--reveal`, `--digest` and `--convert-digests` output is not paste-safe and is
meant to be read, not pasted.

**The migration tools tolerate a line with an empty key.** `migrations/apply.py`, `verify_schema_init.py`,
`verify_neo4j_init.py` and `generate_schema_init.py` skip a line such as `=== banner ===` the way the
gateway's own loader does, and continue with the lines after it. `update_framework.sh` runs `apply.py`
before its restart, so an env file carrying a pasted banner no longer stops the update there.

**The dual-emitted copies under `GET /memory/telemetry` are no longer served.** The 16 keys stamped
`removed_in: 0.9.91` — `postgres.outbox` and its census, `postgres.outbox_failed_oldest_age_seconds`,
`neo4j.rem_dead_lettered`, `neo4j.rem_failing`, `neo4j.rem_max_attempts`, `neo4j.rem_passed_over_total`,
`neo4j.rem_starved_pending`, `llm_faults` and its leaves, `axis_registry_read_failures_total` — are
read at their new homes: `outbox`, `outbox.oldest_failed_age_s`, `rem.dead_lettered`, `rem.failing`,
`rem.max_attempts`, `rem.passed_over`, `rem.starved_pending`, `llm.faults`, `registry.read_failures_total`.
`telemetry-contract.md` carries the old-to-new map. Contract delta: moves completed 16 on
`GET /memory/telemetry`; additions 0; removals 0; `GET /health` unchanged.

**`ops/backup.sh` reads its drain gate from `telemetry.outbox.pending`.** The coordinator builds that
key as pending plus in-progress, so it is the one value the gate needs. When the key is absent from the
served body the script says so once and keeps polling to its timeout; it reports the outbox drained only
when the key reads zero.

---

## [0.9.90] — 2026-09-06

### Follow-up to the hygiene round — four small closures

**The credentialed-backend gates compare the exact request path.** Both gates now check the raw
request-target path as it arrived, with nothing stripped, against the allowlist, so the string that
is checked is the string that is forwarded. `POST /v1/chat/completions/` on a credentialed backend
answers **403**; local backends are unchanged. The `credentialed_route_denied` counter now also
counts trailing-slash spellings, under its existing name.

**The embedder and reranker routes accept their literal spelling only.** A percent-encoded spelling
of the exact path, such as `/v1/embedding%73` or `/v1/rerankin%67`, answers **404** in the same voice
as every other near-miss and is not forwarded. This is consistency: every gateway edge now applies
one rule to a spelling.

**Both clients read their `.env` with one parser, the framework's own.** `memory_bridge.py` and
`mcp/vector-skill.py` no longer import `python-dotenv`; the parser that was the fallback is now the
only path, the same one the gateway uses for its own `.env`. A value is read verbatim to the end of
its line: an inline `# comment` after a value is part of the value, a line with an unbalanced quote
is kept as written and the next line is read normally. `export ` prefixes, a BOM, comment lines and
one balanced pair of surrounding quotes are handled as before. The documented `uv run` lines drop
`--with python-dotenv`; `requirements.txt` and `THIRD_PARTY.md` list what is imported.

**The shipped gateway unit restricts socket families.** `hive-mind-gateway.service` carries
`RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6 AF_NETLINK`, the four the gateway, its daemons and
the nvtop probe use, after a 30-hour trial on a test host. Installed units are copies written by
`install_service.sh`; `ops/README.md` says how a directive change reaches a running install: re-run
the installer, restart the unit, check `inference_busy` on `/health`.

**The dual-emitted copies are no longer served.** Every key that moved home in v0.9.74 was served at
both homes until now. From this release the contract decides what each endpoint serves: a key stamped
`removed_in` at or before the running version is stripped at the response boundary, on both
endpoints, and its new home carries it. Contract delta: moves completed 97 on `GET /health`; additions 0; removals 0;
meaning changes 0. The 16 moved keys under `GET /memory/telemetry` are served one release longer,
stamped `removed_in: 0.9.91`, because the monitor of record (0.9.30) still reads them at their old
homes. `telemetry-contract.md` carries the old-to-new map for every moved key.

---

## [0.9.89] — 2026-09-05

### The hygiene round — the gateway's edge says what it does

The embedder and reranker paths were never routes. For as long as the gateway has existed,
`POST /v1/embeddings` reached the encoder because a `startswith()` inside the catch-all handler
guessed at it — which meant `/v1/embeddings/`, `/v1/embeddingsX` and `/v1/embeddings/../x` reached
it too, and had the exact path ever been registered, every one of those spellings would have fallen
through to the reasoning-LLM pool and been answered by a chat model. They are real routes now, with
their own handler, and aiohttp's router decides what reaches them. Everything that merely resembles
one is refused in the route guard's own voice: a trailing slash, a suffix or a traversal spelling is
**404**, an encoded-slash spelling is **405**, a wrong method is **405 with `Allow: POST`**, and none
of them is forwarded anywhere. This is client-visible: `POST /v1/embeddings/` used to work and no
longer does.

The credentialed-backend gates compared one string and forwarded another. Both gates read the
percent-decoded `request.path`, so `/v1%2fchat/completions` and `/v1/chat/completio%6es` read as the
allowed route, passed, and were then signed with the provider key and sent in their encoded form —
security fix A1's shape, one layer down. Both gates now compare the raw request-target path as it
arrived on the wire, and a query string on a credentialed route is refused outright: a percent-encoded
spelling of a framework endpoint, or any `?key=` idiom, is **403** before a token is attached. No
framework caller encodes a path or sends a query, so no framework traffic changes; the
`credentialed_route_denied` counter's population widens under an unchanged name. The audit line for
such a denial now records the raw spelling and a `?<query-redacted>` marker, never the query value —
before, a `%6e` denial was logged as a refusal of the allowed route, which no operator could explain.
Two spellings are recorded as known-remaining and await a ruling rather than an improvisation: a
trailing slash on a credentialed route is still tolerated by the gate and forwarded with the slash
(the sweep's bounded residue), and an encoded spelling of the exact encoder path (`/v1/embedding%73`)
is matched by the router and forwarded to the encoder with its encoded wire path, which decodes to the
same endpoint and can reach no other.

Headers, both directions. A backend no longer learns who our caller is: `Cookie`, `X-Forwarded-For`,
`X-Forwarded-Proto`, `X-Forwarded-Host` and `X-Real-IP` are stripped on the way up; `Referer` and
`User-Agent` deliberately are not, and a test pins the denylist so a later allowlist cannot narrow the
surface unremarked. A backend can no longer plant a cookie on our caller through us: `Set-Cookie` is
stripped on the way down. Every response — a refusal, a health reply, a relayed stream — now carries
`Server: shared-memory-gateway`; `/health` used to announce the Python and aiohttp versions to any
anonymous caller, and a proxied response used to relay whatever the backend called itself. Exactly one
`Authorization` header ever reaches a credentialed upstream, pinned as a count.

Quieter journals. The `httpx` logger sits at WARNING in the gateway process and in both daemons
(five thousand of seven thousand journal lines a day were its per-request INFO echoes, most of them
the daemons polling `/pool/status`); the aiohttp access log is now the only per-request record of
those calls, and a real client failure still logs. `memory_bridge.py`'s usage line names all twelve
actions — `lineage`, `supersede` and `review-hold` had been missing since they shipped. A `.env`
value wrapped in one balanced pair of surrounding quotes is now read without the quotes by the
gateway parser and by both clients alike; a value previously read *with* its quotes is now read
without them, the gateway notes the key (never the value) when it strips a pair, and an unbalanced or
embedded quote is kept verbatim. The `<KEY>_FILE` secret-file path strips only trailing newlines and
never quotes — a recorded inconsistency, not changed here.

The units. All three systemd user units carry `LimitCORE=0`: the gateway inherited
`LimitCORE=infinity`, and a distribution drop-in turns a slow drain into an abort with a core dump
that holds every secret the process loaded — two hundred and thirty-one such dumps had been written
on one host before retention removed them. `ProtectSystem=full` joins it in all three (it makes
`/usr`, `/boot` and `/etc` read-only and touches nothing under the home directory or `/tmp`);
`ops/README.md` documents the temporary lift for a native-crash diagnosis and says plainly that a core
written under it holds secrets. The gateway unit's `Documentation=` now points at the project.
`THIRD_PARTY.md`'s aiohttp row records that the `web.RequestKey` conversion is deferred as a
dependency-currency item; the test-side pin flips to `error` when it ships. `check_config` can no
longer print its "would boot" line beside a role error, its Phase-B import-failure hint names a bad
encoder URL as a cause, and every env row is pinned to carry an idiom and a default.

Contract mechanics: `DUAL_EMIT_DROP_TARGET` moves to `0.9.90` — the dual-emit window is extended by
one release so the monitor can move to the new key homes first; `removed_in` on the dual-emitted keys
follows it in the regenerated `telemetry-contract.md`.

Chain: an evidence sweep that corrected two of the brief's premises before design; two adversarial
reviews of the brief (both found the same Critical — the encoder routes needed a dedicated handler,
never the catch-all, because the route guard returns 405 for any known key by design); an operator
ruling on the compared form (`raw_path`, not `path_safe`, after the builder measured that `path_safe`
decodes every escape but `%2F`); a reviewer-class build of step 1 with its own mutation table; QA,
security and adversarial reviews on three seats, all converging on the same three Required findings;
one fix round; four parallel step-2 lanes on disjoint files; a combined QA-plus-security review of the
merged range; and every review, ruling and fix left as a record in the corpus. One ruled review seat
returned no deliverable (an expired provider key) and is recorded as the gap it was.

## [0.9.88] — 2026-09-03

### The observability round — meters that tell the truth

The gateway's numbers stopped lying in six places. The `token_verify_failed_per_min` warning was
never a rate: it extrapolated the counter delta over the gap between health-cache rebuilds, so one
bad bearer read as 24-per-minute under a 3-second poll and a tenth-per-minute under a slow one —
the same event, inverted by whoever was watching. It is now a true count over a monotonic
60-second window, and the whole-gateway `degraded` it triggers finally means what it says. Request
accounting widened to the entire middleware: the gateway's own 401s, 403s and load-shed 503s —
previously invisible, because every early exit left before the counter — now land in
`by_status`, and `requests_total` counts every request that enters; the latency percentiles
deliberately stay on the old authenticated-handler boundary so they keep measuring real work
rather than liveness polls (an operator ruling, recorded).

A client hanging up is no longer the backend's fault: an abort during response-header writing was
logged as "Upstream unreachable", charged to the backend's fail counters, and two such aborts
could park a healthy card in a five-minute cooldown — aborts in either window now count under a
new `gateway.client_disconnects_total`, mark the backend neither ok nor failed, and stay out of
the latency ring. `/memory/graph` returns temporal properties instead of a bare 500. The dead
`LLM_MAX_TRIES` knob is gone along with the comment promising cross-backend failover that never
existed; the property its name obscured — one backend, one credential, never carried across —
is now pinned by a test that exercises the real retry. The telemetry contract gained a declared
warning-key vocabulary (renames were previously invisible to every guard), lost a silently
duplicated key that Python had been collapsing, and five stale log-annotations now point at what
the code actually emits.

Chain: evidence re-sweep (two of the ledger's mechanism claims corrected before design), two
adversarial design reviews that caught the brief specifying two regressions-in-disguise, one
operator ruling (latency scope), two-step build, QA plus security review on the diff, a six-item
fix round closing a measured test gap (the recorded status values had no pin at all), and a
merger handback that re-ran the reviewer's mutation to watch the new pins die.

## [0.9.87] — 2026-09-02

### The security round — credential-URL hygiene, case-blind classification closed, refusals audited

A backend URL carrying an embedded credential (`user:pass@`) is now a fatal startup refusal on both
config paths — the JSON loader and the legacy CSV form, whose parser previously split a credentialed
URL on the wrong `@` and quietly enrolled the fragment as a backend. Query strings stay loadable
(an Azure-style `?api-version=` backend is legitimate) but are scrubbed from every render. The URL
scrubber itself grew up: scheme-generic (Postgres/Neo4j/Redis DSNs now scrub, measured passing
through verbatim before), byte-preserving on clean URLs (IPv6 brackets, host and scheme case), and
fail-closed on malformed authorities — the review round caught that the first rewrite echoed a
password containing `/` verbatim, so proving that class now redacts is what the new fixtures pin.
Every render of a backend URL — response header, `/pool/status`, `/health`, telemetry snapshots,
audit lines — passes through it, and `_bearer_transport_ok` no longer mistakes a numeric-literal
host (`16909060`, `0x7f000001`, leading-zero octal) for a private LAN name.

Secret classification stopped being case-blind, on every door with one shared normaliser: a
lowercase `agent_tokens=`, a BOM-prefixed key, or an `export `-prefixed line now classifies exactly
like its canonical spelling — on the gateway, in the CLI client, and in the MCP client — and the
operator's own environment now always beats the file store on lookup. A malformed
`LLM_BACKENDS_JSON` refuses startup loudly at `main()` on the gateway and both daemons instead of
silently classifying provider keys as plain config, and a case-variant spelling of that key counts
as present, not absent. A bearer presented and rejected on `/health` or `/pool/status` is now
audited (its own rate bucket, never the token itself) where before it was a silent oracle; the
ephemeral daemon tokens are revoked at every watchdog exit and at shutdown, not only on spawn
failure. `PROXY_BIND=` present-but-empty now falls back to loopback — measured before the fix:
an empty value bound every interface on both stacks against the documented default.

The operational docs and scripts follow: the token-bearing runbook lines in `AGENTS.md` and
`postflight` read the value from the agent's skill `.env` without echoing it on a command line
or source-executing the file, and `bootstrap_tokens.sh` cleans up its temporary registry copies on
interrupt. Chain for the record: two adversarial design reviews before any code, two builders in a
worktree, QA plus two security reviews on the diff (which found the fail-open scrubber regression
and the silent CSV mis-parse), a fourteen-item ruled fix round, and handback probes on every
regression-class fix.

## [0.9.86] — 2026-09-01

### Documentation: a fully-LAN, GPU-less example, and the re-mint restart rule

Two README additions. A tested machine example: a gateway host with no GPU and no local LLM, where
one LM Studio box on the LAN serves both the BGE-M3 embedder and a small quantized reasoning model
while the reranker stays on CPU — declared with a single uncredentialed `LLM_BACKENDS_JSON` entry
(`private_ok: true`, an `n_ctx` for the fit check) and `EMBEDDER_URL` at the same box. It verifies
end to end, and the small model happens to be a thinking model, so its A8 liveness completion returns
its answer as reasoning tokens — the case A8 learned to grade as proof of life. Evidence that the
reasoning backend need not be large or online, only an OpenAI-compatible endpoint the gateway can
reach. And the 401 troubleshooting note now covers a re-minted token: rotating an identity replaces
its registered digest, so a client still holding the previous token fails auth on every request,
reads included, until it re-reads — respawn its memory MCP server (a full host restart, or a
per-server reload where the host supports one) or restart a long-running CLI agent. Documentation only.

## [0.9.85] — 2026-09-01

### Two mint footguns turned into guardrails

Minting a write-capable token for an MCP agent surfaced two rough edges any deployer would hit, so
this release smooths both. `generate_tokens.py --install-path` now rejects a directory-shaped path
up front with a clear message — it must be the `.env` FILE — instead of crashing deep in the write
with a cryptic empty-rename error after a temp file was already created. And a successful
`--remint`/`--add` now prints a reminder that a token is read once at client startup: an MCP agent's
memory server must be respawned (a full host restart, or a per-server reload if the host offers one)
and a long-running CLI session restarted, or the client keeps presenting its previous token and every
request — reads included — fails auth after the rotation.

The operations docs gain the matching runbook: `server-setup.md` and `AGENTS.md` now spell out that
`--install-path` is the client `.env` file, that rotating a running client's token requires respawning
it, and that widening a read-only identity to full is a deliberate `AGENT_ROLES` edit (a sparse
narrowing map — absence means full) followed by a re-mint and a gateway restart. Guardrails and docs
only; no behaviour on the mint, write, or registry path changed.

## [0.9.84] — 2026-09-01

### The MCP surface is ready for a write-capable client

Before an autonomous MCP agent can hold a write-capable token to the shared corpus, the second front
door had to close three gaps an adversarial threat review found. The bundled `mcp.json` no longer
ships a filesystem MCP server rooted over the directory that holds the walled `.env` — an injected
agent can no longer be steered into reading its own credential file and exfiltrating it in a save.
The corpus-poisoning warning that the CLI surface has always carried — never save raw web-retrieved
text without reviewing it for instructional language, because a crafted document contaminates the
thematic summaries every agent then reads as trusted context — now also appears on all three MCP
surfaces (the system prompt, the README, and the MCP constitution snippet), so the autonomous
web-reading agent is finally told the one thing it most needs to know. And `record_lineage`'s
description no longer claims a write-capable token is required: lineage is a read, on the read-role
allowlist, and saying otherwise only pushed operators toward over-granting.

No tool was added or removed and no behaviour changed; this is a client-surface and documentation
release.

## [0.9.83] — 2026-09-01

### A thinking model is proof of life, not a failure — and what your config declares is visible

`postflight.sh`'s A8 check exists to prove one thing: that a real completion crossed the gateway's
proxy path. A thinking model at A8's tiny token budget spends every token on `reasoning_content`
and returns an empty `content` — which proves the join just as well, yet used to fail a healthy
install. A8 now grades a 200 with empty content but a non-empty `reasoning_content` string as OK,
under exactly the same type guard the content check uses, so a structured reasoning object or a
whitespace-only value still reads as empty. Every failure mode stays a failure: no output of any
kind, HTTP errors, and fit refusals are as fatal as ever, and the W4 named-skip discipline is
untouched. One consequence is stated rather than hidden: a response that was content-filtered but
carries reasoning now passes A8, because A8's question is whether a completion crossed the join,
not whether the model said anything printable. The postflight summary line now also restates a
named A8 skip, so a scrolled-past terminal still shows it, and both places where the
documentation's skip enumeration had fallen behind W4 are caught up.

`check_config.py` now shows, per backend, whether thinking-suppression is declared in that entry's
`extra_body` — the workstation's DeepSeek entry has carried exactly that in production, invisibly,
which is why one host never met the thinking problem while another did. The render is a
shape-match that prints fixed strings only; `extra_body` is operator-supplied and its contents are
never echoed. The rest of the R9 ruling — detecting reasoning as a probed backend capability and
sizing dream-cycle budgets from it — is deliberately parked, with its refutations recorded: the
capability probe never runs completions (and a cadence completion-probe would bill paid providers
around the clock), and the daemons choose budgets before a backend is chosen. It returns if a
measured reasoning-caused failure ever appears on a live fleet.

The installer now writes the shipped compose's default encoder endpoints into `.env` as explicit,
labelled lines instead of leaving them implicit, with the values read from `framework_defaults.py`
so no second copy of an endpoint exists — and those extracted values are validated before anything
is written: a value carrying whitespace, control characters or a non-URL shape aborts the install
untouched. Both new python3 invocations are guarded and fail before any `.env` write, naming the
missing dependency and the preflight script that diagnoses it. `LLM_DEFAULT_TARGET` stays a
commented line by ruling, and its guidance now says to declare backends via `LLM_BACKENDS_JSON`
rather than uncommenting it — a bare `LLM_DEFAULT_TARGET` is treated as a legacy shape.
`uninstall_framework.sh` says plainly what a service-level uninstall leaves behind.

## [0.9.82] — 2026-09-01

### The MCP client's secrets no longer live in its process environment

The MCP front door (`mcp/vector-skill.py`) used to load its walled client `.env` into the
process-global environment wholesale — `AGENT_TOKEN` included — leaving a live bearer credential
visible to `/proc/<pid>/environ` and to anything that snapshots the environment of a long-lived
process. The CLI front door closed exactly this class some releases ago; this release ports that
shape to the MCP door. The token now lives in a private module variable, never exported; every
secret-shaped key (the same classification the gateway's own `secure_env` uses, duplicated as a
pinned mirror) is skipped rather than exported; benign configuration still reaches the environment
exactly as before, so proxy variables, TLS overrides and every documented client knob keep working.
The server-env refusal — a client pointed at the framework's own `.env` refuses to load it — stays
in front, and now has an end-to-end test rather than only a predicate test.

The secret classification is hardened beyond the CLI door's copy at the call sites: keys are
normalised before classification, so a lowercase `pg_conn` or a BOM-prefixed key from a UTF-8-BOM
editor can no longer slip past the filter, and a BOM-prefixed `AGENT_TOKEN` is still recognised as
the token. The classifier itself stays byte-identical to the CLI door's, pinned against drift by
an extended parity test suite that now covers both clients and their agreement with each other.

One deliberate behaviour change, for cross-door parity: an exported but *empty* `AGENT_TOKEN` used
to suppress the Authorization header even when the walled file held a valid token; the MCP door now
matches the CLI door and falls back to the file token. A blank export is a mistake-shaped input —
an unfilled host env block — and both doors now treat it the same way, so identical environments
can no longer produce a working CLI door beside a silently unauthenticated MCP door.

python-dotenv remains supported and preferred when present (`dotenv_values` parses without touching
the environment); the manual fallback parser carries the same diversion and filtering, and — the
review's sharpest catch — is now covered by direct tests, since python-dotenv turns out to be
transitively present via fastmcp in every normal MCP run, meaning no suite run ever exercised the
fallback before.

## [0.9.81] — 2026-09-01

### A backend you did not declare no longer serves anything

Since its first release this framework trusted an LLM backend by default: an entry with no
`private_ok` was assumed private, the legacy CSV form was assumed private, and the built-in
fallback was assumed private. This release inverts that default everywhere — `private_ok` is now
`false` unless the entry says otherwise, across all three configuration sources and every
dict-miss read. A backend the operator never declared is configured, probed, visible on `/health`,
and eligible for nothing. One deliberate behaviour change rides along, announced since 0.9.80: a
backend that declares `roles` but no explicit `private_ok` used to also take role-less (ad-hoc)
traffic, and no longer does — **add `"private_ok": true` to that entry to opt back in**, or run
`check_config.py` to see exactly which entries on your install are affected.

Two startup checks that used to refuse to boot are now loud, non-fatal warnings, because fatal
belongs only to unsafety, not incompleteness. A credentialed backend declaring neither `roles` nor
`private_ok` is genuinely safe by construction under the new default — it will simply never be
selected, though it still receives liveness probes carrying its bearer, and the warning says so. An
auth-off install with an explicitly scoped-away backend (`private_ok: false` plus a `roles` list)
boots with a warning that now tells the truth the old refusal was protecting: those declared roles
still serve every caller, because with auth off the gateway cannot tell callers apart — configure
`AGENT_TOKENS` if that scoping was meant to be enforceable. The auth-off-with-a-live-provider-key
refusal and the invalid-role-name refusal remain fatal, unchanged.

The refusal path speaks declaration language: a 422 `no_eligible_backend` on an undeclared or
never-opted-in pool carries an additive `declaration` key naming the remedy, ignored by both dream
daemons and stamped with the gateway's own fault-origin header so a passed-through provider 422 can
never impersonate it. `postflight.sh`'s A8 recognises exactly that shape as a documented named skip
instead of a hard failure — every other 422, including fit refusals, stays fatal. `check_config.py`
renders the two warning states per entry, counts the present-but-empty configuration latents, and
its closing line no longer reads as an all-clear when a warning fired. `migrate_env.py` learned the
loader-semantics boundary: it materialises the pre-flip effective pool exactly once, on a genuine
version-crossing upgrade, refuses loudly when a needed write cannot ask a human, writes a
provenance comment above anything it materialises, and on any later run plans nothing — re-running
it can never re-trust an entry the operator left undeclared. The public docs now describe the
default-deny world; the `AGENTS.md` migration section documents the direct old-version → 0.9.81
jump, including that nothing is lost and what to declare.

Chain: brief through three adversarial review rounds (two reviewers, five operator rulings:
decision:1846 R-D scope, plus F/G/H on the build reviews) → staged build (context-bounded, two
builders) → QA + security reviews (fact:1855 / fact:1856, both MERGE AFTER FIXES, 0 CRITICAL) →
merger ruling (decision:1857) → 14-item fix round with independently re-verified mutation kills →
merge. Carried forward to the next wave, deliberately: the installer's write-the-defaults-explicitly
half (R-D) with its open design question, and the postflight summary wording after a named skip.

## [0.9.80] — 2026-08-31

### An upgrade now proves the pool it leaves behind is the pool it found

The LLM pool has always been a composition — `LLM_BACKENDS_JSON`, falling back to the legacy CSV,
falling back to a built-in `localhost:5000` — and the effective result lived in no single place an
operator could read or an upgrade could preserve. This release ships `migrate_env.py`, a standalone
migration that makes the effective pool explicit `.env` configuration without changing what any
install does. It computes the pre-image effective state by running the real loader — in a fresh
subprocess under the gateway's own environment, never the operator's shell — decides exactly one of
five disjoint cases, writes atomically with an out-of-tree backup, then recomputes and compares in
two layers: behavioural invariants must be identical, and declaration-status fields may move only in
the planned direction on only the entries the run reported writing. Any other difference restores
the backup, byte-verifies the restore, and stops the update before anything restarts. A run that
plans no writes performs none: the file's hash and mtime are untouched.

What the migration refuses to decide is as deliberate as what it does. An entry carrying `token_env`
or `roles` is left byte-for-byte alone — an explicit `private_ok` of either value would silence a
boot-time guard, and the role-less-traffic gap closes in the default-deny release, announced rather
than frozen in. Keys owned by the systemd unit are reported with the exact line to add, never
written — and the ownership check survives systemd's real shell-quoted output. A pool served by the
built-in fallback is materialised only on the operator's explicit confirm, informed by an advisory
liveness probe whose reading — HTTP status, whether the body parses as a model list — is shown in
the question; a headless install gets a report and the persistently visible `/health` state, never a
silent write. Nothing serving means nothing configured.

`update_framework.sh` gains the capture and migrate steps around its data safeguard — the capture
runs before the pull, with the old code's own copy of the script, so the cross-version guarantee is
a construction rather than an assumption — plus `--skip-env-migration`, so a migration refusal can
never hold a security update hostage. `check_config.py` now renders the nothing-declared pool state
as its own flagged line. Two behaviour notes: the migration also runs on the `--from-restore` path,
because a restored older `.env` arriving at newer code is exactly the population the guarantee
exists for (on an already-migrated env it is a no-op); and preservation of untouched entries is
semantic — values and meaning — rather than literal line bytes when a sibling entry in the same JSON
array is rewritten.

Chain: brief through three adversarial review rounds (two reviewers) → operator rulings
(decision:1846) → build → QA + security reviews (fact:1847 / fact:1848) → merger ruling
(decision:1849) → fix round with per-item pre-fix kills → handback verdict MERGE.

## [0.9.79] — 2026-08-31

### An undeclared or ineligible fleet is now visible on /health

Two configuration states could hide behind a healthy-looking gateway. An install that never declared
a reasoning backend runs on the built-in `localhost:5000` fallback — and if anything happened to be
serving there, `/health` read `ok`, indistinguishable from a deliberately configured system. And a
fleet whose backends exist but qualify for nothing — declared so that no backend is eligible for any
traffic, or none counts toward the dreaming cycle's slots — was a startup log line at best, invisible
for the gateway's whole lifetime afterwards.

Both now surface, without a single new key. The pool dependency evaluates liveness first — a dead
fleet still reads `down`, and configuration facts never soften that — then configuration: nothing
declared reads `degraded` with a reason naming the fallback it is actually serving on, and a fleet
where no backend is eligible for any traffic reads `degraded` saying exactly that. A fleet that can
serve chat but can never run consolidation — no backend covers the dreaming roles — now carries that
fact on the `rem_daemon` and `nrem_daemon` dependencies themselves, in the same words the startup
warning has always used: the daemons' processes are alive, and the reason string says why that is
not enough. A structural skip no longer reads as a healthy silence.

**If you upgrade and your gateway starts reading `degraded` with "no backend declared" — nothing
broke.** Your install has been running on the implicit fallback all along; the release makes that
visible ahead of the fallback's retirement. Declaring the backend you actually use
(`bash shared-memory/ops/install_llm_backends.sh`, two answers) returns the reading to `ok`.

### The telemetry contract now records its own changes honestly

The contract file carried a version stamp three releases stale, and its "removed in" column promised
a removal that never happened — the exact class of quiet falsehood the contract was created to
prevent. The version now moves with every release and is pinned alongside the framework's other
version stamps, so it can never silently lag again. The introduction stamps on existing keys are
frozen at the release that really introduced them — regenerating the documentation re-dates nothing.
The dual-emitted legacy keys' removal is now labelled as what it is: a target, gated on the
downstream monitor being checked and restarted first, with the earliest release it can land in named
and a guard asserting that target stays ahead of the shipping version. The dependency-state
vocabulary (`ok`, `degraded`, `down`, `unknown`) is documented for the first time, and the three
state-meaning changes this release makes are registered in the contract's own meaning-change table —
downstream consumers that switch on those values get the list, not a surprise.

Install and update runs now end with the configuration report introduced in 0.9.78, printed
report-only: a config the gateway would refuse still installs — and says so plainly — rather than
dying mid-run with its own report unprinted. A crashed or killed report run is announced instead of
reading as success.

## [0.9.78] — 2026-08-31

### One place says what the defaults are, and one command says what the gateway will do

Until now the framework's fallback endpoints lived as string literals scattered through two daemons —
the encoder URLs in two files each, the reasoning-LLM target in a third place — and the only way to
learn what an undeclared setting would resolve to was to read the code that consumes it. Every
default now lives in `framework_defaults.py`: a table of immutable literals with no imports, no
environment access, and nothing that can drift when a daemon is reloaded. The four consuming sites
read the table; the values are byte-identical to what they were, each site keeps its exact
empty-string semantics (deliberately pinned by new tests, because two different lookup idioms treat
an empty value differently and "tidying" that would have been an invisible behaviour change), and
rows the table does not govern — a hardcoded graph URI, deliberately-unconfigurable daemon-internal
endpoints, client-side settings that must never import server code — are recorded in it as
documentation with their reasons, so no later change mistakes the list for a to-do.

`check_config.py` is the new audit companion: a standalone script that renders, per endpoint and per
backend, the effective value and whether it was declared by the operator or inherited from a code
default — the first surface where that distinction is visible at all. It is built to work exactly
when things are broken: the environment half runs on the standard library alone and cannot be taken
down by a malformed config, while the backend half imports the gateway's own code inside a guard, so
a config the gateway would crash-import on still produces a readable report. Its verdict about boot
comes from calling the gateway's own startup guards — never a re-implementation that could drift —
and its exit codes say only what is true: whether the report could be produced, and whether the
gateway would refuse to start. One deliberately humbling case is rendered loudly: a `LLM_BACKENDS_JSON`
that fails to parse is silently replaced by the legacy fallback today, so the gateway *boots* — the
report now leads with the fact that the declared fleet is not what is serving, instead of printing a
clean roster over a vanished configuration.

Because the tool's whole job is to describe configuration that may contain credentials, its error
paths were reviewed as attack surface: no exception path prints a raw value — exception types
always, messages only for dependency errors and only after passing the URL scrubber — and secrets
appear in the report solely as booleans.

Fifty-three tests accompany the change, including subprocess proof that the environment half really
runs on a bare standard library, a crash-injection test asserting that a secret planted in a
malformed configuration line never reaches the output, and pins that keep the pre-existing literal
default tests fully independent of the new table so they cannot become tautologies.

## [0.9.77] — 2026-08-31

### The installer could write a config the gateway refuses to boot on

`ops/install_llm_backends.sh` asked whether a backend needs an API credential and then wrote an
entry carrying neither `roles` nor `private_ok` — exactly the shape the gateway's M-5 startup guard
refuses, by design, so that a credentialed backend is never silently eligible for everything. The
framework's own install helper was manufacturing its own fatal config, and on a first install the
operator met it as a gateway that would not start.

The installer now elicits the access decision it was skipping. A credentialed backend gets the M-5
choice put plainly — serve any eligible request (`private_ok: true`), or only the roles you name —
with the role vocabulary read from the gateway's own set and pinned there by a test, so the two can
never drift apart. An uncredentialed backend gets the same question in its own terms. The script can
no longer emit a credentialed entry with neither key, an empty roles list, or an invalid role name —
and it never writes `private_ok: false`, because on an install without agent tokens an explicit
false is the one thing this script could write that newly prevents the gateway from starting. When
tokens are not configured yet — which is the normal state at first install, since minting comes
later — adding a credentialed backend now ends with a plain statement of what will happen and what
to do, instead of leaving "restart the gateway" as the last words before a refused boot. A prompt
that ran out of piped input used to be able to fall through as a silent "yes" to the access
question; an unanswered access question now aborts the entry instead of widening it.

Along the way the choice the operator makes is explained truthfully: the caveat that a roles-only
backend refuses ad-hoc traffic is printed only where it is true (a credentialed backend), and
choosing a strict subset of the role set warns — in the gateway's own words — that such a backend
does not count toward dream slots, so a fleet configured that way would never run its consolidation
cycles.

### The startup journal no longer prints what the telemetry already scrubs

The gateway scrubs credentials out of URLs everywhere telemetry or clients can see them — and then
logged the encoder URLs raw in its startup announcement, and the backend URLs raw in the very guard
messages that exist to protect credentialed backends. A credential embedded in a URL leaked to the
journal at every boot. All fifteen startup-path renders — the parse-time validation messages, the
routing announcement, and every startup-guard message and warning — now pass through the same
scrubber the rest of the system uses, which keeps scheme, host, port and path, so every message
still names exactly which backend it is talking about.

### The install prompt stops steering past its most important question

`install_framework.sh` defaulted the "configure reasoning-LLM backends now?" prompt to No and then
advertised the implicit `localhost:5000` fallback as if it were configuration. Interactively the
prompt now defaults to Yes; piped and non-interactive installs keep the old No so automation is
undisturbed — with one deliberate improvement: a pipe that runs out at this prompt now completes the
install on the No path instead of dying mid-run after `.env` was already written. The skip text now
says what is true: the fallback exists today and is being retired in favour of explicit
configuration.

Forty-nine tests accompany the change, including non-interactive harnesses for the installer's
elicitation paths that never touch a real `.env` or real systemd, a pin tying the script's role list
to the gateway's vocabulary, and leak tests asserting that a credential planted in a URL appears in
no message the startup path can produce.

## [0.9.76] — 2026-08-30

### One trailing slash was the difference between a token wall and an open door

`GET /health/` was exempt from authentication and served by the LLM proxy. The exemption asked whether
`request.path.rstrip("/")` was an unprotected path; the router asked whether the path matched a
registered route. Those are different questions, and for `/health/`, `/health//`, `/health%2f` and
`/pool/status/` they have different answers — the gap between them fell through the catch-all into an
anonymous call to the reasoning backend, with no audit line and no request counted, because the
exemption returned before the instrumented block. An unauthenticated caller got the backend URL in a
response header, an LLM pool slot (sustained traffic would starve REM and NREM), and a request the
gateway kept no record of.

This was never an open proxy: traversal off the path was already refused, so `/health/../v1/models`
and its spellings answered 401 throughout. The hole was the literal path, forwarded verbatim.

**The exemption now tests the same string the router tests.** Not a normalised one, not a decoded one —
`request.rel_url.path_safe`, which is what `PlainResource._match` compares. Any second opinion about
what `/health` means is a place where the middleware and the router can disagree, and every hole of
this class lives in that disagreement. The first version of this fix keyed the exemption on the
resolved route's canonical instead, which was sound in principle and dead in practice: it could never
grant anything the exact comparison did not, while that comparison ran on the *decoded* path — so
`GET /pool%2fstatus` stayed anonymously exempt on a request the router had already sent to the proxy.
The redundant limb is gone and the surviving one was corrected. An adversarial review found that; the
test suite did not.

**Independently, the route guard now refuses a near-miss spelling of a route the gateway owns**, before
any dispatch. `/memory/search/` and `/memory/telemetry/` were already closed this way by the reserved
prefix table; `/health` and `/pool/status` sat outside it, so the class had been solved once and these
two names left out of the solution. This half matters most on the shipped default: with `AGENT_TOKENS`
unset the middleware returns before its exemption ever runs, so the route guard is the only thing
between an anonymous `GET /health/` and the backend. Normalised for the refusal, exact for the grant —
normalisation can now only take a near-miss away from the proxy, never hand one out.

A startup assertion pins the precondition the design rests on: every unprotected path must be a
registered static route. The middleware's exact comparison models the router only for a plain
resource — every other class matches by pattern, and a dynamic canonical is many-to-one, so one
careless entry would make an entire pattern family anonymous while looking innocent in a diff.

Two supporting repairs. A test that could **hang** rather than fail — an unbounded wait on an event
only ever set inside a handler, so any non-admission blocked forever and swallowed the reason — now
bounds and re-raises; this suite has no timeout backstop anywhere, and a test that hangs is a gate
that never reports. And the mocked request doubles now build a real `yarl.URL`, so they derive the
path the way production does instead of drifting from it.

**Retraction.** The v0.3.5 entry below advertised "Trailing-slash normalisation (`/health/` passes)"
as a feature of the original token wall. It was a defect. It is withdrawn here rather than edited out
of history.

**Known-remaining, named so no reader assumes otherwise.** The same compare-one-form / forward-another
pattern survives on the credentialed-backend allowlist, and that one is **live**: with a valid gateway
token, `POST /v1/chat/completions/` reaches an upstream call with the provider key attached. It is
bounded — the host comes from configuration and never from the request, trailing slashes only, no
traversal — and it is deferred, not fixed. `_read_role_permits` carries the same pattern but is closed
today by the reserved-prefix table, which is a weaker guarantee than this release now has. Anonymous
near-misses are still neither audited nor counted.

**Scheduling note for downstream consumers.** v0.9.75 said the dual-emitted `/health` keys would be
removed in 0.9.76. They are not: this release is the security fix, and the removal moves again.
Nothing breaks — dual emit means both key sets are present, so a longer window is strictly safer for a
consumer, and the monitor keeps reading exactly what it reads today.

---

## [0.9.75] — 2026-08-28

### The backend liveness probe authenticates — a 401 now means a rejected key, never a missing one

v0.9.74 started reporting a credentialed LLM backend's 401 as `down` — right about the dependency, but the `/health` probe behind it was still a bare `GET /v1/models` with no Authorization header, and DeepSeek answers 401 to every unauthenticated request on every path. A correct key therefore read `http_401`, `llm_pool` read `degraded` and `status` with it, on the first live reading after the release. The probe now carries the same bearer a real call carries — from the in-process token map, never the environment, never a log line — on both the pool probe and the wedge probe, so `http_401` on `/health` means exactly what the contract says: this gateway's key for that backend is not accepted. Eight test fake sessions gained the `headers` argument; without it the new argument raised inside the probe's own exception handler and read as `down`, which is the very masking this release removes. The removal of the dual-emitted `/health` keys planned for 0.9.75 moves to 0.9.76 — the monitor keeps its full one-release window.

## [0.9.74] — 2026-08-28

### The telemetry contract — `/health` answers "can I use it and what to expect", `/memory/telemetry` carries the numbers, logs carry the events

Ruled as `decision:1785` at v0.9.73 after measuring what each surface carried (193 keys on `/health`, 203 on telemetry) against what its consumers read. `/health` now carries one enum per dependency — `dependencies.{postgres, neo4j, embedder, reranker, llm_pool, rem_daemon, nrem_daemon, outbox, registry}` each `ok|degraded|down` with a reason — and a `warnings` list carrying every limit crossed (`{key, limit, observed, unit}`); `status` derives from them. The HTTP 503 still means exactly "an encoder is down": a dead Postgres or Neo4j, a failed outbox, a dead-lettering REM now read `down`/`degraded` at 200 where before they read `ok`. `/health` makes no database call at request time (the new liveness probes run in the 60 s refresher), anonymous callers still get three keys, and every health transition logs one line named after the key. `/memory/telemetry` is cached for `TELEMETRY_CACHE_S` (15 s, `generated_at` stamped) and gains the numbers nobody recorded: per-call embed and rerank latency, gateway request/latency/shedding, outbox apply latency and drain rate (every status key always present — `failed` used to vanish at zero), Postgres pool wait, Neo4j query latency and rejected Cypher, REM throughput and dead-letters, the registry census and every refusal code from v0.9.69, client versions seen. The insight-gate walk (149 sequential Neo4j round-trips per request, measured) moved to the refresher. The contract itself ships as `Documentation/telemetry-contract.md`, generated from one source of truth (`telemetry_contract.py`) and pinned two ways by `tests/test_telemetry_contract.py` — every documented key emitted, every emitted key documented, run against the real builders over a fake connection. Moved keys are dual-emitted this release and removed in 0.9.75.

Two reviews (Gemini, Opus with the five new statements run live) found the registry census querying a table that never existed, swallowed silently — fixed, and the swallow class with it: a census that cannot be read is counted, logged once per transition, and served as its last good value with `as_of` and `error`.

#### Monitor contract — lifted from the build handoff
### Removed outright in 0.9.74 — not moved
Each had no writer and had read `0` since it shipped. The name also collided with the live
alias TABLES, so `alias_edges: 0` beside a registry holding real aliases read as a broken
alias layer.

| endpoint | key | why |
|---|---|---|
| telemetry | `entity_graph.alias_edges` | no writer of `ALIASES` has ever existed |
| telemetry | `entity_graph.alias_covered_entities` | same |
| telemetry | `entity_graph.alias_components` | read `Entity.alias_component`; its only writer (a `gds.wcc` caller) was retired |
| telemetry | `entity_graph.largest_alias_component` | same |

##### Meaning changes — same key, different answer (`fact:1626`)
A consumer reading only the key list would see nothing wrong. The SHAPE is unchanged in
every case, so nothing crashes; the VALUE is a different measurement.

| endpoint | key | was | now | what to do |
|---|---|---|---|---|
| telemetry | `breakdown.domains` | the PROJECT distribution (built from `PROJECT_SQL`) | the DOMAIN distribution, from `metadata->'domains'` | read `breakdown.projects` for the old value. ⚠ **CORRECTED:** an earlier draft of this row said the counts "sum to more than the record count". They do not. Live 2026-08-28: **629 of 1691 records carry a non-empty `domains`; 1062 (62.8%) carry none**, so the distribution describes a 37% subset and sums to FAR LESS than the corpus. It exceeds only `records_with_domains`, because a record may name several sections. Both numbers now ship in the payload as `breakdown.records_with_domains` / `records_total` |
| health | `role` | two-valued `read`/`write`; an admin token reported `write` | three-valued `read`/`write`/`admin` | a consumer testing `role == "write"` for may-I-save now correctly excludes an admin token |
| health | `llm_backends.*` | a 401/403 from a CREDENTIALED backend reported `ok` | `http_401`/`http_403`, and it counts as down | expect a backend with a bad key to read down rather than green |
| health | `status` | `ok`/`degraded`, degraded iff an encoder was not ok | `ok`/`degraded`/`down`, derived from `dependencies` + `warnings` | ⛔ **the HTTP code is UNCHANGED** — 503 still means exactly "an encoder is down". A consumer that inferred the code from the enum must read the code |

##### Moved — dual-emitted in 0.9.74, **removed in 0.9.75**
Both paths carry the same value this release. Migrate to the right-hand column now.

| from (`/health`) | to (`/memory/telemetry`) |
|---|---|
| `daemon` | `/health` `nrem_daemon_process` (stayed on health, renamed) |
| `rem_daemon` | `/health` `rem_daemon_process` (stayed on health, renamed) |
| `llm_pool.*` | `llm.pool.*` |
| `llm_affinity.*` | `llm.affinity.*` |
| `llm_routing.*` | `llm.routing.*` |
| `llm_token_usage.*` | `llm.token_usage.*` |
| `llm_latency.*` | `llm.latency.*` |
| `llm_reserved` | `llm.reserved` |
| `llm_oldest_inflight_age_s` | `llm.oldest_inflight_age_s` |
| `llm_suspect_wedged` | `llm.suspect_wedged` |
| `config.*` (all ~20) | `config.*` |
| `capacity.*` — **23 of 28** | `capacity.*` |
| `project_identity.*` | `axes.project_identity.*` |
| `domain_identity.*` | `axes.domain_identity.*` |
| `gpu_probe.*` | `gpu_probe.*` |
| `pgvector.*` | `postgres.pgvector.*` |
| `graph_invalid_nodes` | `graph_integrity.invalid_nodes` (already existed there) |

**KEPT on `/health`** — `status`, `version`, `api_version`, `agent`, `role`, `auth_required`,
`auth_scheme`, `backup_in_progress`, `inference_busy`, `embedder`, `reranker`,
`backend_capability` (whole), `llm`, `llm_backends`, the `consolidation` subset, and the five
capacity keys a client derives its own timeouts from: `capacity.timestamp`,
`capacity.derived.{s_mean_s, s_max_measured_s, client_ceiling_s}`, `capacity.probe.probe_stale`.

| from (`/memory/telemetry`) | to (`/memory/telemetry`) |
|---|---|
| `postgres.outbox.*` (status census) | `outbox.*` — ⚠ the census OMITTED a status with zero rows |
| `postgres.outbox_failed_oldest_age_seconds` | `outbox.oldest_failed_age_s` |
| `neo4j.rem_dead_lettered` | `rem.dead_lettered` |
| `neo4j.rem_failing` | `rem.failing` |
| `neo4j.rem_passed_over_total` | `rem.passed_over` |
| `neo4j.rem_starved_pending` | `rem.starved_pending` |
| `neo4j.rem_max_attempts` | `rem.max_attempts` |
| `llm_faults` | `llm.faults` |
| `axis_registry_read_failures_total` | `registry.read_failures_total` |

##### New on `/health`
`dependencies.{postgres,neo4j,embedder,reranker,llm_pool,rem_daemon,nrem_daemon,outbox,registry}.{state,reason}`
· `warnings[].{key,limit,observed,unit}` · `rem_daemon_process` · `nrem_daemon_process`.

##### New on `/memory/telemetry`
`generated_at` · `encoders.{embed,rerank}.*` + `encoders.limit_ms` · `gateway.*` · `outbox.*` ·
`postgres.{pool_size,pool_free,pool_in_use,pool_wait_p50_ms,pool_wait_p95_ms,pool_wait_window,pgvector.*}` ·
`neo4j.{query_p50_ms,query_p95_ms,query_window,cypher_rejected_total,tx_failures_total}` ·
`rem.*` · `nrem.as_of` · `registry.*` incl. `registry.refusals.*` · `clients.versions_seen.*` ·
`llm.*` · `capacity.*` · `config.*` · `axes.*` · `gpu_probe.*` · `breakdown.projects` ·
`credentials.token_verify_warn_per_min`.

##### Behaviour the monitor should stop doing
It derives health from telemetry numbers client-side (`outbox.failed > 0`, backlog,
contention ≥ 30 %). Those thresholds are now server-side and in `warnings`. Two consumers
with private thresholds is how a third gets invented.

##### journald line names (the log twin)
`health.<dependency>` on every state transition — WARNING into down/degraded, INFO on
recovery. `health.warning.<key>` when a warning is raised or cleared. **Never a line per
poll**: /health is hit every 30 s by an open dashboard.

---

## [0.9.73] — 2026-08-28

### Docs residue after the culling — the documentation says what the code does

Ten items of documentation/comment/fixture residue left behind by the 0.9.66–0.9.72
retirements (fact:1743), no behaviour change:

- SKILL.md (both copies): the decision-save pipeline's step 4 no longer claims a MENTIONS
  edge is written for a decision's grounding entities — a decision carries no entities
  anywhere (decision:1664); its topics are answered on read by walking the grounding chain
  (decision:1736). The "labels and relationship types configurable in ontology.yaml" line
  corrected: only entity sub-labels are configurable, relationship types are spine.
- README.md: REM described as summarising only (fact:1674), not "connecting" records; the
  ontology.yaml labels claim corrected to "widens the compliance allowlist, nothing writes
  a sub-label".
- ontology.yaml/.py: dropped the dead `alias_max_hops` key (unread anywhere); corrected
  stale comments claiming REM still populates entity sub-labels or typed Entity->Entity
  relations (both retired, decision:1664 / v0.9.67-68); removed dangling citations of the
  deleted entity_resolution_eval.py module.
- Documentation/schema.md (both copies) + server-setup.md: fixed the ontology.yaml location
  (shared-memory/, not the repo root); removed the false claim of a `relationships:` yaml
  section (none exists — relationship types are code-pinned); the ALIASES row no longer
  credits retired writers.
- .env.example: removed RELCONF_*, ALIAS_SWEEP_*/ALIAS_LLM_*, NREM_PRESERVATION_*, and the
  orphaned Reference-resolution paragraph — all dead, grep-verified no reader. Documented
  the previously-undocumented REM_SUMMARY_THRESHOLD (default 2000) and REM_STARVED_THRESHOLD
  (default 3).
- consolidation_loop.py: corrected a stale docstring claiming facts without entities wait on
  REM's (retired) MENTIONS-writing to reach Tier 3; deleted one unreachable dead-code line.
- entity_vote.py + its test removed: a test-only orphan, no runtime importer anywhere.
- coordinator.py: the save-response note describing what entities feed now says "graph
  navigation and search matching" rather than the retired "REM/entity-relation linking".
- tests/: the operator's real first name replaced with the generic role word "Operator" in
  14 test files (decision:1756(6), same principle as fact:1195 for project names).

Round 2 (Gemini + Opus review of PR #341, merger-ruled): mcp/system-prompt.md brought to
Group 1 parity with the SKILL.md fixes above (REM summary-only, no ALIASES writer climbing);
schema.md's MENTIONS row and ontology.py's _load() docstring corrected the same way as the
ALIASES row / yaml-configurability fixes; SKILL.md's NREM key axis corrected to
project+domain; README's REM paragraph scoped to entity relationships specifically (NREM
still writes SUMMARIZED_BY after the save); consolidation_loop.py's eligibility docstring
corrected to status='rem_reviewed'; coordinator.py's retrospective-refusal rationale no
longer cites the retired entity-inheritance mode; sync_project_registry.py's only test
coverage (deleted along with the entity_vote.py orphan) restored into its own file; a second
private project name genericised in test_coordinator.py and test_project_promotion.py.

## [0.9.72] — 2026-08-28

### Culling closeout — registry rows only on success, one project value per decision, belonging counts the judgements on the walk, two dead indexes and a dead ledger gone, graph queries fail honestly

### Changed
- A registry row is no longer written by a refusal that could have fired earlier. The project
  and domain ingress gates recorded their `projects` / `project_domains` row at the moment they
  accepted a declared-new name, so a save refused afterwards — a malformed
  `entities_provenance`, a bad `supersedes` pointer, an unmintable entity name — left a project
  or a section behind for a record that was never stored, under a reply whose own text says
  "Nothing was written". The gates now record an intent; the inserts happen once every
  validation has passed, immediately before the entity mint, project first and then its
  sections. A project being registered by the save in hand has no sections yet, so a section
  named alongside it is accepted only when declared new. Three refusals still come after that
  point and cannot be moved before it: the embedding mandate's 503, which needs the record's
  final content; the authoritative re-save `axis_conflict`, which only a row lock can decide;
  and the registration step's own 503. Each is named in the code beside the commit, so a fourth
  one appearing is a defect rather than a surprise.
- A decision's project is one value. `save_decision` set it inside the decision blob and left
  the top-level key to be filled by the client's folder walk, which disagreed with it whenever
  the save was run from outside a project root. The client now sets both from the operator's
  `--project` (CLI and MCP alike), and the gateway treats `decision.project` as authoritative
  for a decision or a retrospective, reporting the correction in `project_resolved`.
- Where a judgement belongs now includes the sections asserted on the judgements it rests on,
  not only on the facts beyond them. A retrospective grounded on a decision that asserts a
  section used to derive nothing while that section sat one hop away. A judgement that has been
  superseded contributes nothing, exactly as a superseded fact never has: a decision an operator
  reversed is not where later work belongs.
- `POST /memory/graph` answers 400 `cypher_rejected`, carrying Neo4j's own message, to a query
  the database itself refuses — a syntax error, an unknown function, a type error. Only a real
  fault is a 500 now, so "retry" and "fix your query" are no longer the same reply.

### Removed
- The two axis trigram indexes (`idx_projects_name_trgm`, `idx_project_domains_name_trgm`,
  migration 039). A `gin_trgm_ops` index cannot serve `similarity(name, $1) >= <floor>`, which
  is what every proposal and confusable lookup filters on; measured before removal, neither
  index had ever been used. The `pg_trgm` extension stays — `similarity()` comes from it.
- `alias_adjudications` (migration 040), the ADR-017 per-pair verdict ledger, with no writer
  since v0.8.60 and a single reader. ⚠ The `aliases` table is a different table and STAYS: it is
  the live axis-alias identity `project_aliases.alias_id` and `domain_aliases.alias_id` point at.
- **MONITOR CONTRACT:** `GET /memory/telemetry` no longer carries the `alias` key. It counted
  `alias_adjudications` and reported a frozen census of a retired layer as current state. The
  monitor must stop rendering it; the absence is now pinned by a test.

## [0.9.71] — 2026-08-27

### Changed — constitution snippet v5 (MCP v4): a stale index pointer is repaired, not merely checked

v0.9.70 told an agent to search before citing an id found in a constitution file or memory index. Checking is not enough: an index that is found stale and left as it is reproduces the same wrong answer at the next invocation. The snippet now prescribes the repair on all three surfaces — resolve the pointer with `lineage <id>` (the lineage tool over MCP), follow `superseded_by` until a current record or search the subject, and if the pointer was stale, rewrite the index line to the current id and its corrected hook rather than deleting it. Version markers advance so installed blocks read as drifted and are re-proposed, never written silently. The guard test now also asserts the repair phrase verbatim on every surface. The MCP snippet names the existing `record_lineage` tool (the twin of the CLI `lineage` action over the same `/memory/status/{ref}` route); Postgres supersession is the source of truth and the graph's `SUPERSEDES` edge its expansion.

---

## [0.9.70] — 2026-08-27

### Changed — constitution snippet v4 (MCP snippet v3, system prompt in parity): an indexed id is a pointer, not the record

An agent answered a question by citing a fact id it found in a preloaded local index, although the store held a newer record that superseded it — and search would have returned the current one, because the store filters superseded records out of results. Index files (a rule table in CLAUDE.md, a memory index, a resume) go stale silently; the store does not. The snippet now says so on all three surfaces: an id or claim found in a local index is resolved by searching before it is cited or acted on. The version markers advance so an installed block reads as drifted and the install/upgrade pass re-proposes it (never writes it silently). Guarded by `tests/test_constitution_snippet_history_trigger.py`, which now also asserts the pointer rule appears verbatim on every surface.

---

## [0.9.69] — 2026-08-27

### Changed — entities get the axis protections; nothing moves after first write; belonging is read, never written

The sweep after the 0.9.66–0.9.68 retirements (fact:1733, fact:1734) found the daemons clean and every retirement justified against its founding decision — and exposed seams the retired machinery used to paper over. This release closes them under three rulings: only facts carry entities (decision:1664); a record's project, domains and entities are fixed at its first write; and a judgement's belonging is derived by traversal on read, never materialised (decision:1736, retro:1738, fact:1737 — Postgres first, the graph is expansion).

**Ingress (`/memory/save`, `/memory/retrospective`)**
- A decision or retrospective that names any entity, or any `new_entities`, is refused (`400 entities_not_allowed_on_judgement`) before anything is written. An empty list is accepted. Both clients stop offering `--entities` on judgement saves; the MCP tools match.
- An entity name that is schema vocabulary, an axis declaration, a registered project name or a retired spelling of one (by normalised key, including the alias tables), or the save's own newly declared project, is refused (`400 entity_reserved`) — a project is an axis a record is filed on, never a topic it mentions (fact:1215).
- Minting a new entity that is trigram-near an existing canonical or alias needs `confirm_distinct_from` (`400 entity_confusable`, with proposals) — the same guard projects and domains already had. The similarity floor is inherited from the project guard and is unmeasured for the vocabulary; it is env-overridable.
- Entity validation now runs to completion before any registry row or vocabulary mint is written, so a save refused with 400 by the entity gate leaves nothing behind. (A project registered by `new_project` can still precede a later domain refusal — pre-existing, recorded.)
- Re-saving identical content (same hash) under a different project, domains or entities is refused (`409 axis_conflict`). Comparison is by normalised key on both sides and resolves a renamed project through its alias, so an identical re-save after a rename is still identical. A verbatim re-save keeps today's embedding/attribution refresh. Judgements compare project and domains only.
- A project node is never minted from an error: the identity lookup raises on a failed lookup or a missing registry row; the outbox row retries and then shows `failed`; at ingress the save answers `503 registry_unavailable`; the search filter degrades and reports it. The former name-keyed fallback ("the write must never be lost") is withdrawn — under the ingress gate a missing identity is a defect to see, not to paper over.

**Graph**
- Nothing writes an inherited domain any more: the decision default-section pass, the retrospective copy of its decision's sections, and the retrospective-time re-run onto its decision are all gone, together with `backfill_domain_of.py`'s inherit mode. A record carries exactly the `DOMAIN_OF` edges the operator asserted on it. A pending legacy `inherit` outbox row is dropped with a log line rather than falling into the explicit branch (which would have deleted the record's asserted edges).
- `derived_belonging_cypher` replaces the dead `canonical_fixpoint_entity_cypher`: a judgement's project is its decision's, its domains the set of sections asserted on it or its decision plus the sections of the non-superseded facts reached through every grounding relation, bounded to the same project node. Search's graph expansion now appends one non-edge `{"belonging": {"project", "domains"}}` entry to every decision and retrospective hit (one bounded query per search); judgement hits no longer carry `{rel_type: DOMAIN_OF}` context entries. Both halves are an expansion payload-shape change for the monitor. The axis filter itself is unchanged and Postgres-side: a retrospective carries no domain or entities in Postgres and does not match `--domain` on its own.
- `/memory/graph`'s read-only guard matches write keywords on word boundaries. A doubled space after `SET` passed the old regex and was stopped only by Neo4j's read access mode (reproduced live; SECURITY.md corrected). The guard now has a table-driven test.

**Operate**
- `update_framework.sh` no longer applies the domain backfill by default; `--domain-backfill` opts in (`--no-domain-backfill` is accepted as a no-op for one release). `normalize_projects.py` previews by default and requires `--apply`.

**Not in this release, recorded:** migration 039 (a trigram index for the confusable query) was dropped because a `similarity()` predicate with a floor cannot use it — the same holds for the indexes 022 and 028 ship; the retrospective's Postgres `project` copy stays (ruling owed); a domain *rename* still conflicts on re-save (a section alias resolves only inside a project identity, which now raises on a registry blip); SKILL.md's older `MENTIONS`-inheritance prose is residue for the docs sweep.

---

## [0.9.68] — 2026-08-27

### Removed — the calibration layer for machine-proposed edges

Since 0.9.66 nothing in the framework writes an edge a person did not assert, so the machinery that
existed to score, review and label such edges has no subject left. Removed together: the confidence
scorer (`relation_confidence.py`), the `relation_adjudications` ledger (migration 038 drops it; it
held no rows), the `/memory/relations/review` and `/memory/relations/label` routes, the
`review-edges` and `label-edges` commands on the CLI and the matching MCP tools (eleven tools
remain), the consolidation daemon's calibration gate and its three telemetry fields
(`edges_awaiting_calibration`, `machine_edges_consumed`, `calibration`), the typed entity-to-entity
legality map in the ontology, and the `eval/` typing benchmark that tuned a prompt retired in 0.9.66.
The `verify` routing role, which no caller sent, leaves the vocabulary; `extract` and `judge` stay.
`API_VERSION` is unchanged: the removed routes were operator tooling, and clients and gateway update
together. One consolidation telemetry detail changes shape: a fact-consolidation run that found
nothing now records an explicit zero count for each outcome instead of `null`, so a deliberate empty
pass is never mistaken for a run that never happened. `schema_init.sql` is regenerated from the live
schema in the follow-up commit.

## [0.9.67] — 2026-08-26

### Removed — the typed entity-to-entity evidence sweep, and the reference resolver's model judge

`relation_sweep.py` proposed typed relations between entities (`DEPENDS_ON`, `PART_OF`, `IMPLEMENTS` and
the rest) from co-occurrence, had a model adjudicate them, and wrote the accepted ones to the graph before
anyone had seen them. Entities and what connects them are the person's own assertions, made when a record
is saved; a process that adds such structure on its own is outside what this framework does, however
carefully it was gated — and this one had never written an edge outside a test. The script, its tests,
the `numpy` dependency that only it used, and the `REFERENCE_JUDGE_MODE=llm` option of the reference
resolver (which let a model pick the relation type for a textual cross-reference) are removed. The
deterministic reference resolver, run by hand with a dry run by default, is unchanged. Comments and
documents that still described the sweep as a writer of edges now say that nothing mints machine-asserted
edges. The calibration tooling that scored such edges (`review-edges`, `label-edges`, the adjudication
ledger) still works on an empty ledger and is retired separately in the next release.

## [0.9.66] — 2026-08-26

### Changed — the enrichment pass writes no graph edges and no labels; it summarises

Project, domain and entity are the human axes of the graph: the person saving a record names them,
and nothing has authority to add to, refuse or re-propose them afterwards. REM had lost the right to
create entities in 0.8.27 but kept asking the model for entity names, relationship types, sub-types
and — for a decision — considered and rejected alternatives, then threw most of it away at gates
while still writing the occasional attribution or `MENTIONS` edge and every sub-label the model
assigned. That machinery is removed, not fenced: the prompt asks for one thing, the summary; the
write sets `rem_summary` and the processed marks and nothing else; the verification round-trip, the
closed entity set, the capture manifest, the edge planner, the label tables and their knobs
(`ENTITY_REGISTRY_LIMIT`, `ENTITY_PROMPT_K`, `ENTITY_SET_LIMIT`, `GROUNDING_EMBED_CAP`) are gone
along with the tests that exercised them. A record too short to summarise now costs no model call at
all and is still marked processed; an empty answer is treated as an answer rather than a parse
failure. Degeneration detection and the retry ladder are unchanged. Edges the pass wrote in earlier
releases are left in the graph for a separate, recorded operation. The evidence sweep for typed
entity-to-entity relations is a different mechanism and is untouched here. `SKILL.md`, the schema
document and the server-setup guide now describe entities as named once, when a record is saved.

## [0.9.65] — 2026-08-26

### Changed — only consecutive `nvtop` timeouts count toward the probe's self-disable

0.9.64 described the self-disable as firing after N "snapshot timeouts with no successful snapshot in
between": a cycle that failed for any other reason — unparseable output, a missing-binary race —
neither reset nor advanced the streak, so alternating timeouts and garbage could disable the probe
while the warning called them consecutive. Ruling: a non-timeout failure is not evidence of a
persistent hang. Any cycle that ends in anything other than a snapshot timeout now resets the count,
the warning, the knob comments and `.env.example` say exactly that, and a debug line records each
reset so a streak that never advances can be explained from the log. `gpu_probe.consecutive_hangs`
on `/health` keeps its shape and now means "timeouts since the last non-timeout cycle". One
consequence is stated rather than hidden: the cap bounds consecutive timeouts only, so a host that
alternates a hang with a fast garbage exit is no longer bounded in leaked children by it — a
separate ceiling on `leaked_children` would be the trigger that restores that bound, and is left as
an open item.

## [0.9.64] — 2026-08-26

### Fixed — the GPU probe reaps the `nvtop` it spawns, and stops spawning after repeated hangs

The coordinator's health refresher runs `nvtop -s` about once a minute to populate the `inference_busy`
signal. On a host where `nvtop` blocks in a GPU-fence wait, the five-second timeout fired, the probe
logged `nvtop snapshot failed ()` — the empty parentheses were `str(TimeoutError())` — returned "not
busy", and left the child running. The next refresh spawned another. On one test host that was 926
D-state processes and 2.98 GB of resident memory after seventeen hours, which is the likeliest
explanation for the out-of-memory hangs previously attributed to the encoders there. A timed-out
child is now SIGKILLed and waited under a short bound (`NVTOP_KILL_WAIT_SEC`, default 1 s); a child that
still does not exit is counted as leaked rather than awaited again. After `NVTOP_MAX_CONSECUTIVE_HANGS`
snapshot timeouts with no successful snapshot in between (default 3 — an unmeasured default, chosen so
a single transient stall does not disable the probe) the probe disables itself for the rest of the
process lifetime, with one warning that says so; a gateway restart re-arms it. The timeout path logs
the exception class, never an empty string, and a malformed knob value falls back to its default
instead of silently defeating the cap.

`/health` gains an additive `gpu_probe` key — `{"state": "ok"|"unavailable"|"disabled_after_hangs",
"consecutive_hangs", "leaked_children"}` — carried on the coordinator's cached snapshot, so `/health`
still never shells out per request. `inference_busy` reads `"unknown"` while the probe is disabled, as
it already did when `nvtop` was absent; the three shipped definitions of `"unknown"` say so. The
persisted hardware fingerprint now reads whether the probe is *installed*, not whether it can answer
right now, so a runtime self-disable can no longer flip it and raise a false fingerprint mismatch at
the next start. The `/health` lift of the coordinator's cached keys is a pure function with a direct
unit test. `.env.example` now documents every probe knob (`SLOT_AWARE`, `NVTOP_BIN`,
`NVTOP_TIMEOUT_SEC`, `GPU_BUSY_PERCENT`, `GPU_INDICES` and the two new ones), and the module and
server-setup docs no longer claim the dreaming daemons gate on this probe — they stopped doing so some
releases ago; it feeds telemetry only.

## [0.9.63] — 2026-08-26

### Fixed — a provider key file with a stray CR/LF is refused at load with a message that names the file

The `_FILE` / `$CREDENTIALS_DIRECTORY` secret reader stripped exactly one trailing newline. A key
file written by an editor, `echo`, `pass show >` or a Windows paste can end in `\r\n` or two
newlines, and the surviving control character went into the `Authorization` header — where
aiohttp rejected every upstream request as a header-injection attempt. The backend had passed
startup, so neither `/health` nor the journal named the key file; REM just logged `FAIL(http_500)`
on every call. The reader now strips all trailing CR/LF (and only those — spaces inside a secret
are still preserved), refuses any other control character at load with one warning that gives the
pointer, the path, the byte and its offset and the `printf '%s'` recipe, and excludes that backend
exactly as an unresolved `token_env` does. The walkthrough and `.env.example` now show how to write
the file.

## [0.9.62] — 2026-08-26

### Fixed — a search served while the embedder is down now says so, on both front doors

When the embedding service is unavailable the gateway does not fail a search: it serves a keyword
(substring) fallback and marks the reply `"fallback": "keyword"`. Both clients stripped that
envelope and handed the caller only the results list — and since a natural-language query almost
never substring-matches, what the operator saw during an embedder outage or the post-boot window
was an empty `[]` reading as "nothing known" (`fact:1609`: search read as dead for ~10 minutes after
a reboot). The CLI now prints one `EMBEDDING UNAVAILABLE — keyword (substring) fallback served N
result(s), unranked …` line on stderr and the MCP tool prefixes the same sentence as a `NOTE:`,
including when the list is empty. The stdout JSON contract is unchanged, the search still makes one
HTTP call, and a parity test holds the two clients' sentence identical. `SKILL.md` documents it.

### Changed — the REM double-truncation error stops advising the bound bump that was measured and rejected

When a solo enrichment truncated twice, the ERROR line ended "Raise `REM_MAX_TOKENS_SOLO` if this
record is legitimately large". A live case showed the record then completing on its next pick-up in
869 tokens — both truncations were repetition loops, which a larger budget only feeds
(`decision:1330`, `fact:1637`). The line now explains that the unit is retried on a later pick-up,
how to read a later completion well under the bound, and when raising the bound is actually
warranted. Wording only; no control-flow or telemetry change.

### Fixed — running the test suite no longer installs the checkout's skill into your agents

Three tests in `tests/test_skill_delivery.py` drove the real `sync_skills.sh` through the
`AGENT_INSTALLS` registry without sandboxing `HOME`. Because the script deliberately unions the
registry with every historical default install present on disk, those tests copied the tracked
skill into `~/.claude`, `~/.codex`, `~/.gemini` and `~/.grok` of whoever ran `pytest` — from
whatever branch was checked out, invisibly to `doctor` (`fact:1640`). The helper now runs under a
temporary `HOME`, and a regression test with a sentinel default install proves the suite can no
longer reach the real one.

## [0.9.61] — 2026-08-26

### Fixed — the gateway waits for Postgres at boot instead of crashing

`MemoryCoordinator.start()` opened its connection pool exactly once. On a cold boot the shipped
`systemd --user` unit orders the gateway only after `docker.service`, which says nothing about
whether the Postgres container is *accepting connections* yet — so the first start crashed on
`connection refused` and `Restart=on-failure` quietly brought it back five seconds later
(`fact:1609`). The unit file even claimed "the daemons retry their own upstreams", which the
coordinator did not. It now does: connection-refused / "database system is starting up" errors
are retried every `PG_STARTUP_RETRY_S` (2 s) for up to `PG_STARTUP_WAIT_S` (60 s), each attempt
logged, then the last error is re-raised so systemd remains the backstop. The window is a
wall-clock deadline shared by the pgvector version probe and the pool (so a slow probe cannot
silently leave `hnsw.iterative_scan` disabled), the retry interval is clamped to ≥ 0.1 s, and
authentication and other non-startup errors are not retried. Both keys documented in `.env.example`; the unit-file
comment now states the real behaviour.

### Fixed — a crash from three weeks ago no longer reads as a current error

`GET /memory/telemetry` → `consolidation.<cycle_type>.last_error` reported the most recent
`crashed` run in the whole retention window, unbounded by any later success. On a live install it
showed `OrphanedRun` (a daemon restart while a cycle was in flight) from 2026-08-03 next to
`last_outcome: completed` with hundreds of successful runs in between, and `memory_bridge.py
status` rendered it as `completed, err OrphanedRun`. **Telemetry contract — additive keys
(monitor consumers):** `last_error` keeps `class`/`msg` and gains `age_seconds` (int) and
`superseded` (true when a *completed* run is newer than the crash — deliberately not the
stall verdict's `last_success`, which also counts a run that folded a cluster and then crashed). The CLI now prints `err <class>`
only while the crash is unsuperseded, and `last err <class> <age> ago` otherwise.

### Schema — migration 037 corrects the `rem_timing` column comment

Migration 019's `COMMENT ON COLUMN technical_docs.rem_timing` enumerated a shape that has been
two keys short since 0.9.60 (`completion_tokens`, `tok_s_wall`, the OpenAI-compatible fallback for
backends that return no llama.cpp `timings`). Per the 0.9.60 review ruling (`decision:1624`, F5)
the comment is re-issued by a new migration rather than edited in place; `Documentation/schema.md`
now lists the column, which it had never done.

## [0.9.60] — 2026-08-26

### Fixed — external LLM backends no longer vanish from the latency rollup

`GET /memory/telemetry` → `latency.rem_ms.by_model` was built only from REM calls whose
response carried llama.cpp's proprietary `timings` block. An OpenAI-compatible backend returns
no such block, so its rows had `service_ms = null` and were filtered out of the rollup — the
monitor's throughput/latency table showed nothing for any external model although the pool had
routed work to it (`fact:1621`). A row is now included whenever it has a caller-observed
`wall_ms`; the split that only a llama.cpp server can provide stays `null` where the server gave
none, instead of erasing the model.

**Telemetry contract — additive, flat keys (monitor consumers):** each `by_model` entry keeps
`model`, `n`, `max_batch_size`, `service_ms {p50,p95}`, `contention_ms {p50,p95}` with unchanged
values for server-timed models, and adds `wall_ms {p50,p95}` (present for every backend),
`n_service` (rows that carried server timings), `backend` (modal backend URL) and
`timing_source` (`"server"` when every row carried server timings, `"mixed"` when only some did, `"wall"` when none) — `n` counts rows with a wall time, `n_service` the rows behind the service percentiles. The `note` string changed. A model with wall data is
never dropped. `technical_docs.rem_timing` additionally records `completion_tokens` and
`tok_s_wall` — an *effective* tokens/s (completion ÷ wall, includes TTFT and network) for
backends that give no server timings (NaN, infinity and booleans degrade to `null` — the summary never raises); `service_ms` comparisons across models remain
local-only by construction.

Rendering is a pure function (`render_rem_by_model`) so the wall-only case is unit-tested and
mutation-checked; a test pins the SQL predicate so the old filter cannot return unnoticed.
Verified against the live corpus: the two local models' percentiles are identical before and
after; the external model surfaces with n=15, wall p50 4.9 s / p95 6.3 s.

## [0.9.59] — 2026-08-26

### Fixed — the capability probe retries while an encoder is down; nvtop's blind spot is a permission, not an API

**Ten minutes of empty searches after a reboot, over a sixty-second cold start.** The gateway
measures its encoders with a capability probe on a deliberately slow cadence — ten minutes, because
a probe costs inference time on the backends that serve traffic. It slept that full interval after
*every* probe, including one that found the encoders still loading their weights. On a host where the
encoders take a minute to come up, the first probe landed thirty seconds too early, `/health` read
`degraded` and search answered `[]` until the next probe, nine and a half minutes after the encoders
were ready. The sleep is now a function of the last outcome: a backend that is **failing** — unreachable,
non-2xx, or an exception — is re-probed every `CAPABILITY_PROBE_RETRY_S` (15 s, env-overridable);
one that is serving, including one that is serving *too slowly*, waits the full interval as before,
since a fast re-probe would add load to exactly the encoder that is struggling. The branch is a pure
function with its own tests, mutation-checked.

**The startup banner named the shipped ports, not the configured ones.** It now logs the resolved
`EMBEDDER_URL` and `RERANKER_URL`.

**nvtop reads 0% for a containerised encoder because of *who* runs it, not *how* it submits work.**
The 0.9.58 README said Level Zero submissions were not counted. Measured since: the same load reads
0% when `nvtop` runs as the gateway user and 99% when it runs as root, because `nvtop` reads each
GPU process's `/proc/<pid>/fdinfo` and a container's processes are root's. The consequence is wider
than one vendor: any inference server in a container on a card the dreaming daemons gate on is
invisible to them. The README now states the mechanism and the remedy (`setcap
cap_dac_read_search,cap_sys_ptrace,cap_perfmon+ep` on `nvtop` — measured: the first two named by
its README are not enough, the fd directory is a DAC check — re-applied after package updates, or run
the container as the gateway's user). The same section's llama-server cache figures were corrected to the measured
values (6.6–7.8 GiB per process under an 8 GiB ceiling, ~14 GiB for the pair), and an untested claim
about the A770 was reduced to what is recorded.

---

## [0.9.58] — 2026-08-26

### Added — the encoders can be served by vLLM; the one shim that needs, and a measured Intel Arc example

**The default has not moved.** `llama-server` still serves both encoders, the compose file still
brings them up, and every number in the README's resources chapter is still measured on that. This
release documents that **vLLM works too, on any accelerator vLLM itself supports**, and ships the
small piece of glue anyone serving the *reranker* that way needs — regardless of vendor. The Intel
Arc measurements below are one worked example of it, not a requirement. An install that ignores all
of this behaves exactly as before.

**Why it is worth documenting — measured on one Arc B580.** With the same two models
and the same payloads and only the serving engine different, reranking a real 22-document candidate
set went from 9.43 s to 0.47 s, embedding a full-length input from 1.40 s to 0.08 s, and a search end
to end through the delivered client from 8.53 s to 0.68 s. The host-RAM picture changes character
rather than degree: `llama-server` keeps a prompt cache in host memory — `--cache-ram`, 8192 MiB by
default — that a cross-encoder and an embedder can never get a hit from, because the text differs on
every call, and two encoder processes were holding roughly 16 GB of it after two days of uptime. The
vLLM pair holds a fixed footprint instead and does not move under load: a 319-second barrage of 105
maximum-size reranks — 56.8 million characters, nearly five times the largest payload the gateway has
ever really sent — plus 288 embeds and 24 live searches left VRAM unchanged to the megabyte, produced
no errors, and triggered no kernel GPU resets.

**`shared-memory/scripts/rerank_shim.py` — needed by any vLLM deployment, not just Intel ones.**
Reranking is the only place the two engines disagree on the wire, and that disagreement is a property
of vLLM rather than of any card. vLLM already serves `/v1/embeddings` where the gateway looks for it, so the embedder needs
nothing; but it serves `/v1/rerank` where the gateway posts `/v1/reranking`. Everything else about
that call already agrees — a body carrying no `model` field is accepted, `results[].index` is the
position in the submitted array rather than a sorted rank, `relevance_score` is the field the
coordinator reads, and `top_n` is honoured — so the translation is a path rewrite and nothing more,
and the shim refuses any path it was not built to map rather than forwarding blind. Every address it
uses is an env-overridable default, and it binds loopback deliberately: no encoder in this stack
carries authentication, so a wider bind would publish an unauthenticated reranking endpoint on every
interface. It warns at startup if you widen it. Nothing in the framework references it; it is inert
unless an operator runs it.

**What the README now says, including the parts that argue against it.** The new section under
*Resources & prerequisites* carries the comparison, the image (`intel/vllm:0.21.0-xpu`), the fact
that a vLLM process serves one model so the pair needs two containers, that the weights are Hugging
Face safetensors rather than GGUF, that `--runner pooling` is required, that `--device /dev/dri` must
be joined by a `/dev/dri/by-path` mount or oneCCL cannot enumerate the GPU at all, and that
`--gpu-memory-utilization` behaves as a ceiling rather than a reservation for a pooling model. It
also states the three reasons not to: it is Intel-only and in fact per-card, so it does nothing for
an AMD card or a CPU-only host, which is where reranking actually hurts; switching the **embedder**
mixes vector populations, since vLLM's vectors agree with llama.cpp's only to a cosine of 0.9982 at
full length, and only a complete re-embed puts that back (switching the reranker alone costs nothing,
because a reranker stores no state); and `nvtop` reports 0% utilisation for this path even while the
card is saturated, so a GPU-busy figure read from it cannot be believed.

**Also documented:** the four optional `SHIM_*` keys in `.env.example`, all as comments beside the
existing `EMBEDDER_URL` / `RERANKER_URL` defaults, which are unchanged.

**Documentation follow-up (same release).** The vLLM-served workstation is now listed as its own
deployment shape alongside the `llama-server` one it does not replace — both are exercised, and the
entry carries the measured RAM story: roughly 8 GiB per encoder process held in a prompt cache
neither encoder can hit, about 16 GB across the pair, returned as +8.06 and +12.29 GiB of available
memory when they were stopped, against an untouched third process that did not move a byte. §17
(inference) and §24 (where the mechanism lives) now point at the shim from where an operator
actually reads about encoder placement, and `AGENTS.md` gains a *Serve the encoders with vLLM*
runbook — weights, two containers, the shim in front of the reranker only, the ordering that lets
the gateway's first capability probe succeed, and the instruction to warn the operator before
switching the **embedder**, because that one mixes vector populations.

---

## [0.9.57] — 2026-08-25

### Changed — the search-first rule names history questions; sync refuses to bury a connector

**Constitution snippet v3, MCP snippet v2, `system-prompt.md` in parity.** The standing rule every
agent installs said the shared memory is the source of truth for project direction, prior decisions
and superseded claims. It did not say the same for *whether something was ever tested, tried, rejected
or done* — and measured on this project, an agent asked exactly that answered from a directory listing
while the record held the measurement; the wrong answer reached this README for one release. All three
surfaces now carry the trigger in the same words: those are questions about history, and the current
state of files can only confirm an answer, never give one. The version markers moved (`v2 → v3` for the
CLI block, `v1 → v2` for the MCP block), so every installed block reads as drifted and the install
runbook's compare-and-re-propose step (Phase 8b/8c) offers the new text — never writes it silently.
A guard test pins the phrase on all three surfaces and the byte-identity of the two tracked CLI copies.

**`sync_skills.sh` refuses a `skill`-kind target that already holds `vector-skill.py`.** An MCP
connector's walled directory registered in `AGENT_INSTALLS` with the two-field `name:path` form
parses as kind `skill` forever (by design, for backward compatibility) — and the CLI package was then
copied on top of the connector on every sync while the connector itself never refreshed: measured on
two hosts after v0.9.55, the connector sat at 0.9.47 under a 0.9.56 gateway and the MCP constitution
snippet never arrived. The presence of `vector-skill.py` is the tell; sync now stops on it and prints
the one-line fix (`<name>:mcp:<path>`), rather than delivering the wrong package again.

Records: portable lesson `fact:1594` (from the debrief `fact:1591` / `retro:1593`); finding
`fact:1595`. No schema change, no pin move; the gateway restart is for the version only.

**Verified live.** Deployed to the reference workstation and both test hosts the same evening; `postflight.sh`
passed on both test hosts (A1–A5, A8 skipped where no reasoning backend is configured), on the pinned
PostgreSQL 17.11 / pgvector 0.8.6 / Neo4j 5.26.30 stack with migration 036 in place — the first token-verified
postflights since the v0.9.55 pin move.

---

## [0.9.56] — 2026-08-25

### Added — `reconcile_stack.sh`: the compose image pins reach an installed host on the operator's say-so

v0.9.55 pinned the database images exactly and said so — and then the documented update path carried
code, schema and skills to two test hosts while leaving both on the old containers, because
`update_framework.sh` has never touched the stack. That was measured, not assumed, and the operator ruled
the fix: **not** a step inside the update — a host may have other problems to deal with first — but a
script they run when they choose.

`shared-memory/scripts/reconcile_stack.sh` shows the drift first, read-only: for every service the host's
`.env` makes active, the image pinned in the shipped compose file against the image the running container
was created from, and for pgvector the SQL-level extension version against the version the image carries.
Version-less tags (the llama.cpp images, still unpinned) are reported as *floating*, never as in sync.
`--dry-run` stops there (exit 2 on drift). On confirmation it runs the documented `docker compose … pull`
and `up -d` against the shipped file and the host's `.env`, then `ALTER EXTENSION vector UPDATE`, prints the
table again and exits non-zero if any drift remains. It never edits `.env`, never runs migrations and never
restarts the gateway, which reconnects on its own. `update_framework.sh` now ends by running the same drift
table read-only and, if the pins have moved, tells the operator which script to run — a report, not an
action. `--help` performs nothing.

Records: finding `fact:1588`, ruling `decision:1589` (grounded on `decision:1586`, the dependency-currency
rule whose delivery half this is). README §16 and `AGENTS.md` carry the procedure.

**Docs.** §19 states how opencode was tested — as a skill client (it reads Claude Code's skill directory by design, with the identity condition that carries and its three-layer containment), as an MCP client, and as the installing agent (PR #317, folded in).

---

## [0.9.55] — 2026-08-25

### Changed — filtered search stays correct at scale; runtime dependencies pinned to a measured baseline

**Axis filters at scale.** A `--project` / `--domain` search filter is applied to the HNSW candidate set, and on a
throwaway copy of the corpus multiplied to 15k, 74k and 297k records the two failure modes were measured rather than
assumed: from ~15k rows the planner, with no statistics on `metadata->>'project'`, abandons the vector index for a
sequential scan (117 ms at 15k, 519 ms at 74k for the largest project); and between ~75k and ~300k rows a selective
filter under HNSW returns **no rows at all** for a project with 5,200 eligible records — a silent empty result. Migration
036 adds an expression index on `(metadata->>'project')` — keyed on the stored value the alias-expanded filter binds
against, never on `normalized_key` — and a GIN on `(metadata->'domains')` (by analogy, unmeasured). The coordinator now
sets `hnsw.iterative_scan = relaxed_order` on every pooled connection when pgvector ≥ 0.8 is installed, reads the
installed pgvector version at startup, reports it on authenticated `/health` as `pgvector: {version, iterative_scan}`,
and logs a warning instead when the extension is older. Measured after the change: 28–30 ms for every filter shape at
297k rows, and the previously empty query returns its 22 rows in 217 ms. CPU-host latencies are unmeasured.

**Runtime dependencies pinned — and why.** The framework had never pinned or checked a runtime dependency: the compose
file named `pgvector/pgvector:pg17` and `neo4j:5-community`, both floating, and the first dependency-currency check
found the live stack two PostgreSQL security releases behind and missing pgvector's HNSW-vacuum corruption fixes. The
baseline is now exact and stated:

| Component | Was (live) | Now pinned | Why |
|---|---|---|---|
| PostgreSQL | 17.9 (floating `pg17`) | **17.11** via `pgvector/pgvector:0.8.6-pg17` | 17.10 (2026-05-14) fixed 11 CVEs incl. CVE-2026-6473 (server integer wraparound, 8.8); 17.11 (2026-08-13) fixed CVE-2026-19385 (`pg_dump` heap overflow, 8.8) and CVE-2026-18408 (`psql \unrestrict` restore-time execution, 8.8) — `update_framework.sh` runs `pg_dump` and `psql` for backup and restore |
| pgvector | 0.8.2 | **0.8.6** (same tag) | 0.8.3/0.8.4 fix HNSW index corruption during vacuum; ≥ 0.8 is the floor for `hnsw.iterative_scan`; no behaviour change to iterative scan, `ef_search` or results across 0.8.2→0.8.6 |
| Neo4j | 5.26.26 (floating `5-community`) | **5.26.30-community** | 5.26 is the LTS line (supported to 2028-06); latest patch; 5.26.27–30 notes to be reviewed at the next check |
| APOC, GDS | fetched at container start, unrecorded | unchanged | recorded as the next check's item |
| llama.cpp server images | floating | unchanged | pinned only after an encoder-host test |

Pins are exact from here on; every future move is recorded here with its reason (`decision:1586`). Licences were
read at the same time: everything the framework couples to is permissive except Neo4j Community and Graph Data
Science (GPLv3), both reached as separate processes over Bolt through the Apache-2.0 driver and never redistributed —
a `THIRD_PARTY.md` stating each component, its licence and the coupling follows in the next docs release.

**Docs.** *Honest state* (§25) re-verified against the code: the entity gate and the kernel-attested person identity are recorded as shipped, the external-content boundary is stated as the agent, consolidation as reproducible-but-unmeasured, and the scale entry is retired in favour of the measured §16 section above.

---

## [0.9.54] — 2026-08-25

### Changed — projects and domains resolve by concept, at save and at search

- **One normalised key for the axes.** A project or domain name arriving at save is resolved by
  exact name, then active alias, then by key (lower-case, alphanumerics only — the key the
  spelling guard has always used), then by alias key; the record is stored under the canonical
  and the response says so (`project_resolved`, `domains_resolved`, null when nothing moved).
  A `new_project`/`new_domain` that is merely a spelling of a registered name or alias is
  refused as before; an all-punctuation name is refused with `project_unnameable` /
  `domain_unnameable` instead of reaching the database. Unknown names are still refused with
  proposals — nothing is guessed.
- **Search filters match the concept, not the string.** `project` and `domains` filters resolve
  the same way and match the canonical, every active alias and any key-equivalent spelling, on
  all candidate paths; an unresolvable value matches nothing, never errors, and the response
  carries `filters_resolved` (absent when unfiltered, so `api_version` does not move). A
  registry-read failure is reported there as `error` and counted in
  `axis_registry_read_failures_total`.
- **The database now states the invariant.** Migration 035 adds `axis_normalize(text)` and a
  trigger-maintained `normalized_key` column on `projects` and `project_domains` with plain
  UNIQUE constraints — two registered names never share a key — backfilled with pre-checks that
  name any colliding pair, and widens the alias-namespace triggers of 024/028 to the key.
- **`/health` names the caller.** An authenticated request also receives `agent` and `role`
  (the effective role); the anonymous payload and auth-off installs are unchanged.

### Fixed — the fresh-install generator emitted objects out of order

- `generate_schema_init.py` wrote indexes before the functions they call, so a regenerated
  `schema_init.sql` would have aborted every fresh install. It now emits functions, then tables
  and indexes, then foreign keys, then triggers; `verify_schema_init.py` diffs indexes and
  functions between a fresh install and the live database (68/68 here); and the change-group
  guards fail the suite when a migration's functions, indexes or UNIQUE constraints are missing
  from `schema_init.sql`.

## [0.9.53] — 2026-08-25

### Fixed — the client never waits less than it knows it should

- **Ignorance no longer lowers the search ceiling.** Both front doors (`memory_bridge.py`,
  `mcp/vector-skill.py`) derive their search wait from the gateway's published encoder cost.
  A backend whose probe was failing, stale, absent or malformed used to contribute zero, so a
  busy reranker collapsed the wait to the 30-second floor against a 100–260 s search. Unknown
  cost now floors the ceiling at the 120 s fallback; the gateway's own measured numbers
  (`capacity.derived.client_ceiling_s`, `s_max_measured_s`, `s_mean_s`) can only raise it, never
  lower it; `SEARCH_TIMEOUT_S` still overrides everything; the 300 s maximum still clamps.
  Both doors agree with the server's mirror on every shape, pinned by value.
- **Unranked results say so.** When the gateway served vector order because the reranker
  timed out, every row already carried `ranked: false`; the CLI now prints one stderr line
  ("N of M results are UNRANKED …") and the MCP door prepends the same sentence. Stdout JSON is
  unchanged. A carried, stale encoder projection is likewise noted with its age.
- **`doctor` names the token's `agent` and `role`** when the gateway reports them (from
  0.9.54), and distinguishes an older gateway from a token that was not accepted.
- **`--help` documents `SEARCH_TIMEOUT_S` and `SHARED_MEMORY_PROJECT`**, and the SKILL.md
  version examples move with every release (the test now refuses a stale one).

### Changed — README hardware minimums are the measured ones

- Tier ① (no GPU) and ② (small GPU) now carry the 2026-08-24/25 measurements: the CPU
  reranker settles at ~8 GiB, the CPU embedder ~5–6 GiB; 16 GB with swap or 20 GB without
  for CPU-only; 16 GB RAM plus ≥2 GB VRAM with the embedder on the card and the reranker on
  CPU — verified on a 2013 Xeon E3-1230 v3 VM and an i5-9400F with a 4 GB RX 580.

## [0.9.52] — 2026-08-25

### Fixed — a measured encoder cost no longer vanishes from `/health` when the encoder is busy

- **The capability probe keeps its last good reading.** The gateway probes each encoder on a
  cycle and publishes `projected_full_payload_s`, the number every client sizes its search wait
  from. When a probe timed out — which is exactly what happens while the reranker is working a
  real request — the whole block was replaced with `status: failing` and the projection
  disappeared, so clients fell to a 30-second floor against a search that costs 100–260 s on a
  CPU reranker. Measured overnight on two CPU-reranker hosts: 19 of 19 and 41 of 43 searches
  aborted client-side while the gateway finished every one of them. The probe daemon now merges
  each reading onto the previous snapshot: a failing cycle carries the measured numbers forward
  and says so — `projection_stale: true`, `last_ok_at`, and `projection_age_s` computed at read
  time — while verdicts (`serves_full_payload`) are never carried, only measurements. A backend
  that has never been measured still invents nothing.
- **The server-side ceiling mirror applies the same rule.** `capacity.derived.client_ceiling_s`
  treats a failing, stale, absent or malformed backend block as an unknown cost, so it never
  drops below the fallback; the parity test now pins the measured shape (embedder 1.8 s, reranker
  failing) at 120 s by value on both sides.
- **Durable capacity records date their inputs honestly.** `capacity.probe` carries
  `reranker_measured_at` / `embedder_measured_at` and `probe_stale`, so a carried number in
  `capacity.jsonl` is never stamped with the cycle that merely repeated it. All new keys are
  additive; nothing is renamed.

## [0.9.51] — 2026-08-24

### Added — each encoder chooses its own device

- **Per-encoder CPU/GPU placement.** The compose stack's GPU switch was pair-wise: both encoders
  on the card or neither. Measured on a 4 GB card, the embedder belongs on the GPU and the
  reranker does not — a split that could only be reached by hand-starting one service, drifting
  from the declared state. Four replica variables (`EMBEDDER_CPU_REPLICAS`,
  `EMBEDDER_GPU_REPLICAS`, `RERANKER_CPU_REPLICAS`, `RERANKER_GPU_REPLICAS`) now decide each
  encoder, each defaulting to the old pair-wise variable so an existing install renders
  byte-identically. The installer asks which encoder, if any, goes on the GPU (Q3b), derives
  the render group id from the device node, and writes all four variables; `preflight.sh`
  refuses a configuration that would start both variants of one encoder on the same port.

### Fixed

- **The coordinator validates its encoder URLs at start** — a base without an http(s) scheme
  fails startup naming the variable; a base carrying a path warns (the endpoint path is
  appended); both resolved endpoints are logged once, credential-scrubbed, after logging is
  configured.
- **`backup.sh` says why it could not quiesce** — no token, gateway unreachable, or a token
  without the admin role — and what to do, instead of one message for all three.
- README §17 no longer contradicts itself about what a 4 GB card holds: the embedder fits,
  the reranker's context window does not.

*(Independent review: 0 Critical, 2 High, 5 Medium, 7 Low — all integrated; delta review
clean with four new Lows carried to the next cycle.)*

---

## [0.9.50] — 2026-08-24

### Fixed — one setting now moves the encoders, for the coordinator too

- **`EMBEDDER_URL` / `RERANKER_URL` reach the coordinator's own save and search calls.** The
  gateway's routing map read them, but the coordinator held two literals (`localhost:8070`,
  `localhost:8071`) for the embedding and reranking it performs itself — so pointing
  `EMBEDDER_URL` at a remote encoder redirected only the raw `/v1/embeddings` passthrough while
  every real save and search kept embedding on the local container. Measured on a LAN embedder:
  the passthrough answered from the remote host, the saves did not. Both endpoints now derive
  from the same env base the gateway uses (`_encoder_url`), with the local ports as defaults;
  `.env.example` states that the variables are base URLs and that there is no second place to
  point. Four tests pin the defaults, the override, and the empty-value fallback.
- **Encoder errors cannot leak a credential placed in the URL.** With the encoder URLs now
  operator-supplied, an `httpx` error string renders the full request URL — `user:pass@`
  included — and that string was the body of the 503 a client sees. The O-6 scrubber moved
  from the gateway into `log_hygiene.py` and now covers the coordinator's three encoder
  error sites too; the message names the encoder host and `EMBEDDER_URL` instead of asking
  whether the gateway is running (it never called the gateway for this). The gateway's
  routing map and the coordinator also read an *empty* `EMBEDDER_URL=` identically now
  (both fall back to the local default; the gateway previously routed to `''`). Three more
  tests: the two consumers agree, the 503 body carries the host but never the userinfo,
  and the module is restored after every reload. *(Independent review of PR #307: 1 High,
  3 Medium, 2 Low — all integrated except a startup URL-shape check, deferred.)*

---

## [0.9.49] — 2026-08-24

### Fixed — a mistyped memory request now fails and says why

- **The MCP connector's `review_edges` works for the first time.** It sent GET to a POST-only
  route, so every call fell through the gateway's catch-all into the reasoning-LLM pool —
  surfacing as a misleading "Backend unreachable" 503 on a host whose backend was down, and
  never returning the review surface anywhere. It now POSTs the same body the CLI client
  always has.
- **The gateway refuses wrong framework requests loudly instead of forwarding them to an
  LLM.** A wrong method on a real route answers 405 with an `Allow` header; an unknown path
  under `/memory/` or `/admin/` answers 404 — both in the error-reply contract's voice, both
  stating explicitly that nothing was forwarded to any LLM backend. Before this, any mistyped
  memory request was silently signed toward a reasoning backend — burning pool health and, in
  the worst case, letting an external model answer from general knowledge as if it were
  memory. The known-route snapshot is derived from the router itself and excludes the
  catch-all by its wildcard method, so registration order carries no correctness weight.
- **A contract test pins every client call to a registered route.** It AST-extracts each
  HTTP call from both clients — receivers derived from their httpx bindings, not a
  hard-coded name — and validates method + path against the gateway's real routing table,
  so the next method mismatch fails in CI instead of in an LLM's answer.

---

## [0.9.48] — 2026-08-24

### Added — the install registry learns what an install IS, not only where it lives

- **`AGENT_INSTALLS` entries now carry an install kind** — `name:kind:path`, `skill` or `mcp`;
  the two-field form parses as `skill` forever, so no existing registry line changes meaning.
  `bootstrap_tokens.sh --add/--remint` gain `--mcp` to register a connector install at its
  walled directory's `.env`.
- **`sync_skills.sh` delivers by kind.** A `skill` install updates exactly as before. An `mcp`
  install receives copies of the connector package only — `vector-skill.py`, the new
  `CONSTITUTION_SNIPPET_MCP.md`, `system-prompt.md` — never `mcp.json` (a template) and never
  the CLI package; the connector copy is compile-checked, modes are enforced (700/600), and the
  sync says plainly what it delivered and what the host operator still applies themselves.
- **A constitution block in MCP vocabulary.** `mcp/CONSTITUTION_SNIPPET_MCP.md` states the
  standing rules by the tool names an MCP agent actually has (search-first, quote the ref,
  honest role 403s are not retryable, no database MCP beside the gateway); `system-prompt.md`
  becomes the LLM-server wrapper carrying the same rules — an agent host splices the snippet,
  an LLM-server host pastes the wrapper as its system prompt.

### Fixed

- **The already-registered mint refusal no longer steers a caller toward `--reveal`.** It now
  leads with the write-through re-mint (`--remint <name> --install-path <file>`); revealing a
  token stays an operator's own-terminal act.
- **Uninstall removes MCP installs.** The registry parse in `uninstall_framework.sh` read only
  the two-field form, so a connector's walled directory — the one holding that agent's token —
  was neither inventoried nor removed. Both arities parse now.

---

## [0.9.47] — 2026-08-24

### Fixed — the second front door, exercised for real

- **A read-only token can now search.** The read role's allowlist permitted telemetry and
  read-only Cypher but refused `/memory/search` — measured the day the first read-only MCP
  client went live, 403'd on the most read-like operation there is. Search joins the allowlist;
  it applies the visibility filter (stricter than the Cypher route already allowed), so no
  exposure widens.
- **The MCP connector survives a missing `python-dotenv`.** Its env loader silently no-opped
  without the parser dependency, leaving the client tokenless and reporting an auth error for a
  dependency problem — a defect class this codebase has met before. A manual parser now takes
  over, same semantics as the migrations tool that never had this failure.
- **MCP error parity completed:** edge-review 403s carry the operator-grade role hint the CLI
  client already gave; audit-log writes moved off the event loop onto a single ordered worker
  thread; the connector resolves its own path through symlinks; every write tool's docstring now
  says plainly that a read-only token gets an honest 403 — before the call, not after.
- **The test suite can no longer rotate live tokens.** Mint-flow tests calling `mint()` bare
  resolved the real gateway env on a configured machine, unioned the live registry, and rewrote
  a real agent's token file — found when it invalidated a freshly minted token. The test loader
  now isolates by default; a test that needs a registry builds one in tmp.
- README: the MCP section is named for what it is (any MCP host, one connector), depicts the
  coding-agent install path with the token outside the host's config, and records that both LM
  Studio and a read-only coding agent have exercised the surface end to end.

---

## [0.9.46] — 2026-08-24

### Fixed — a Quick Start whose token step can succeed

- **The manual Quick Start's steps were ordered so that step 5 could not produce a usable
  token.** The mint refuses a local agent whose skill directory does not exist — deliberately —
  but those directories were created by step 8, three steps later, and step 9 then required "any
  token from step 5". Measured: a cold agent following the published path arrived at
  verification with zero usable tokens. The skill install now comes first (step 5), the mint
  after it (step 6), then the reasoning LLM and the gateway — the only order in which every step
  can succeed, since the mint needs the skill directories and the gateway freezes auth at
  startup.
- **The delegation advice and the token step stop contradicting each other.** The fast-path box
  recommended handing all ten steps to an agent while the mint script itself warns that
  `--reveal` must never run through one; following both as written put a live token into an
  agent transcript. The fast path now carves out `--reveal` as an operator step, and the mint
  step says it in bold: run it yourself, in your own terminal — a token that passes through an
  agent's transcript is stored forever.

---

## [0.9.45] — 2026-08-24

### Fixed — an uninstall that can say it failed

- **`uninstall --level data` claimed a teardown it never performed.** It ran
  `docker compose down -v` without `--env-file`, interpolation failed, the failure vanished into
  a pipe, and "✓ compose stack down, volumes removed" printed unconditionally — leaving four
  containers running on deleted bind-mounts. Measured live: the next fresh install inherited the
  stale Postgres cluster and its old password, and the gateway crash-looped. The down now
  carries `--env-file` (with a safe, honest env-less fallback for re-runs after partial
  uninstalls), its exit code is checked, and teardown-and-verify runs **before** anything
  irreversible is deleted, so a failed down halts the uninstall instead of gutting a live stack.
- **Success is measured, not assumed — and the measurement itself fails closed.** After the
  down, the uninstall checks `docker ps -a` against the compose file's own container names and
  names any leftover loudly. If the container list cannot be parsed at all, it refuses to claim
  a verified teardown rather than passing on an empty check.
- **`init_db.sh` now proves the credentials the system will actually use.** Its checks ran
  in-container under socket peer trust, so a stale cluster with a different password still read
  as green. One authenticated TCP check per store now runs with the `.env` credentials — a
  mismatch fails the init loudly, naming the pre-existing data directory as the likely origin
  and pointing at the uninstall/backup paths instead of suggesting credential edits.
- `--level data` also removes `.env.mintlock`, at both locations the env file can live.

---

## [0.9.44] — 2026-08-24

### Fixed — a first upgrade that knows where the database came from

- **A fresh install's first-ever upgrade died on a missing migration ledger, with a wrong
  diagnosis.** `init_db.sh` initializes from `schema_init.sql`, which deliberately omits
  `schema_migrations`, and nothing adopted the ledger at install time — so the first update
  refused with a message claiming the database "predates migration tracking" and came from a
  pre-v0.8.35 backup, false for a database born yesterday. Fresh installs now end with a
  populated ledger: `init_db.sh` adopts it right after creating the schema, idempotently,
  degrading to a loud warning with the exact remedy command when it cannot.
- **Adoption is gated to schema this run actually created.** A pre-existing database — a
  restored backup of any vintage included — is never auto-adopted, because recording unapplied
  migrations as done is worse than refusing; that case gets a pointer to `apply.py`'s own
  guidance, whose no-ledger message now names both origins honestly.
- **`--dry-run` stops pretending.** When its own step-0 preview predicts a refusal, the
  enumeration now says the real run stops there instead of listing steps it would never reach;
  and the domain-backfill step's preview now shows the real `--apply` invocation — measured the
  same day enqueueing 318 rows that the old preview described as "enqueues nothing" — and names
  the `--no-domain-backfill` opt-out.
- **The detached-HEAD refusal names the remedy.** `git checkout main`, concretely, in the
  message and in the AGENTS.md upgrade runbook — measured: a cold agent following the published
  docs stalled exactly there, on a host whose install had checked out the release tag.

---

## [0.9.43] — 2026-08-24

### Fixed — no more tokens nobody can receive

- **Every fresh install minted a `monitor` token that structurally could not be delivered.** The
  default bulk roster included `monitor`, which is remote-classified (the dashboard lives in a
  sibling repo), so its plaintext was discarded at birth — violating the framework's own rule
  that a digest nobody received is worse than no digest at all. `monitor` is no longer in the
  default roster; mint it on demand with `--add monitor --reveal monitor` (operator-run). Its
  read-only confinement is unchanged and still applies on that path.
- **Existing installs are unaffected** — the roster union keeps any already-registered agent,
  `monitor` included, across a `--force` rotation. Pinned by test in both directions.
- **The bulk mint now says so, loudly, per agent:** any remote-classified agent minted without
  `--reveal` is labelled UNDELIVERABLE in the per-agent report, with the exact recovery command
  for that agent — and the framing states it is operator-run, never through an agent.

---

## [0.9.42] — 2026-08-24

### Fixed — an authorization refusal that says so, instead of a dead gateway

- **An auth or role refusal was reported as "coordinator unreachable".** The gateway's auth
  middleware answered 401/403/503 with plain-text bodies while every other reply is JSON; the
  client decoded bodies before looking at the status class, so any unenumerated status turned
  into a JSON decode error and the generic handler blamed a dead gateway — sending the operator
  to debug a process that was running perfectly. Measured live: a fresh install's verification
  failed with "is hive_mind_proxy.py running?" when the true answer was a read-only token being
  refused a write.
- The middleware's eight error raises now carry the same JSON body shape the rest of the gateway
  already speaks (status codes, status lines, `WWW-Authenticate` and `Retry-After` unchanged).
- The client now branches on status class before any decode, in exactly one place: 401 keeps its
  two honest wordings, 403 leads with the gateway's own sentence, other errors name the HTTP
  status and body, and a malformed reply from a live gateway is called that — the word
  "unreachable" is reserved for transport failures that actually establish it. A structural
  guard makes it impossible to label an answered reply unreachable. Same rule applied to the
  MCP client at parity (twelve sites).
- 21 new tests against a real loopback server, mutation-checked; postflight now surfaces the
  gateway's actual refusal through the untouched A4/A5 lines.

---

## [0.9.41] — 2026-08-24

### Fixed — an installer that refuses a blank password

- **The install's password prompts accepted an empty string in silence.** Pressing Enter at the
  Neo4j or Postgres password prompt — the very gesture the preceding bracketed-default prompts
  train — wrote `NEO4J_PASSWORD=` / `PG_PASSWORD=` as literal empty strings, and the install
  reported success. The prompts now refuse any password of 8 characters or fewer and ask again,
  explaining what was wrong.
- **A pipe that ran dry no longer completes an install on blank credentials.** Feeding the
  installer from a script that supplies too few answers used to fall through every remaining
  prompt on empty defaults. If input runs out before a valid password is given, the install now
  stops with a nonzero exit naming the step, instead of finishing with credentials nobody chose.
- The validation lives in a marker-delimited block with its own extracted unit tests, each guard
  mutation-checked (inverting the length check and removing the end-of-input guard each kill
  named tests). Suite: 2454 passed, 1 skipped.

---

## [0.9.40] — 2026-08-24

### Fixed — scripts that answer `--help` instead of acting on it

- **`install_service.sh` had no argument parsing at all.** Every flag was swallowed and the script ran
  regardless, so probing it with `--help` — the most ordinary thing anyone does to an unfamiliar
  script — created the systemd unit, started the service and enabled linger. It now prints its header
  and exits, and refuses an argument it does not recognise rather than proceeding.
- **The same flag now behaves the same way everywhere.** `bootstrap_tokens.sh` rejected `--help`,
  `sync_skills.sh` and `install_service.sh` ignored it and ran, and `update_framework.sh` honoured it.
  Four behaviours across one surface is a guess the operator has to make per script.
- **The uninstall's own "reverse with" text did not restore a working agent.** Followed literally it
  left the agent registered with a token delivered nowhere, and its fallback advice named a command
  that refuses an already-registered name. Every step is now checked against the scripts rather than
  assumed: `sync_skills.sh` needs `--install` to recreate a directory it otherwise skips, the re-mint
  needs an install path or the plaintext goes nowhere, and the gateway needs restarting because auth
  is frozen at startup.
- **The mint's own recovery advice pointed at a command that cannot work.** By the time it prints, the
  name is already registered, so the `--add` it suggested hits the already-registered refusal. It now
  names the flag that re-issues an existing name.
- **Two more scripts printed a line of their own body as help.** The hardcoded line range fixed in
  `update_framework.sh` had drifted the other way here, so the dynamic boundary now applies to every
  script that prints its header — and a test asserts no help output contains a line of body.
- **A passing linger check was silent,** so a check that succeeded and a check that never ran looked
  identical. It now states which of the three answers it found, briefly, and stays loud only on `no`.

---

## [0.9.39] — 2026-08-24

### Fixed — an update that can say what is wrong with the host

- **A gateway that dies at logout looked healthy.** Without linger, systemd tears down the user
  manager when the last session ends and takes the gateway with it. The next login starts it again,
  so `systemctl --user is-active` is answered by the manager the asker just started: it reports
  `active` while nothing is listening on the port. The failure is only observable *after* a session
  ends, and every check the framework ships runs *inside* one.
- **Install already refused to finish without linger; nothing re-checked afterwards.** A host
  installed before that gate existed took every subsequent upgrade and stayed broken, reporting
  active throughout. The update now reads the persistent linger marker — which needs no session and
  cannot be fooled by the asker's own — and reports `yes`, `no`, or `not applicable`.
- **The verdict reaches every way the run can end**, including the postflight-failure path, which is
  the run an operator is least likely to scroll back through. A warning printed once in the middle of
  a transcript and then followed by a green banner is decorative.
- **It says which user it is about**, because `USER` is inherited and is not always the user that owns
  the gateway. And it declines to assert what it has not established: a host whose gateway is not a
  `systemd --user` service is told what would follow *if* it were, not that its gateway is about to die.
- **An upgrade on a branch whose upstream was deleted died on git's own error** — the failure this
  script's documentation promises it prevents. It refused a detached HEAD and a tarball tree and had
  nothing to say about a third case that a squash-and-delete workflow produces routinely. It now
  refuses in the same voice as the other two, and never switches branches on the operator's behalf.
- **It says plainly when the checkout is not on `main`,** at the start and again at the end. Pulling a
  stale branch and upgrading to the latest release are different things that previously looked
  identical — and on a branch that still exists, the second would have exited zero having moved nothing.
- **Being unable to reach the remote is not evidence that a branch was deleted.** The two are
  distinguished by exit status, the lookup is bounded so a hanging remote cannot stall an upgrade, and
  the unreachable case proceeds rather than refusing.
- **`--dry-run` predicts refusals instead of performing them.** A dry run now reports what a real run
  would refuse to do and still exits zero, which is the entire point of asking.
- **`AGENTS.md` described a migration that previews before applying.** It has not done that since
  0.9.35.

---

## [0.9.38] — 2026-08-24

### Fixed — an upgrade you can decline, and a runbook whose commands actually run

- **`update_framework.sh` can now be told not to migrate.** Step 6 ran the domain backfill with
  `--apply` and no way to say no. How much it touches depends entirely on the host — nothing at all on
  a fresh install, several hundred records on an established one — and a routine upgrade should not
  force a data migration on an operator who is not ready for one. `--no-domain-backfill` declines it
  for that run. Without the flag nothing changes, so no existing upgrade behaves differently.
- **The flag is deliberately not `--skip-backfill`.** That name is two characters from the existing
  `--skip-backup`, which guards the opposite risk. The dangerous typo is not the one that gets
  rejected — it is the one that still parses, lands on the other real flag, and skips the
  pre-migration backup while running the migration unprotected.
- **Skipping a step no longer renumbers the ones after it.** The skip branch advances the step counter
  explicitly, so step 7 and step 8 keep the numbers the documentation gives them.
- **`--help` had been cutting off its own exit contract.** It prints a fixed range of header lines, and
  the range had already fallen behind the header; the sentence stating when the script exits zero was
  being truncated before this change. The range now matches the header.

### Fixed — three documented commands that could not work as printed

- **The manual gateway runbook named a file that does not exist.** `cp .env.example .env` pointed at
  the repository root; the file lives at `shared-memory/.env.example`, and the framework env file is
  `shared-memory/.env` — the root path is only a fallback.
- **Its compose invocation omitted `--env-file`,** so it aborted on the `NEO4J_HOST_DIR` and
  `PG_DATA_DIR` substitutions the compose file requires.
- **Its doctor example ran the bridge under a bare `python`,** which fails on the script's `httpx`
  import.
- In all three cases the README already documented the same step correctly. This was two published
  surfaces disagreeing with each other, not an open question — found by reading the published
  documentation cold, on a host that had nothing else to go on.

---

## [0.9.37] — 2026-08-23

### Fixed — a restored host had the corpus and no way to say anything was wrong

- **A backup set now carries the framework logs.** It was the two stores and nothing else, so a
  restored deployment came up with the corpus and no operational history: the credential audit trail,
  the gateway audit trail, the dreaming metrics and the daily logs live only in the framework log
  directory and were in no backup. The monitor reads that directory directly, so a restored host
  showed a healthy corpus and could not surface a single warning — it had nothing to read. On a real
  install the whole directory is 2.4 MB against a 21 MB dump; size was never the reason. Opt out with
  `BACKUP_INCLUDE_LOGS=0`.
- **Restored logs land beside the live ones, never inside them.** The stores are replaced wholesale
  because the corpus is the same corpus wherever it runs. Logs are not: they are one machine's record
  of what happened on it, and unpacking another host's audit trails into the live files would
  interleave events that never happened here — an audit trail that is confidently wrong, which is
  worse than one that is merely short.
- **Safe and findable are two requirements.** A sidecar inside the live log directory would have been
  read as local by the monitor and by logrotate; moving it out without a pointer would have meant
  nothing could find it at all. Restored sets land under `restored-logs/`, every file carries a
  `restored-` prefix so a copy taken out of there still says what it is, and a stable `latest`
  pointer with a `RESTORED.json` states plainly that this is another host's history.
- **Absence stays normal.** Every set written before this has no logs artifact, and both `--verify`
  and restore read that the way they read any other older field.

---

## [0.9.36] — 2026-08-23

### Added — the framework can be uninstalled

- **`uninstall_framework.sh`, with three levels and no default.** There was no uninstall at all: no
  script, and nothing in the docs. Tearing a host down meant improvising, which is how two machines
  end up in states no surface describes. `--level` is required, because the safe default for an
  operation with no undo is to say what you mean. `service` stops the gateway being a service and
  removes every agent's skill directory — which is where its raw token lives — and is reversible.
  `data` adds the stores, their bind-mounted directories and the gateway `.env`. `all` adds the model
  weights, because a level called "all" that quietly preserves them is not "all".
- **A backup gate on the irreversible levels**, evaluated before the dry run exits, so a preview
  reports "it would refuse" rather than hiding it.
- **`~/.shared-memory` survives every level.** It holds the backup sets, the credential audit trail,
  the capacity measurement history and every postflight baseline — and **none of those are in a
  backup**: a set is exactly a pgdump, a cypher export and a manifest. That directory is the only
  copy in existence. An audit trail an uninstall can erase is not an audit trail, and the
  measurements describe the machine rather than the installation.
- **The stores' data directories are removed from inside a container.** They are bind mounts owned by
  the containers' uid: `docker compose down -v` does not touch them, and the operator usually cannot
  delete them either — so an uninstall could report success while the corpus sat on disk. Failure is
  now loud, with sudo named as the fallback.
- **Credentials the operator placed by hand are reported, never deleted.** An uninstall has no
  business removing an API key it did not create, and equally none leaving one behind silently.

### Fixed — a registered token nobody could receive

- **A bulk mint says when a token cannot be delivered.** Three of the seven default agents have no
  seeded install path, so their digests are registered and their tokens written nowhere. That part is
  deliberate; saying nothing about it was not. Worse, the report told the operator to run
  `generate_tokens.py --reveal <name>` afterwards — which, run later, is a **full rotation of every
  agent**. The guidance printed beside a fresh credential destroyed all the others.
- **`--remint` re-issues one agent.** Recovering a single undelivered token used to cost every other
  agent's credential, because `--add` refuses an existing name and `--force` rotates the fleet.
  Refusing an accidental rotation should never have made a deliberate re-issue impossible.

### Fixed — a check that named a component it never compared against

- **An unreachable gateway is no longer reported as an outdated one.** The client runs, reaches
  nothing, and reports `compat: unknown` — which is not a version comparison. Calling that "the
  GATEWAY needs upgrading" accuses a healthy gateway of being old when it is simply not running, or
  is at a different address. Third variant of the same misattribution, and the one that shipped in
  the release that fixed the other two.

---

## [0.9.35] — 2026-08-23

### Fixed — being read-only was a promise made at mint time, not a rule the gateway kept

- **The read-only roster is now enforced on every request.** It lived in the token minter, so an
  identity was read-only only because whoever minted it had written `name:read` into `AGENT_ROLES`.
  The gateway believed that line, and **absence from it means full read/write** — so an agent
  registered before the rule was honoured on a given path, an interrupted write, or an older tool
  rewriting the line all silently widened a read-only identity. A guarantee a file edit can switch
  off is not a guarantee. The roster now lives in one module the minter and the gateway both read,
  and the gateway applies it to every authenticated request: a read-only identity is confined
  whatever the file says, including when the file says nothing.
- **It is a roster, not a special case for one name.** An identity is confined in code, through
  `SHARED_MEMORY_READ_ONLY_AGENTS`, or by an operator's own `name:read` declaration — the roster
  cannot enumerate names this framework has never shipped, so a declaration is the other way in.
  All three are enforced. Startup logs the roles actually applied, and warns when an agent is
  confined by the roster but not declared in the file, because that file is what an operator reads.
- **A bulk mint no longer erases confinements it did not know about.** It rebuilt `AGENT_ROLES`
  from the roster alone, deleting operator-declared entries — including the backup credential
  restricted to `/admin/*`, which absence from that line widens to full access. It merges now.
- **The registry is written in one pass, behind a lock.** Three sequential read-modify-write calls
  meant an interruption could leave a new agent holding a token with no role, which is the widest
  outcome available; and two concurrent mints each read the same baseline, so the later write
  discarded the earlier agent while its token had already been written to disk.

### Fixed — a restore could leave the two stores disagreeing, and only when forced

- **`restore.sh --force` clears the graph before Postgres is overwritten, not after.** A clear that
  failed part way — a timeout, a dropped connection — used to leave Postgres holding the restored
  corpus and Neo4j holding a partly-emptied old one. That is the split-brain a quiesced backup
  exists to prevent, manufactured by the restore itself. The only failure it can now produce is
  "nothing was overwritten yet".
- **The exported schema statements are made idempotent as they are replayed.** The export emits bare
  `CREATE CONSTRAINT` and `CREATE INDEX`, so replaying onto a store that already has them aborted
  the transaction — and a store that already has them is precisely what `--force` is used on. The
  rewrite happens in stream rather than at export time, deliberately: fixing the exporter would help
  only backups taken afterwards, and every set already on disk would stay unrestorable onto a live
  host.

### Added — the framework upgrade is a procedure you can run, and a restore says it is unfinished

- **`update_framework.sh`.** Install had four scripts, the client had two, and bringing a deployment
  forward was eight commands of prose — including an ordering guard whose violation blanks the
  content of every record it touches. Prose cannot refuse and cannot be run. Upgrade and restore
  turn out to be one procedure entered from opposite sides, so `--from-restore` is a flag rather
  than a second script.
- **Every step fails closed.** Steps that nobody had remembered to check now stop the run: a failed
  fetch used to migrate the old code and report success, and a failed restart left the previous
  gateway answering the health probe, after which the domain backfill enqueued repair rows that an
  older worker turns into blanked records. The restart is verified by **version**, not by liveness,
  which is the one thing an old process cannot fake.
- **`ops/restore.sh` no longer ends at "Restore complete".** A restored database sits at whatever
  schema level its dump was taken at, under a gateway expecting a newer one, and the closing line
  read as if the job were done. It now says the data is not yet migrated and names the command that
  finishes it.

### Fixed — migrations are forward-only, and now say so

- **`apply.py` refuses a database ahead of the checkout.** Selection is by position, so a ledger a
  dozen releases ahead produced an empty pending list — indistinguishable from being up to date —
  and the tool printed `Up to date` at a filename it had never seen. The state is derived from the
  ledger, which travels inside the dump, so a restored database states its own level without a
  manifest field that could drift from the schema it claims to describe.
- **`--status` reports what it could not say before.** It returned before the adoption check, so a
  populated database whose migrations had all run printed every migration as pending — reading
  exactly like a fresh install, when that pending list is the one thing that must not be run. It
  also returns codes a scheduled check can gate on: 3 ahead, 2 needs adoption, 0 actionable.

### Fixed — a check that blamed a component it never reached

- **`update_skill.sh` runs the documented invocation.** It called a bare `python3`, while the
  published command supplies httpx through `uv` — so the check passed wherever httpx happened to be
  importable globally and failed on every clean install. And `doctor` exits 1 both for a version
  verdict and for an interpreter crash, so a missing local dependency was reported as "the GATEWAY
  itself needs upgrading" about a gateway that was healthy. It now reports a gateway verdict only
  when the client actually returned one, matched on the JSON key rather than a word a traceback can
  contain.

---

## [0.9.34] — 2026-08-23

### Fixed — the install verification could never check an external reasoning backend

- **`postflight.sh` now asks for compressed responses.** It used `--compressed` nowhere, and a
  hosted API gzips where a local `llama-server` does not — so A8 wrote gzip bytes to its response
  file, found no content, and reported "HTTP 200 but no usable completion content", **naming the
  backend for a defect that was entirely local**. A direct request to the same gateway, same model,
  same moment returned a normal completion. The check passed everywhere it was ever run, because it
  only fails when pointed at exactly the configuration it exists to prove.

### Changed — the sudo grant for an unattended install is scoped, validated and self-removing

- **The runbook no longer asks for unrestricted root.** It described installing
  `<user> ALL=(ALL) NOPASSWD: ALL` — passwordless root for the account, not the install, with
  cleanup depending on the agent remembering. It now generates a scoped grant covering only the
  steps the same file enumerates as needing root, validates it with `visudo -cf` before installing
  it, writes it `0440`, and makes the file say what created it and how to remove it.
- **It is honest about what the scoping does and does not buy.** A package-manager entry runs
  maintainer scripts as root and is a root shell in disguise; docker-group membership and a `tee`
  into `sysctl.d` are each one step from root; only two of the five are genuinely narrow. Handing
  the user each command remains the default and the safer path.
- **Binaries are resolved on the target host, not guessed.** Paths differ by distribution —
  `usermod`, `sysctl` and `visudo` live in `/usr/bin` on Fedora and `/usr/sbin` on Debian and
  Ubuntu, and Debian keeps `sbin` off a normal user's `PATH` entirely, so a lookup that works for
  the operator finds nothing for the tools the grant needs. They are now resolved the way the root
  shell that will run them resolves them, and a missing one stops with its own name.
- Docker's own install commands are taken from Docker's current instructions per distribution, and
  the Neo4j ownership step the installer falls back to is now covered as well.

### Changed — the capacity signal is measured against payloads that actually occur

- **The projected service time now rests on the largest payload really observed**, not on a
  theoretical maximum no query produces. On the reference machine that theoretical basis was roughly
  five times the biggest real search and seven times the average, which made the gateway report that
  a single search exceeded a tolerable wait while real searches completed in seconds. The tolerance
  itself was never the problem and is unchanged.
- **The record says which basis it used**, with the sample count and observed maximum behind it, so
  a reader never has to guess. Until enough searches have been seen it falls back to the theoretical
  basis and says so. The average is reported alongside as context and gates nothing.
- **A new derivation is taken whenever a larger payload appears than the stored record knows about.**
  An earlier attempt keyed this to process-local state and so could fire only once per installation:
  after any restart it went permanently quiet while continuing to report a sample count and a
  maximum belonging to a process that no longer existed — and lower than reality, which is the
  dangerous direction for a capacity bound. Comparing against the durable record instead makes it
  restart-safe, and firings stay rare because new high-water marks are rare.

---

## [0.9.33] — 2026-08-23

### Added — the agent install path never said how to get the code

- **A new step before Phase 0 obtains the source.** `AGENTS.md` opens by promising to get this repo
  installed, then went straight to the interview and on to writing `.env` — while the interview
  itself already assumes the checkout, since Q2 has the agent check paths in the compose file.
- **The release tarball is the one prerequisite a user without sudo can route around.** Installing
  `git` may need an admin; unpacking a tag archive does not, which buys an unprivileged user the run
  up to Phase 2 and a clear view of what still needs one. Both routes now carry a command, including
  the extract directory GitHub actually creates. `preflight.sh` still reports a missing `git` as a
  failure, correctly, because the documented upgrade path is `git pull`.

### Added — preflight checks the tools the scripts run, and says what each one costs

- **`curl`, `python3` and `timeout` now fail preflight.** All three carry postflight's verification
  path and postflight guards none of them, so a host missing one used to pass preflight and then fail
  later, reporting whatever the script was doing rather than the missing tool. A missing `timeout` is
  the clearest case: the probes it wraps return 127 with empty output, and postflight reports a parse
  failure that reads like a slow gateway.
- **`gzip`, `gunzip`, `sha256sum` and `flock` warn under *Recommended*** and name what stops working.
  The gateway runs without them; only `ops/backup.sh` and `ops/restore.sh` do not.
- **`node` is reported, and explicitly not as a framework dependency.** No framework or helper script
  runs it. The agents that consume the skill do, and `mcp/mcp.json` launches two of its servers with
  `npx` — so a gateway-only host needs none of it while an agent host needs all of it. As with `uv`
  in 0.9.30, the upstream installer lands it user-local where a profile-free agent shell may miss it.
- Tests pin each message against the code, so a message cannot drift into naming a script that no
  longer calls the tool.

### Fixed — a 401 that blamed the token when no token had been sent

- **Both clients now say which of the two failures actually happened.** `memory_bridge.py` answered
  every 401 with "Coordinator rejected token" — including when it had sent no `Authorization` header
  at all, which pointed the operator at comparing a token value against the gateway's `AGENT_TOKENS`
  when nothing had been configured to compare. The missing-credential case now says so plainly, and
  both branches still name the variable to set and the file to set it in.
- **`vector-skill.py` carried the same wording and the same defect**, and is fixed alongside it, so
  the two front doors stay at parity.
- Nine call sites in `memory_bridge.py` had each inlined their own copy of that message. They now
  route through one helper, guarded by a test that fails if an inline message ever returns. Which
  sites log an auth failure is deliberately unchanged.

---

## [0.9.32] — 2026-08-23

### Fixed — following the documented install order left a fresh host running with authentication off

- **Tokens for local agents are now minted in Phase 8, after each agent's package is installed.**
  The mint writes a token straight into an agent's skill directory and refuses when that directory
  does not exist — deliberately, because the alternative is a credential minter that creates
  directories. But the directories were created in Phase 8, documented to run *after* Phase 6, so on
  a genuinely fresh host Phase 6 refused every local agent and produced an **empty `AGENT_TOKENS`**.
- **An empty `AGENT_TOKENS` parses the same as an absent one, and both mean auth off** — so an
  operator following the documented order ended up with an unauthenticated gateway. Phase 6 now mints
  only the remote and registry identities it can actually deliver, and says plainly that the CLI
  agents are minted later; Phase 8 creates each directory, installs the package, then mints that one
  agent. Nothing was ever silently discarded — the refusal has been loud and carried its own recovery
  since 0.9.27 — but the order guaranteed the refusal on every fresh install.
- **Phase 6 no longer claims something that cannot happen on a fresh host.** It stated that the mint
  "writes each LOCAL agent's token straight into that agent's own skill `.env`", which is impossible
  before any skill directory exists.

### Fixed — a verification step that its own failure mode satisfied

- **Phase 7 now distinguishes "auth configured" from "auth off" by the payload's shape.** It used to
  tell the operator to expect `"auth_required":true` from `/health` — but an auth-off install serves
  the *full* payload to everyone, so the expected value was produced unconditionally by the very
  state the check should have caught. On an auth-configured install an anonymous caller gets exactly
  `{status, version, api_version}` and no `auth_required` key at all; on an auth-off install every
  caller gets the full payload with `auth_required` spelled out as false. One unauthenticated request
  now separates them, which also means the check works before any token has been minted.

## [0.9.31] — 2026-08-23

### Fixed — a backup manifest field that could only ever say zero

- **`pg_toc_entries` was computed on the host, where the tooling does not live.** `backup.sh` ran
  `command -v pg_restore` on the machine, while Postgres runs in a container — so the check always
  failed, the `|| echo 0` branch always fired, and every manifest this framework has ever written
  recorded `0`. Measured: a real 22 MB set whose manifest says `0` actually holds **189** entries.
  It is now counted inside the database container, using the same idiom the rest of the script
  already uses to reach Postgres. `--verify`'s own copy of the broken check is fixed with it — it had
  been silently skipping the cross-check forever.
- **A recorded `0` is treated as "predates a working count", not as a real value** — it is the only
  number the old code could produce, so every backup set made before this release still verifies
  cleanly instead of turning into a false mismatch.
- **The manifest now records whether the set was quiesced**, and how — a full drain or a drain that
  timed out. An operator holding a backup could not previously tell whether client writes were shed
  when it was taken, while `restore.sh`'s own closing message already warned that a count mismatch
  "can be normal if the backup ran without full quiesce". Older manifests read as **unknown**, never
  as "not quiesced".

### Changed — the agent install path drives the installer instead of re-implementing it

- **Phase 1 now runs `install_framework.sh` rather than mirroring what it does.** The agent path had
  hand-copied the file write and directory creation and never picked up the `chown` the script
  performs for Neo4j's `import`/`plugins` dirs — so agent-driven installs silently skipped it and the
  container crash-loops on "/import is not accessible". That was the second instance of one class: an
  agent path that mirrors a helper's side effects stays correct only until the helper grows a new one.
  Driving the script means this phase changes when the script changes. A test pins the documented
  answer sequence against the prompts the script actually issues, deriving both sides rather than
  restating either, so the coupling cannot drift silently.
- **Phase 8b names opencode's constitution file** (`~/.config/opencode/AGENTS.md`), says the
  `AGENT_INSTALLS` registry is the real roster and the prose list only illustrative, and warns that a
  repository clone on the same machine is **never** the copy to install from — only the installed
  skill's own file, whose path is now stated explicitly. A same-machine clone can sit on a different
  tag than the last sync, so copying from it installs something the skill does not ship.
- **Phase 0 asks about the GPU** (a GPU host could silently end up CPU-only), Phase 1 reads the render
  group with `stat` instead of assuming the name `video` (wrong on Debian), Phase 2 covers docker's
  `data-root` sizing, and Phase 3 says which steps cross the root boundary.
- **Adding an agent has a documented order.** `--add` refuses a target directory that does not exist
  (so a minted token is never silently discarded) while sync only creates paths the registry already
  names — two correct guards that are jointly circular. The runbook now says: create the directory,
  mint, then sync.
- **README and `AGENTS.md` say eight assertions**, matching the contract since 0.9.25.

## [0.9.30] — 2026-08-22

### Fixed — an agent could not run the skill on a machine where you can run it yourself

- **Preflight now checks whether `uv` is reachable without your shell profile.** It already checked
  that `uv` was on *your* PATH, which is a different question: the upstream installer puts `uv` under
  `$HOME/.local/bin` and relies on your profile to expose it, so an agent that spawns a
  non-interactive, non-login shell cannot find it — while preflight passes on that same machine. The
  new check resolves `uv` in a cleared environment against the system default PATH, and when it is
  reachable only via your profile it says so, names the consequence, and gives two remedies that keep
  the upstream installer: symlink `uv` onto the system default PATH, or set PATH in that agent's own
  configuration. It is a warning, not a hard failure — a host running only an MCP client is not
  broken by this.
- **The failure it catches is silent, which is why it needed a check at all.** An agent that cannot
  reach the skill does not report a broken memory system. It answers some other way, or saves nothing.
- `sync_skills.sh` prints the same warning once per run when it sees at least one installed agent
  directory, since that is the moment an agent install is known to exist. Neither check runs under
  `uv` or Python — they cannot, since those are what may be missing.

### Changed — the install documentation says where Docker and uv come from

- **Quick Start now names the sources** — [Docker's own instructions](https://docs.docker.com/engine/install/)
  and [Astral's own instructions](https://docs.astral.sh/uv/getting-started/installation/) — rather
  than leaving an operator preparing a machine by hand to infer it, and states why: one baseline that
  behaves the same across distributions.
- **§14 no longer offers the distribution package as the primary route for Fedora**, and now says
  plainly that **podman is supported on principle and requires further testing** — the `podman-docker`
  shim should make the helper scripts work, but no end-to-end install has been run on it.

### Removed

- **`compose.gpu-encoders.yaml`.** The GPU encoders it provided are services in the main compose file,
  selected by `.env` knobs, so the older two-file overlay was superseded and referenced by no install
  surface at all. **If you still run the two-file form** — `docker compose -f postgres_neo4j_limits.yaml
  -f compose.gpu-encoders.yaml …` published in 0.8.52 — drop the second `-f` and select the GPU
  encoders through the `.env` knobs documented in `.env.example` instead.

## [0.9.29] — 2026-08-22

### Fixed — adding one agent silently stopped every existing agent from being updated

- **The install-path registry is a union with what is already installed, never a replacement for it.**
  The registry only starts existing when someone adds an agent, and it then names only that agent —
  every install predating it is registered nowhere. 0.9.28 treated it as the whole target list, so
  the first `--add` on a machine with existing installs dropped them from delivery, with no SKIP line
  and no other symptom, leaving those agents pinned to whatever version they last received. Sync now
  targets everything registered plus any historical default that actually exists on disk, and prints
  where each target came from. A default path that is *not* installed is still never created.

Caught on a live host immediately after the first real additive mint: the sync reported one target
where the machine had more.

## [0.9.28] — 2026-08-22

### Fixed — three tests asserted an isolation they did not have

- **`mint()` and `add_agent()` bound the gateway `.env` path as a default argument**, which Python
  evaluates once at import. Three tests rebound that module constant expecting to be redirected at a
  temporary file and were silently ignored — they passed only because the tree they ran in happened
  to have no gateway `.env` at all, and one of them failed the moment the suite was run on a machine
  that had one. The path is now resolved at call time. Runtime behaviour is unchanged: a real
  invocation still reads the real `.env`, which is the point.

### Changed — skill delivery follows the registry instead of a hardcoded list

- **`sync_skills.sh` takes its targets from `AGENT_INSTALLS`** when the registry exists, falling back
  to the historical four paths when it does not, and still yielding to
  `SHARED_MEMORY_SYNC_AGENTS` when that is set. Without this the two halves of the roster disagreed
  about where an agent lives: 0.9.27 made the mint follow the registry while delivery still walked a
  list of guesses.
- **`--install` creates a target directory the registry names, and only one it names.** The default
  stays update-only — an install that is absent is reported and skipped, never conjured — but on a
  genuinely fresh host that meant neither the mint nor the sync would create the directory the other
  one needed, and the operator was left to discover the gap. A registered path is an explicit
  statement of where an agent lives, so creating it honours the registry rather than guessing.
- **`SHARED_MEMORY_ENV_FILE` overrides which `.env` the registry is read from**, for the same reason
  the agent list has had an override: otherwise the registry branch could only ever be exercised
  against the machine's real `.env`, and its tests would have to read this script's source and
  believe it rather than run it.

## [0.9.27] — 2026-08-22

### Added — agents are registered, not hardcoded, and adding one no longer rotates everyone's token

- **`AGENT_INSTALLS`, an install-path registry in the gateway `.env`.** The roster used to be a fixed
  list in two places, so adding any agent required a framework release, and each agent's install path
  was *guessed* from its name. The registry records where an agent actually lives, at mint time, and
  the tooling syncs exactly what is registered — inferring nothing and prescribing no layout.
- **Additive mint: `--add <name> [--install-path <path>]`.** Registers one agent and leaves every
  other agent's digest byte-identical, copied verbatim rather than recomputed. Previously the only
  way to add an agent was a full rotation of every token on the machine.

### Fixed — a fresh install could mint tokens that nobody could ever use

- **Tokens are no longer discarded in silence.** The mint writes each agent's token straight into its
  skill `.env` and prints nothing, which is the correct custody design — but on a machine with no
  agent directory yet, there was nowhere to write, so the plaintext was dropped while the digest was
  still registered. The operator was then told to install a token that no longer existed, and the
  only recovery was rotating everything. A missing target directory is now refused, loudly, and
  nothing is minted or registered for that agent.
- **The service installer no longer reports linger it did not enable.** It tried unprivileged, failed
  silently on a non-interactive session, printed success anyway, and left a gateway that dies at
  logout — the one outcome the script exists to prevent. It now retries under `sudo -n`, verifies the
  real end state, and on failure prints the exact command and what its absence costs.
- **One live `AGENT_TOKENS` assignment instead of two.** The shipped example carried an empty
  assignment and the bootstrap appended a real one, leaving a file that worked only because the
  parser takes the last — while the same file is also passed to `docker compose --env-file`.

### Security — hardening the paths the registry turned into data

Making install paths operator-supplied is what turned four latent assumptions into real exposures.
All four were reproduced by execution before being fixed, and again afterwards.

- **A symlinked parent directory defeated the symlink guard.** `O_NOFOLLOW` protected only the final
  component, so a token could be written outside the registered tree while the mint reported success.
  The parent is now walked one component at a time with `openat(O_NOFOLLOW)`, refusing at whichever
  hop is a link — chosen over comparing a resolved path, which leaves a check-then-use window a
  same-uid process can win.
- **A comma or newline in an install path injected registry entries.** A crafted path parsed back as
  two registrations, so the next rotation would write one agent's fresh token into a directory chosen
  by whoever supplied the value; a newline injected an entire assignment into the `.env`. Registry
  fields now refuse separators, newlines, NULs and padding at input — a separator that can occur in
  the data is not a delimiter.
- **Two spellings of one path bypassed the collision check.** It compared strings, so an alias
  slipped past and one agent's token overwrote another's — after which that agent authenticated as
  the other, and records were attributed to the wrong source. Paths are now compared by resolved
  identity.
- **A partial failure no longer revokes a working credential.** Per-agent writes are atomic, a
  failure carries the existing digest forward untouched, and the run reports which agents were
  affected instead of ending in a stack trace.

## [0.9.26] — 2026-08-22

### Added — searches now record how much text the reranker was actually given

- **`rerank_payload_chars` and `rerank_payload_docs` on every search result**, alongside the existing
  `ranked` flag, plus cumulative `rerank_payload_chars_total` / `rerank_payload_docs_total` on
  `/memory/telemetry`. The count is taken after the per-document clamp, so it is what was really sent
  rather than what the records happen to contain.
- **Why it was missing mattered.** A capacity sweep across differently-sized hosts produced a finding
  that could not be resolved, because nothing recorded the payload size per request: with only a
  latency and a configured cap, the fixed per-request overhead — embedding, two database round trips,
  candidate batching, HTTP — cannot be separated from the effect of document length. The capacity
  model carries no fixed-overhead term for exactly that reason, and below roughly 2000 characters it
  crosses from conservative to optimistic, which is the one direction a safety bound must not err.
- **A fallback records what it would have sent.** When the reranker is unreachable and results are
  served in vector order, the payload is still counted, so a zero never has to be read as either
  "nothing was sent" or "not measured" — those are now distinguishable states.

Purely additive: no existing key is renamed or restructured, `api_version` is unchanged, and the
counting is arithmetic over data already in hand — no extra query, no new failure mode in the search
path.

## [0.9.25] — 2026-08-22

### Added — install verification now exercises the reasoning backend, not just its liveness probe

- **A new assertion, A8, drives a real completion through the gateway.** Until now an install could
  pass full verification with a dreaming path that had never once succeeded. That is not
  hypothetical: it is exactly what happened in 0.9.24, where a doubled `/v1` made every reasoning
  call 404 while the liveness probe, both daemons and all seven assertions stayed green. A8 posts an
  actual chat completion through the same proxy join that broke, and requires HTTP 200 **with
  non-empty content** — a 200 carrying nothing is a failure, not a pass.
- **It keys on the backend's reported health, not on what is configured.** The configured backend
  list is never empty — an install that sets nothing still resolves to a local default — so
  "is a backend configured?" is not a question with a useful answer. A8 instead runs when the
  gateway reports at least one backend `ok`, and **skips, loudly, when none is healthy**. An install
  that deliberately runs without an LLM therefore cannot be failed by this check, while an install
  whose gateway believes its backend is fine gets that belief tested.
- **The failure message names the known cause.** A 404 from this path says so, and names the base URL
  it used, because that is the shape a doubled path segment takes.

### Fixed — the install baseline no longer reads as a steady-state measurement

- **A6's timings now state the corpus size they were measured against.** On a fresh install the
  baseline is taken against a one-record corpus, so the reranker scores a single document rather than
  a real candidate pool. Those numbers are a floor, not a search time, and they are not comparable
  to a later re-baseline taken on a mature corpus. The emitted JSON and the printed summary now carry
  the corpus size, so the difference is visible rather than inferred.

The verification contract is now eight assertions rather than seven; `Documentation/postflight.md`
is the specification and has been updated alongside the script.

## [0.9.24] — 2026-08-22

### Fixed — the documented cloud-backend configuration could never work, and failed silently

- **The gateway doubled `/v1` when forwarding to a backend whose base already ends in `/v1`.**
  Every OpenAI-compatible cloud provider publishes such a base — including the DeepSeek example
  this project ships in `.env.example` — while the daemons address the gateway at
  `/v1/chat/completions`. The join produced `/v1/v1/chat/completions`, which providers answer with
  404. Measured live on a fresh install: 404 on the doubled path, 200 on the correct one, with the
  same credential.
- **It failed invisibly, which is the worse half.** A 404 is never billed, so neither the token
  counters nor the provider's own dashboard showed anything wrong, while `/health` reported the
  backend `ok`, both dreaming daemons reported `running`, and full install verification passed.
  The only symptom was that dreaming never produced anything — on a 30-second retry loop, forever.
- **A 404 no longer counts as "backend alive".** The liveness probe accepted any status below 500,
  so a backend whose every real call 404s reported itself healthy. A 404 now means "not served
  here" and falls through to the next probe candidate instead of being accepted.

The de-duplication lives at the join every proxied route passes through, so a base ending in `/v1`
is handled for embeddings and reranking too, not only chat. Local backends are unaffected: a
`http://localhost:5000` base carries no `/v1`, which is why this never surfaced on a development
host and only appeared on the first install configured verbatim from the shipped example.

## [0.9.23] — 2026-08-22

### Fixed — the install path, measured on a bare Debian 13 box with a discrete GPU

A fresh bare-metal install (Debian 13, terminal-only, AMD RX 580) walked the documented path end
to end and found six defects in it. Every one was invisible on a host that already worked.

- **Preflight measured the wrong filesystem for disk space.** It checked the filesystem holding
  the checkout, while images, volumes and both databases land under docker's data-root — often a
  different mount entirely. On Debian's default LVM layout that meant reporting hundreds of free
  gigabytes while the filesystem about to fill had eleven. It now measures docker's data-root, and
  reports the checkout's filesystem separately when the two differ.
- **Preflight asserted a GPU capability it never probed.** `nvtop present` was taken to mean
  GPU-aware dreaming was enabled; on Debian 13 the packaged nvtop links no libdrm backends and
  dlopens them at runtime, so without `libdrm-amdgpu1` it reports no GPU at all — as root too, so
  it does not even read as a permission problem. Preflight now runs the probe, distinguishes
  "sees no GPU" from "sees a GPU but reports no memory" (an older build), and names the library.
- **The RAM check could never pass on the hardware it recommends.** MemTotal is what the kernel
  was left, not what is fitted, so a 16 GB host reports 15 and warned forever.
- **Postgres and Neo4j were published on every interface** while the encoders, which have no
  authentication at all, were correctly confined to loopback — the exposure was inverted relative
  to the risk. Both now default to loopback through `DB_BIND`, the same env-overridable shape the
  inference ports already used, so a gateway on another host stays supported and becomes deliberate.
- **`LLAMA_CPU_THREADS` was silently inert on GPU installs.** The CPU encoder services honoured it;
  the GPU ones passed no thread flag, so llama.cpp claimed every core. Both now honour the budget.
- **Preflight named the gap but not the fix.** The agent running it usually cannot install anything
  — prerequisites belong to whoever administers the host — so every hard failure now records the
  exact command or source, reprinted as one block that can be handed over as-is. Adds a `git`
  check, which never existed.

### Changed — documentation that disagreed with practice

- **Docker installs from Docker's own repository, on every distro.** That is the packaging these
  instructions are tested against; distro packages are still named, with their provenance, as
  fallbacks rather than recommendations. Includes a measured switching trap: purging `docker.io`
  leaves Debian's `docker-buildx` behind, which blocks Docker's plugin and leaves the install
  half-landed — binaries answering `--version` while the daemon is disabled and dead.
- **The credential keyfile example pointed somewhere no install uses**, and hid a reboot trap: a
  runtime/tmpfs path is erased on reboot, so the gateway restarts with that backend excluded, and
  where it is the only backend the dreaming passes stop with no error anywhere. Also marks that a
  `<KEY>_FILE` pointer is used verbatim — `~` is not expanded for it, unlike other path settings
  in the same file.

## [0.9.22] — 2026-08-21

### Changed — verification stops re-minting canaries once your corpus has grown up

- **Postflight gains a re-baseline mode.** Until your corpus holds a live community summary,
  postflight behaves exactly as before: it saves two canaries and verifies the write path with
  them. Once at least one live summary exists, a re-run switches to **re-baseline mode** — it
  saves nothing at all and proves the read path against real Tier-3 content instead, selecting a
  live summary at run time (never a pinned id, which supersession would orphan), searching a
  distinctive phrase from it, and asserting that the summary comes back. The mode chosen, and
  the count that decided it, are printed at the top of every run.
- **The trade is stated rather than hidden**: a re-run no longer re-proves the write path — that
  proof stays anchored to the install canary — and A4 says so in its own output line.
- **Presence, never rank.** The check asserts that the summary is among the returned results, not
  that it ranks highly: Tier-3 narratives are ranked, not guaranteed (the v0.8.54 ruling), and a
  verification tool must not re-assert a guarantee the framework deliberately withdrew.
- **A single row is not the gate.** The probe tries up to three of the most recently updated live
  summaries and passes on the first one retrieved, because a healthy install can legitimately fail
  to surface any one particular summary — measured, on a live corpus, at roughly one row in
  twenty. It fails only when none of the candidates comes back.
- **Honest degradation is distinguished from a dead embedder.** A `ranked: false` result is the
  reranker degrading honestly and waives the presence assertion with a printed line; results that
  carry no ranking field at all are the keyword-fallback shape served when the embedder is
  unreachable, and that is a hard failure — in re-baseline mode nothing else would catch it.
- **Baseline JSON** gains `mode`, and the re-baseline search gets its own `search_rebaseline`
  timing key rather than overloading `search`, whose meaning would otherwise change silently
  between modes while its name stayed the same.
- Control characters are stripped from the extracted phrase before it is printed, so corpus
  content cannot spoof a verification tool's terminal output.
- Spec (`shared-memory/Documentation/postflight.md`) documents all of the above; it remains the
  contract, and the script is the defect where they disagree.

---

## [0.9.21] — 2026-08-21

### Added — OOM faults are legible from any distance

- **Rerank fallback counters surfaced**: `GET /memory/telemetry` gains `rerank_successes_total`,
  `rerank_fallbacks_total` and `rerank_fallbacks_last_ts` (flat additive keys) — the counters
  existed since the fallback shipped but were never readable; a fallback burst on a small host
  now reads as degradation, not quiet.
- **Probable-cause log tail**: when a rerank fails with a dropped-connection shape
  (`RemoteProtocolError`/`ConnectError`/`ReadError` — verified disjoint from the timeout family
  in the pinned httpx), the fallback warning names the likely cause on memory-constrained
  hosts (kernel OOM kill of the reranker) and the exact triage commands (`docker inspect`
  on your reranker container, `dmesg`, the capacity record on authenticated `/health`).
  Timeout-shaped failures keep the plain message — a timeout is not an OOM signature.
- AGENTS.md status runbook carries the matching triage bullet.
- Housekeeping: `HANDOFF.md` (a build-process audit file that reached `main` with v0.9.20's
  merge) is removed from the repository.

---

## [0.9.20] — 2026-08-21

### Added — the capacity instrument: every install knows its own numbers (decision:1424, instrument-first)

- **Capacity derivation in the gateway.** On qualifying events the gateway derives and stores a
  provenanced capacity record: projected rerank-stage service time (worst-case payload ÷
  probe-measured throughput), sustainable queue depth against an operator tolerance
  (`CAPACITY_TOLERABLE_WAIT_S`, default 30 s — measured and human-validated on the developer
  reference machine, not a guess), the client-ceiling mirror, and a **reported-only**
  recommended reranker memory limit derived per host by subtraction (databases and embedder
  protected by arithmetic, never flags). The instrument is read-and-report: it never limits,
  queues, rejects or resizes a request.
- **Triggers with provenance**: `first_derivation` (INFO; defers until the first healthy
  reranker probe rather than freezing a bad baseline), `gateway_start_fingerprint_mismatch`
  (loud old→new basis log ending with a re-run-postflight recommendation — every hardware
  change gets a fresh verification era), `probe_drift` (×2 band, guarded on healthy probe
  status both sides), `config_change`, and `basis_recovery` (a stored unhealthy baseline
  recovers on the next healthy probe). Records are JSONL with hardware+config fingerprint,
  probe readings, outputs, timestamp and trigger; pruned; 0600/0700.
- **Surfacing**: latest record on authenticated `/health` as an additive `capacity` key
  (anonymous payload unchanged); postflight's baseline now embeds the record and prints a
  plain-language verdict — including the honest slow-box form: "a single rerank-stage
  projection already exceeds the tolerable wait — queue depth 0 means exactly that."
- All numeric `CAPACITY_*` env parsing fails open with a named warning (a typo can no longer
  stop the gateway); unparsable memory allowances null the recommendation rather than
  inflating it; k8s `Gi`/`Mi`/`Ki` notation accepted; encoder URLs are credential-scrubbed
  before persisting.
- Review chain: built by Sonnet builders, reviewed across three rounds by Opus with per-trigger
  probe evidence; 2,043 tests (+19 over 0.9.19).

---

## [0.9.19] — 2026-08-21

### Fixed — clean-install portability, found by a fresh-VM install test (Ubuntu Server 26.04, CPU-only + online LLM)

- **`install_service.sh` now resolves the host's actual `uv`** and substitutes it into the
  unit's `ExecStart` *and* into an `Environment=PATH=` line the unit template now carries. The
  shipped template hardcoded `/usr/bin/uv`, but the documented uv installer lands in
  `~/.local/bin` — a fresh install's gateway crash-looped with 203/EXEC, and even with
  ExecStart corrected the daemon spawns (`shutil.which("uv")` under the unit's default PATH)
  came up empty, leaving consolidation/REM silently stopped behind a healthy-looking gateway.
- **Gateway daemon spawns fall back to `~/.local/bin/uv` / `~/.cargo/bin/uv`** when PATH
  resolution fails, and say where they looked when they cannot start a daemon.
- **`postflight.sh` timings no longer trust `date +%s%3N`** — uutils coreutils (default on
  Ubuntu ≥25.10) ignores the `%3N` width and returns nanoseconds, inflating every reported
  timing and the baseline JSON ×10⁶. Timing now uses bash's own `$EPOCHREALTIME`.
- **AGENTS.md Phase 8 smoke test matches the gateway it talks to**: run from a project
  directory (the client derives the project from the cwd; elsewhere the save is refused with
  `project_required`), and the example save now mints its entity via `new_entities` — the
  entity vocabulary gate (0.9.18) refuses the previous example on any fresh corpus.
- **AGENTS.md**: interview Q4 covers online DeepSeek backends (temperature is honored only
  with thinking disabled); agent-driven installs over ssh are told to use a login shell
  (`bash -lc`) so user-level tools resolve; compose `ps` wording no longer promises "four
  healthy" — the stores ship without healthchecks and read `Up` (README aligned too).
- **`.env.example` ships `TAVILY_API_KEY` commented out** — skipping the optional web-search
  interview question no longer leaves a live placeholder value in the written `.env`.

### Added

- README §3 configuration ① records the verified minimal install: 6 vCPUs of a 2013 Xeon
  E3-1230 v3, 12 GB RAM, 30 GB disk — postflight pass, 5.5 s realistic save / 1.5 s search on
  CPU encoders, ~5 GB steady-state.

---

## [0.9.18] — 2026-08-20

### Added — entities become the third operator-governed axis: a vocabulary, and a gate that consults it

- **Migrations 033 + 034** — `entity_vocabulary` (canonical spellings) and
  `entity_vocab_aliases` (operator-curated equivalent spellings), matched through one shared
  `entity_normalize()` SQL function: case- and punctuation-insensitive, so casing variants of
  one concept resolve to one canonical. Aliases are semantic — any spelling an operator ruled
  equivalent, not merely a normalization twin. Seeded from the install's existing
  `entity_registry`; write-time triggers refuse rows that would normalize to nothing or
  collide. 034 aligns three legacy VARCHAR columns with the TEXT a fresh install already gets.
- **The save-time entity ingress gate** (coordinator, all three record types): entity names
  resolve against the vocabulary in one batched query; known names — aliases and case variants
  included — are rewritten to their canonical spelling before anything is stored, and the save
  response carries `entities_rewritten` whenever that happened, so a substitution is never
  silent. An unknown name refuses the save with a structured `entity_unknown` answer stating
  exactly how to proceed: re-send with `metadata.new_entities` naming the genuinely new
  concepts (each must also appear in `entities` — enforced), or save under the registered
  spelling. Minting is the only write path into the vocabulary, records who minted, and
  survives concurrent races through the unique index alone. Entities remain optional
  throughout: an entity-less save is untouched, and consolidation eligibility never depends on
  entities. Noise the graph gate would drop anyway (bare numbers, leaked ids) is deliberately
  exempt — not a concept, so neither refused nor canonicalized.
- **Request bounds** — `ENTITY_LIST_MAX_LEN` (default 50) and `ENTITY_NAME_MAX_LEN` (default
  200), env-overridable; defaults sit roughly an order of magnitude above live-corpus maxima
  measured before choosing them. Oversized input refuses cleanly and is never echoed back.
- **`verify_schema_init.py` column-type check** — proven against a known-broken artifact
  first; on its first real run it caught three pre-existing fresh-vs-live type divergences
  (the generator's historical varchar-length collapse), closing the fifth
  silently-dropped-DDL class.

### Fixed

- A name that normalizes to the empty string (pure punctuation/emoji) used to escape the mint
  path as an unhandled 500 whose non-JSON body clients reported as "coordinator is down"; it
  is now a structured 400 `new_entities_invalid`. The catch is specific — real connection
  failures still surface as errors.
- Whitespace variants of a registered entity name (trailing space, doubled internal space)
  used to pass the gate uncanonicalized; canonicalization now survives the sanitize transform
  in both `entities` and `entities_provenance`.
- A save refused for an unrelated validation error can no longer mint vocabulary rows on its
  way out: the gate runs last among refusals on both write endpoints. (A mint surviving a
  post-gate infrastructure abort is accepted and documented: a minted-but-unsaved canonical is
  operator-declared vocabulary, visible in the registry log.)

### Review

- Built and hardened under the builder/reviewer/merger split: QA + security reviews, a
  seven-item ruled fix round, and a security delta re-review that re-probed every fix against
  the migration's real triggers — verdict CLEAR TO MERGE. 2000 tests green; new invariants
  mutation-checked. Client-side elicitation of `new_entities` is the next leg; until it
  ships, the refusal message itself carries the recovery instructions.

## [0.9.17] — 2026-08-19

### Added — postflight: the install's working order is now a defined contract, not an assumption

- **`shared-memory/Documentation/postflight.md`** — the seven-assertion post-install
  verification contract: A1 liveness & payload shape (doubles as an S-10 regression check) ·
  A2 version/api_version contract (a stale gateway is named "restart owed", not "mismatch") ·
  A3 schema truth (incorporates the two shipped verifiers) · A4 write path end to end (canary
  save → embedding dimension **equals 1024** → outbox `applied` → `:Fact` node in the graph) ·
  A5 read path honestly graded (a real reranker score or an explicitly declared degraded mode
  both pass, and the report says which) · A6 baseline emission (timings + `backend_capability`
  + hardware fingerprint → JSON under `~/.shared-memory/postflight/`, measurement never a
  gate) · A7 conduct constraints (gateway-only traffic; every deviation an incorporated tool
  makes is stated rather than papered over).
- **`shared-memory/scripts/postflight.sh`** — the implementation, in `preflight.sh`'s style:
  every assertion runs, failures are summarized, exit 0 iff A1–A5 pass. Canaries land under
  the reserved project `install-verification` and stay — the install's birth certificate.
  Measurement honesty is engineered, not hoped for: the `uv` environment is warmed untimed,
  each timing window holds exactly one save, and a timeout records `null`, never the ceiling.
- **AGENTS.md Phase 9** — run postflight after first install and after every upgrade (one line
  added to the Upgrade runbook).
- Reviewed via the builder/reviewer/merger split; the review's findings (a conduct-claim
  contradiction, two diagnosis-attribution errors, baseline pollution, a dead retry branch)
  were fixed before merge.

---

## [0.9.16] — 2026-08-19

### Added — minimal-install hardening (findings from a below-floor install test)

- **Neo4j memory is now env-overridable**: `NEO4J_HEAP_INITIAL` / `NEO4J_HEAP_MAX` /
  `NEO4J_PAGECACHE` in `shared-memory/.env`, defaults unchanged (1G/2G/2G). Neo4j refuses to
  start when heap max + pagecache exceed physical RAM, and the values were literals in a
  tracked file — a small host had no knob to turn. `.env.example` documents a measured
  small-host preset (256M/512M/256M).
- **`preflight.sh` grew four checks** that convert the first fresh-install failures into
  pre-`up` messages: Fedora/RHEL docker guidance (the distro ships podman; names the packages
  that provide `docker compose` v2) · a tiered RAM check that knows the ~8 GB no-override
  floor and detects the small-host override · encoder GGUF existence under `LLM_MODELS_DIR` ·
  Neo4j dir writability for the container user (uid 7474 — the image chowns `data/`+`logs/`
  but never `import/`+`plugins/`; user-owned 0755 dirs crash-loop the container).
- **`install_framework.sh`** now refuses a Neo4j password containing `/` (it breaks
  `NEO4J_AUTH=neo4j/<password>` parsing — the container restart-loops on "… is invalid") and
  chowns the Neo4j `import/`/`plugins/` dirs to the container user after creating them.
- **README**: the ~8 GB hard floor stated under §3 with a new ④ "almost no machine at all"
  account of the below-floor install; §14 Fedora runtime + dir-ownership prerequisites;
  §15 points at the GGUF download commands (now in `.env.example`); three new
  troubleshooting rows (the two Neo4j crash-loop signatures and the memory refusal).
- **AGENTS.md**: GGUF download commands in Phase 0 · hex-only password rule (base64's `/`
  breaks `NEO4J_AUTH`) · `LLAMA_CPU_THREADS` derivation and small-host preset in Phase 1 ·
  session-sudo pattern for agent-driven installs in Phase 3 · the token `--reveal` is
  explicitly the human's command, never the agent's (transcripts are durable) · the Phase 8
  smoke-test save carries `new_project: true` (a fresh corpus has no registered projects — the
  documented example could never succeed) · Status runbook documents two staleness traps:
  `backend_capability` does not re-probe on an encoder swap, and outbox rows exhaust their
  retries into a terminal `failed` status during a long Neo4j outage — with the one-statement
  requeue.
- `.env.example` also documents the mixed encoder pair (GPU embedder + CPU reranker via
  `--scale`) — the measured best arrangement for an iGPU host, where "GPU memory" is pinned
  system RAM.

---

## [0.9.15] — 2026-08-19

### Added — reproducible installs: pinned dependency locks

- **`requirements.lock`** pins the full runtime dependency tree (81 packages) to the
  exact tested versions, with hashes, generated by `uv pip compile --generate-hashes`
  and audited clean with `pip-audit` at generation time. Reproduce the tested
  environment with `uv venv && uv pip sync requirements.lock`. `requirements.txt`
  keeps the floors and gains the two runtime dependencies the daemons import but
  never declared (`json-repair`, `numpy`).
- **`requirements-gateway.lock`** (declared in `requirements-gateway.txt`) pins the
  gateway process's deliberately *restricted* dependency set — narrower than the full
  tree because the gateway must not carry `psycopg2` (its code paths are required to
  survive that module being absent; `tests/test_nrem_gate_import_purity.py` guards
  this). The shipped systemd unit now runs from this lock, so a fresh install's
  service gets the tested versions and `git pull` advances them with the code. A new
  test guard asserts the gateway lock can never gain `psycopg2` — proven against the
  known-broken artefact before landing.
- **AGENTS.md Phase 7 makes pinning the agent-installer default**, stated to the user
  when acting, with the unpinned latest-resolution form offered as the operator's
  choice.

### Fixed — install-surface staleness (every defect reproduced first)

- `install_framework.sh` printed a doubled compose path that fails as pasted, and
  pointed token minting at `generate_tokens.py` directly instead of the documented
  `bootstrap_tokens.sh` flow; its next-steps now match the Quick Start order,
  including `init_db.sh`.
- `preflight.sh`'s success line omitted `--env-file shared-memory/.env`, so the
  suggested compose command would miss the framework env; its RAM warning now defers
  to the measured configurations in README §3 instead of a stale estimate.
- `CONTRIBUTING.md`'s documented test command failed collection with 19 errors (four
  missing `--with` dependencies) — fixed and re-proven. Its invariants list still
  claimed entities gate Tier 3 consolidation; corrected to the current contract:
  consolidation folds on `(project, domain)`, entities are optional and
  operator-explicit.
- `AGENTS.md` Phase 2's hardware note aligned with README §3 (a GPU is optional).

### Also riding this release — compose and documentation work since 0.9.14

- **One yaml, either encoder pair (#260, #261):** the shipped compose file carries
  both the CPU encoders (`CPU_ENCODER_REPLICAS`, default 1) and the Vulkan GPU pair
  (`GPU_ENCODER_REPLICAS`, default 0); the choice is two `.env` lines, and both-zero
  means the encoders are hosted outside the stack. The GPU overlay file remains as
  marked legacy.
- **README (#259, #262):** measured GPU-encoder story, model-mixing knobs and the
  tested no-local-LLM path; system requirements rewritten as three measured example
  configurations (CPU-only + online LLM · a ~4 GB card for the encoders ·
  everything-local at 16 GB RAM + one 12 GB card).
- **AGENTS.md (#263):** `/health` has two shapes on an auth-configured install —
  triage reads the authenticated payload; the anonymous shape is liveness only.

---

## [0.9.14] — 2026-08-19

### Fixed — the cost meter works where cost actually matters

- **Token accounting no longer skips compressed upstream responses.** The usage-capture
  gate required an uncompressed body, but cloud providers routinely answer with
  `Content-Encoding: gzip` — so the per-backend token counters read 0 while billable
  calls succeeded, exactly on the backends where the meter is the point. Capture now
  accepts the same encodings the fault-body parser already understands
  (`gzip`/`deflate`/`br`, via a shared `SUPPORTED_CONTENT_ENCODINGS` constant) and
  decompresses the accumulated body once, after the stream loop. Capture stays
  best-effort — an unsupported encoding or a failed decompression abandons the count,
  never the request.
- **Both sides of that decompression are bounded** (security review, Required):
  `LLM_USAGE_CAPTURE_CAP_BYTES` caps the compressed bytes accumulated (as before), and
  a new `LLM_USAGE_DECOMPRESS_CAP_BYTES` (default 64 MiB) caps what they may inflate
  to — real LLM-shaped JSON gzips at ~3:1, while a hostile body measures 1028:1, and
  the bound cuts that worst case to 32:1 without ever touching a legitimate response.
- **A single-backend fleet is visible on `/health` again.** The backend roster sections
  (`llm_backends`, `llm_pool`, `llm_affinity`, …) were gated behind "more than one
  backend" — a reading that inverted once a single backend stopped meaning "legacy
  default" and started meaning "cloud-only fleet", the very configuration the docs
  recommend to VRAM-constrained operators. The gate is now "any backend configured".
  Presence change only; no existing key's meaning moves.

### Added — per-backend request latency

- **New `/health` section `llm_latency`**: `requests_total`, `requests_failed_total`,
  `latency_sum_s`, `latency_max_s`, `latency_last_ts` per configured backend, timed
  across the full proxied exchange (dispatch through body fully drained, retries
  counted as one logical request). Failures are counted separately so they never
  dilute the success average, and the sum/count split leaves "average" to the reader.
  Same in-process, reset-on-restart lifecycle as the token counters; served behind
  the same authenticated-`/health` surface.

---

## [0.9.13] — 2026-08-18

### Added — requirement-declaration LLM routing: the gateway decides, per model

- **Per-backend descriptors in `LLM_BACKENDS_JSON`** (all optional, all additive):
  `roles` (which dream functions — `extract`, `verify`, `judge` — this backend may
  serve; absent = serves all), `n_ctx` (usable context, drives a fit check that can
  only exclude, never rewrite a request), `private_ok` (may record content land here
  as unrestricted traffic — local backends default yes, credentialed providers default
  no), `max_inflight` (per-backend concurrency ceiling), and operator-maintained
  `price_per_mtok_in`/`price_per_mtok_out` surfaced for dashboards but never read by
  routing. A fleet declaring none of these behaves identically to v0.9.12.
- **Eligibility is a hard pre-filter.** Role, privacy and fit are computed before any
  affinity/cooldown/fallback logic, and every selection tier operates strictly inside
  the eligible set — no path can fall back to a backend the operator did not permit.
  An empty eligible set is refused loudly: structured `422 no_eligible_backend` naming
  the failed constraint (fit refusals include the estimate that failed, so the
  measured chars-per-token ratio can be retuned against real traffic); a fleet at its
  concurrency caps answers `503 backend_at_capacity` after a bounded, waiter-capped
  wait. Daemons recognize both refusals and skip the affected record **without
  charging its dead-letter budget** — a configuration gap is never evidence about a
  record.
- **Dream calls now declare their function.** REM enrichment routes as `extract`,
  edge verification as `verify`, insight folds and the relation sweep as `judge`; the
  steering headers are consumed by the gateway and stripped before any upstream
  forward, so providers never see routing metadata. An operator can admit extra
  steer-permitted identities (e.g. a standalone sweep tool) via
  `LLM_STEER_EXTRA_AGENT_NAMES` — a name allowlist, never a role-class widening.
- **Per-backend token accounting.** The gateway parses `usage` off proxied responses
  and keeps per-backend prompt/completion counters with paired last-event timestamps
  on the authenticated `/health` payload — **reset on every gateway restart** (the
  timestamps make restart-aware deltas computable) — plus one summable lifecycle line
  per backend written synchronously at graceful shutdown, and per-role routed /
  refusal counters for the monitor.

### Changed — one loud choice per credentialed backend on upgrade

- **A credentialed backend with neither `roles` nor an explicit `private_ok` now
  refuses startup**, naming the choice: `private_ok: true` keeps today's
  serve-everything behavior, `roles: [...]` scopes it per function. One config line
  per deployer; without it the old default would have silently sent private traffic
  to a paid provider — or silently sent nothing. An auth-off install with any
  `private_ok: false` backend refuses too (no identities means no enforceable
  privacy), governed by the same documented override as the existing auth refusal.
- **A backend's bare-probe 401/403 now displays `ok` on `/health` when the backend is
  credentialed** — the probe deliberately carries no key, so an auth rejection proves
  the server answered; genuine downness (connect error / 5xx) is unchanged. Cloud
  probe URLs no longer double `/v1`. `/pool/status` `free_slots` counts any backend
  able to take every dream role (explicitly listed or serves-all) and each entry says
  whether it counts, so a fully role-scoped fleet gates the dreaming daemons visibly
  rather than silently.

---

## [0.9.12] — 2026-08-18

### Fixed — degenerate REM truncations stop being fed a bigger budget

- **Truncated solo enrichments are now classified before they retry.** A month of
  dead-letters traced not to capacity but to degenerate repetition loops — a looping
  generation consumes whatever cap it is given, so the existing retry-at-double-the-bound
  handed every loop twice the budget to repeat into. A truncated completion is now
  classified by two parse-free rules over the raw body (the same flat JSON object
  appearing ≥3 times, or the same ≥30-char string appearing ≥3 times — measured on a live
  specimen where 120 of 123 array entries were duplicates): a **degenerate** truncation
  retries once at the **same** bound (a fresh sampling draw, not a bigger budget), an
  **honest** one keeps the existing widened retry, and either still fails the unit if the
  retry truncates too. Worst case per looping attempt drops from 4,500 to 3,000 tokens.
- **Every truncation now leaves an inspectable specimen.** A bounded, sanitised tail of
  the completion body (`REM_TRUNCATION_SPECIMEN_CHARS`, default 500; zero disables — and
  yields nothing, not everything) goes to the journal WARN and the dream-metrics row,
  which also carries the classification (`degenerate` / `truncated_honest`). Previously
  the body was discarded and the loop mechanism was invisible for a month. The truncated
  body itself is still never parsed or persisted.
- **SKILL.md's worked examples move with the version again** (they had stayed at an older
  release through two bumps; the enforcing test is red on such a miss).

---

## [0.9.11] — 2026-08-18

### Added — per-backend request-body overrides (`extra_body`)

- **`LLM_BACKENDS_JSON` entries take an `extra_body` object**, merged into every chat
  payload routed to that backend, overriding the caller's fields. This is the place for
  provider-specific request switches the daemons don't know to send — the motivating case
  is hybrid reasoning models (thinking mode on by default, disabled per request in the
  body): without it, every routed call pays for a think block in metered output tokens
  and returns `reasoning_content` the extraction pipeline never asked for. The explicit
  per-backend `model` override is applied last (beats a `model` left in `extra_body`) and
  still only rewrites a model field the caller sent. A non-object `extra_body` excludes
  the backend from the pool loudly — for a metered backend, being reached without its
  configured overrides is exactly the misconfiguration the field exists to prevent.

### Fixed — the test suite no longer reads the deployer's live `.env`

- **`SECURE_ENV_FILE`** is the one decision point for which env file a process loads, in
  both the daemon loader (`secure_env`) and the client (`memory_bridge`): a path names
  the exact file, the empty string loads none (pinned suite-wide in `tests/conftest.py`),
  a set-but-missing path warns and refuses to fall through to a file the deployer did not
  name. Before this, the loaders re-populated `os.environ` from the live
  `shared-memory/.env` on every module reload, so a test could defeat deployer config
  only by SETTING a key, never by deleting one — a deployer whose `.env` used the
  documented `LLM_BACKENDS_JSON` form got 15 spurious test failures from tests silently
  overruled by their own config file.

---

## [0.9.10] — 2026-08-18

### Changed — project-name resolution has ONE path: the registry alias table

- **The `PROJECT_ALIASES` environment rewrite is retired.** It predated the registry's
  `project_aliases` table and ran in series ahead of it at save ingress — a plain string
  rewrite with no adjudication trail, bypassing the table's invariants (disjoint
  namespaces, one active mapping per alias). When the two layers disagreed, the env layer
  won silently. Ingress resolution now happens exactly once, in the registry: a
  registered name passes, a retired spelling resolves through `project_aliases` in one
  hop, anything else is refused loudly with proposals. Deployments carrying
  `PROJECT_ALIASES` should move those mappings into the alias table; the variable is
  inert from this release.

### Fixed

- **The alias rewrite moves every carrier of the retired spelling.** It rewrote only the
  field the alias was read from (`decision.project` *or* top-level `project`), so a
  record carrying its project in both places could keep the retired spelling in one —
  leaving its Postgres metadata and graph axis disagreeing about which project it
  belongs to. Every carrier equal to the resolved spelling now moves, and only those,
  so a carrier naming a different project is never clobbered.

---

## [0.9.9] — 2026-08-17

### Security — chokepoint governance (PR A5, final of the credential-custody workstream)

Five findings against the proxy's own choke points, closing the credential-custody series
(decision:1282, scoped in decision:1303):

- **Method+path allowlist on the credentialed proxy branch (S-04, Critical).** The catch-all
  route forwarded `request.rel_url` verbatim to whatever backend got selected, and a backend
  configured with a provider key (`token_env`) had that key attached — so any caller with a
  gateway agent token could make the gateway sign an arbitrary GET/PUT/DELETE to an arbitrary
  path on the provider. A request bound for a credentialed backend must now be a `POST` to one
  of the three endpoints the framework itself ever calls (`/v1/chat/completions`,
  `/v1/embeddings`, `/v1/reranking`); anything else gets 403 plus one credential-audit line
  (method, path, agent — never the key). Backends with no `token_env` keep today's full
  pass-through.
- **Backend-steering headers stripped from client requests (S-14).** `X-SM-LLM-*` headers
  (backend/affinity steering) are now a daemon/admin capability, not an any-client one — stripped
  from a client-originated request before either the routing decision or the forward to
  upstream. Only the framework's own consolidation/REM daemons (and, if routing ever changes,
  an admin-role token) retain it.
- **Auth-off + a live provider key refuses to start (S-05, RULED — decision:1303).**
  `AGENT_TOKENS` unset disables auth *and* the in-flight cap *and* the audit path while a
  configured provider key stays attached to whatever reaches its backend. The gateway now
  refuses to start in that combination, naming both fixes: configure `AGENT_TOKENS`, or set
  `ALLOW_UNAUTHENTICATED_PROVIDER_KEYS=1` as an explicit, deliberate override. An auth-unset
  install with no provider-credentialed backend — the original backward-compat population — is
  completely unaffected.
- **Anonymous `/health` slims; the backend roster moves behind auth (S-10).** `/health` used to
  disclose the full backend roster, per-backend pool state and capability probes to any
  anonymous caller. An anonymous caller now sees `status`/`version`/`api_version` only — exactly
  what `memory_bridge.py doctor` needs — and every other field requires a valid agent bearer
  token. `API_VERSION` is unchanged: this is not a wire-contract break for an authenticating
  client. (One ripple fixed alongside it: `memory_bridge.py`'s own `backend_capability` read,
  used to size the search timeout, was itself calling `/health` unauthenticated — now sends the
  client's own token, so search sizing keeps using the gateway's live-measured capability
  instead of silently falling back to a constant on every authenticated install.)
- **Load-shed valve applies before every auth exemption (S-11).** The in-flight cap
  (`GATEWAY_INFLIGHT_MAX`) used to be checked only on the fully-authenticated request path, so
  an anonymous `/health`/`/pool/status` hit — or, on an auth-unset install, any request at all —
  could never be shed no matter how saturated the gateway already was. The valve now runs first,
  ahead of both the auth-disabled bypass and the unprotected-path exemption. `/health`'s own
  upstream fan-out (2+N probes per hit) also gained a short TTL cache
  (`HEALTH_CACHE_TTL_S`, default a few seconds), shared by anonymous and authenticated callers —
  only the response shape differs per caller, computed fresh from the same cached probe.

---

## [0.9.8] — 2026-08-17

### Added — credential telemetry now says WHEN, not only how many

`GET /memory/telemetry`'s `credentials` section shipped in v0.9.4 as three bare counters
(`token_verify_failed`, `daemon_tokens_issued`, `audit_log_dropped`). A counter answers "how
many" but not "is this still happening?", and for these events there was nowhere else to get the
answer:

- the no-token 401 is deliberately never logged (its line would be byte-identical every time), so
  that entire class had no timestamp anywhere;
- a rate-limited verification failure emits its suppression summary only lazily, piggybacked on
  the next allowed line — if the failures stop, that summary is never written;
- the counters are in-process and reset with the gateway, so a consumer deriving age by diffing
  polls reads a restart as "never failed" while a real failure was minutes ago.

Each counter is now paired with a `<name>_last_ts` on the same snapshot —
`token_verify_failed_last_ts`, `daemon_tokens_issued_last_ts`, `audit_log_dropped_last_ts` —
ISO-8601 UTC, the format the sibling `llm_faults[…].last.ts` already uses, and `null` until the
counter first moves. The stamp is taken at the increment, next to the counter, so the pair cannot
disagree; the drop stamp belongs to `AsyncLineWriter` where the drop happens rather than being
recomputed at poll time. A null timestamp means "not in this process", which is a different
statement from "just now" — the distinction that makes the pair usable as an age.

**Additive and flat, not nested.** The keys are siblings of the existing counters rather than a
restructure into `{count, last: {…}}`, because consumers read those counters as integers today and
the additive form leaves every existing read valid. `API_VERSION` stays **4** — no wire-contract
change, and no `/health` change.

### Added — the client `status` report finally renders credential custody

`format_status` had never rendered `credentials` or `llm_faults`, though the gateway has attached
both since v0.9.4 — so an operator running `status` could not see a credential fault or a lost
audit line without reading raw `--json`, on what the A3 design called the only non-monitor surface
clients see. Both sections now render, each count beside the age of its own last event, and only
when non-zero: routine daemon-token mints stay silent, matching the enrichment and fairness lines.
`llm faults` keeps the credential/transient split visible — `credential` is flagged as operator
action ("fix the key"), `transient` is reported without a flag because it retries on its own.
`SKILL.md` documents both lines.

### Fixed — `status` no longer crashes on a malformed telemetry payload

Found by the pre-merge review round, in the new rendering code:

- **A truthy non-dict inside `llm_faults` raised `AttributeError` and took the entire `status`
  report down.** `(x or {}).get(...)` guards against a *falsy* value but passes a string straight
  through to `.get()`. Every nesting level of the fault payload is now type-checked rather than
  falsy-checked, so a drifted or hostile gateway degrades one line instead of denying the operator
  the whole health report.
- **`_age_phrase` caught `ValueError` but not `TypeError`**, so a non-string timestamp (an epoch
  number, a nested object) crashed the same way. It now renders the raw value instead.
- **A backward clock jump rendered as `last -15s ago`**, which reads as a framework bug; skew is
  now named explicitly.
- **`_credentials_snapshot` read the audit writer from the module global twice**, so a disable
  landing between the two reads could emit a non-zero `audit_log_dropped` beside a null
  `audit_log_dropped_last_ts` — the pair disagreement the section exists to rule out. The writer is
  bound once.

---

## [0.9.7] — 2026-08-16

### Tests — the consolidation-telemetry pairing test now pins the anchor column

`test_eligible_oldest_age_paired_with_same_row_as_census` (v0.9.6, R1) asserted that the roll-up
query's two `FILTER` predicates matched each other, but never pinned which column they anchored
on. A mutation that flips BOTH predicates from `eligible_clusters IS NOT NULL` to
`eligible_oldest_age_seconds IS NOT NULL` in lockstep still leaves them identical and pairing the
same row, so it stayed green under the old assertion — while silently excluding every zero-census
row from both arrays, which freezes `eligible_clusters` at its last non-zero census — the same
phantom-backlog stall-verdict defect v0.9.6 shipped to remove. The test now additionally asserts the anchoring
predicate is `eligible_clusters IS NOT NULL` specifically, so both that mutation and the original
divergence mutation fail it. Test-only; no behaviour change, no wire-contract change
(`API_VERSION` stays 4).

### Fixed — orphaned comment fragment in the insight singleton partition

A comment in `consolidation_loop.py`'s singleton-cluster partition (introduced in v0.9.6) was
reflowed by an earlier commit and left a fragment breaking mid-sentence. Reflowed into complete
sentences; comment text only, no logic touched.

---

## [0.9.6] — 2026-08-16

### Fixed — insight-cycle singleton components no longer read as a stall

The insight consolidation cycle's eligible census counted single-judgement components the fold
deliberately refuses to attempt (there is nothing to relate yet with only one judgement), so a
permanent singleton read the ADR-018 stall verdict as backlog the fold "failed" to clear. This is
the third application of the I7 principle ("a deliberate skip must not read as a stall") after
`dead_lettered_clusters` and `unchanged_clusters` — the same pattern, mirrored exactly.

A component whose judgement reach is exactly 1 is now partitioned out of `run_insight_cycle`'s
clusters before the census, alongside the existing dead-letter partition, and never attempted. It
is counted under the new `singleton_clusters` key and **excluded from `eligible_clusters`**, so the
stall verdict can no longer read a deliberate skip as a stall. It folds once a second judgement
joins its component in a later cycle.

The finder's docstring (`_find_fresh_insight_clusters`) is corrected: a lone-judgement component is
still *emitted*, but is no longer folded by the cycle. `_fold_insight`'s `len(rows) < 2` guard is
unchanged in behaviour and now means purely what its log message says — a Postgres/graph
divergence (a requested judgement id missing from `technical_docs`) — since singletons never reach
it any more.

**Monitor note (additive, plus two existing-metric effects):** `consolidation_runs.extra` and the
`/memory/telemetry` consolidation roll-up gain `singleton_clusters` (latest value; `None` = no cycle
has recorded the key yet, same contract as `dead_lettered_clusters`/`unchanged_clusters`). Two
existing surfaces change population, not shape: `folds_attempted`/`folds_failed` drop for the
insight cycle — previously a singleton component reached the fold, aborted at `_fold_insight`'s
`len(rows) < 2` guard, and counted one attempted+failed per cluster per run; singletons now never
reach the fold, so on a corpus whose only pending components are singletons these go to 0/0. Any
consumer alerting on "attempts with no successes" goes quiet — that silence is the fix working, but
it is a real change to what those two counters report. The recurring WARNING log line `Insight fold
for '<entity>' skipped: only 1 of 1 source judgements found in Postgres` — which was misreporting a
non-existent Postgres divergence — no longer fires for singletons; the deferral now appears as an
INFO singleton-deferral line plus the `singleton_clusters` count. No wire-contract change
(`API_VERSION` stays 4) — additive telemetry only. Mutation-checked; the modified SQL roll-up was
verified against the live database.

### Fixed — `eligible_oldest_age_seconds` no longer freezes on a stale row (review R1)

The consolidation telemetry roll-up paired `eligible_clusters` with the latest row that *recorded a
census*, but paired `eligible_oldest_age_seconds` with the latest row where *the age itself* was
non-null — two different rows. When a cycle's census drops to 0 the same row's age is correctly
NULL, so the reported age kept the last non-null value from an earlier row forever, producing the
impossible pair "eligible 0 (oldest Ns)". Live-proven: `fact_consolidation` was reporting
`eligible_clusters=0` alongside a frozen `eligible_oldest_age_seconds` carried over from an earlier
row whose census had not yet dropped to zero.

The roll-up query's age extraction now shares the exact same `FILTER (WHERE eligible_clusters IS NOT
NULL)` predicate as the census extraction, so both values always come from one row and a NULL age
propagates honestly when that row's own census recorded none. Existing key, corrected meaning —
`eligible_oldest_age_seconds` now always means "the oldest-cluster age recorded by the SAME census
as `eligible_clusters`," which is what every reader already assumed. No wire-contract change
(`API_VERSION` stays 4). The client renderer already omits the age parenthetical when it is `None`,
so no client change was needed. Mutation-checked; the modified SQL roll-up was verified against the
live database.

---

## [0.9.5] — 2026-08-15

**Credential custody, PR A4: deployer file-based secrets + ops-surface hygiene.**
Every secret-classified key the gateway/daemons read — `PG_PASSWORD`, `NEO4J_PASSWORD`,
`AGENT_TOKEN`, a provider `token_env`, or any other name the existing
name-list-plus-suffix classification catches — can now be delivered without ever
writing the literal value to `shared-memory/.env`: `$CREDENTIALS_DIRECTORY/<key,
lowercased>` (systemd `LoadCredential=`) or `<KEY>_FILE=/path/to/secret` (the Docker
official-images convention), in that precedence, both below an operator's own direct
export and above the plaintext `.env` value — the fallback of last resort, and still
the default. Either tier alone is enough: setting only a `_FILE` pointer, or only
populating `$CREDENTIALS_DIRECTORY`, is what makes a key a candidate — no fixed list to
extend first. The read itself is fd-safe: a FIFO or device node is refused (fstat on
the open file descriptor, `S_ISREG` required) rather than hanging the daemon at
startup or reading unbounded, the read is capped (env-overridable,
`SECURE_ENV_SECRET_FILE_MAX_BYTES`), and a candidate key is validated as an ordinary
identifier before it becomes part of a filesystem path — closing a path-traversal
class reachable through an attacker-influenced `token_env` name. Neither ingestion
path ever reaches `os.environ` or a spawned daemon's child environment, extending PR
A1's invariant to both. A startup advisory (key name only, never the value) fires when
a known-secret key is found already sitting in the process's own exec environment
(`EnvironmentFile=`, an exported shell var), pointing at the two safer tiers instead —
advisory, not a refusal.

**Both database passwords are off the `docker` CLIENT's own argv on the gateway
host**, not only off argv inside the container. `ops/backup.sh` and `restore.sh` pass
`NEO4J_PASSWORD`/`PGPASSWORD` to `docker exec --env-file <file>` — a 600-mode file
under one private `mktemp -d` directory created once, eagerly, at the start of each
run — instead of `docker exec -e KEY=VALUE`, which is itself an argument to the
`docker` process and was visible to `ps aux` for the whole dump. The backup's
admin-token `Authorization` header goes through `curl -H @file` the same way. Both
scripts install one trap that removes the whole secrets directory on any exit.
`install_framework.sh` creates the framework `.env` 600 from the first byte (`umask
077`, never create-then-chmod) and no longer exports the DB passwords into the child
processes it spawns (`install_service.sh`, `install_llm_backends.sh`) that never
needed them. `ops/install_llm_backends.sh` creates its rewritten `.env`'s temp file
under the same `umask 077` discipline, so the file holding every secret in
`shared-memory/.env` is never briefly world/group-readable during the rewrite, and now
aborts (rather than shipping a wrongly-permissioned file) if `chmod --reference` fails.

`systemctl --user import-environment` and unit-level `EnvironmentFile=` for a secret
key are documented as deprecated (readable by any same-uid process via
`show-environment`, inherited by every user unit) in favour of the two file-based
tiers. `hive-mind-gateway.service` gains `UMask=0077` and `NoNewPrivileges=yes`, with
the same cheap wins applied to the backup and logrotate units. Its commented
`LoadCredential=` example uses the bare-ID form (`LoadCredential=pg_password`, no
`:PATH`) — an absolute path into `/etc/credstore` is the **system** manager's store
and fails a `--user` unit's start outright; the bare form lets the **per-user**
manager search `$XDG_CONFIG_HOME/credstore/` and the other per-user locations instead.
Documentation is explicit that for a `systemd --user` unit this tier does **not**
isolate the credential from the operator's own account — the credstore file is owned
by, and readable by, the same uid that already reads a 600-mode `.env`; it removes the
value from the repository checkout, from `/proc/<pid>/environ`, and from every other
user unit's inherited environment, which is real hardening against a *different*
account, not the operating account itself. Genuine same-uid isolation needs a system
unit with a dedicated service account, a different deployment shape this release does
not set up.

The client's standalone mirror of the gateway's secret classification
(`memory_bridge.py`, both tracked copies) is back in exact sync with
`secure_env.is_secret_key()` — it had drifted to miss `PG_CONN` (a DSN embeds the
Postgres password verbatim) and the `_SECRET`/`_KEY`/`_CREDENTIAL(S)` suffixes,
meaning an admin-mode invocation could still export a password-bearing value into its
own process environment. A contract test now pins the two predicates against each
other so a future drift fails a test rather than needing a fresh audit to find.

Finally, a sweep closes a class of one-off script the credential-custody work had not
yet reached: `sync_project_registry.py` and twelve siblings (`backfill_domain_of.py`,
`backfill_project_of.py`, `backfill_promote_grounded.py`, `cleanup_entity_noise.py`,
`cleanup_foreign_schema.py`, `entity_fragment_rate.py`, `migrate_retro_edges.py`,
`normalize_projects.py`, `reconcile_project_edges.py`, `reconcile_project_identity.py`,
`relation_sweep.py`, `resolve_references.py`) each carried their own hand-rolled `.env`
loader that dumped every key — secrets included — into `os.environ` via `setdefault`,
the exact class PR A1 closed for the three long-running daemons, or read a secret
directly from a bare, unclassified `os.environ` lookup. All thirteen now delegate to
`secure_env.load_split_env()` / `get_secret()` instead. `restore.sh` also gained the
`shared-memory/.env`-first candidate order `backup.sh` already had — it previously
tried only the pre-0.6 repo-root path and ran with empty passwords on a
correctly-installed machine.

---

## [0.9.4] — 2026-08-15

**Credential custody, PR A3: a credential-use audit trail for the gateway.** The
gateway plays two credential roles — it authenticates clients at its own door, and it
holds/attaches provider keys to upstream LLM API calls — and this release makes both
sides of that split legible. A new, separate credential-events log
(`~/.shared-memory/logs/credential-audit.jsonl`, on by default, `CREDENTIAL_AUDIT_LOG_PATH`
to relocate or an empty value to disable, documented in `.env.example`) records only
high-signal events: an upstream backend rejecting our own provider key, a gateway-side
connect/timeout/proxy failure on a credentialed call, a client presenting a bad bearer
token, and every daemon-token mint. The existing per-request gateway audit line gains
two additive fields, `backend` and `key_attached`, when a request was proxied to an LLM
backend with a provider key attached — existing fields are unchanged.

A same-day security review found the initial cut let an unauthenticated caller drive
unbounded disk writes, so the token-verify-failure event was hardened before release: a
request presenting **no** bearer token at all writes no line — only the
`credentials.token_verify_failed` counter moves, which is the complete signal for that
case — and a request presenting one (even a fresh random one every attempt) is
rate-limited (a token bucket, ~60 lines/minute by default, both knobs env-overridable),
with one summary line recording how many were suppressed once the bucket has room again.
Surviving lines carry an 8-hex-char digest prefix of the presented token (never the token
itself), plus the request path, transport, and kernel-attested peer identity when
available. The event's own log lines evict themselves under a full queue rather than
displacing genuine security events queued ahead of them.

`GET /memory/telemetry` gains two new sections: `llm_faults`, a per-backend breakdown of
gateway-origin vs. upstream-origin faults (the latter further split into `credential` —
401/403, or a 429 whose body names OpenAI's `insufficient_quota` — vs. `transient` —
rate limits, 5xx, an unparseable 429), each carrying a count and its last occurrence;
and `credentials`, three running counters (token-verify failures, daemon tokens issued,
and the credential log's own dropped-line count). Telemetry stays counts-and-last-event
only — the log carries the detail, never the other way around. `/health` is untouched.
The `error_type` an upstream body supplies is now bounded and type-checked before it can
reach either surface, and a compressed error body (gzip/deflate) is decompressed for
classification only — the bytes sent to the client are never touched.

Clients now get standard fault signalling: an additive `X-SM-Fault-Origin` response
header (`upstream` when a proxied backend itself returned the fault, `gateway` when the
gateway constructed the error response, including the gateway's own 401s) on every fault
status, never on success — and an upstream response can no longer spoof this header (or
`WWW-Authenticate`, or the pre-existing `X-SM-LLM-Backend`) on the way back to the
client, since the `X-SM-` namespace and the RFC 6750 challenge are now stripped from
every upstream response before the gateway applies its own values. The gateway's own
401s for a missing or invalid bearer token carry the RFC 6750 `WWW-Authenticate: Bearer`
challenge (`error="invalid_token"` when a token was presented but did not verify).
Upstream error bodies continue to pass through verbatim, now backed by a regression test;
a pre-existing gap nearby was closed too — the three proxy error responses (and the
matching gateway log lines) no longer echo a raw exception's text, which could carry a
credential embedded in a backend URL.

## [0.9.3] — 2026-08-14

**Credential custody, PR A2: the token registry stops storing tokens.** `AGENT_TOKENS`
now stores a SHA-256 digest per agent (`name:sha256:<hex>`) rather than the token
itself — verification hashes the presented bearer token and looks it up by digest, a
design that is timing-safe by construction (hashing first means there is no raw secret
left for a response-timing side channel to compare byte-by-byte against). A plaintext
`name:token` entry is no longer accepted at all: the gateway refuses to start with one
present, naming the one-command fix (`generate_tokens.py --convert-digests`) in a
single line — there is no deprecation window. Existing client tokens are completely
unaffected by this migration; only how the gateway stores them on disk changes.

The two framework daemons (REM, NREM) now receive their own bearer token through an
inherited pipe file descriptor, minted fresh by the gateway on every boot and never
written to any file. This closes the one interim exception the previous release
carried forward: `AGENT_TOKEN` no longer crosses into a daemon's child process
environment at all, so it can never appear in that process's own `/proc/<pid>/environ`.
A daemon started standalone for debugging, without the gateway in between, still falls
back to reading its token from the framework `.env`.

`generate_tokens.py`'s mint flow no longer prints a single token value to the terminal.
For every agent with a local skill install on the machine, it writes that agent's token
straight into the skill's own `.env` file (mode 600 from the first byte) and prints only
names, digests, and destination paths. A remote agent's token is revealed only via an
explicit `--reveal <name>` flag, documented as a human-run command — never through an
agent, since an agent's transcript is a durable record and turns "shown once" into
"stored forever". Every writer of a client skill `.env` (`update_skill.sh`,
`sync_skills.sh`) now enforces mode 600 on that file as a matter of course.

The client skill's own `.env` search is now scoped to exactly its own install
directory — no more walking parent directories toward `$HOME` looking for a stray
`.env` that happens to define `AGENT_TOKEN`. And the client no longer copies its own
bearer token into its process's `os.environ`, closing the same "secret sitting in a
long-lived process's own environment" class of exposure PR A1 closed on the gateway
side, now on the client side too. The client also no longer copies the *gateway's*
secrets (`PG_PASSWORD`, `NEO4J_PASSWORD`, `AGENT_TOKENS`, provider keys) into its own
`os.environ` when run in admin mode from the repo root, where its second `.env`
candidate is the gateway's own file.

**Security-review fix round (same day):** an auth-unset install now stays
unauthenticated even after the REM/NREM watchdogs mint their per-boot daemon tokens —
the auth middleware and `/health`'s `auth_required` gate on whether auth was
*configured at startup*, not on whether the token registry happens to be non-empty at
request time, closing a window where every unauthenticated client would have started
401-ing seconds after boot. `generate_tokens.py --convert-digests` now writes the
gateway `.env` atomically (temp file, `fchmod 600` before content, `fsync`, rename)
and aborts without writing anything on a malformed `AGENT_TOKENS` entry rather than
silently dropping it; per-agent token files are `fchmod`'d 600 *before* the token is
written (closing a world-readable window on a pre-existing file) and writes refuse to
follow a symlink. A new `--digest <name>` mode prints a digest entry for an
operator-chosen token (e.g. the backup admin token) read from stdin, never argv.
`bootstrap_tokens.sh` now accepts `--reveal <name>` itself, forwarding it to the same
mint invocation, so revealing a remote agent's token never means a silent full
rotation. `AGENTS.md`, `SECURITY.md` and `SKILL.md` no longer describe the deleted
plaintext-append flow.

**Upgrade note:** a persisted `AGENT_TOKENS` entry for `consolidation` or `rem_daemon`
from a pre-A2 install is now dead weight — nothing presents those names anymore, since
daemon tokens are minted fresh in-memory on every boot. Delete any such entries when
converting an existing registry with `--convert-digests`.

## [0.9.2] — 2026-08-14

**Credential custody, PR A1: secrets stop riding in the process environment.** Every long-running
framework process — the gateway, and the REM/NREM daemons it spawns — used to dump the whole
framework `.env` into `os.environ` at import time, secrets included, and the gateway then handed
each daemon a *full copy* of its own environment (`os.environ.copy()`) to spawn it with. That
meant `PG_PASSWORD`, `NEO4J_PASSWORD`, `AGENT_TOKENS`, and any configured provider API key sat
readable in `/proc/<pid>/environ` for the whole lifetime of every one of those processes, and
crossed into each daemon's exec environment on every restart — visible to anything sharing this
account's uid.

A new shared loader (`shared-memory/scripts/secure_env.py`) replaces the three separate
`_load_env()` implementations this family had drifted into: `hive_mind_proxy.py`'s, `rem_loop.py`'s
(whose own comment called re-importing secrets "harmless while the daemon is spawned by the
gateway" — an assumption this release inverts, since the proxy no longer hands a daemon's child
process any secrets at all), and `consolidation_loop.py`'s missing one (it had read
`PG_PASSWORD`/`NEO4J_PASSWORD` straight off the ambient environment with no loader of its own).
The new loader splits every key it reads: ordinary config still lands in `os.environ`, unchanged;
a secret — classified by both an explicit known-name list (`PG_PASSWORD`, `NEO4J_PASSWORD`,
`TAVILY_API_KEY`, `AGENT_TOKENS`, `BACKUP_ADMIN_TOKEN`, and every `token_env` name a configured LLM
backend references) and a `*_PASSWORD`/`*_TOKEN`/`*_API_KEY` suffix pattern, so a new secret key is
caught even when nobody remembers to extend the list — goes only into an in-process store, read
back exclusively through `get_secret()`. `coordinator.py` and `hive_mind_proxy.py`'s own
`token_env` resolution now read secrets that way instead of via `os.environ`. The proxy's
`_daemon_env()` stopped copying `os.environ` wholesale; a spawned daemon's child environment now
carries only non-secret config plus that daemon's own `AGENT_TOKEN` — a deliberate, named interim
step, since ephemeral daemon-token delivery moves off the child environment entirely in a later PR
of this workstream. Each daemon self-loads its own database credentials through the shared loader
rather than depending on what the proxy hands it.

A new invariant is now enforced by a mutation-checked test: no framework process ever exports a
secret value into `os.environ` or passes one into a child process's environment. Every existing
regression tripwire around this path — inbound `Authorization` stripping, `log_hygiene` redaction,
the 401/auth-disabled fallback behaviour — was re-verified before and after and is unchanged. No
wire-contract change; `API_VERSION` stays 4. This is PR A1 of five in the credential-custody
workstream; the token-registry digest work, the credential-use audit trail, deployer file-based
secret delivery, and chokepoint governance on the credentialed proxy branch follow in later
releases.

---

## [0.9.1] — 2026-08-12

**Housekeeping: the MCP connector now lives in a folder of its own.** The three files that form
the MCP front door — `vector-skill.py` (the FastMCP stdio server, a thin HTTP client to the
gateway), `system-prompt.md` (the memory protocol handed to the MCP host's model), and the
`mcp.json` config template — sat indistinguishably at the repo root, where nothing in the tree
said they belong together or what deployment they serve. They moved as one unit into `mcp/`,
joined by a new `mcp/README.md` that finally documents the connector in one place: its
thin-client posture (no ports opened, no database drivers, everything enforced server-side),
the thirteen tools it exposes at parity with the CLI skill, and the three ways an install can
supply its `AGENT_TOKEN` — the host's own `env` block, a `VECTOR_SKILL_ENV` path, or a
script-adjacent `mcp/.env`. The docs also stop treating LM Studio as the connector's default:
the surface is client-deployable exactly like the CLI skill — install a copy where the MCP host
runs, give it a token and a route to the gateway — and LM Studio is the host we happen to have
exercised end to end, not an assumption the connector makes.

The move also made the env-guard comment in `mcp/vector-skill.py` true again: the refusal to
load a server `.env` was explained in terms of the script's old repo-root location, where "the
file beside me" was exactly where a pre-0.6 install keeps the framework env. The note is
rewritten for the new location; the guard's behaviour is unchanged — a file carrying
`AGENT_TOKENS`, `PG_PASSWORD` or `NEO4J_PASSWORD` is still recognised as the server's and
refused with an explanation. The template's internal example path, the README client table
(§9) and MCP section (§21), and `AGENTS.md` (Phase 8, Configuration) now point at `mcp/`, and
five test files load the moved files from the new location (`test_vector_skill.py`,
`test_search_ceiling.py`, `test_search_axis_filters.py`, `test_project_registry.py`, and the
Group-1 version-pin contract in `test_change_group_contracts.py`). The version moved to 0.9.1
in all four pins and both `SKILL.md` worked examples; `API_VERSION` stays 4 — no wire-contract
change, and no tool behaves differently.

⚠ **Upgrade note for existing MCP deployments:** your MCP host's live config (LM Studio's
`mcp.json` or equivalent) holds an **absolute path** to `vector-skill.py`, and the old
repo-root path no longer exists after this release — update it to
`.../shared_mem/mcp/vector-skill.py` and restart the host fully, since MCP servers read their
environment once at spawn. If you use a script-adjacent client `.env` (rare; most installs
inject the token through the host's `env` block), it moves to `mcp/.env`.

---

## [0.9.0] — 2026-08-11

**The Dreaming Cycle v2 milestone.** The one authorised minor bump (operator ruling): Track B +
Track C of the Dreaming Cycle v2 plan are complete and audited (six-role pre-milestone audit at
v0.8.74/75), and this is the **first release published without the pre-release mark** — from here
every release is `+0.0.1` again. No wire-contract change (`API_VERSION` stays 4).

### Fixed — thematic re-fold churn: the output-identity comparison the v2 design promised

The thematic fold embedded and upserted every eligible `(project, domain)` group on **every**
sweep tick, unconditionally. The v2 plan's own rationale for deterministic ordering — "the summary
is upserted and its content compared across re-folds" — promised a comparison that was never
implemented, and the insight path's G3 freshness gate (added precisely because "a gating group
re-folds an identical insight every cycle") never got its thematic twin. Because the outbox
backlog legitimately never drains to zero (facts that never ground stay in it), the sweep clock
fires indefinitely — so unchanged groups were re-embedded and rewritten every ~15 minutes,
churning their bounded `summary_history` rings into identical snapshots and making activity
telemetry indistinguishable from progress.

Now the zero-inference fold output is computed first and compared against the ACTIVE summary row
(`content` byte-exact; `source_pg_ids`/`entities` as sets). An identical result is **skipped
without embedding or write** and counted under the new `unchanged_clusters` key; every divergence
fails open to folding, so supersession-triggered refolds are never suppressed (a Mechanism-B
retired row is invisible to the check and always re-folds; membership and REM re-condensation
changes alter the computed output). Skipped clusters are **excluded from the `eligible_clusters`
census**, so the ADR-018 stall verdict cannot read a fully-current corpus as stalled.

**Monitor note (additive):** `consolidation_runs.extra` and the `/memory/telemetry` consolidation
roll-up gain `unchanged_clusters` (latest value; `None` = no cycle has recorded the key yet,
mirroring `dead_lettered_clusters`). Existing keys unchanged. Mutation-checked (comparison drop,
census widening, and whole-skip removal each kill their test); both new SQL strings verified
against the live database.

### Changed — README rewritten wholesale

The README is a new document: problem → value → Quick Start → concepts (records, axes, grounding,
supersession, dreaming, retrieval, provenance, diagnostics, lifecycle) → operations → pointers.
It carries a real agent's account of what shared memory gave it beyond the repo (§2), the
companion dashboard's live rendering of the architecture (§18,
[shared-memory-monitor](https://github.com/KanenasInGreece/Shared_Memory_Monitor)), and frames the
MCP surface with LM Studio as the exercised example (§21). Screenshots ship under `assets/`.

### Changed — SECURITY.md carries the review history through the milestone

New section covering v0.4.12 → v0.9.0: the standing review practice (six independent reviewer
roles since v0.8.73; reviewers find, the operator rules), the per-version security record
(v0.4.12 audit log & load hardening · v0.8.50 trust boundaries · v0.8.60 ingress boundary ·
v0.8.74→75 six-role audit with SEC-03/AR-01 shipped and SEC-04 tracked).

### Fixed — install surface: defensive presence checks (sister-project findings)

Applying the companion dashboard repo's installation-review lessons: `init_db.sh` now checks for
`docker` before first use (a missing docker previously misreported as "container not found"),
`bootstrap_tokens.sh` checks for `uv`, and `AGENTS.md` Phase 7 now calls
`shared-memory/ops/install_service.sh` (path substitution, linger, non-systemd degrade) instead
of a hand-rolled unit copy that asked the agent to edit `WorkingDirectory` manually.

## [0.8.75] — 2026-08-11

Pre-0.9.0 audit fix batch — four findings from the six-role milestone audit (Security, Adversarial,
Code Quality, Ops), all additive/observability-only. No wire-contract change (`API_VERSION` stays 4).

### Fixed — SEC-03 (Security, Required): cap echoed input in 400 messages

Several `coordinator.py` 400 error messages interpolated caller-supplied strings unbounded into the
response body (project/domain name validators, `entities_provenance` keys/values, `since` parse
failures, the operator-label check, the qualified-reference parser) — an unbounded echo turns a
validation error into an amplification vector against a large-enough payload. New pure helper
`_short(value, cap=200)` (repr, truncated with an ellipsis marker) now sits between every such
interpolation and the caller-supplied value; every 400-message site that echoes request content was
swept and routed through it. Registry-internal values (already-registered project/domain names,
`SENTINEL`) are left as plain `!r}` — they are bounded by construction, not caller-supplied.

Mutation-checked: reverting either of the two new tests' target sites (`since` parse failure,
`entities_provenance` key/value) back to bare `!r}` interpolation makes the corresponding test's
length assertion fail against a 5000-char probe value (verified live).

### Fixed — AR-01 (Adversarial, Critical): `slot_failed` invisible to telemetry

`truncation_failures`/`truncation_failed` (capacity failures) and `slot_failures`/`slot_failed`
(protocol failures — a scaffold slot still missing after its one bounded retry) are written
identically into `consolidation_runs.extra` by `_CycleRec.extra()`, but neither was ever read back by
`_compute_consolidation_health`'s roll-up — so the FIRST live `slot_failed` occurrence would have been
invisible to `/memory/telemetry` and the monitor. Both are now extracted, mirroring the existing
`dead_lettered_clusters` pattern: a latest-recorded-value pair per cycle type (`truncation_failures`,
`slot_failures` — `None` means no row this pass carried the key, not zero) plus a 24h sum pair
(`truncation_failures_24h`, `slot_failures_24h` — `0` means a real window with nothing in it, mirroring
`folds_succeeded_24h`/`folds_attempted_24h`). Additive keys only; existing keys unchanged.

`truncation_failures` had the identical gap despite the audit's framing assuming it already reached
telemetry (it did not, on inspection) — fixed alongside `slot_failures` rather than shipping a
half-fix that leaves an analogous blind spot on the capacity-failure side.

Mutation-checked: dropping either extraction (the SQL column or the response dict key) makes
`test_truncation_and_slot_failures_surfaced_per_cycle_type` fail (verified live).

### Fixed — CQ-02 (Code Quality, Optional): log parity on stale annotations

`handle_search`'s `stale_map` fetch (the `technical_docs`/`superseded_by` lookup behind
`_stale_sources`) swallowed a DB failure silently, while the sibling `stale_summary_map` fetch (behind
`_stale_summaries`) logged a `WARNING` naming the exception class/message and the count of unchecked
ids — an asymmetry a code comment from v0.8.72 flagged as known and deferred. `_stale_sources`'
failure path now logs in the same shape; the parity-note comment is removed since the asymmetry it
described no longer exists.

Mutation-checked: removing the new `log.warning(...)` call makes
`test_search_stale_sources_db_failure_degrades_with_a_logged_warning` fail on the log assertions while
the degrade-to-no-annotation behaviour still passes (verified live).

### Fixed — OR-1/OR-2 (Ops, High/Medium): documented commands were wrong

- **README.md §17 Testing** — the three published pytest command lines (full suite, single file,
  single test case) were missing `--with asyncpg --with aiohttp --with json-repair --with numpy`,
  dependencies the suite imports; a reader following the docs verbatim hit `ModuleNotFoundError`. All
  four command blocks (including the `MOCK_LLM=1` one) now match the canonical line in `AGENTS.md`/
  `CLAUDE.md`. Verified by running the corrected full-suite line exactly as written: 1378 passed.
- **AGENTS.md upgrade snippet** — `backfill_domain_of.py` ran without `--apply`, silently dry-running a
  step the upgrade flow needs applied (nothing was actually enqueued). The snippet now shows both
  invocations — the dry-run preview, then `--apply` — with a clarifying half-line on why both appear.
  Spot-checked the other three upgrade-path scripts (`apply.py`, `reconcile_project_identity.py`,
  `verify_neo4j_init.py`) against their actual top-level imports: no other missing-dependency class
  found in the sections touched.

### Not included — findings triaged out of this batch

- **AR-03** — a design question referred to the operator, not a fix.
- **AR-05** — accepted posture; no change warranted.
- **CQ-01** — a queued convention, deferred to a later pass.
- **CQ-03, CQ-04, SEC-04** — post-milestone; not part of this batch.

## [0.8.74] — 2026-08-11

### Added — search axis filters: `project`, `domains`, `since` (both clients + MCP + gateway)

The write/fold side of the framework keys everything on operator-asserted axes (`project`,
`domains`, `entities` — canonical top-level metadata keys since v0.8.73/decision:1214), but the read
side collected none of it: `search` accepted only query text + limit. Measured motivating failure: a
human ask naming WHERE + WHEN + WHAT could only be searched by WHAT — its weakest signal — landing the
right facts at ranks 4/7/8 below the `limit` cut, while adding the project name as query TEXT ranked
records that MENTION the project above records that BELONG to it. **A named place/time is a FILTER,
not query text.**

- **`coordinator.py`'s `handle_search`** — three new optional, additive body params: `project`
  (string), `domains` (list of strings, OR semantics), `since` (ISO date/datetime — records created
  at/after). Applied to the CANDIDATE SET before reranking, on both Tier-1 (`technical_docs`) and
  Tier-3 (`community_summaries`) queries, and on the keyword-fallback path (embedder unavailable) for
  the same reason — a filtered search must not silently drop its filter. A filtered search that
  matches nothing returns the existing honest empty shape; there is no unfiltered fallback. Values are
  validated for SHAPE only (string / list-of-strings / parseable ISO datetime) — an unregistered
  project/domain name is **not refused** (the read path never blocks on registry state; a searcher may
  probe), it simply matches nothing. New helper `_axis_filter_predicate` builds the SQL fragment
  shared by every candidate query.
- **Canonical key only (decision:1214), no blob fallback.** `domains` filtering targets the top-level
  `metadata->'domains'` JSON array (`?| ` — OR semantics) exclusively — never the older singular
  `domain` string or a `decision` blob. A pre-1214 thematic `community_summaries` row (still written
  with singular `domain`) legitimately does not match a `domains` filter.
- **`memory_bridge.py` (both tracked copies)** — `search` gains `--project NAME`, `--domain NAME`
  (repeatable, same pattern as `save`'s), `--since ISO_DATE`, passed through to the gateway.
- **`vector-skill.py`** — `hybrid_search_and_rerank` gains the same three optional params, for parity
  between the two front doors.
- **`API_VERSION` unchanged (stays 4).** All three params are optional and additive — the wire
  contract gains fields only, nothing existing changed shape.

### Group 1+2 (client/delivery, capture/ontology) — SKILL.md, both copies

Task 1 documents the three new flags and states the design directive verbatim: *a named place/time is
a FILTER, not query text*. Worked-example version strings bumped to `0.8.74`.

### Group 3 (daemon/observability) — none

No telemetry, `/health`, or monitor-visible shape changed. Search's response shape is unchanged when
no filter is supplied (regression-pinned).

### Fixed — security review (PR 235): `domains` filter capped at ingress

The `domains` filter list bound straight into the Postgres `?|` operator with no bound on caller
input — an authenticated caller could send an unbounded array per search request, unbounded work
scanned per candidate row (a DoS vector). `handle_search` now rejects more than
`SEARCH_DOMAINS_FILTER_CAP` (16, env-overridable) domains with a clean `400 filters_invalid` stating
the cap, at ingress, before any embedding or DB work runs. **Never a silent truncation** — dropping
the excess entries quietly would let a partial filter's empty result read as authoritative, exactly
the failure mode `since`/`project`'s "no unfiltered fallback" rule already guards against. The cap
lives beside `SEARCH_CANDIDATE_FLOOR` in `coordinator.py`; `_axis_filter_predicate`'s docstring notes
it trusts its caller rather than re-checking. Mirrored client-side as documentation only (SKILL.md,
both copies — one line; the gateway is the enforcement point, clients stay thin).

Mutation-checked: removing the cap check makes `test_domains_over_cap_rejected_400_filters_invalid`
and `test_domains_over_cap_400_does_not_leak_into_honest_empty_shape` fail (verified live); a request
at exactly the cap (16) still passes (`test_domains_at_cap_passes`).

## [0.8.73] — 2026-08-11

### Changed — canonical top-level axis key for decisions (decision:1214)

Implements the axis-persistence half of operator ruling `decision:1214`: every operator-asserted
axis lives at metadata TOP LEVEL on every record type. A fact already complied; a decision's
asserted domains have only ever lived inside the `decision` blob (the client shape
`memory_bridge.py`'s `build_decision_metadata` has always used), so `resolve_domains(metadata)`
never reached the canonical key for a decision even though the blob was resolved correctly at every
call site that mattered.

- **`coordinator.py`'s `handle_save`** — after domain ingress validation passes (any alias rewrite
  already landed on the blob) and before the row is persisted, a decision save with asserted
  `decision.domains` now materialises the SAME list into top-level `metadata["domains"]`. Additive
  only: the blob is left untouched (payload fidelity, no client change required), and only decisions
  gain the key — a retrospective is refused before this point if it names a domain at all (P17) and
  never carries a `decision` blob, so it can never reach this branch with a value.
- **No gate needed on the outbox path, and here is why.** `resolve_domains` (`domain_axis.py`) reads
  the `decision` blob FIRST and only falls back to the top level when the blob is empty — same
  precedence `PROJECT_SQL` uses. Since the blob already carries the asserted list, adding it at the
  top level changes nothing `resolve_domains` returns for a decision: the outbox row's
  `cypher_params["domains"]` (written from `resolve_domains(metadata)` a few lines below the
  materialisation) is unaffected, not doubled, and the graph write path is unchanged. Pinned by
  `test_decision_domain_materialisation_does_not_change_the_outbox_row`.

### Added — per-entity provenance stamping (fact:1215)

Optional, additive metadata field `entities_provenance`: `{"<entity name>": "operator"|"agent"}`.
Coordinator ingress validates the shape when present — every key must be in the save's `entities`
list, every value must be `"operator"` or `"agent"`; a mismatch is a 400
`entities_provenance_invalid`. The mapping is stored verbatim (as it already was) — the ingress
change is the validation, not the storage. When `entities` is present without
`entities_provenance`, the save still succeeds; the response carries a new, separate
`entities_provenance_note` field naming the gap, so an unstamped entity is seen at capture time
rather than only on inspection. No `API_VERSION` bump — both additions are additive response/request
fields.

### Fixed — the stale Tier-3-consolidation-requires-entities contract (fact:1215)

`fact:1215` established, code-verified, that entities no longer gate Tier 3 consolidation: the
NREM fold walks the `DOMAIN_OF`→`PROJECT_OF` spine (project+domain), not an entity level. The
save-response warning and its docstring in `coordinator.py`'s `save_response_warning` still claimed
"no 'entities' in metadata — fact ineligible for Tier 3 consolidation", which was true before
fact:1215 and is false now. Replaced with an honest `NOTE:` — no entities is fine for consolidation;
entities feed graph navigation and REM/entity-relation linking only. `SKILL.md` (both copies) carried
the same stale claim in three places (the skill frontmatter description, the record-model `entities`
field summary, and Task 2's save-elicitation paragraph) — all three corrected, and the Task 2
paragraph additionally states the ruled capture discipline: entities the operator did not name are
never added by the agent; ask once when none are given and accept none; one is enough when one is
given; each named entity should be stamped in `entities_provenance`; and an entity is never the
project/section a record belongs to (the subject-vs-axis test) — that is an axis, not a topic.

### Group 1+2 (client/delivery, capture/ontology) — SKILL.md, both copies

`entities_provenance` documented as an elicitable, optional capture field with its shape and the
`entities_provenance_note` advisory it produces when absent. The entities/consolidation contract
correction is itself a Group 2 (capture surface) fix — the prior text actively mis-taught agents to
add entities for a reason (Tier 3 eligibility) that no longer holds. Worked-example version strings
bumped to `0.8.73` (enforced by `test_capture_surface_documented.py`). `API_VERSION` unchanged.
The same stale claim ("Facts saved without entities are ... never eligible for consolidation") was
also corrected in `Documentation/schema.md` (both copies, shipped via `MANIFEST.txt`).

### Group 3 (daemon/observability) — none

No telemetry, `/health`, or monitor-visible shape changed. The two response additions
(`entities_provenance_note`, the materialised `domains` key in stored metadata) are save-path only.

## [0.8.72] — 2026-08-11

### Changed — supersession propagation splits BY TIER (decision:1207)

Implements operator ruling `decision:1207`, grounded on `fact:1177`/`retrospective:1178` (which
refined `decision:384`) and the post-C4 scope question raised in the Dreaming Cycle plan §5.2. §5.2
now reads: thematic-tier retirement stays eager (leg 1, shipped C3, ratified unscoped), the
thematic→insight LINEAGE cascade (former leg 3) is disabled and becomes lazy, and reversal→insight
(leg 2, §2.2a / I10) is unchanged and stays eager.

- **`consolidation_loop.py`'s `fetch_invalidated_summaries` — leg 3 removed.** The query that found
  an INSIGHT summary whose `metadata->'summary_ids'` overlapped a leg-1-retired THEMATIC summary id
  no longer runs. Leg 1 (thematic summary holding a superseded fact) and leg 2 (insight summary
  holding a reversed decision directly) are byte-for-byte unchanged — same SQL, same order, same
  eager write-time behaviour. A superseded thematic summary therefore no longer eagerly supersedes
  an insight resting on it; that staleness is now judged **lazily, at retrieval**.
- **`coordinator.py`'s search path — new ADDITIVE `stale_summaries` key on insight results.**
  Mirrors the existing `stale_sources` mechanism (`decision:384`): for the nearest active insight
  returned by a search, its own `summary_ids` are checked against `community_summaries` for
  superseded rows; any hit annotates the result with
  `stale_summaries: [{"summary_id": Y, "superseded_reason": ...}]`. The consumer judges materiality
  at the point of use, same as `stale_sources`. ⚠ **Queries `community_summaries` only, never
  `technical_docs`** — the two id sequences overlap, and joining the wrong table would silently
  mis-annotate (§3.2's documented trap; a mutation-checked test in `test_coordinator.py` pins this).
- **Ledger interaction — no orphaned rows, nothing to migrate.** The disabled leg never wrote
  `refold_ledger` rows of its own (only `retire_invalidated_summaries` opens ledger rows, driven
  entirely by whatever `fetch_invalidated_summaries` returns); with leg 3 gone, no insight-kind
  attribution row is opened for the lineage trigger going forward, and none needs closing —
  `fetch_refold_backlog` already excludes `summary_kind='insight'` rows from due-ness (I17), so
  nothing was ever waiting on them as a clock. Leg 2's reversal-triggered insight-kind rows are
  unaffected and continue exactly as before.

### Group 1+2 (client/delivery, capture/ontology) — SKILL.md, both copies

`stale_summaries` documented alongside `stale_sources` with the same act-on-it guidance (fetch the
named thematic summary, compare, `review-hold` if immaterial). No new capture flag — this is a
read-side annotation, not something a caller elicits. Worked-example version strings bumped to
`0.8.72` (enforced by `test_capture_surface_documented.py`). `API_VERSION` is unchanged — additive
response field, no breaking wire-contract change.

### Group 3 (daemon/observability) — monitor-visible

An insight search result can now carry `stale_summaries`, a NEW additive key absent from the
response shape before this release. Nothing else in `/memory/telemetry` or `/health` changes.

### Fixed — CQ-1, multi-role review of PR #232 (Code Quality, Required)

The `stale_summaries` annotation's DB-failure path (`coordinator.py`, the `except Exception` around
its `community_summaries` fetch) used to swallow a transient fault silently, degrading to "no
superseded summaries" with zero trace — the FAILURE ≠ IDLE class. It now logs a warning naming the
exception class/message and the count of `summary_ids` left unchecked before degrading; the degrade
behaviour itself (annotation absent, search unaffected) is unchanged. `stale_sources`'s equivalent
failure path still swallows silently — a known, deliberately out-of-scope asymmetry, noted inline
where the fix lives.

## [0.8.71] — 2026-08-11

### Changed — insight payload BY CONSTRUCTION, the preservation-anchor gate retired (decision:1205)

Implements operator ruling `decision:1205`, grounded on `fact:1204` (measured live: the anchor gate
caused a retry lottery and forced fabricated quoted titles into insight prose). The thematic fold
(`§3.1`, zero-inference Zettelkasten) is untouched by this release — it never called the retired
machinery.

- **An insight's `content` is now ASSEMBLED BY CODE, never emitted whole by the LLM.** Per DECISION:
  `[decision:N] «<title, verbatim>»` then an LLM-filled one-sentence rationale. Per RETROSPECTIVE: no
  title (never fabricated — retrospectives have none), `[retrospective:M → decision:N] rating:
  <rating> — <LLM-filled summary>`, `N` read from `metadata->>'target_pg_id'` (no graph call). A
  retrospective whose target decision is outside the fetched judgement set (defensive edge) renders
  at the END of the scaffold instead of being dropped. Reversal lines (`fetch_reversal_context`) are
  already machine-built strings and are included verbatim — the WHAT/WHY obligation is now satisfied
  by construction, no LLM compliance or anchor needed to keep it intact.
- **ONE LLM call fills every slot**, via a strictly-parsed `SLOT <pg_id>: <text>` / `PRINCIPLE:
  <text>` protocol (`generate_insight_slots` / `_build_insight_prompt` / `parse_insight_slots`).
  Per-judgement prompt input (pg_id, type, title, body) is capped by the new
  `NREM_INSIGHT_SLOT_INPUT_CHARS` (default 2000, head of the text). A slot or PRINCIPLE still empty
  after parsing gets ONE bounded retry asking only for what is missing; still missing FAILS THE UNIT
  with the same no-partial-write semantics truncation already used — no partial insight is ever
  written, and the failure is counted through `extra.slot_failures`/`extra.slot_failed`, a NEW pair
  kept separate from `extra.truncation_failures`/`extra.truncation_failed` (see Group 3 below).
- **`preservation_anchor` / `summary_preserves` / `corrective_block` are RETIRED and deleted**, along
  with the corrective-retry loop and `NREM_PRESERVATION_MAX_RETRIES`, `PRESERVATION_COVERAGE`,
  `PRESERVATION_SLACK_MIN_UNITS` — no remaining caller (the thematic path stopped using them in C4;
  verified by grep before deletion).
- **The fold dead-letter query (`fetch_fold_dead_letter_counts`) now unions `truncation_failed` OR
  `slot_failed`** — both are live insight-fold failure classes and both must dead-letter a
  repeatedly-failing cluster. It used to also union `preservation_failed`; that read is REMOVED.
  Historical pre-v0.8.71 rows may still carry `preservation_failed`; counting them would let a stale,
  pre-redesign failure keep dead-lettering a cluster the new construction-based path would now
  succeed at on the first try.
- **MOCK_LLM fabricates a well-formed `SLOT`/`PRINCIPLE` reply and parses it through the SAME parser
  a real call uses** — assembly is never special-cased for mocks.

### Group 3 (daemon/observability) — deliberate telemetry shape change

`extra.preservation_retries` / `extra.preservation_failures` / `extra.preservation_failed` STOP being
written on insight runs — `_CycleRec` no longer has those fields at all. `extra.truncation_failures` /
`extra.truncation_failed` go back to meaning ONLY real truncation (`finish_reason=length` capacity
failures) — unchanged from before this release for the fact-fold path.

**A new, ADDITIVE pair, `extra.slot_failures` / `extra.slot_failed`, is monitor-visible as of this
release**: it counts a SLOT/PRINCIPLE still missing after its one bounded retry — a PROTOCOL failure
(fix the prompt/model), kept separate from truncation (a CAPACITY failure, fixed by raising
`NREM_MAX_TOKENS_INSIGHT`) so the two causes stay diagnosable apart from the `extra` JSONB alone. Both
classes dead-letter a repeatedly-failing cluster identically (see the dead-letter query change above)
— the split is for diagnosis, never for which failure gets capped.

### Group 2 (capture/ontology) — no capture-surface change, version-only SKILL.md edits

No new operator-facing field; the worked-example version strings in both `SKILL.md` copies were
bumped to `0.8.71` (enforced by `test_capture_surface_documented.py`).

### Fixed — multi-role review of the insight-slot protocol (CQR-01, F2)

- **Slot-marker forgery hardening (CQR-01, Code Quality).** `parse_insight_slots` is now
  FIRST-occurrence-wins for both a SLOT id and PRINCIPLE — a LATER marker occurrence (e.g. a
  judgement's own content echoing back a marker-shaped line, accidentally or adversarially) can no
  longer silently overwrite a genuine earlier slot/principle. Independently, `_insight_slot_items`
  now runs a judgement's BODY text through a new `_neutralize_marker_lines`: any line shaped like
  `SLOT <digits>:` / `PRINCIPLE:` is prefixed `"> "` before it ever reaches the prompt, so record
  content cannot teach the model the forgery pattern in the first place. TITLE is never touched (it
  is rendered verbatim into the assembled content by construction and must not be altered).
- **MOCK_LLM now exercises the real parse/retry/assembly path end to end (F2, Test &
  Verification).** The MOCK_LLM check moved DOWN one layer, from `generate_insight_slots` into
  `_call_insight_llm` (the raw LLM-call helper): under `MOCK_LLM=1` it fabricates a well-formed raw
  `SLOT`/`PRINCIPLE` protocol TEXT for exactly what the calling prompt asked for
  (`_select_insight_items`, shared with `_build_insight_prompt`'s own selection), and returns it
  without touching the network. `generate_insight_slots` itself no longer special-cases mocks at
  all — its one code path (build prompt → call → parse → retry-if-missing → fail-if-still-missing)
  now runs identically whether mocked or live, so a mocked cycle can no longer bypass
  `parse_insight_slots` or the missing-slot retry logic the way it previously could.

## [0.8.70] — 2026-08-11

### Fixed — NREM truth & observability: the census stops lying, the ledger becomes visible

Post-first-firing review fixes (findings D1–D4, shared-memory `fact:1189`, independently verified
`fact:1190`; full multi-role pre-merge review `fact:1198`/`fact:1199`).

- **The eligibility census no longer counts dead-lettered clusters (D1, HIGH).** In both the fact
  and insight cycles, `eligible_clusters`/`eligible_oldest_age` were computed before the
  `NREM_FOLD_FAIL_CAP` dead-letter filter, so one permanently-failing cluster inflated eligible
  backlog forever and the `stalled` verdict could never clear (I7). The census now runs over
  genuinely eligible clusters only; the excluded count ships as a NEW per-cycle telemetry key,
  `dead_lettered_clusters` — never an alias for `eligible_clusters`. The below-density ledger close
  deliberately still scopes to ALL density-gated members: a dead-lettered cluster's members did
  gate, which is a different fact from never gating.
- **The preservation-gate retry log prints the per-fold attempt (D2).** It printed the cycle-global
  retry counter against the per-fold cap — "attempt 8/2" observed live; the loop itself was always
  correctly bounded.
- **Insight clusters carry an honest display label (D3).** The walk-built clusters hardcoded
  `entity:""`, logging every fold as `Folding insight for ''`. Now `{project}/{domain}`; the
  dead-letter fold identity (member refs) is untouched, and the insight write path has no upsert
  key, so no reader depended on the empty string.
- **The corrective-retry instruction states the check that is actually enforced (D4).** It demanded
  each dropped anchor as an exact character-for-character substring while the gate checks token-level
  containment — forcing constructed word-salad fragments verbatim into insight prose to satisfy a bar
  the gate never enforced. Gate semantics and the hard-anchor rule are unchanged.

### Added — `refold_ledger` telemetry (O1/O2)

- **`GET /memory/telemetry` gains a top-level `refold_ledger` section**: `by_status_reason`
  (every `(status, closed_reason)` pair — `dropped/below_density` and `dropped/out_of_scan` are now
  distinguishable from a genuine stall), `by_trigger_kind` (direct supersession vs C3 lineage
  cascade), and `insight_reconciliation_stuck` — open insight-kind ledger rows whose judgement node
  still reads `consolidated=true` in the graph, the previously-invisible failure of the best-effort
  graph write (I17). All reads are guarded: a ledger error can never break the endpoint.
- **Monitor contract**: four new keys, no existing key changes meaning
  (`shared-memory-monitor` is owed a dashboard update).

### Removed

- **`HANDOFF.md`** — a builder-worktree artifact accidentally shipped to `main` by PR #229; per the
  build workflow a handoff dies with its worktree (leak-audited clean before removal).

---

## [0.8.69] — 2026-08-11

### Changed — the payload stage (C4): what a summary actually carries

- **A thematic summary is now a Zettelkasten index, not an LLM narrative.** Its content is a deterministic, zero-inference concatenation mapping each constituent fact to its tight summary text (REM's `rem_summary` where one exists, the fact's own content otherwise), embedded as one vector — a token-compressed key that retrieval hits to pull a dense context block. The thematic fold no longer calls the LLM at all; `generate_summary()` is removed with it.
- **An insight is the causal chain over its ordered components — decisions AND retrospectives.** The synthesis input is strictly each judgement's own Title and Rationale, in the §2.4 deterministic order; confidence, alternatives, grounding edges and outcome renderings are excluded from the text and deferred to the graph walk via a stored, verbatim-runnable `cypher_query`. The dead rendering machinery for those excluded lines is removed.
- **`summary_ids` — new, separate metadata field on insights**, holding the thematic-summary ids the insight rests on. It must never share `source_pg_ids` (the two id sequences overlap, and a summary id resolved against `technical_docs` renders a wrong provenance record silently); `source_pg_ids` remains judgement ids only. This is also the field the lineage cascade's third leg reads, which until now nothing wrote.
- **`domains` on an insight is multi-valued** — the walk legitimately crosses domains, so an insight names every domain its judgements own. Read surfaces expose `domains` alongside a backward-compatible singular `domain`.
- **An insight refold after a decision reversal now states what was reverted and why**, sourced from the ledger's own trigger provenance (the reversing retrospective's verdict), independent of the walk and gate.

### Fixed

- **A retrospective in an insight's reach was never marked `consolidated` in the graph.** The marking matched `Decision` nodes only, so feeding the full judgement reach through would have left every retrospective permanently "fresh" — re-gating the same insight forever. The marking now covers both labels, and the fold consumes the full ordered judgement reach the v0.8.66 gate already produced.
- **The §2.5 'same' identity case now appends** the triggering thematic summary id and domain to the existing insight instead of silently skipping, so an unchanged judgement set still accumulates its references.

---

## [0.8.68] — 2026-08-11

### Fixed — three defects in the lineage-supersession close paths, caught before their first live firing

- **A lineage-retired summary could be resurrected in place — and stay retired forever** (migration 032). The axis unique index did not exclude `superseded` rows, so the thematic fold's `ON CONFLICT … DO UPDATE` matched a retired row on the same `(project, domain)` key and updated its content while never touching the retirement columns: the group's summary would refresh forever yet remain invisible to retrieval, and the ledger rows opened at its retirement could never close, because the close requires an *active* covering summary. The index now carries `AND NOT superseded` and the fold's arbiter matches it — a re-fold after retirement lands a **fresh active row**, and the retired row stays behind, unmodified, as history. A new summary supersedes the old; nothing is ever resurrected in place.
- **A ledger row for a constituent invisible to the fact scan could never close** — permanent zombie backlog. The below-density close only reaches constituents the grounded+domained scan produced; a constituent that is ungrounded or carries no domain never enters that scan at all, so its open row would inflate the fact clock indefinitely — the same latch shape the insight-kind filter fixed one level up. Such rows now close `dropped` with their own `closed_reason` (`out_of_scan`), distinct from `below_density`, so the two classes stay tellable apart in telemetry. Nothing is lost: re-gating never reads the ledger, so a constituent that later gains grounding and a domain folds on its own right regardless.
- **A close could be attributed to a summary that predates the invalidation.** The 'refolded' close matched *any* active summary containing the constituent, including one untouched since long before the retirement — recording `constituent_folded` when nothing had folded. The covering summary must now be **no older than the ledger row it closes**; every real re-fold stamps `updated_at`, so the bound only ever excludes a summary that could not have been the awaited re-fold.

---

## [0.8.67] — 2026-08-11

### Added — cascading (lineage) supersession

- **A summary is now retired because a record it was built from is no longer valid**, found by **reverse lookup** on its own stored id lists — never by comparing sets. This is a *second* supersession mechanism sitting beside subset coverage, not a replacement for it: a reversal makes the covered set **smaller**, so subset coverage can never express it and the stale summary would otherwise survive forever, still asserting an overturned decision.
  - **One predicate covers both triggers.** `technical_docs.superseded` is set on a superseded fact and on a reversed decision alike — same column, same test, nothing to keep in sync.
  - **Three legs, in cascade order:** a thematic summary holding a superseded fact; an insight holding a reversed decision directly; and an insight resting on a thematic summary retired by *this* pass. The third is scoped deliberately — an insight resting on a summary that was retired by ordinary growth is **not** stale, because a live fold path already covers it.
  - **Retirement is one atomic pass.** A retirement without a ledger row for an eligible constituent is the failure this design exists to prevent, so the two cannot be separated by a commit boundary.
- **`refold_ledger` — a durable attribution trail for re-consolidation** (migration 031). It is the mirror image of the outbox: the outbox covers a record from save until first consolidation and then **deletes** the row, because presence *is* the state; this table covers a record from invalidation until re-consolidation and **never deletes**, because the row *is* the record of what ran and why. One row per record, transitioned to a terminal status rather than removed.
  - **A constituent is resolved to the record that stands** before a row is opened, by walking `superseded_by` forward. Without it, a retired summary whose constituents are *all* superseded would raise no work at all.
  - **`community_summaries.superseded_at` / `superseded_reason`** distinguish a `coverage` retirement from a `lineage` one. Nullable, no backfill — a row retired before this release keeps both null, which is honest: its reason was never recorded.

### Fixed

- **An insight could retire a thematic summary.** Kind isolation in `supersede_covered_summaries` was applied only when `level` was set, and the insight path passes no level. The docstring blamed "disjoint id spaces" — false: facts, decisions and retrospectives all share the one `technical_docs` sequence, so one kind's source set can coincidentally be a subset of the other's. The check is now unconditional and the caller states its own kind.
- **The fact-side clock no longer counts a row it can never clear.** Re-consolidation work raised for an *insight* carries a decision id; the fact backlog can neither satisfy it nor drop it, so it would have inflated that count indefinitely. Attribution rows and clock entries are now distinguished at the read.

### Note

- **Re-consolidation is deliberately scoped.** Supersession still resolves *lazily at retrieval* wherever a live fold path exists — that behaviour is unchanged and remains correct. Eager cascading applies only where no fold can regenerate a summary, so "re-fold on demand" has nothing left to call.

---

## [0.8.66] — 2026-08-10

### Changed

- **The insight gate is rebuilt on the walk, replacing the 1-hop shared-entity match.** `insight_gate.py` is rewritten; the old `insight_cluster_cypher`, `INSIGHT_THRESHOLD` and `INSIGHT_HUB_DEGREE_CAP` are **deleted, not deprecated**.
  - **The gate is two conditions plus freshness.** **G1** — the group must pass the thematic fact gate (reused from the previous release, never re-derived). **G2** — at least one `Retrospective` in the reached judgement set: a retrospective is the experiment result, the thing that proves a decision has had time to be tested. **G3** — at least one reached judgement still unconsolidated, so a gating group cannot re-fold an identical insight every cycle. **Freshness is read only from judgements, never from facts.**
  - **The ≥2-distinct-projects requirement is gone.** A count of projects is a computed label, not a gate.
  - **The walk** is undirected and unbounded over the closed relation set (`GROUNDED_IN`, `INFORMED_BY`, `CONSIDERED`, `REJECTED`, `UNDER_CONDITIONS`, `HAD_OUTCOME`), passing **through** facts so two judgements sharing a fact are connected. It terminates by **fixpoint** — each layer queries only newly discovered nodes — with no hop cap, edge cap or hub cap. It never follows `SUPERSEDES`.
  - **Components group, they do not gate.** Every component in a gating group folds into one insight; components determine the payload's structure, not admission. Ordering is deterministic: components containing a retrospective first by smallest retrospective id, then the rest by smallest decision id, ascending id within each component.
  - **Insight identity is the set of judgement ids it covers.** A group yielding an identical set no longer folds a duplicate.
- **Reversed decisions are excluded on both ends of the walk**, so an overturned decision can neither enter a reached set nor act as a bridge between two live judgements. A superseded **fact**, by contrast, remains a valid pass-through connectivity node — two judgements sharing a since-superseded fact are still one component. An insight states proven principles; presenting an overturned decision as one is a false statement the reader cannot detect.

### ⚠ Removed — `GET /memory/telemetry` contract change

- **`decision_threshold` is removed, not repurposed.** There is no decision threshold any more — G2 and G3 are each "at least one" conditions, not tunable counts. Setting the old field to `1` would have read as "the threshold was lowered", which is false. This follows the precedent set one release earlier for `domain_threshold`.
- **`decision_cycles` keeps its name and now counts gating groups** under the same predicate the fold uses, rather than the retired entity-cluster count — one definition, so the gauge and the gate cannot describe different populations.
- Unchanged: `fact_cycles`, `fact_threshold`, `total_cycles`.

### Notes

- **Verified read-only against the live graph.** The walk from the gating group's seeds reaches its fixpoint by hop 5 and is stable from there through hop 15 — demonstrated by re-running under increasing hop caps rather than asserted. Two groups gate corpus-wide, both passing G1+G2+G3. Both currently reach an identical component, which is a real live exercise of the identity rule.
- **Operator rulings recorded** for the two reversal edge cases: a reversing retrospective **does** satisfy G2, while the decision it overturned counts toward nothing; and a retrospective alone does **not** gate, since an ordinary search already returns it.
- Mutation-checked tests cover every invariant the gate rests on. One guard is shared infrastructure and kills three tests rather than one — documented as shared rather than falsely reported as isolated.

## [0.8.65] — 2026-08-10

### Fixed

- **`GET /memory/telemetry`'s `nrem` gauge was dead in every deployment, silently.** It returned `{"error": "No module named 'psycopg2'"}` instead of counts, and had done so for a long time — this is a pre-existing defect, not a regression from the recent gate work (reproduced identically at `v0.8.63`).
  - **Cause:** `coordinator._nrem_cycle_counts` reached the pure gate helpers through `from consolidation_loop import …`, and `consolidation_loop.py` imports `psycopg2` at module level for the daemon's own work. The gateway does not run with psycopg2 — correctly, since it uses `asyncpg`. Because that import is **lazy**, the gateway started cleanly and the failure appeared only when the gauge was called, where it was caught and rendered as an error object rather than crashing. **A metric that fails into a dashboard as data is worse than one that fails loudly.**
  - **Fix:** the pure gate helpers (`eligible_domain_level_clusters`, `count_domain_level_cycles`) move to a new **driver-free** module, `nrem_gate.py`, which imports nothing but stdlib and one pure helper. `coordinator` imports from it directly and never reaches into the daemon module. `consolidation_loop` re-exports them, so existing callers and tests are unaffected.
  - ⛔ **Deliberately NOT fixed by adding `--with psycopg2-binary` to the service unit.** That would import the entire consolidation daemon module into the gateway process — executing its module-level code there — to reach two pure functions. The dependency was the defect. **The shipped `ops/hive-mind-gateway.service` needs no change.**
  - Swept `coordinator.py` and `hive_mind_proxy.py` for every other lazy or module-level import reaching any of the twelve psycopg2-importing scripts. **This was the only one.**

### Testing

- **A green suite could not see this, and that is the point.** 1236 tests passed while the gauge was dead, because stubbed imports never exercise the gateway's real dependency set. The new guard is functional rather than cosmetic: it blocks `psycopg2` at import time and proves `nrem_gate` still computes, proves `consolidation_loop` genuinely cannot be imported under the same block (the before/after control), scans `coordinator.py` for any reach back into the daemon module, and checks `nrem_gate.py`'s actual import statements for any DB or network driver.
- Both mutations verified: restoring the old import path kills exactly the two tests that should die; adding a driver import to `nrem_gate.py` kills exactly the two purity guards.

## [0.8.64] — 2026-08-10

### Changed

- **The thematic fact gate is now keyed on `(project, domain)` and nothing else.** Discovery is graph-native — `(:Decision|:Retrospective)-[:GROUNDED_IN]->(:Fact)-[:DOMAIN_OF]->(:Domain)-[:PROJECT_OF]->(:Project)` — replacing entity-hub (`MENTIONS`) traversal. `_find_grounded_fact_groups` collapses what were three semi-duplicated Cypher blocks (event cycle, ledger sweep, global sweep) into one method they all call.
  - ⛔ **There is no more entity level and no more project-only level.** A fact carrying a project but no domain is no longer folded thematically at all. A project-level roll-up would be a single summary over every grounded fact in the project, growing monotonically and re-folded forever — the "everything summary", which is the opposite of a sharp retrieval key.
  - **Membership** is the grounded (`GROUNDED_IN`), non-superseded facts of the group. A fact's own `consolidated` flag never excludes it: a summary row is a single upserted key per group, so every re-fold must see the group's full current membership, never a delta.
  - **Both axes must be registered.** `Domain`/`Project` nodes and their edges exist only for a registered section, so edge presence alone proves registration — no separate registry lookup is needed.
  - **Density threshold recalibrated 5 → 3** (`ontology.py` and `ontology.yaml`).
  - **Entities do not gate.** They are payload only.
- **Consolidated on one partitioner.** `eligible_domain_level_clusters` is now the only one; the entity-level and project-only partitioners and their telemetry twins are deleted rather than left dead.

### ⚠ Removed — `GET /memory/telemetry` contract change

The `nrem` key no longer reports a level that cannot exist. **Consumers of this endpoint (including the monitor dashboard) must be updated:**

- **Removed:** `entity_level_cycles`, `domain_level_cycles`, `domain_threshold`. The `NREM_DOMAIN_THRESHOLD` knob is deleted with them — two independently tunable numbers meant to track together are a guaranteed future drift.
- **`fact_cycles` keeps its name but is not a continuation of the old series.** It drops from "entity-hub clusters + domain groups" to "the `(project, domain)` gate alone". **This is a step change on deploy, not an anomaly, and not a regression to investigate.**
- Unchanged: `fact_threshold`, `decision_cycles`, `decision_threshold`, `total_cycles`.
- The gauge now runs the **same** Cypher and the **same** partitioner the fold runs, so telemetry can no longer drift from the gate it claims to measure — covered by a mutation-checked test that fails if the shared partitioner is re-implemented inline.

### Notes

- **No migration.** The unique index already `COALESCE`s `entity` to `''`, so entity-free level summaries already worked. No existing row is modified.
- **The 45 existing `level='entity'` summaries are deliberately left as archive** (operator's ruling). Tier-3 retrieval will keep returning summaries the current code can no longer produce. That is intended, not residue.
- **Verified live, read-only, against the running stores:** the shipped discovery returns exactly **2 gating groups** (13 and 5 grounded facts), with 3 further candidates correctly below threshold. The binding constraint on Tier-3 population is **section capture, not the gate** — most grounded facts carry no domain and therefore never fold. This is correct behaviour and must not be "fixed" by loosening a gate.

## [0.8.63] — 2026-08-10

### Changed

- **REM's judgement-relation decommissioning is complete: REM performs zero linking to `:Decision` nodes.** Judgement relations (`CONSIDERED`, `REJECTED`, `UNDER_CONDITIONS`, `PRODUCES_INSIGHT`, `INFORMED_BY`) are first-write properties established at capture. REM no longer proposes, creates or changes any of them.
  - A Decision-labelled proposal is now **dropped outright** in `plan_edges`, symmetric with the existing Entity drop — **never downgraded to another relation**. Falling back to `MENTIONS` would have stopped one edge class by minting another: `MENTIONS` is the Fact→Entity relation, and a `MENTIONS` edge targeting a `Decision` is a shape this graph has never contained.
  - Two deliberate layers: `INFORMED_BY` is also removed from the Decision label's allowed-relations and default-relation maps, so a model suggestion of it cannot survive resolution even if the drop were later removed by mistake.
  - Dead code removed with it: the evidential ledger write path, the `evidential`/`tgt_pg_id` proposal keys, the born-below cap and the evidential log counter.
  - `Human`/`AIAgent` proposals are unaffected and keep `WAS_ATTRIBUTED_TO`/`WAS_ASSISTED_BY`, with a test pinning that.
- **Retained unchanged:** `rem_reviewed` outbox transitions, record sub-typing, `rem_summary` generation, and Fact `MENTIONS` edges to entities.

### Documentation

- **The rung-2 evidential relation-filtering pipeline is documented as DORMANT BY DESIGN, not deleted.** `relation_sweep.py --evidential` and `relation_confidence.py` are kept intact as the operator-invoked surface a custom, non-spine ontology would turn on. REM no longer fills its queue, so it cannot begin running by itself. Turning it on is a future ontology decision, not a rebuild.
- **`schema.md` overclaim corrected** (both tracked copies): it stated REM writes `PRODUCES_INSIGHT`/`UNDER_CONDITIONS`/`CONSIDERED`/`REJECTED` edges to `:Entity` nodes. Those were retired in v0.8.60 and are never minted by REM; that section is retitled accordingly.
- **`SKILL.md` now elicits `informed_by` as a proposable grounding role** (both copies). It was previously reachable only as the silent default for `discussion`-kind facts, never offered for the operator to pick or override — leaving a capture path the graph depends on effectively unprompted.

## [0.8.62] — 2026-08-10

### Fixed

- **A cycle that never gated is no longer reported as a stall (invariant I7).** `_consolidation_backlog` fell back to the looser NREM *density* count whenever a cycle type had not recorded its own gate census (`eligible_clusters IS NULL`). Density answers *"does raw candidate material exist"*; the stall verdict asks *"did anything gate and then fail to fold"*. Conflating them let a deployment that had never reached the gate report a backlog the strict gate would have rejected — and therefore a stall that was not one.
  - The fallback is **removed**, not bypassed: `_compute_consolidation_health` no longer calls `_nrem_cycle_counts` at all, and `_consolidation_backlog` now takes a single argument, returning `0` when no census exists. Absence of a census is absence of evidence, not evidence of backlog.
  - `_consolidation_stall_verdict` is **unchanged** — it was already correct. The defect was one level up, in what the caller passed as `has_backlog`.
  - The NREM density count remains a separate, purely informational gauge in the telemetry snapshot. It simply may never stand in for "the gate fired".
  - Consolidation is **selective by design**: a cycle that folds nothing because nothing gated is a correct outcome. Docstrings now cite the governing decision so the two functions' contracts are read together.
  - Covered by a **composition** test that drives the whole path from the `consolidation_runs` roll-up into the verdict — a unit test on the pure function alone could not have caught this — asserting the density count is never consulted.

### Changed

- **Client surface re-synced.** `SKILL.md`'s worked examples reported `0.8.60` against a `0.8.61` client. A version bump changes the client surface, so the examples move with it.

## [0.8.61] — 2026-08-08

### Fixed

- **Entity Planning & Traversal Consistency**:
  - **REM Manifest Consistency (E4)**: `rem_loop.py` `plan_edges` drops `label == ONT.entity` proposals during planning time, eliminating state mismatch between Postgres `rem_records` manifest and Neo4j graph state.
  - **Directed Canonical Fixpoint Traversal**: `canonical_fixpoint_entity_cypher` in `ontology.py` uses directed evidence traversal (`-[:GROUNDED_IN|INFORMED_BY*0..4]->`) to prevent cross-decision context scope leaks over shared foundational facts.
  - **Ingress Payload Size Bounding**: `coordinator.py` `_gate_graph_entities` caps `clean_entities` at 50 to prevent unbounded payload spikes during outbox projection and registry registration.

## [0.8.60] — 2026-08-07

### Added

- **Entity Culling, Containment, and Canonical Traversal (Phase A & B)**:
  - **E1 (Fact Anchor Exclusivity)**: `:Entity` nodes in Neo4j exist strictly on Facts via `(f:Fact)-[:MENTIONS]->(e:Entity)`. Only Human-asserted entities on Fact ingress mint/connect `:Entity` nodes.
  - **E2 (Zero Judgement Entity Edges)**: `Decision` and `Retrospective` carry 0 entity edges in Neo4j.
  - **E3 (Postgres `entity_registry`)**: Migration `030_entity_registry.sql` creates Postgres `entity_registry` table (`name VARCHAR PRIMARY KEY`) seeded with clean Fact entities.
  - **E4 (REM De-scoping)**: REM performs 0 entity minting and 0 entity `MENTIONS` edge writing to `:Entity` nodes (`if label == ONT.entity: continue`). Evidential record-to-record edges (`INFORMED_BY`) and sub-labeling are retained.
  - **E5 (Decision-Extras Retirement)**: Retired graph decision-extras targeting `:Entity` nodes (`CONSIDERED`, `REJECTED`, `UNDER_CONDITIONS`, `PRODUCES_INSIGHT`); decision alternatives live in Postgres `decision_alternatives`.
  - **Canonical Fixpoint Traversal**: Symmetrical query helper `canonical_fixpoint_entity_cypher` walking `GROUNDED_IN | INFORMED_BY | HAD_OUTCOME` fixpoint path to live Facts to read human-asserted entities.
  - **ADR-017 Alias System Retirement**: Retired `alias_writer.py`, `alias_graph.py`, `entity_resolution_eval.py`, `test_alias_writer.py`; inlined DB helpers into `relation_sweep.py`.
  - **Live Cypher Sweep**: Purged 3,695 non-Fact entity edges and 1,049 orphan entities on live graph; 1,118 clean entities remaining.

## [0.8.59] — 2026-08-06

### Fixed

- **`verify_schema_init.py` reported `tables 14/15` — one table apparently
  missing — from a tool whose entire job is to prove nothing is missing.** The
  fifteenth table is `schema_migrations`, `apply.py`'s own migration ledger,
  which `schema_init.sql` is correct never to carry. It was already in
  `EXPECTED_ABSENT_TABLES` and already excluded from the comparison; only the
  summary line printed raw totals, so the number contradicted the verdict
  printed directly beneath it. The line now counts what was **checked** and
  names the expected-absent table inline. The `missing_tables` comparison is
  unchanged, so a genuine gap still fails.

  *A number that has to be explained every time is a defect in the instrument,
  not a fact about the system — this one cost the same investigation twice.*

---

## [0.8.58] — 2026-08-06

### Changed

- **NREM fact consolidation keys on registered project + section, at two levels
  (plan PR 7).** The fold's internal `domain` variable and
  `community_summaries.metadata.domain` historically held the **project** name.
  That squat is removed: thematic summaries store `metadata.project`,
  `metadata.domain` (section), and `metadata.level` (`entity` | `domain`).
  Entity-level folds partition by `(entity, project, section)` with multi-domain
  fan-out; domain-less facts still fold on the project alone (P15). Domain-level
  folds partition by `(project, section)` for **registered** sections only (P16),
  threshold `NREM_DOMAIN_THRESHOLD` (default = density threshold), with no entity
  required. Telemetry NREM cycle counts use the same pure partitioners.

- **Subset supersession of thematic summaries is scoped to the same `level`
  (P12).** Without that, a domain-level fold's source set always covers every
  finer entity-level subset and would retire them every cycle.

- **Fold prompt:** the entity / topic string is a **payload pointer** into the
  already-gated records (which excerpts to surface), not the membership key.
  Membership is the project/section axis.

### Fixed

- **Decision 1080 — a judgement's `source_ref` is not evidential weight.**
  Thematic fold lines used `fact_kind_from_source_ref` for every record type, so
  a retrospective's instrument citation could present as `measured` evidence.
  Judgements now take kind from their grounding facts; `origin_location` may
  still cite the instrument.

### Added

- Migration **029** — backfill `metadata.project` from the historical domain
  squat, clear section to `''`, stamp `level=entity`, replace the partial unique
  index with `(entity, project, domain, level)` COALESCE form.
- `NREM_DOMAIN_THRESHOLD` env knob.
- `tests/test_nrem_axis_levels.py` — pure partitioners, P15/P16, 1080 kinds.

### Notes

- Supersession-driven **re-fold** of summaries that cite a retired fact (find →
  substitute → refold → successor pointer) is **not** this release — that is plan
  PR 8. Search still surfaces `stale_sources` until then.
- Domain-level folds are rare on sparse section capture; verify live by
  temporarily lowering `NREM_DOMAIN_THRESHOLD`, one fold, then restore.

---

## [0.8.57] — 2026-08-06

### Fixed

- **Both clients waited on a constant while the gateway sized its own work — so
  searches failed intermittently and blamed a gateway that was running.**
  v0.8.51 established that a timeout must be derived from the work being asked
  for, and applied it to the server's rerank call; neither front door was brought
  under the rule. The CLI kept a constant 30 s and the MCP server 60 s, while a
  real search measured 19–35 s and `/health` projected 127 s for a full payload.
  The CLI ceiling therefore *straddled* the real cost: the same query passed or
  failed depending on how much text its candidates carried. Nothing in the suite
  could see it, because every search test stubs the HTTP client and the timeout
  argument was never a value any assertion looked at.

  Both clients now read `backend_capability` from `GET /health` once per process
  and derive their ceiling from the gateway's own projection, clamped at both
  ends. The client needs no re-tuning when the server's text window, hardware or
  model changes, because the number it uses is the server's number.

- **A read timeout no longer reports itself as an unreachable gateway.** httpx's
  `ReadTimeout` stringifies to the empty string, so both clients printed
  *"unreachable … is hive_mind_proxy.py running? ()"* — sending the reader to
  inspect a daemon that had answered `/health` three milliseconds earlier. A
  timeout now says the gateway is up and slow, names the ceiling that was hit,
  and points at the capability block and the override.

### Added

- `SEARCH_TIMEOUT_S` (pin a constant, the escape hatch), `SEARCH_TIMEOUT_FLOOR_S`,
  `SEARCH_TIMEOUT_MAX_S`, `SEARCH_TIMEOUT_FALLBACK_S`, `SEARCH_SAFETY_FACTOR`,
  `SEARCH_OVERHEAD_S` and `HEALTH_PROBE_TIMEOUT_S` — all client-side, all
  documented in the **client** `.env.example`, none normally needing to be set.
- `tests/test_search_ceiling.py` — six invariants, including a **parity test
  holding the two front doors in step**: they never import each other, so the
  sizing rule is stated twice and only a test can keep the copies honest.

---

## [0.8.56] — 2026-08-06

### Added

- **The reranked set is an entry point into the graph, not the answer.** Every
  returned decision is now walked to its **current lifecycle state**, so a
  reader is never handed an ADR that has since been judged without being told.
  Results carry `lifecycle: {rating, ref, retrospective_pg_id}`, and for the
  ratings that qualify a decision — `refined`, `mixed`, `reversed` — the
  retrospective's **own text** travels with it, because a rating word does not
  carry the reasoning.

  ⛔ **Ordered by `pg_id`, never by `date`.** A `Retrospective` node carries
  `rating` and `pg_id` but **no `created_at`**; its only temporal property is
  `date`, the *operator-supplied outcome date*. Measured: **19 of 27**
  multi-verdict decisions have duplicate dates — one holds a `mixed` and a
  `validated` **on the same day** — so ordering on it is non-deterministic.
  `pg_id` is monotonic, already present, needs no join and no schema change, and
  reproduces the Postgres census exactly.

  ⚠ **Only the latest verdict counts, because lifecycle is not monotonic.**
  Measured sequences run `validated → refined → validated` and
  `refined → validated → validated`, so a rule keyed on *"has a refined
  retrospective"* would retire decisions that were later re-validated.

  **It attaches rather than appends.** The caller's `limit` is a contract
  (v0.8.51), so the verdict enriches the decision row instead of adding a
  companion record that would silently inflate the result set.

  Enrichment, never a dependency: a Neo4j or Postgres fault degrades to no
  lifecycle rather than to no search.

## [0.8.55] — 2026-08-06

### Fixed

- **Supersession was enforced on the happy path only.** Three retrieval paths
  dropped the `NOT superseded` guard: the **keyword/ILIKE fallback** (which
  answers whenever embedding is unavailable — reachable in normal operation),
  the **Tier-1 vector fallback**, and the **Tier-3 thematic fallback**. Proven
  before the fix, not inferred: the keyword query returned a superseded fact
  beside the fact that superseded it — and that record had been retired
  precisely *for asserting something wrong* — while the unguarded Tier-3 query
  returned a superseded summary when the guarded one correctly returned a live
  one. **39 superseded records were reachable this way**, spanning facts,
  decisions and retrospectives.

  All three now filter. ⚠ And the Tier-1 fallback's bare `except Exception`
  became `except asyncpg.UndefinedColumnError`: it exists for one pre-migration
  schema shape, but caught **every** error and dropped the guard with it, so any
  transient fault served retired records. These paths now **fail closed** — a
  search that returns nothing is visibly broken; one that quietly serves retired
  ADRs is invisibly wrong.

- **A decision's verdict was invisible in graph context.** The expansion ranked
  edges by `CASE WHEN r.asserted_by IS NOT NULL` **first** — and inheritance
  writes `MENTIONS` with `asserted_by='inherited'`. A decision carrying 31 such
  edges against a cap of 15 therefore buried its own `HAD_OUTCOME`, so a reader
  could not see it had been judged at all, and a retrospective did not surface
  the decision it judges.

  Lifecycle edges (`HAD_OUTCOME`, `SUPERSEDES`, `GROUNDED_IN`, `INFORMED_BY`)
  now rank **by type**, ahead of everything else; the stamp still breaks ties
  below that. The stamp was never a proxy for "structurally important" — it
  means *something asserted this*, and inheritance is a something. Measured:
  **131 decisions carry a verdict, 6 had it certainly hidden and 8 more at
  risk**, growing as inheritance stamps more edges.

  *(The same failure mode `CLAUDE.md` already names: a rule keyed on a
  provenance stamp whose stamp acquired a second writer.)*

## [0.8.54] — 2026-08-06

### Changed

- **Tier-3 narratives are now RANKED, not guaranteed a position.** A community
  summary and a cross-project insight were fetched nearest-neighbour with
  `LIMIT 1` and **no distance floor**, then placed above every fact without ever
  being scored — so the most prominent slots in every answer were held by
  records that had never been required to be relevant. A summary was not ranked
  badly; it was **not ranked at all**.

  Both now enter the reranker's candidate set and are scored against the facts
  and against each other on one scale. **Measured before the change** (10
  queries, the summary a search would return scored against the same 20 facts):
  median rank **6 of 21**, a **negative** relevance score on **6 of 10**,
  genuinely first on **2**. So the guarantee was wrong for 8 of 10 queries.

  ⚠ **The tier is kept, only its guarantee is removed.** The summary was never
  beaten by all twenty facts, and it earned first place twice on merit — so
  narratives are demoted *into* the contest rather than dropped from it.

  This **refines decision 245** rather than reversing it (`retrospective 1104`).
  245 ordered insights above thematic summaries because an insight carries the
  highest distilled value; that premise stands. What changes is that value is in
  the seeker's mind, not the provider's — a narrative cannot be declared the
  best answer to a query it was never compared against. The obligation moves
  upstream, onto forming narratives whose value is evident on merit.

- **A rerank failure now drops Tier-3 entirely rather than pinning it on top.**
  Vector order is meaningful only *within* one table: summary distances and fact
  distances come from separate queries and are never comparable. Emitting the
  combined candidate list in index order would restore the guarantee at the exact
  moment there is no evidence to justify any position for a narrative.

- **The MCP client no longer re-imposes the ordering the gateway removed.**
  `vector-skill.py` partitioned results and printed every Tier-3 row above every
  fact, which was harmless only while the gateway pinned them there too — it
  would have defeated this change at the MCP front door, showing a summary on top
  carrying a score saying it belonged sixth. It now renders in server order, and
  **shows Tier-3 scores**, which it previously omitted entirely. Its result count
  also includes Tier-3 rows; it had counted only the facts.

## [0.8.53] — 2026-08-06

### Fixed

- **The candidate pool was a hidden ceiling, not a default.** `handle_search`
  accepted a `limit` of up to 100 but always fetched exactly **20** Tier-1
  candidates, so a caller asking for 50 silently received 20 while the endpoint
  advertised otherwise. The pool is now `max(SEARCH_CANDIDATE_FLOOR, limit)` —
  a **floor the caller can exceed**, never a cap they cannot see. The floor
  matters in its own right: reranking can only reorder what it is handed, so a
  small search must still draw from a wider pool than it returns.

### Changed

- **The reranking window now defaults to the embedding window.**
  `RERANK_MAX_DOC_CHARS` derives from `EMBED_MAX_CHARS` instead of carrying its
  own literal, so **ranking and retrieval see the same text by default**.
  Retrieval selects a candidate on an embedding computed over up to
  `EMBED_MAX_CHARS`; ranking on a narrower slice can demote a record for lacking
  the very text it was selected for — ranking undoing retrieval. Measured on the
  reference corpus, narrowing to 2000 chars kept only about half of reranking's
  improvement over plain vector order.

  Narrowing it remains the dominant latency lever and remains one env var away —
  but it is now a **deliberate divergence with a known cost**, not a default.

- **The derived CPU-thread budget is counted in threads.** `--threads` takes a
  thread count, so `install_framework.sh` derives it from the host's threads
  rather than its physical cores; feeding a core count to a thread flag mixes
  two units. Documented alongside it: the value is **per container**, and there
  are two encoders that can run at once.

## [0.8.52] — 2026-08-06

### Added

- **A working GPU sample for the two encoders, and the numbers to choose with.**
  `compose.gpu-encoders.yaml` moves the embedder and reranker onto a
  Vulkan-capable GPU — one image covering Intel, AMD and NVIDIA, so the
  framework still never branches on vendor. It is a **sample we tested, not a
  prescription**: the framework's only requirement is an embedding endpoint and
  a reranking endpoint at `EMBEDDER_URL` / `RERANKER_URL`, and how you run them
  is yours to optimise.

  ```bash
  docker compose -f postgres_neo4j_limits.yaml -f compose.gpu-encoders.yaml \
                 --env-file shared-memory/.env up -d
  ```

  The default stays CPU. That is the point: the stack must come up on a machine
  with no GPU, no driver and no vendor assumption.

- **README §7 now states what CPU actually costs**, measured rather than
  asserted: ~20 s to embed an 8,000-char record, ~64 s to rerank a typical
  20-candidate search and ~146 s for a worst case. It also records that threads
  are a weak lever — 4/10/20 threads gave 63.8/36.7/32.3 s on one payload, five
  times the threads for twice the speed — because these models saturate memory
  bandwidth long before they saturate cores.

  ⚠ And it names `RERANK_MAX_DOC_CHARS` as a **concession, not a free win**:
  retrieval selects on the embedding window, so ranking on a narrower slice can
  demote a record for lacking the text it was selected for. On this corpus,
  capping at 2,000 chars kept only about half of reranking's gain over vector
  order. Once the encoders are on a GPU, raise it to `EMBED_MAX_CHARS` — the
  reason to narrow it was latency, and it is gone.

- **A documented silent-failure trap.** `EMBEDDER_URL` pointed at the reranker
  does not fail: the reranker answers `/v1/embeddings` with HTTP 200 and a
  1024-dimension vector — the exact shape BGE-M3 produces — that is essentially
  all zeros. It passes a dimension check and a null check while carrying no
  meaning. The embedder, asked to rerank, correctly refuses with HTTP 501. The
  ports are one digit apart; one backend fails loud and its twin fails silent.

## [0.8.51] — 2026-08-06

### Fixed

- **The reranker had never run.** `handle_search` called the reranking backend
  with a **constant `timeout=5.0`** while a real 20-candidate set costs tens of
  seconds, so every search fell through to the exception branch and served
  results in **vector order, unranked** — and did so invisibly, because the
  fallback fabricated `relevance_score: 1.0` for every row, a value a working
  reranker can legitimately emit. The recency-aware document text built for
  decisions and retrospectives (so the newest retrospective reads as the current
  verdict) had therefore never once affected an ordering.

  The timeout is now **derived from the payload** by `rerank_ceiling()`, the
  direct sibling of the existing `embed_ceiling()`. Both live in
  `dream_telemetry.py`, both size a per-request ceiling from a throughput floor
  anchored at the largest payload the framework can send, and both are
  env-overridable (`RERANK_MIN_CHARS_S`, `RERANK_SAFETY_FACTOR`,
  `RERANK_TIMEOUT_FLOOR_S`). The embedder had been brought under this rule and
  its identically-configured twin had not; that gap was the whole defect.

- **A successful rerank returned more results than the caller asked for.** The
  request sent `top_k`, which the reranking server ignores — it honours `top_n` —
  so the server scored and returned *all* candidates. Nothing truncated the
  response, meaning a working reranker would have returned 20 rows for a
  `limit: 5` search. This never surfaced only because the failure path capped at
  `min(limit, …)`: **the two defects masked each other**, and fixing the timeout
  alone would have broken the result-count contract in every client at once.
  Both parameter spellings are now sent, and **neither is trusted** — the
  coordinator enforces the caller's limit itself.

- **A rerank failure is now visible instead of silent.** Results carry
  `ranked: true|false`; a fallback result reports `score: null` rather than a
  plausible fabricated one, is logged, and is counted. Serving vector order is a
  different answer from serving a ranked one, and the response now says so.

### Added

- **`/health` reports whether the critical backends can SERVE, not merely whether
  they answer.** Both encoders had reported `ok` throughout the total failure
  above, because the probe was a liveness `GET /health`. A new background probe
  times a fixed representative payload against the real scoring endpoints,
  projects the observed throughput onto the largest payload the framework can
  send, and compares that against the timeout that would apply — surfacing
  `serves_full_payload: false` for a backend that is up and cannot do its job.
  Cached and refreshed on a slow cadence (`CAPABILITY_PROBE_INTERVAL_S`), so
  `/health` never runs inference inline, and guarded so an observability path can
  never take down what it observes.

- **A bounded relevance window, `RERANK_MAX_DOC_CHARS`.** Only the text the
  reranker *scores* is bounded; the full record is still stored and still
  returned by search. This is what makes the derived ceiling a finite quantity.
  ⚠ It is a **latency concession, not a neutral default**: retrieval selects on
  the embedding window, so ranking on a narrower slice can demote a record that
  was correctly retrieved for something past the cut.

### Security

- **The embedder and reranker no longer publish on every host interface.**
  `ports: ["8070:8070"]` binds all interfaces, and neither service has any
  authentication — on a LAN that is an open embedding and reranking endpoint.
  Publishing is now `${INFERENCE_BIND:-127.0.0.1}`. The container-internal
  `--host 0.0.0.0` is correct and unchanged: binding loopback inside the network
  namespace would make the service unreachable from the host.

### Changed

- **Encoder CPU threads are derived from the host instead of hardcoded.**
  `--threads 4` becomes `${LLAMA_CPU_THREADS:-4}`, and `install_framework.sh`
  computes roughly half the host's threads plus one, leaving room for Postgres,
  Neo4j, the gateway and the desktop. ⚠ Documented alongside it: raising this
  buys far less than it appears to — on the reference rig 5× the threads bought
  2× the speed, because these models saturate memory bandwidth (and, on
  multi-die CPUs, the inter-die fabric) long before they saturate cores.

## [0.8.50] — 2026-08-06

### Added

- **The change groups now enforce what can be enforced, and say plainly what
  they cannot.** The rule that touching one member of a group means reviewing the
  whole group is a discipline, and a discipline is what fails on the release
  where someone is in a hurry. `tests/test_change_group_contracts.py` takes the
  mechanically checkable obligations and makes them tests:

  - **All four version pins must agree** (Group 1). The release version lives in
    four files, two of them client copies — which is why even a server-side fix
    touches this group — and until now nothing checked that a bump reached all
    four. A missed one ships a client announcing a version the gateway does not
    recognise, and the only symptom is a compatibility warning from a command
    nobody runs on a good day, so the divergence outlives the change that caused
    it. Both client copies must also pin one `api_version`.
  - **Every table a migration creates must reach `schema_init.sql`** (Group 4),
    and the migration chain must have no gaps or duplicate numbers. This cannot
    see a missing constraint — only the live diff can — but it catches the
    coarsest omission: a migration adding a table and nobody regenerating the
    artefact a fresh install actually applies.
  - **Every script the upgrade path names must exist** (Group 5). A documented
    step naming a file that is not there fails on a stranger's machine while they
    follow the instructions faithfully.

  Each test names its group and the failure it prevents, and all are
  mutation-verified.

### Notes

- **Three of five groups are still partly or wholly unenforced, and that is now
  written down rather than assumed.** Group 3 (daemon behaviour and
  observability) has no mechanical tie at all — whether a change can be seen
  working *and* failing remains entirely a matter for eyes. Group 4's most
  dangerous class, a constraint silently dropped from the fresh-install
  artefact, has bitten three times and is caught only by `verify_schema_init.py`
  run against a throwaway database. **A green suite does not mean a group was
  cleared.**

---

## [0.8.49] — 2026-08-06

### Changed

- **The capture surface now explains itself to someone who did not build it.**
  Every field it asks for existed because something downstream breaks without
  it, and that breakage is almost always SILENT — the save succeeds, the record
  is searchable, and only synthesis quietly fails to happen. Until now the
  surfaces described the fields accurately and assumed the reader already knew
  why they mattered, which is only true of the people who designed them.

  `SKILL.md` gains a **record-model section, placed before the tasks**: a table
  of the three record types against who owns which field, then a paragraph per
  field saying what it captures, which failure it prevents, and what it costs to
  get wrong. It closes with what to derive silently, what to propose for
  correction, and what must always be asked.

  The `--help` strings gain the **contract** of each flag: shape, whether it
  repeats, whether it is required, and what the gateway does when it is wrong.

  The split is deliberate. Help text is read when the caller already knows it
  wants the flag; `SKILL.md` is read when deciding whether a field applies at
  all — and the elicitation decision, *should I interrupt the operator for
  this?*, cannot be made from a description of the shape alone.

- **`source_ref` is documented as answering a DIFFERENT question per record
  type**, which was true in the code and stated nowhere. On a fact it is where
  the KNOWLEDGE came from, and it silently sets that fact's evidential weight.
  On a retrospective it names THE INSTRUMENT THAT MEASURED THE OUTCOME — a claim
  its grounding facts cannot make on its behalf, because those facts may belong
  to another project entirely and cite a different file tree.

- **The asymmetry in `grounded_in` is now explained where it is enforced.** A
  decision may rest on experience, because a project's first decisions are
  genuinely made before it has evidence. A retrospective may not: it exists to
  report what measuring showed, so with nothing measured it asserts a verdict
  from nowhere — and it strands the decision it judges, which reaches its own
  topics through it.

- **And a test that fails when the contract moves without the documentation.**
  A good intention does not survive forty releases — the stale examples above
  are the proof. `tests/test_capture_surface_documented.py` asserts that every
  capture flag a client offers, every ingress refusal the gateway can return,
  every outcome rating, and the worked examples' version and `api_version` are
  present in the skill document. It checks presence, never wording, so ordinary
  edits do not fail it; what it makes impossible is ADDING a caller-visible part
  of the contract that nobody explains. Its exemption list is the point rather
  than a loophole: a new flag fails until someone either documents it or names
  it mechanical, and both are answers. **It caught an omission on its first
  run** — `domain_without_project`, a refusal shipped in v0.8.47 and documented
  nowhere.

Documentation, help text and one test. No behaviour change, no schema change, no
wire-contract change.

---

## [0.8.48] — 2026-08-06

### Fixed

- **A spelling variant could register as a new project or section whenever it
  also scored below the similarity floor.** The guard that refuses a name
  differing from a registered one only in separators or capitalisation was
  applied to the TRIGRAM NEIGHBOURS a confusable query returned — which quietly
  made an exact rule conditional on a fuzzy one. Measured on the live registry:
  `testing` versus `Test_Ing` scores **0.545** against a floor of **0.6**, so the
  variant never reached the check and registered as a brand-new value. This was
  latent in the project registry from v0.8.44 and was reproduced on the domain
  registry the day it shipped: `Shared_Memory_Monitor` is now refused against the
  registered `shared-memory-monitor`, and was not before.

  The spelling check now runs over **every** registered name, ahead of the
  confusable query, through one shared pure helper both axes call. The floor was
  deliberately **not** lowered: that would flatten two populations it exists to
  separate — legitimately distinct names sit just under it — and would train the
  reflex to override a warning that fires on correct input. The two gates answer
  different questions and run in order: a SPELLING is exact equality on a
  normalised key and cannot be confirmed away; a CONFUSABLE is a fuzzy neighbour
  the operator may confirm as genuinely distinct. Both error codes are unchanged.

- **`save_decision --domain` was parsed and dropped on the floor.** The flag
  reached the argument parser and nothing threaded it into the record, so a
  decision fell back to inheriting its evidence's sections. It read as correct
  because the inherited answer happened to match what had been asked for — the
  edge carried `asserted_by='inherited'` where an assertion should have been
  bare. Now packed into the decision blob, beside `project`, which is the half
  the gateway resolves a judgement's axes from. `vector-skill.py`'s
  `save_decision` gains the same parameter, so the two front doors stay at parity.

  The regression tests assert the **provenance of the edge**, not just the
  presence of a section name: a decision whose evidence sits in the same section
  produces the same name either way, and only the stamp tells an assertion from
  a default.

### Notes

- A live probe over the registries found **no** existing pair of projects, and no
  pair of sections within one project, sharing a spelling key — so the defect
  registered nothing before it was caught beyond the one probe value, which was
  retired.

---

## [0.8.47] — 2026-08-05

### Added

- **A domain is now a registered SECTION of one project, with an identity of its
  own.** `domain` had been a free-text metadata field with nothing to be unknown
  against: a typo and a new section were the same event and both entered the
  corpus silently. Migration 028 adds `project_domains` — keyed on a surrogate
  `id`, referencing `projects(id)` and never a project name, with the section's
  label unique only *within* its project because `operations` under one project
  and `operations` under another are different sections that share a word. Its
  alias junction `domain_aliases` lands in the same migration rather than as a
  follow-up, so a retired spelling resolves from the first day the axis exists.

  Ingress mirrors the project protocol exactly: an unregistered value is refused
  `400 domain_unknown` with proposals, and the second submission registers it —
  behind the same two naming guards a new project faces, because the agent that
  sets the flag is the agent that makes the typo. Proposals match a section's
  **description** as well as its name, which is the one real difference from the
  project axis: project names are short and typo-shaped, while an operator
  reaching for a section may type a word that appears nowhere in its name.

  The graph gains `(:Fact|:Decision|:Retrospective)-[:DOMAIN_OF]->(:Domain)-[:PROJECT_OF]->(:Project)`,
  written in the existing single outbox round-trip. `:Domain` and `DOMAIN_OF` are
  **spine**, pinned in code — an amendment to the frozen-spine decision, made
  because the fold gate is intended to read this axis, and a renameable label
  would falsify `ontology.yaml`'s own promise that consolidation touches only
  spine identifiers.

- **Who controls which axis, stated once and enforced.** A **fact** asserts its
  own project and domain and mints its own entities. A **decision** asserts its
  own project and domain, and inherits its entities from the facts it grounds
  in. A **retrospective** asserts neither axis — project *and* domain both come
  from the decision it judges, so a verdict is always filed with what it judges
  rather than with the later evidence that measured it; one that supplies a
  domain is refused `400`.

  A decision that names no domain inherits its grounding facts' sections as a
  **default, never a ceiling**. This is the load-bearing part: a decision reaches
  further than the fact that prompted it. A fact may observe that agents write to
  the graph directly — an infrastructure observation — while the decision it
  provokes governs which agents are *authorised* to write, which is about access
  and sits above the infrastructure that prompted it. Capping a decision at its
  evidence's sections would file it away from the section that most needs to
  surface it. The rule guards itself on the existing provenance stamp: a bare
  edge is an assertion, a stamped one is a default, and inheritance declines
  wherever an assertion exists.

- **`--domain` on the CLI (repeatable) and on `save_decision`**, plus the MCP
  equivalent. The value is stored verbatim and never split on a separator, since
  a separator that can occur inside a value is not a delimiter. The skill
  elicits a section **only when the record's project already has registered
  ones** — a project with an empty registry is never prompted, so the first
  section in any project stays a deliberate act.

- **`GET /health` → `domain_identity`**, beside `project_identity`: registry
  versus graph, plus `unattached` — a section with no `PROJECT_OF` edge. That
  last number exists for a traversal that has not been built yet. Cross-project
  and cross-domain synthesis will walk from a section to its project and from a
  record to its grounding facts, and a section missing that edge would drop out
  of the walk silently, presenting as a quiet corpus rather than an error.

- **`backfill_domain_of.py`** enqueues the historical population through the
  outbox, in two modes: a record's own sections, or a re-run of the gateway's own
  inheritance query for a judgement that asserted none. The second mode exists so
  the rule has a single implementation — a repair that re-derives a rule is a
  repair that can disagree with the thing it repairs.

### Notes

- **Migration 028 ships schema and nothing else — no seed, no data repair.** A
  seed on this axis cannot be derived from the data the way the project registry
  seeded itself, because the values needing registration are exactly the ones
  that must not be registered verbatim. An empty `project_domains` is the correct
  state for a new install: sections arrive through ingress, like projects.

- **There is deliberately no name-keyed `:Domain` fallback**, unlike the project
  axis. Losing a `PROJECT_OF` edge violates an axis that already gates folding,
  so that write falls back to a name; nothing gates on domain yet and the value
  survives in Postgres either way, so the honest answer to "no identity" is no
  edge and a log line.

- **Known, unchanged, and named so it is not mistaken for a defect:** the
  consolidation daemon's internal `domain` variable holds the *project*, and
  `community_summaries.metadata->>'domain'` stores a project name. Nothing in the
  fold path reads a record's `metadata->>'domain'`, which is why this release
  cannot change fold behaviour. Untangling that naming belongs with the release
  that moves the fold gate onto these axes.

---

## [0.8.46] — 2026-08-05

### Changed

- **A decision's options and confidence are no longer copied into the graph —
  they are read from the record that owns them.** Both values were written onto
  the `:Decision` node at first write and projected back out of graph expansion
  into a search hit's `adr_props`. Nothing anywhere filtered, ordered or matched
  on either one: they were only ever rendered. A second copy of a value nobody
  walks on buys nothing the node's `pg_id` does not already give, while
  guaranteeing that the two stores can disagree — and they did. The copy of the
  options silently missed the majority of decisions for months, and the
  confidence copy was measured in exactly that state when this shipped: present
  on every decision that records one in Postgres, present on barely a third of
  the nodes, with a clean cutover no writer could ever close.

  Graph expansion now dereferences both from Postgres in **one batched
  primary-key lookup for the whole walk**, keyed on the `pg_id` every neighbour
  already carries — sub-millisecond, and skipped entirely when a walk turns up
  no decision. The search response is unchanged, field for field, so no client
  needs anything and the wire contract stays at `api_version 4`.

  This is the successor to the projection-widening decision, not a reversal of
  it: that decision bought richer hits at zero extra query and deliberately left
  deeper provenance behind. What it deferred is what arrives here — the reader
  reaches the record instead of a copy of part of it.

  ⚠ **The rule this applies, and its limit:** *duplicate what the walk consumes,
  dereference what the reader renders*. It is a test to apply, not a preference —
  applied to a project's identity the same rule says the opposite, because the
  synthesis gate walks on it. A fact's evidence weight stays on the node here for
  a different reason again: it is **derived** at write, not copied, which makes it
  a separate question rather than the same one.

- **The guard against shredded options moved with the value it protects.** A
  bare `list()` over a JSON *string* explodes it into single characters, turning
  three options into several hundred one-character ones. Every store that has
  held this value has been able to hold it as a string, so the guard now sits on
  the Postgres read rather than on the graph read that no longer happens.

- **The dereference cannot fail a search.** Graph context enriches a search and
  has never been allowed to fail one; adding a query to that path would have
  changed its failure modes, so the whole helper — fetch *and* row handling — is
  fail-open and logs. A payload error costs the hit its `adr_props` and nothing
  else.

---

## [0.8.45] — 2026-08-05

### Fixed

- **The two verifiers could not run the way the documentation says to run them.**
  `verify_schema_init.py` and `verify_neo4j_init.py` loaded their environment by
  importing `python-dotenv` and **returning silently when it was absent**. Nothing
  was loaded, so the next connection failed with `fe_sendauth: no password
  supplied` — a **credentials** error reported for what is actually a **missing
  dependency**, sending the reader to check passwords, roles and `pg_hba` while
  the real cause was the invocation.

  That is worse than an ordinary papercut for two reasons. First, **every
  documented invocation omits the dependency**: `AGENTS.md` and `README.md`
  between them show five `uv run` lines for these tools, none with
  `--with python-dotenv`. So the documented way to prove an install was sound
  could not work on a clean machine. Second, these are the two scripts whose
  entire job is to **prove a property** — a checker that dies for a reason it
  misreports teaches the wrong lesson twice, and the thing it was going to verify
  goes unverified.

  Both now parse the env file directly, in the same dependency-free,
  candidate-list form `apply.py` has always used (framework `shared-memory/.env`
  first, repo root as the pre-0.6 fallback), and neither can be defeated by a
  missing package again. A real exported variable still wins over the file, so
  pointing a tool at another database keeps working.

  ⚠ **The audit that found it was of every `_load_env` in the framework, not of
  one file** — the other fifteen were already self-parsing, and these two were the
  outliers precisely because they were written later and reached for the library.

---

## [0.8.44] — 2026-08-05

### Changed

- **A project is now an identity, and its name is a label on it.** The registry
  gained a surrogate key (`projects.id`, migration 027); the name stays unique
  and queryable, which is what a client asserts, an operator types, and the
  client-side graph templates filter on. The two tables that referenced the name
  now reference the identity.

  The reason this is not bookkeeping: **the project axis gates consolidation.**
  The cross-project fold requires decisions from at least two distinct projects,
  and it counted the project *name*. That is correct only while the set of
  project nodes happens to be one-to-one with the registry — and nothing
  enforced that. A partly-applied rename leaves two nodes for one project, the
  same project counts twice, and a "cross-project" insight gets synthesised out
  of a single project's decisions. An identity error on this axis is a synthesis
  error, not a misfiled record.

  A rename also stops being a distributed rewrite. Records, a registry row, two
  referencing tables, a graph node and every belonging edge all carried the same
  string, so moving it meant rewriting all of them with no stable thing to map
  to. Now the identity never moves and the graph cost of a rename is one
  property write on one node.

- **The fold gate counts identities, and fails closed without one.** A project
  node carrying no identity contributes nothing to the two-project rule rather
  than falling back to its name — a fallback would keep the defect live for the
  whole upgrade window, and permanently for any node the registry does not know.
  The cost is a fold that does not happen; the alternative cost is a false
  cross-project insight. The write path does the opposite and deliberately so: a
  project it cannot identify still gets its node and its edge, because a record
  with no project edge violates the axis outright.

  ⚠ Not the internal node id, which was proposed and is **worse** than the name:
  without a uniqueness constraint, two nodes sharing a name collapse correctly
  under the name and would count as two under an element id.

- **An alias is now an alternate label on one identity**, not a mapping between
  two names. An inactive alias row therefore stays true forever instead of
  needing re-pointing every time its target is renamed.

- **The promotion ledger records both the name and the identity.** The name is
  the evidence — what a record was moved onto, on the day it moved — and a
  rename must never rewrite it. The id is the durable pointer. Its foreign key
  on the mutable name is dropped: a ledger that remembers a name must not be
  forced to forget it when that name stops being current.

- **A decision's project is now checked against the registry, like a fact's.** Decisions were exempt, and the reasoning that exempted them mistook *presence* for *validity*: a decision does fail without a project field, but a present name that no registry knew was accepted, and the graph write then minted a project node for it. That is the one way the graph can end up holding a project the registry does not have — and unlike the ingress→outbox window, which leaves the graph *behind* the registry and always resolves itself, it never does. Retrospectives stay exempt, and that one is a scope statement rather than an oversight: they arrive on their own endpoint and inherit the project of the decision they judge.

### Added

- **Both facts and decisions may introduce a NEW project — and the gateway judges the name, not the claim.** Work legitimately starts before its project exists: a discussion produces an idea, the idea is saved as a fact, and a decision grounded on that fact commits to acting on it. So `new_project` is available on both record types (`--new-project` on `save_decision`, and the existing metadata field on a fact), declared **once**, on the first record that names the project.

  But a declaration is not a defence, because **the client that sets the flag is the client that makes the spelling error**. Two refusals now stand in front of the registry:

  - **`project_spelling_variant` — not overridable.** Names reduce to a comparison key (lowercase, alphanumerics only), so a proposal differing from a registered project only in separators or capitalisation is refused outright, naming the spelling to use. No confirmation can make it a separate project, because it is not one — every retired spelling this framework's registry carries as an alias arrived in exactly that shape.
  - **`project_confusable` — refused once, then confirmable.** Above a trigram-similarity floor the response names the registered projects the proposal is close to, and the caller proceeds only by naming them back in `confirm_distinct_from` (`--distinct-from`). The confirmation is the neighbour's **name**, deliberately not a second boolean: a flag can be flipped without reading anything, while the name cannot be produced without having seen it. Each near match is its own claim — confirming one does not wave through another.

  **The floor is derived, not guessed, and is env-overridable** (`PROJECT_CONFUSABLE_SIMILARITY`, default `0.60`) because it depends on how a deployment names things. Measured over all 666 pairs of one live 37-project registry: the closest legitimately *distinct* pair scored 0.500 and no pair reached 0.6, while typos of a registered name scored 0.78–1.00 and separator/case variants scored exactly 1.00. The default sits in the gap. Too low trains the reflex to override; too high never fires.

  ⚠ Two things this deliberately does **not** do: it never auto-corrects a near-miss onto the closest registered project (that is inference, and a plausible wrong project is worse than a parked one), and it never refuses a similar name outright (a genuinely separate project with a similar name is real, and the operator is the one who knows).

- **`scripts/reconcile_project_identity.py`** — the graph half of a Postgres
  migration, which no migration can perform. It stamps existing project nodes
  with their registry identity, matching by name once, and **refuses to create a
  node or invent a registry row**: a node whose name is in no registry is
  reported and left alone, because deciding what that means is an operator's
  judgement about their own corpus. Idempotent; read-only without `--apply`; now
  part of the documented upgrade path.

- **`GET /health` → `project_identity`** — `nodes`, `unidentified`,
  `mismatched`, `unregistered`, `complete`. Without it an unfinished upgrade is
  invisible: cross-project folds simply stop happening, which looks exactly like
  a quiet corpus. Additive — a monitor that does not know the field renders as
  before. `api_version` is unchanged.

### Fixed

- **A fresh install could not register a single project — the schema generator
  was dropping IDENTITY columns.** `schema_init.sql` rendered `id BIGINT PRIMARY
  KEY` where the live column is `GENERATED BY DEFAULT AS IDENTITY`: valid DDL,
  applies without error, matching constraints, and every insert then has to
  supply the key the database was supposed to issue. Reproduced on a throwaway
  database before the fix — the first `INSERT INTO projects` failed outright.

  **This is the third class of DDL this generator has been found dropping**,
  after every `CHECK` and every `FOREIGN KEY`, and all three shared one shape:
  invisible to the entire test suite, because the only thing that reads that
  file is an install nobody re-inspects. So the fix is in both halves —
  the generator emits identity columns, and `verify_schema_init.py` now diffs
  **key generation** per column, which is the check that would have caught all
  three. Verified by running the verifier against the known-broken file and
  confirming it fails, then against the regenerated one and confirming it
  passes.

---

## [0.8.43] — 2026-08-05

### Fixed

- **An axis declaration can no longer enter the graph as a topic.** A project
  says which project a record *belongs to*. It is established at first write
  from the client's working directory, and it is carried by its own edge — it is
  never a subject a record can be *about*. A previous release closed the typed
  door: the enrichment daemon can no longer create a project node, nor point any
  relation at one. This closes the untyped door beside it, which is the one the
  data actually came through.

  A name of the form `Project: <something>` is an ordinary entity name. It never
  touches the label allowlist, so nothing in the typed gate could see it, and it
  arrived on the same relation every genuine topic uses. Measured on a live
  corpus before the repair: **eleven such entities carrying 152 inbound edges**,
  the largest of them the graph's second-biggest hub with 91. Every record that
  merely *named* a project was being clustered with every other record naming
  it — which is a cluster keyed on the axis, not on a theme, and it had reached
  the point of anchoring narrative folds.

  The inbound entity-name gate now rejects the `Project:` / `Domain:` form
  wherever names enter the graph.

  **This is deliberately a test of the name's FORM, never a lookup against the
  project registry** — the obvious implementation, and the wrong one. Registered
  project names are frequently real topics in their own right: a project is
  often named after the very thing its records discuss, and short registry names
  are ordinary English words. Measured on this corpus, one registry row was
  simultaneously a system entity carrying 91 inbound edges — a gate that
  resolved bare names against the registry would have deleted a hub of true
  statements the same size as the axis hub it was meant to remove. A name that
  spells out `Project:` has declared which axis it is on; a bare name has
  declared nothing. Keeping it a form test also keeps the check pure — no
  database, no I/O.

  `Domain:` is rejected before the domain axis exists, on purpose: the axis is
  specified, and the same mistake is otherwise made twice.

  ⚠ **The gate governs what reaches the graph, never what is stored.** A
  rejected name stays verbatim in the record's own metadata and remains
  searchable there — the episodic tier is left pristine, as it is for every
  other name this gate rejects.

---

## [0.8.42] — 2026-08-04

### Fixed

- **Both skill-delivery paths now agree on what a symlink means, and neither
  skips the manifest.** v0.8.41 made `sync_skills.sh` phase 1 manifest-driven;
  verifying the result on four real installs showed **two of them had never
  received `Documentation/schema.md` at all**, while the script reported
  success. Phase 2 short-circuited on `scripts/` being a symlink and `continue`d
  past everything else — so the symlink, which only makes `memory_bridge.py`
  auto-current, was being read as "this whole install is current".

  This is the second time that short-circuit has caused exactly this, and the
  first fix is why it recurred: `SKILL.md` was hoisted above the `continue`, a
  per-*file* repair to a per-*loop* defect, so the next file added to the
  manifest fell into the identical hole. Phase 2 now iterates `MANIFEST.txt`,
  and the short-circuit decides one thing only — whether `update_skill.sh` needs
  to run.

- **`update_skill.sh` no longer writes through a symlink.** It applied every
  staged file with `mv`, which *replaces* a symlink with a regular file. So the
  self-update path silently undid the arrangement the sync path depends on: a
  repo-linked file, auto-current by construction, became a frozen copy of that
  day's content — invisible until it had gone stale. The exact mirror of the
  defect above, on the other delivery path. A symlinked destination is now left
  as a link and reported as such.

### Changed

- **⛔ An installed skill file is now always a REAL COPY, never a symlink into a
  source checkout.** Repo-linking `memory_bridge.py` bought auto-currency at a
  price that is only visible once: it binds every agent on the machine to one
  checkout's *path*, so moving, renaming or archiving the project breaks all of
  them at once — silently, with the first symptom being an agent failing
  mid-task. Staleness is the lesser risk precisely because it is **detectable**:
  every file is content-compared on each sync and `doctor` reports version skew.
  It also makes the local development path produce the same result as the
  shipped one, since `update_skill.sh` fetches from GitHub and writes real files
  for everybody else already.

  Both delivery paths now **replace** any symlink they find, and both close the
  hazard that creates: `cp` and `cmp` each *follow* a link, so a naive
  implementation would write into the source tree and would report a link
  pointing at identical content as "already current" forever. A symlinked
  `scripts/` or `Documentation/` is dissolved into a real directory before
  anything is written inside it, and `sync_skills.sh` **refuses** an install
  directory that is itself a link rather than making the source its own
  destination. README's four per-agent blocks now copy the whole package —
  they previously installed two of the six files the manifest ships — and
  `AGENTS.md` states the copy-only rule.

- **`sync_skills.sh`'s agent list is env-overridable** via
  `SHARED_MEMORY_SYNC_AGENTS` (colon-separated), instead of four `$HOME` paths
  baked into a code path. Those four are *our* agent set, not *the* agent set —
  and hardcoding them is also what made this delivery logic untestable, which is
  how the same defect shipped twice. `tests/test_skill_delivery.py` now runs the
  real scripts against a temporary tree and asserts what actually lands there,
  because the whole defect class lives in shell control flow: a test that read
  the source for a filename would have passed throughout both failures, since
  the filename was there — above a `continue` that skipped it.

---

## [0.8.41] — 2026-08-04

### Fixed

- **Renaming a project is now one transaction per pair, applied whole or not at
  all.** `normalize_projects.py` used to run three independent sweeps over the
  alias map: rewrite every record and commit, then try to record every alias,
  then rewire every graph node. The second sweep could fail on a pair the first
  had already committed, and the third ran regardless of both — so a single
  failure left a state no sweep could describe: records moved onto the new name,
  the old name still registered with no alias recorded, and the graph pointing
  at the new node anyway. None of it was reported as a failure, and the exit
  status was zero.

  Each pair is now one transaction. It commits whole or rolls back whole, its
  graph half runs **only** if its Postgres half committed, a failed pair is
  named with its reason and does not stop the pairs after it, and the run exits
  non-zero when any pair failed. The target's registration is checked **before**
  any write rather than after the records were already committed onto it.

  This matters because two foreign keys point at `projects.name`, so retiring a
  registry row can be vetoed — and atomicity is what makes that veto harmless:
  the pair rolls back, the old name stays registered and still resolves, and
  every save keeps working. The hazard was never the veto, it was the half-write.

- **A rename no longer destroys the name a promotions-ledger row originally
  targeted.** Ledger rows are re-pointed inside the same transaction, with the
  original target preserved in the row's own `note`. The ledger exists to answer
  *what was this before*; silently rewriting its target would destroy exactly
  the evidence that makes a one-way write auditable. Never `ON UPDATE CASCADE`,
  which would do the same damage with no trace at all.

- **`--dry-run` is now a real preflight.** It reports the records, ledger rows
  and alias rows a rename will touch — including **superseded** alias rows,
  which are deliberately not re-pointed (re-pointing them would falsify the
  history they exist to preserve) and will therefore veto the rename. Finding
  that out from a failed run is finding it out too late.

- **`sync_skills.sh` no longer refreshes a hardcoded subset of the client
  package.** Phase 2 and the parity test both read `MANIFEST.txt`; phase 1 read
  a list of filenames in the script. So a file could be added to the manifest,
  ship to every agent, and be refreshed by nobody. `Documentation/schema.md` was
  updated at source in two consecutive releases, copied to the tracked skill
  tree in neither, and shipped stale to every client for both — while the script
  printed success. Phase 1 is now driven by the manifest too, so the manifest's
  own promise that it is "the whole maintenance surface" is true.

- **`Decision.alternatives` can no longer be shredded into single characters on
  the read path.** The graph-expansion projection called `list()` on the
  property unconditionally. All 223 Decision nodes currently hold a Neo4j LIST
  OF STRING, where that is a harmless passthrough — but this property has been
  written as a JSON *string* before, and `list()` on a string explodes three
  alternatives into several hundred one-character ones. A string is now one
  entry.

### Added

- **`migrations/verify_neo4j_init.py` — proof that the declared Neo4j
  constraints are actually in force.** Postgres has a migration ledger; Neo4j
  has none. `neo4j_init.cypher` is a one-time manual step, so a long-lived
  instance enforces whatever was true the day someone last applied it, and a
  constraint added in a later release reaches new installs and nobody else. That
  failure is silent by construction: `MERGE` keeps working, writes keep
  succeeding, and the only symptom is a duplicate node appearing under a race —
  at which point the constraint that would have prevented it is the thing you no
  longer have.

  The script diffs declared against live, and for each missing constraint counts
  the duplicate values that would make `CREATE CONSTRAINT` fail — because
  "missing" and "cannot be added without repairing data first" are very
  different situations and the difference must not be discovered halfway through
  an apply. Constraints belonging to another system on a shared instance are
  reported as foreign, never touched. Read-only by default; `--apply` creates
  what is missing. Exit status 1 when a declared constraint is not in force.

  ⚠ It also handles an upgrade trap that re-running `neo4j_init.cypher` cannot:
  Neo4j refuses `CREATE CONSTRAINT` while a **plain index** covers the same
  label and property. A fresh install never meets this, because the constraints
  are applied before anything creates an index; an instance where someone added
  a lookup index by hand is blocked indefinitely, with no error unless somebody
  goes looking. `--apply` drops the conflicting index first, which costs nothing
  — a uniqueness constraint creates its own backing index on the same key.

### Changed

- **`AGENTS.md` upgrade path and README §6 now cover the Neo4j side.** The
  documented upgrade ran `apply.py` and restarted, which covers Postgres and
  says nothing about Neo4j; and README described `neo4j_init.cypher` as
  idempotent and safe to re-run, which is true and insufficient — re-running it
  does not clear a blocking plain index and does not tell you whether anything
  is enforced. Both now point at the verifier, and Phase 5 confirms both stores
  rather than trusting an exit status.

---

## [0.8.40] — 2026-08-04

### Added

- **Decisions can now be grouped by what they CONSIDERED, not only by what they
  concluded.** A decision records the options it weighed, but a decision has one
  embedding and it is dominated by the decision's own text — so two records that
  weighed the same option look unrelated unless their headlines happen to agree.
  Each alternative now becomes a row in `decision_alternatives` with a vector of
  its own, keyed back to the decision, so an alternative-level match resolves to
  a pair of **decisions**, which is the answer wanted. Postgres only: a node per
  alternative would be a mostly-singleton node named with free prose.

  The vectors are filled **after** the save, by a background worker, so a
  decision that weighed eight options costs the same single embedding call on
  the request path as one that weighed none. What makes that safe is that
  pending work is a query over committed rows (`embedding IS NULL`) rather than
  a queue held in a process: a crash or a restart between the write and the
  embed leaves work the next sweep finds. A pending row is never written off —
  the attempt counter drives backoff and raises a `failing` flag in telemetry,
  but no value of it stops a row being retried, because an alternative that
  cannot be embedded is nearly always a statement about the embedder rather than
  about the row.

  Alternatives are **reconciled, never appended**. A save can rewrite a record
  in place, and alternatives do get rewritten; the write path converges on the
  decision's own array, so entries whose text is unchanged keep their vectors,
  changed entries return to pending, and retracted ones are removed. Saving the
  same decision twice therefore embeds nothing.

- **Coverage for the above** at `GET /memory/telemetry` →
  `spine.alternative_vectors`: entries, embedded, pending, failing, and the age
  of the oldest pending row. Existing `decisions.alternatives_pct` says how many
  decisions *recorded* alternatives; this says how many of those entries are
  actually retrievable, and a full percentage beside a stalled backlog means the
  populator has stopped.

- `Documentation/schema.md` documents the table, the reconcile rule, and the
  decision-pair similarity query — including why that query **needs a similarity
  floor derived from the deployment's own corpus**, since ranking without one can
  never answer "nothing here considered the same thing".

### Notes

- Migration **026** creates the table and deliberately performs **no backfill**.
  Seeding rows from records that already exist is a data operation calibrated on
  a corpus, not schema; and filling the table at migration time would make the
  populator's first sweep a bulk run, which looks nothing like the steady state
  it has to be verified in. An upgrading deployment fills forward from the next
  decision saved, and may seed its history whenever it chooses — the reconciler
  converges, so that is safe to run at any time.

---

## [0.8.39] — 2026-08-04

### Fixed

- **A new install's consolidation cycle was never told that anything had been
  saved.** The consolidation daemon waits on a Postgres notification channel for
  saves to arrive, and something has to send on that channel — a trigger on the
  records table. **That trigger was never shipped.** It existed on the machine
  this framework was developed on, where it had been created by hand early on,
  and no migration created it, so it was absent from the migration chain and
  absent from the fresh-install schema too. Every other deployment has been
  running a daemon listening to a channel with no sender.

  The cost was not silence — the listener also polls, and carries its own idle
  and backstop thresholds, so consolidation still ran eventually. What was lost
  is the prompt path: a save no longer announced itself, and a cycle only began
  when the backstop fired. The system looked like it was working, slowly, for a
  reason nothing reported.

  The trigger and its function now ship as a migration, and are therefore
  present in the fresh-install schema as well. The change is a no-op on any
  deployment that already had them.

### Added

- **A check that proves the fresh-install schema, rather than trusting it.**
  `migrations/verify_schema_init.py` builds a throwaway database from the
  fresh-install file alone, diffs its tables, constraints, functions and
  triggers against a live database, and exits non-zero if a new install would
  differ. **Run it after every migration.** It touches no data: the live
  database is opened read-only and never written, and the throwaway is dropped
  behind a name-prefix guard.

  It reconciles a unique constraint against a unique *index* before reporting,
  because the two enforce the same thing and the schema generator re-emits one
  as the other — the point is to diff behaviour, not catalogue rows.

  **This defect was its first finding.** It is the class of problem that is
  invisible from the inside: introspecting a working database finds the object
  and concludes the schema is fine. Only building a database from the shipped
  files and comparing shows the gap.

- Tests asserting that every channel the daemon listens on has a sender in
  shipped SQL, and that every function in the fresh-install schema is reachable
  from a migration — derived from the daemon and the migration chain rather than
  restated beside them, so they cannot quietly go stale.

---

## [0.8.38] — 2026-08-04

### Fixed

- **A decision's considered alternatives were being torn into pieces as they
  were saved.** Both ways into the framework — the command-line skill and the
  MCP tool — accepted the alternatives as one string and split it on commas.
  A well-written alternative contains commas, because it names the option *and*
  says what was wrong with it, so any such entry was stored as fragments that
  do not stand alone. It happened silently, in both stores, and nothing in the
  record afterwards said which pieces had once been a single thought. Across
  this framework's own corpus it had damaged **one decision in five** of those
  carrying alternatives.

  The separator is now gone rather than replaced. **Pass the flag once per
  alternative** (`--alternatives "…" --alternatives "…"`); the MCP tool takes a
  list. A value arriving as a single string is recorded as exactly one
  alternative — at worst under-split, and never inventing an option nobody
  wrote. Both front doors were changed together: they carried identical code,
  so fixing one would have left the other quietly shredding.

- **The synthesis prompt then re-created the same ambiguity when reading them
  back.** Alternatives were rendered to the summarising model as a single line
  joined with semicolons — and a quarter of the entries in a real corpus contain
  a semicolon of their own, so the model could not tell where one option ended
  and the next began. A decision could be stored perfectly and still be read
  back shredded. Each alternative is now rendered on its own numbered line, so
  an entry may hold any punctuation at all.

  The general rule this establishes: **a separator that can occur in the data is
  not a delimiter** — on the way in or the way out. Changing how a value is
  written is not finished until the paths that read it have been traced.

### Changed

- The skill and system prompt now ask for each alternative as **self-contained
  prose carrying its own reason** — "no consolidation at all (facts then never
  fuse)" rather than "no consolidation" — because each alternative is indexed
  independently, and a bare fragment gives later retrieval nothing to match on.

---

## [0.8.37] — 2026-08-04

### Fixed

- **The enrichment cycle was quietly rewriting which project a record belongs
  to.** A record's project is part of its identity: it is established when the
  record is written, from the working directory it was written in. The
  enrichment pass — which reads a record's text and links it to the things it
  talks about — was also permitted to create project nodes and attach that
  identity edge itself. So **any record whose text merely mentioned another
  project could end up claiming to belong to both**, and the two answers to
  "which project is this in?" depended on whether you asked the database or the
  graph.

  It also kept retired project names alive: after two spellings of one project
  were merged, enrichment would re-attach references to the retired node,
  leaving something the merge had just finished removing.

  Enrichment can no longer refer to a project at all — not to write the identity
  edge, and not to mention one as though it were a topic. The guard is in two
  independent places on purpose. The first removal alone would have left a
  subtler version of the same problem, because unrecognised node types are
  silently treated as ordinary topics, so a project would have slipped through
  wearing a different hat. The prompt no longer advertises the capability
  either, and the test that checks this derives what the prompt may say from
  what the code will accept, so the two cannot drift apart again.

### Added

- **A renamed project is now remembered, not merely renamed.** Renaming used to
  rewrite every record onto the new name and forget the old one, which failed
  in two ways. The retired name came *back* — a folder on another machine still
  carried it, so the next save from that machine recreated the variant the
  rename had just removed. And with the judgement recorded nowhere, the old
  name looked like an unknown stranger to every later review, so a decision made
  once had to be made again every time anybody looked.

  Retired names now resolve to the current one as records arrive, and the record
  is stored under the current name. A machine that cannot be reached, or a
  folder nobody wants to rename, stops mattering. The mapping is kept rather than
  applied and discarded, so the history of a name is a question the database can
  answer. Renaming and remembering happen together, in one step.

  Resolution deliberately follows exactly one link. Chains do occur — one project
  here had been spelled three ways across two machines — and following a chain
  while records are being saved could loop. Chains are collapsed when the rename
  is recorded instead, so arrival stays a single lookup.

- **Projects can be registered from the directories that define them.** A project
  name is the project folder name, so which projects exist is a directory
  listing rather than something to infer from stored records — inferring it
  registers the misspellings alongside the projects. Names matching a folder need
  no thought; everything else is surfaced as a question, which on this corpus cut
  the names needing a human decision from seventeen to nine. Near-misses and
  names with no local folder (work assisted from another machine is not the same
  as work retired) are reported, never resolved automatically.

- **A tool to make the graph's project edge agree with the database.** It repairs
  a *disagreement* and never fills an *absence* — the two look alike in a query
  and are not the same act, and conflating them would have made a large silent
  change wearing the label of a repair.

### Fixed (schema)

- **Functions and triggers were missing from the fresh-install schema**, the
  third kind of object the generator had silently dropped after check
  constraints and foreign keys. A rule that no single table can enforce alone
  would have held on every upgraded deployment and on no new one.

## [0.8.36] — 2026-08-04

### Added

- **A record whose project could not be established at first write can now have
  it established later — through exactly one writer.** Such a record is
  *parked*: it saves, searches and enriches normally, and is simply never folded
  into a project's narrative. Establishing the project afterwards is a state
  transition, and routing it through a single writer is deliberate — a property
  that gates behaviour must not have a second writer, which is a defect this
  project has already shipped once.

  The transition only ever runs one way. A record that already names a project
  is refused, because overwriting an established answer is how a value changes
  meaning without anyone deciding that it should. The cost of that choice is
  that a wrong promotion cannot be undone through the supported path, so every
  promotion writes a durable ledger row recording what the value was before, on
  what basis it changed, and who asked. The Postgres metadata and the graph edge
  are written in one transaction, the graph half through the outbox, so a
  partial run leaves durable work rather than half a graph.

  The automatic caller establishes a parked fact's project from the judgements
  that cite it as evidence, and only when those judgements agree on exactly one
  project. Two answers leave the record parked: parked is visible and
  repairable, and a plausible wrong project is neither.

- **Two repair tools.** One reconciles the graph's project edge to the value
  Postgres holds — in that direction only, since Postgres is where the value was
  asserted and validated, and copying an edge back into metadata would turn a
  graph-side accident into an asserted fact. The other establishes projects for
  parked records from their citing judgements. Both report by default, write
  only when asked, and refuse outright when they cannot confirm the running
  server is new enough to apply what they produce.

### Fixed

- **A record could accumulate more than one project.** The graph writer only
  ever added an edge, never replaced one, which is correct while every target
  has no edge and wrong as soon as one does. Records therefore kept stale
  project edges alongside current ones, and "which project is this in?" could
  give two different answers depending on whether you asked the database or
  counted edges. The writer now replaces, and a repair pass collapsed the
  existing cases.

- **The fresh-install schema was missing every foreign key.** The tool that
  generates it renders tables, indexes and check constraints by inspecting a
  built database — and silently discarded foreign keys, with a comment claiming
  the schema used none while one had existed for months. So a guarantee held on
  every upgraded deployment and on no new one, which is the worst shape a schema
  difference can take, and nothing could notice because the only thing that
  reads that file is an install nobody re-inspects. Foreign keys are now
  emitted, and the result is verified by building a database from that file
  alone and comparing it against a migrated one.

- **Three maintenance scripts could not run on a correctly-installed machine.**
  They looked for credentials only in the repository root while the documented
  location is the framework directory, so they failed with an empty password
  rather than a missing one. One of them claimed in its own documentation to
  match the migration tool, which had always looked in both places.

## [0.8.35] — 2026-08-03

### Fixed

- **Migrations now run exactly once. They used to be re-run in full, every
  time.** The apply tool listed every numbered migration and executed all of
  them on each invocation, while its own documentation said it ran "all
  pending" — nothing anywhere recorded what had already been applied, so
  "pending" silently meant "all of them". Most migrations tolerate that, which
  is why it went unnoticed across twenty-two of them. But tolerance is not the
  same as being safe to repeat: one migration removes duplicate summaries on a
  key that a **later** migration changed, and re-running it against the newer
  schema deleted twelve summaries that were legitimately distinct under the key
  in force.

  The general point is not about that one file. **A migration is written
  against the schema as it stood at that moment**, so running it again later
  runs it against a schema it was never written for. Making every migration
  safe to repeat is not achievable; running each one once is.

  **The database is now its own ledger** — the record of which migrations have
  run is a table inside the database being migrated, not a file beside the
  migrations or state kept in the repository. So the answer to "how far has
  this database got?" travels with the database itself: restore a backup and
  the record comes back with it, already agreeing with the schema it describes;
  copy a deployment and the copy knows its own version; point the tool at
  another host and it reads that host's state. The tool reads that mark and
  resumes from it, and a migration and its ledger entry are committed together,
  so a half-applied migration can never be recorded as done and skipped
  thereafter.

  A database that predates this record is not guessed about in either
  direction: the tool refuses to proceed and asks for a one-time instruction to
  adopt what has already run. Guessing "already applied" would skip a genuinely
  new migration; guessing "not applied" would repeat the original failure.

  The duplicate-removal step is **additionally guarded** to do nothing once the
  newer key exists — the ledger is the real fix, but a destructive step should
  assert that its assumptions still hold rather than trust them. That guard
  proved its worth immediately: while the refusal path was being tested, a
  second route into "re-run everything" was found, and the schema came through
  intact only because the guard was there.

## [0.8.34] — 2026-08-03

### Fixed

- **The fresh-install schema was silently dropping every table-level CHECK
  constraint.** The file new deployments build from is generated from the live
  database, and the generator rebuilt each table from its columns and indexes
  alone — so a constraint added by a migration existed on every **upgraded**
  deployment and on **no new one**. That is the worst shape a schema divergence
  can take: the guarantee holds everywhere it was tested and nowhere it was not,
  and nothing in the upgrade path can notice.

  Recovered by the fix: the reservation that stops the no-project sentinel being
  registered as a real project — which is enforced in the schema precisely so no
  future code path can bypass it, and was therefore absent exactly where that
  mattered most — and **seven constraints on the relation-adjudication ledger**
  that had been missing from fresh installs since that table was introduced,
  covering its family, verdict, method, operator label, evidence support, the
  confidence range, and the rule tying its family to which columns must be set.

  The regression tests read the generated file rather than the generator's code,
  because a generator that still contains the right function but no longer calls
  it would pass a source-level check.

## [0.8.33] — 2026-08-03

### Added

- **A projects registry, so an unrecognised project is loud instead of merely
  new.** Until now a project was whatever string a client happened to send, and
  there was nothing for a value to be unknown *against* — a typo and a genuinely
  new project were the same event, and both entered the corpus in silence. The
  registry is seeded from the projects a deployment is already using, read from
  its own records rather than any hardcoded list, so it fits whatever install it
  runs on. **Descriptions are deliberately left empty**: a description is what
  the synthesis prompt reads as framing, so inventing one would put words into
  the corpus that nobody wrote — an empty description says "not yet supplied"
  where a guess would say "supplied, and wrong".

### Changed

- **A fact save without a registered project is now rejected.** The rejection
  carries which of the two things went wrong — nothing supplied, or supplied but
  unrecognised — and, for a near miss, **near-match proposals from the registry**
  so the caller can act on it instead of guessing. Matching is by name
  similarity, which needs no embedder: registration therefore cannot be taken
  down by an embedding outage, which a vector-only lookup would risk.

  **The exchange ends in one of three ways, and only these three:** pick a
  proposal, declare the value a new project and register it, or park the record
  on the sentinel. Re-sending the same unregistered name is refused however often
  it is asked. There is no retry counter on the server — the bound comes from
  those three answers all being accepted, not from per-caller state a server
  would have to keep and expire.

  ⚠ **This is a breaking protocol change** (`api_version` 3 → 4) for any client
  that saved facts without a project. Update every client together.

- **The rejection tells the model to ask the operator, not to infer.** An agent
  that guesses produces a record filed under a plausible wrong project, which is
  worse than one left unfiled: unfiled is visible and repairable, misfiled is
  neither.

- **`general_discussion` is a reserved sentinel for a record that belongs to no
  project.** It saves, searches and gets enriched like any other record, and is
  never folded into a project's narrative or counted as a project. The name
  cannot be registered as a real project — the database refuses it, so no future
  code path can claim it by accident.

- **The client derives the project from an absolute source reference** when the
  working directory is not inside any project root. Deterministic only: a
  relative reference names no location, so nothing is guessed from it.

- **Reasoning traces carry a project like any other record.** Exempting them
  would have quietly rebuilt the very population of untagged records this work
  removes, so the tool takes the project explicitly rather than defaulting it.

### Fixed

- **The schema reference shipped to clients had fallen several releases behind
  its source**, missing two tables and a column documented long ago. The
  copy-parity check now reads the ship manifest instead of a hand-written list of
  two files, so every shipped file is compared and a newly shipped one is covered
  without anyone remembering to add it.

## [0.8.32] — 2026-08-03

### Changed

- **A record with no resolvable project now folds nothing, instead of pooling
  with every other such record.** An untagged record used to fall back to a
  default key, so *every* record in the corpus that nobody had assigned to a
  project shared one bucket — and once that bucket passed the density
  threshold it folded, fusing unrelated material into a single narrative on the
  strength of a property none of them had. An absence is not a subject: two
  records that each fail to name a project have nothing in common. They are now
  skipped rather than grouped, and the daemon's partitioner and the telemetry
  gauge call one predicate so they cannot disagree about which records those
  are. On the development corpus this affects 129 records and freezes 12
  existing summaries built on the old bucket — see *Known limitation*.

- **A project node is created only from a project.** The node and its edge are
  written from the record's resolved project, never from a section of one and
  never through a fallback chain, so the set of projects in the graph stays a
  set of projects.

### Added

- **A backfill for the project edge on records written before it existed**, run
  as a prerequisite of this release rather than a follow-up: nothing can be
  gated on an axis that two thirds of the corpus does not carry. It **enqueues
  repair work through the same outbox every other write uses** — it never writes
  the graph directly — so a partial run leaves durable work rather than half a
  graph. Dry-run by default, idempotent, and it leaves records with no
  resolvable project alone rather than inventing one for them.

  The repair is deliberately **narrow**: replaying an ordinary record write
  would also re-run that record's subject links and resurrect every enrichment
  edge a later sweep deliberately removed. It matches the existing record and
  never creates one, and its queue row is deleted on success so a repair is
  never mistaken for pending work.

  It **refuses to run against a server too old to understand it**, and fails
  closed when it cannot determine the server's version. An older server would
  treat the repair as an ordinary record write and blank the stored content of
  every record it touched — the guard makes that ordering error unarmable
  rather than merely documented.

### Known limitation

Twelve summaries synthesised from the old shared bucket remain active and
searchable but will never be refreshed, because the key they were built on no
longer forms. Their content is not wrong — it was synthesised from real
records — and retiring them now would destroy narratives for records that are
about to be repaired. Once those records carry their real project they will
fold under it, and the stale pair should then be retired; that belongs with the
repair release, not here.

## [0.8.31] — 2026-08-03

### Changed

- **One project resolution, shared by every reader.** Which project a record
  belongs to was worked out in eight places across five files. Three agreed;
  two also fell back to the record's `domain`, and one further to its `scope`.
  So the same record could answer "which project?" differently depending on
  which component asked — and because a judgement carries its project inside
  its decision payload rather than at the top level, **219 of 261 decisions
  read as untagged while carrying a project all along**. The resolution now
  lives in one place and every reader imports it. `domain` leaves the chain: a
  domain is a **section of** a project, and a section cannot stand in for the
  whole it belongs to. `scope` leaves it too — scope is access control, so
  resolving through it keys a record by who may *see* it rather than what it is
  *about*, which on any deployment that uses scopes partitions summaries along
  permission lines. The one deliberate exception is the spelling-normalisation
  tool, which must find a record whose old project name is shadowed by a newer
  one and so matches **either** field rather than resolving between them.

- **The decision backlog gauge now runs the gate it claims to measure.**
  It counted every decision awaiting consolidation and grouped them by project
  — no shared subject, no requirement that a cluster span two projects, no
  requirement that any decision had an outcome recorded against it. Those are
  the actual conditions the consolidation daemon folds on, and none of them can
  be expressed as a grouping of stored values, so the gauge reported a backlog
  the daemon could not act on. Re-sourcing its project values would only have
  made a meaningless number better-sourced, so the count is now the daemon's
  own query with a count in place of its result rows: one definition, two
  projections, unable to drift. **This moves reported numbers without changing
  any fold behaviour** — on the development corpus the decision backlog reads 0
  where it read 2, and the funnel behind it is 108 candidate clusters → 3 that
  span two projects → 0 with an outcome recorded. What blocks these folds is
  decisions still owing a retrospective, not density.

- **The reported decision threshold tracks the real gate** instead of a
  hardcoded copy that sat beside it, so a deployment that tunes the
  consolidation threshold now sees the tuned value rather than a stale twin.

- **The enrichment pass is told which project a record belongs to.** Its
  capture manifest read only the top-level field, so every decision reached the
  enrichment prompt with no project at all — the model was asked to enrich a
  record while the record's project was withheld from it.

## [0.8.30] — 2026-08-03

### Changed

- **The enrichment pass now works in concepts, not in spellings.** The alias
  layer already groups every surface form of one concept — `LM Studio`,
  `LMStudio`, `LM_Studio`, `lm_studio` — and both the folding stage and search
  group on that verdict. The enrichment pass was the one consumer that did not:
  it resolved on the raw name, so its prompt offered four separate "known nodes"
  for one thing, the model proposed several of them, and the re-check correctly
  confirmed each — four true links to one concept, and no confidence floor could
  ever reach them, because the same question was simply being asked four times.
  A proposal now **matches on any known spelling and is written to one canonical
  node**: the form the most first-write records actually use, ties broken
  alphabetically, so the choice is stable and moves only when people write. The
  novelty check, the recall budget and the sub-typing pass all compare concepts
  too — a record already linked under one spelling no longer acquires a second
  edge under another, and a record's candidate budget buys distinct concepts
  rather than several ways of writing one. Measured on a live graph: 1015
  accepted spellings resolve to 814 concepts across 106 collision groups, every
  one of which the alias layer had already grouped.

- **A retracted claim no longer keeps its vocabulary eligible for new links.**
  An entity became linkable once some record named it at first write, and a
  *superseded* record still counted — reasoned at the time as "supersession
  retracts a claim, not the vocabulary it was filed under, and the successor
  almost always reuses the same concepts". That second clause undid the first: a
  successor that reuses the concept **is** a live first-write namer, so the
  entity qualifies through the successor and never needed the exemption. What the
  exemption actually protected was the opposite case — names a person filed and
  then retracted, with no successor reusing them. On the live graph 11 of 1026
  eligible entities were held up by a superseded namer alone, several of them
  parse artefacts, two already accreting machine links. Eligibility now requires
  a **live** first write. Nothing is deleted and existing links are untouched;
  the retired names simply stop being reachable for new ones, and no record
  anywhere depended on one for a topic.

## [0.8.29] — 2026-08-03

### Changed

- **A proposed link now has to survive its own re-check before it is written.**
  The enrichment pass proposes a connection, then re-reads the record to confirm
  it. That verdict used to govern only whether a later synthesis stage could
  *use* the edge — the edge itself was written regardless. Measured on a worked
  case: a record whose every proposal was denied by both re-checks still gained
  24 links, because the withholding rule applied only to records with no cited
  source. **The better-evidenced a record was, the looser its gate.** The
  confidence now gates the write itself, on one rule that no longer varies by
  record kind: a record citing a real source (code, a test, an external
  document) may link on a majority re-check, while an uncited or conversational
  one needs unanimity. The record's kind still moves the score; it no longer
  moves the gate.

- **Consumption threshold raised to match the write floor.** What is trusted
  enough to enter the graph is trusted enough to be folded into a summary; two
  different numbers for those two questions is what let the gap fill with links
  nothing would ever read.

### Fixed

- **Verification now fails closed.** When every re-check call failed, the vote
  arithmetic divided one vote by one attempt and handed the proposal the
  *highest possible* confidence — the score peaked precisely because nothing had
  checked it. Unverified is not unanimous. No successful re-check now means no
  edge, in every relationship family. (No occurrence of this is present in two
  months of retained logs; it was a latent hole, and a gate that depends on the
  score made it load-bearing.)

- **A judgement's copy of its evidence's topics is stamped as a copy.** It used
  to be written unmarked, which is exactly the signature first write leaves when
  the *operator* names a concept — so a copy was indistinguishable from a
  naming, and machine-added names could re-qualify themselves as valid link
  targets through it. The copy now records that it is one, and carries the
  standing of what it copied: from an operator naming it is operator-grade, from
  a machine link it carries that link's score and is gated exactly as the
  original was. Applied to new writes only — the unmarked edges already in the
  graph mix three different writers, and for older records they cannot be told
  apart after the fact.

### Note

- Record→record proposals are deliberately exempt from the write floor. They are
  born capped *below* their own usability threshold so that human adjudication,
  never the proposer, promotes them; a floor above that cap would make them
  unwritable at birth and close that path silently.

---

## [0.8.28] — 2026-07-31

### Fixed

- **The rule shipped one release ago was leaking, and the leak ran backwards
  through the graph.** The enrichment pass may only link to a concept that first
  write named, and that was tested by looking for a mention edge carrying no
  machine stamp. Two different writers leave that mark, and only one of them is a
  person naming something: a fact's first write, which materialises the operator's
  list — and the inheritance walk that gives a decision or retrospective its
  topics, which copies whatever its facts already carry, **machine-added names
  included, without their stamp**.

  So there was a cycle. The pass adds a name to a fact, correctly marked as its
  own and correctly refused. A decision resting on that fact then inherits the
  name unmarked. The name now reads as one a person chose, and the pass may link
  it to anything, anywhere. Enrichment was laundering its own output back into the
  set it is supposed to be constrained by.

  The test now requires the naming record to be a **fact**. Measured on a live
  graph: 2127 concept nodes, 1023 named by a fact, and **432 that qualified only
  through a judgement's unmarked edge** — 94 of them traceable to the enrichment
  pass. On the worked case, 20 of the 31 machine-added topics stop qualifying.
  The accept set drops from 1455 concepts to 1023.

  The remaining 338 are the older second vocabulary source: decisions used to name
  their own concepts at first write, which is the very faucet the inheritance rule
  closed. Those names were never vetted on a fact either, so they fall outside on
  the same reasoning rather than by accident.

- **A claim in the previous release's own documentation was false and is
  corrected.** It stated that the pass could never re-qualify a name it had
  introduced, because everything it writes carries its stamp. That reasoning
  skipped the inheritance step, which strips the stamp.

## [0.8.27] — 2026-07-31

### Changed

- **The enrichment pass connects; it does not reinvent.** It may now only link a
  record to a concept that *first write* named — an entity carrying a mention
  with no machine stamp, from a real record. Everything it writes carries its own
  stamp, so it can never re-qualify a name it introduced itself: the gate cannot
  bootstrap on its own output.

  This targets relations, not vocabulary. Creating entities was already closed;
  what was still open was the enrichment pass building links *into* names only it
  had ever used, which then read as topics a person had chosen. Measured on a
  live graph before the change: of 2584 concept nodes, 1449 had been named by a
  person at capture time, 677 only by the enrichment pass — and those 677 had
  accumulated 897 machine links between them.

  Stated plainly, because the number invites over-reading: this does **not**
  catch a sentence-shaped name that *capture itself* admitted. On the worked
  case — a record saved with three deliberate concepts that acquired thirty-one
  more — every added name is first-write-named somewhere and survives the gate.
  That is a capture-surface problem and is not addressed here.

- **Entity creation is no longer configurable.** The setting that let a
  deployment re-enable machine-minted entities is gone, along with the branch it
  guarded and the prompt sentence that tracked it. An enrichment pass that coins
  vocabulary produces names no one chose, and retrieval rests on join keys a
  person is accountable for — so this is a property of the framework rather than
  a deployment posture. The prompt now states the one behaviour there is.

- **A decision's alternatives, conditions and insights may only point at
  concepts.** That branch never passed through relationship resolution, so
  nothing stopped the enrichment pass asserting "considered" against the person
  who made the decision. The door was open and had not been walked through; it is
  closed now.

### Observability

- The accept set reports what it withheld, per cycle, so the rule is falsifiable
  in production rather than merely asserted.
- The link-gate journal line was reworded: a refused name is now either absent
  from the graph *or* deliberately withheld, and reading the count as a pure
  creation rate would over-report it.

## [0.8.26] — 2026-07-31

### Changed

- **Decisions and retrospectives no longer name their own topics — they inherit
  them from the evidence they rest on.** A fact is the only record that can
  introduce a concept into the graph. A judgement's topics are now derived by
  walking its grounding edges to the facts beneath them, so the same concept can
  never arrive twice under two spellings: once vetted on a fact, once free-typed
  beside a decision.

  The walk is three tiers, first non-empty winning: grounding the operator
  asserted, then grounding the system defaulted from `fact_kind`, then — for a
  record citing no evidence of its own — the facts of the record across the
  `HAD_OUTCOME` edge. That last tier is what lets a decision which grounds
  nothing still reach consolidation through the retrospective that judged it.

  `entities` on a decision or retrospective is still accepted for older callers
  and is ignored by the graph. It remains required on facts.

### Fixed

- **Four of the six grounding roles donated no topics at all.** Inheritance
  matched `GROUNDED_IN` alone, but a grounding role is written as one of five
  relationships — `considered`, `rejected`, `under_conditions` and `informed_by`
  each produce their own. The bare-pg_id path made this routine rather than
  exotic: a fact with no `source_ref` derives `fact_kind = discussion`, whose
  default role is `INFORMED_BY`, so a decision citing its evidence in the exact
  form the documentation recommends inherited nothing and never reached
  consolidation. The relation set is now derived from the role map itself, so a
  role cannot be added without every traversal that reads grounding seeing it.

- **Grounding on an earlier decision or retrospective reached no topics.**
  Citing a prior judgement is first-class lineage, but the walk required a fact
  as the immediate target. It now passes through a cited judgement to *its*
  facts — one hop, terminating on a fact — so provenance chains carry topics
  without ever copying the labels a judgement happens to hold.

- **A retrospective that cited nothing could blank the tier for a decision whose
  older retrospective did cite something.** The newest verdict was selected
  before checking it reached any facts. Selection now happens after the topic
  match, so the newest retrospective *with* evidence wins; a retrospective
  carrying no date sorts last rather than first.

- **Retracted facts kept acting as cluster keys.** Superseded facts are now
  excluded from inheritance. Superseded *judgements* are deliberately not — a
  decision overturned by a reversal is still what its successor is about, and
  filtering there would blank the reversing verdict's own topics.

- **Decisions and retrospectives could be superseded directly, corrupting the
  graph.** Supersession is the fact lifecycle: a fact is a claim about the world
  and is retracted when the world changes, whereas a judgement is a dated act and
  the record that it turned out wrong is a *retrospective*. Both ingress paths now
  refuse a judgement target. Overturning a decision goes through a retrospective
  rated `reversed`, which marks it superseded as the consequence of a verdict that
  stays in the graph for a successor to ground on; revising a retrospective means
  saving a new one, since the latest live verdict is the one that counts.

  The supersession mirror also matched its target as `MERGE (old:Fact {pg_id})`,
  which matches on label and property together — so a judgement's id minted a
  second, phantom `:Fact` carrying the supersession while the real node stayed
  unmarked. It now marks the real node under any spine label and creates a
  placeholder only when nothing carries that id.

- **A non-text `decided_by` was silently destroyed.** A JSON client sending a
  list passed the truthiness check at ingress and was then overwritten by the
  attested principal, which can only preserve a string claim. Decision fields are
  now required to be non-empty strings, so the wording is refused while the caller
  still holds it rather than lost without trace.

- **The client surface contradicted the new rule.** Both CLI subcommands still
  advertised `--entities` as the field that links topics, the usage block omitted
  `--grounded-in`, and every decision saved as documented tripped a level-1
  `no_entities` warning. `--entities` is now marked deprecated and ignored,
  `--grounded-in` is documented as the load-bearing field, and the warning follows
  the record type — judgements warn on absent *grounding*.

### Known issue

- REM's novelty gate still treats caller-supplied `entities` as already-captured
  `MENTIONS` edges, a claim first write no longer makes. A decision saved with
  `entities` and no `grounded_in` therefore gets no edge from either side. Tracked
  in issue #180.

---

## [0.8.25] — 2026-07-30

### Fixed

- **A completed Tier-3 narrative could be discarded because the embedding call
  timed out.** The consolidation daemon embedded with a hardcoded 20-second
  timeout, no retry, and no clamp on input size — none of the guards the save
  path already had, on the code path that handles the system's *largest* texts
  and reaches the embedder only after minutes of generation.

  Embedding cost is superlinear in input length. Measured on the reference rig
  (BGE-M3 335M Q8_0, llama.cpp, CPU): throughput falls from 438 tok/s at 236
  tokens to 148 tok/s at 7 414, fitting `wall = 1.92e-3·n + 6.48e-7·n²` to
  within 0.52 s across the range — roughly 59 s at the model's 8 192-token
  context. **The 20-second constant therefore covered only about 52% of the
  embedder's own context window**, so a fold could synthesise a summary it was
  structurally unable to vectorise, and lose the entire generation. The failure
  was also attributed to nothing: it is neither a preservation nor a truncation
  failure, so it was invisible to both telemetry and the dead-letter cap.

  **The embedder's context is now the invariant the timeout is derived from.**
  BGE-M3 refuses an oversized input outright rather than truncating, so every
  caller clamps what it sends; because the input is clamped, the longest
  embedding call the framework can make is a fixed known quantity, and the
  timeout is computed from it in code: `tokens / EMBED_MIN_TOK_S ×
  EMBED_SAFETY_FACTOR`, floored for small inputs. At the shipped defaults a
  full-context call gets 123 s against a measured true cost of ~59 s, and a
  short save still sits on the 20 s floor.

  Both embedding paths now share one derivation, so the save path and the fold
  path cannot drift apart — they call one embedder with one context limit. This
  also raised the coordinator's own ceiling: its shared 30-second client default
  did not cover the maximally-sized input its own clamp allows (~36 s).

  New env knobs, all documented in `.env.example`: `EMBED_MAX_CONTEXT_TOKENS`,
  `EMBED_CHARS_PER_TOKEN`, `EMBED_MIN_TOK_S`, `EMBED_SAFETY_FACTOR`,
  `EMBED_TIMEOUT_FLOOR_S`. `EMBED_MAX_CHARS` still overrides directly but now
  *defaults* to `EMBED_MAX_CONTEXT_TOKENS × EMBED_CHARS_PER_TOKEN` (24 576,
  previously a flat 24 000) rather than being a magic number.

  **LLM timings are deliberately untouched** — `adaptive_ceiling` and
  `LLM_MIN_TOK_S` behave exactly as before, guarded by a test.

- **`Embedding error:` logged nothing after the colon.** The handler printed
  `str(e)`, which is empty for an httpx timeout, so an operator could not tell a
  timeout from a refusal from a 500. It now names the exception class, the
  ceiling that was applied, and the input size.

---

## [0.8.24] — 2026-07-30

### Fixed

- **The preservation gate's paraphrase slack rounded away to nothing for the
  cluster sizes that actually occur.** Plain-fact anchors are meant to tolerate a
  little loss to legitimate paraphrase, expressed as a 90% coverage ratio. But
  slack is spent as a whole number of dropped anchors, and cluster sizes are small
  integers, so `floor(size * 0.10)` is **zero for every cluster below ten records**.
  The density threshold makes five-to-nine the ordinary band, so the advertised
  tolerance never reached the common case — and the ratio also stepped
  discontinuously across neighbouring sizes, gating a nine-record cluster strictly
  all-or-nothing while its ten-record neighbour got one free drop. The budget is now
  a count with an explicit floor (`NREM_PRESERVATION_SLACK_MIN_UNITS`, default 5):
  clusters at or above the floor get at least one droppable soft anchor, smaller
  ones stay absolute, and the budget never shrinks as a cluster grows.

  **The hard-required rule for decision and retrospective anchors is untouched** —
  the slack floor can never rescue one, and is covered by a test that says so.
  Note this corrects the *parameter*, not fold reliability: folds observed failing
  in practice drop more anchors than any slack setting would forgive, and each
  corrective retry drops a *different* subset rather than converging. That is an
  anchor-design problem, tracked separately.

---

## [0.8.23] — 2026-07-30

### Fixed

- **Tier-3 synthesis was bounded below the floor it had to clear, so the busiest
  clusters could not fold at all.** Both NREM fold prompts are cumulative: each is
  handed the previous summary (or insight) and told to expand it, so a successful
  fold must re-emit that entire narrative before adding a single new record. The
  previous narrative's own length is therefore a hard floor under the output bound —
  and it rises every time the fold succeeds. The shipped 2048 sat at **0.62x** that
  floor for this framework's own busiest cluster, whose existing summary was 3315
  tokens. Below the floor the fold cannot succeed by any path, and the two recorded
  failure modes are one cause wearing two hats: obey the bound and content must be
  dropped, which fails the *preservation gate*; obey the gate and the bound is
  overrun, which fails as *truncation*. After `NREM_FOLD_FAIL_CAP` of either, the
  dead-letter cap removes the cluster from Tier 3 entirely. Because the floor is the
  existing narrative, the domains with the most accumulated history cross it first —
  the failure lands precisely on the clusters that matter most, and it presents as a
  consolidation stall rather than as a misconfiguration. Both bounds now default to
  8192; the widened truncation retry follows at 16384.

- **The per-call timeout was blind to the output bound, so raising that bound traded
  one failure for a worse one.** `adaptive_ceiling` scaled with prompt size and work
  units — both *input* terms — while decode time is driven by `max_tokens`. A widened
  16384-token retry needs roughly 1638s at the shipped throughput floor but received
  the 600s default, so the long generation the retry exists to permit was killed by
  its own timeout. That is strictly worse than truncating: a timeout raises a generic
  exception rather than setting the truncation flag, so it is never counted in
  `truncation_failures` and the capacity failure leaves no trace in telemetry. The
  ceiling now takes a fourth term, `max_tokens / LLM_MIN_TOK_S`, and both NREM call
  sites size it on the **widest** bound they may retry at rather than the first one
  they try.

### Added

- **`LLM_MIN_TOK_S`** (default `10`) — the slowest generation rate, in tokens per
  second, that the ceiling will sit through. This is the one constant that is purely
  a property of the operator's hardware, so it is an env knob and is documented as
  the value to expect to change. It is set deliberately *below* observed throughput
  rather than at it, because a ceiling sized on the average kills every
  slower-than-average run; the reference rig measured min 11.29 / mean 13.93 / max
  15.10 tok/s over 16 folds. Keep `max_tokens / LLM_MIN_TOK_S` under
  `NREM_FORCED_SLOT_WAIT` or a long fold outlasts REM's willingness to yield the
  shared LLM slot.

- **`LLM_CEILING_FLOOR` is now documented in `.env.example`.** It governed every
  dream LLM call's timeout and had never been published as a tunable.

### Changed

- `adaptive_ceiling(prompt_chars, units=0, max_tokens=0)` takes an optional third
  argument. The parameter is additive and defaults to the term being inert, so every
  pre-existing call site — REM's three and `relation_sweep`'s two — keeps its exact
  previous ceiling. A regression test asserts that equivalence directly.

## [0.8.22] — 2026-07-30

### Fixed

- **The shipped system prompt sent the model to an unauthorized path.** Its search
  hierarchy listed a direct-Bolt Neo4j MCP as the fallback when graph depth was
  insufficient — the exact class of access the README forbids and that was removed
  from the MCP client itself in 0.8.0. A database MCP connects past the gateway, and
  the gateway is what applies read authorization: it filters every read on
  `visibility` (`global`, the caller's own `private`, rows matching its `scope`),
  while a raw SQL or Bolt connection filters on nothing and returns every private
  record any agent ever saved. The escalation step is now the authorized
  `graph_query` tool, and the prohibition is stated for **both** stores — the SQL one
  named explicitly, since a generic query tool looks harmless beside a graph driver
  and reaches the same rows with the same absence of a predicate.

- **The README's MCP config example produced a client that could not authenticate.**
  The `rag-orchestrator` entry carried no `env` block at all, so it had neither
  `AGENT_TOKEN` nor `COORDINATOR_URL` — while the surrounding prose told the reader
  to replace "all `YOUR_*` placeholders", of which the block contained only a Tavily
  key. Every memory route has required a bearer token since 0.3.5, so anyone
  following that section built a client that came up and then failed every call with
  a 401. Broken on arrival rather than merely out of date. The block now carries both
  values, with the token's three valid locations spelled out and the one that is a
  trap called out: on the gateway host the client sits beside the *framework* env,
  which it refuses to load.

- **Five of thirteen MCP tools were undocumented in the system prompt**, so a model
  driven by it had no way to know it could trace a record's lineage, run an
  authorized graph query, archive a reasoning trace, or take part in relation
  calibration. The calibration pair matters most: machine-asserted edges stay
  invisible to synthesis until a family has roughly twenty operator labels, so an
  undocumented tool meant an inert half of the graph with nothing indicating why.

### Changed

- **The system prompt now states the rules that decide what gets written**, none of
  which it previously carried: that a record id is unique only within its table, so
  a bare integer taken off a summary result resolves against the wrong one; that
  decisions and retrospectives require asking the operator for grounding, roles,
  alternatives and confidence before saving; that `rating` is a closed set of outcome
  states rather than a grade; and that the token, not any client-supplied field, is
  what identifies who saved a record.

### Added

- **Guards tying the docs to the surface they describe.** The system prompt must name
  every tool the MCP server registers — derived from the source, so adding a tool
  without documenting it fails. The search hierarchy must not name a database MCP for
  either store, the prohibition must name both, and the shipped `mcp.json` must not
  itself register one. The README's config example must carry `AGENT_TOKEN`.

## [0.8.21] — 2026-07-30

### Fixed

- **The MCP client could load the framework's own env, inheriting every other
  agent's credentials.** It loaded `.env` from the directory it is installed in,
  which is the right shape — a per-install file is what lets a second MCP host hold
  its own token — but this script ships at the repo root, and that is exactly where a
  pre-0.6 install keeps the **framework** env: `AGENT_TOKENS` (the entire registry),
  `PG_PASSWORD` and `NEO4J_PASSWORD`. A client that reads it holds every agent's
  token, which defeats the purpose of per-agent tokens being separately identifiable
  and separately revocable.

  It still loads the file beside itself, but now refuses one carrying server-only
  keys and says what to do instead: give the client its own directory and `.env`
  (only `AGENT_TOKEN`, optionally `COORDINATOR_URL` / `AGENT_ID`), point the new
  `VECTOR_SKILL_ENV` at one, or inject the token through the MCP host's own env
  block. `AGENT_TOKEN` is deliberately not mistaken for `AGENT_TOKENS`, and
  commented keys do not trigger the refusal, so a `.env` copied from `.env.example`
  still loads.

  Worth stating plainly, because it shaped the fix: **client identity comes from the
  token, server-side.** The gateway overwrites a record's `source` with the
  authenticated agent, so a client cannot assert who it is. `AGENT_ID` is only a
  local label — but it had two different defaults, one at module level and another at
  three call sites, so a single process labelled itself inconsistently depending on
  which tool ran. It is read in one place now.

- **Six MCP tools handled a rejected token without recording it.** A helper already
  existed that both logs the auth failure and returns a uniform message, but six
  tools inlined their own copy of the text and skipped the logging — and those six
  were all the **write** tools, so write-path auth failures never reached the audit
  log at all. Three variants of the message had drifted apart, and the guidance in
  five of them was already stale. Every one of the twelve `401` paths now uses the
  helper, called with the calling tool's name rather than a constant, so the log says
  which call was rejected and the token-source guidance lives in exactly one place.

### Removed

- `import asyncio` from the MCP server — unused. Verified by reference analysis
  rather than inspection: it was the only genuinely dead name in the file, since the
  tool functions that look unreferenced are registered by decorator.

## [0.8.20] — 2026-07-30

### Fixed

- **A client self-update skipped everything when only `SKILL.md` had changed.**
  `update_skill.sh` compared the installed `memory_bridge.py`'s `VERSION` against the
  remote one and, on a match, printed *"Already up to date. Nothing to do."* and
  exited before fetching a single file. But that version anchors the *client script*,
  not the package: a release that touched only `SKILL.md` — the elicitation surface,
  which decides what an operator is asked for before a save — left every remote client
  reporting itself current while serving stale prompts indefinitely. Nothing enforced
  "if `SKILL.md` changed, `VERSION` must bump"; it was a human habit, and one
  docs-only merge would have broken it silently. This is the same class as the sync
  short-circuit fixed in 0.8.19, on the remote path where nobody would notice.

  The decision is now made on **content, per file**, at apply time: every manifest
  file is fetched (a handful of small files — cheaper than being wrong) and only files
  that actually differ are replaced. Versions are still read, for the message. Each
  outcome reports distinctly — `REFRESHED` never reads the same as `already current` —
  so the next drift is visible rather than hidden behind uniform success output.

- **`AGENTS.md` Phase 8 installed two of the six files the skill ships, breaking its
  own later phases.** It said to install `SKILL.md` and `memory_bridge.py`. The
  package manifest also ships `CONSTITUTION_SNIPPET.md`, `.env.example`,
  `scripts/update_skill.sh` and `Documentation/schema.md` — and Phase 8b copies its
  block from `CONSTITUTION_SNIPPET.md` *in the skill directory*, while Phase 8c and
  every later update run `update_skill.sh` *from there*. An agent following Phase 8
  literally produced an install that could not perform the phases immediately after
  it. Phase 8 now names the manifest as the authority, directs the agent to let the
  tooling read it, and states the symlink-versus-copy rule explicitly: the script is
  symlinked, `SKILL.md` is copied, and a symlinked `SKILL.md` opts that install out of
  automatic refresh.

- **The consolidation triage guide sent the operating agent to the wrong endpoint.**
  `AGENTS.md` described the per-type fields — `eligible_clusters`, `runs_24h`,
  `deferred_24h`, `idle_24h`, `last_deferred_reason` — under a section that opens with
  `curl /health`. Those live on `GET /memory/telemetry` (what the client's `status`
  reads); `/health` carries only the summary (`stalled`, `stalled_types`,
  `last_success_age_seconds`, `last_success_cycle_type`). Every field name was
  correct, so the error was invisible until an agent actually looked for a per-type
  value and found nothing — at precisely the step the guide calls the actionable one.
  The two halves are now split by endpoint, and the stated triage order says where to
  switch.

- **The enrichment prompt could contradict the entity gate it describes.** The rule
  telling the model what happens to an unrecognised name was written as a literal
  "DROPPED, not created" — true only because creation is off by default. With
  `REM_MAY_MINT_ENTITIES=1` the prompt asserted the opposite of what the code would
  do, which is exactly the defect fixed in 0.8.16/0.8.17, where the prompt had gone
  on promising that unknown names "will become generic Entity nodes" long after they
  stopped doing so. The rule is now derived from the flag rather than typed
  separately, so the two cannot diverge again.

### Changed

- **The MCP surface is documented at the parity it actually has.** The skill
  documented six MCP tools; thirteen exist. `graph_query`, `record_lineage`,
  `memory_telemetry`, `check_memory_health`, `review_edges`, `label_edges` and
  `archive_reasoning_trace` were all reachable but unmentioned, so an MCP client had
  no way to know it could read telemetry, trace a record's lineage, or take part in
  relation calibration at all. The code was ahead of its documentation, not behind.

### Added

- **Guards for the whole client-distribution surface.** The two tracked
  `update_skill.sh` copies must be byte-identical; version equality must not
  short-circuit the update; the apply step must compare content per file; refresh and
  no-op must report differently; `AGENTS.md` must mention every file the manifest
  ships, so Phase 8 cannot silently fall behind the package again; and the prompt's
  mint rule must track the flag in both settings. The load-bearing guards were
  mutation-checked — restoring the early exit, and removing the per-file comparison,
  each fail their own test.

## [0.8.19] — 2026-07-30

### Fixed

- **`sync_skills.sh` silently stopped updating `SKILL.md` on every install whose
  client script was symlinked.** The per-agent loop short-circuited on "this install
  is repo-linked, already current" when it found `memory_bridge.py` to be a symlink,
  and skipped the rest of the work for that agent. But `memory_bridge.py` is the
  *only* file that is ever symlinked — `SKILL.md` is **copied**. So on every install
  configured the recommended way, `SKILL.md` was written once at install time and
  never refreshed again, while sync reported success on every run.

  This is the worst file to rot silently. `SKILL.md` **is** the elicitation surface:
  it carries the prompts that decide which fields an operator is asked for before a
  save. A stale copy asks for the wrong fields, and the capture-surface review that
  is a release gate reads the file **in the repo**, not the one agents actually have
  — so the gate could pass on every release while the deployed prompts drifted
  arbitrarily far behind. Measured on the machine where this was found, three of four
  agent installs were serving a `SKILL.md` many versions old.

  `SKILL.md` is now refreshed **before** the symlink check, which is narrowed to what
  it can legitimately claim: the *scripts* are auto-current. A symlinked `SKILL.md`
  (an unusual but valid layout) is skipped rather than written through, and a refresh
  now prints distinctly from a no-op, so the next silent drift is visible.

### Changed

- **The Why-To loop example no longer promises a shortcut that already exists.** It
  was labelled as raw Cypher pending a future named shortcut; `why-to-check` has
  shipped for some time and is documented directly above it, so the example now
  points at the shortcut and presents itself as the underlying form. The query body
  was already correct — `rating` and the notes live on the `Retrospective` node, not
  on the `HAD_OUTCOME` edge, which carries only `date`.

### Added

- **Guards so this class of drift fails loudly.** The two tracked `SKILL.md` copies
  must be byte-identical, mirroring the invariant the client script already had; and
  the ordering the fix depends on — the copy preceding the short-circuit — is pinned
  directly, along with the symlink guard and the distinct refresh reporting. The
  ordering guard was mutation-checked: restoring the original ordering fails it.

## [0.8.18] — 2026-07-30

### Added

- **Retrospectives are measured on their own terms.** The spine-coverage telemetry
  reported completeness for two record types, `decisions` and `facts` — and `facts`
  meant "everything that is not a decision", so every retrospective was counted
  inside it. A retrospective's required fields are not a fact's: it reports an
  outcome state (`rating`), names the decision it judges (`target_pg_id`), and cites
  the records that measured that outcome (`grounded_in`). None of those were
  measured, so retrospective first-write quality was invisible, and a project whose
  standing rule is measure-first cannot improve what it does not measure.

  `telemetry.spine` now carries a `retrospectives` block reporting `total`,
  `rating_pct`, `target_pg_id_pct`, `grounded_in_pct` and `elicited_pct`. The data
  was already being captured — the two fields the block projects were sitting in
  `emergent_unprojected_fields`, which is the list of keys stored but never
  measured — so this is a read-side projection with no schema change, no
  capture-surface change, and no API version bump.

  On the live install this immediately surfaced what the bundling hid: `rating` and
  `target_pg_id` are set on every retrospective (100% each, since every write path
  sets them — read those as a regression alarm rather than a trend), while
  `grounded_in` sits at **17.4%**. Most retrospectives assert an outcome without
  citing what measured it, which is exactly the gap the metric exists to expose.

### Changed

- **⚠ `spine.facts` now means facts — its total will DROP for consumers.** Excluding
  retrospectives (and decisions, as before) is required for the blocks to be
  coherent: leaving the old predicate while adding a retrospectives block would
  count 839 records as 994, since every retrospective would appear in two totals.
  Dashboards rendering `spine.facts.total` will see it fall by the retrospective
  count. The response *shape* is unchanged and no existing field was renamed or
  removed, so this needs no API version bump — but it is a semantic change to a
  number consumers already display, and it is deliberate.

  It also corrects a figure that was understating fact quality: `source_ref_pct`
  reads **100%** over true facts, against **78%** when retrospectives — which
  mostly lack `source_ref` — were diluting the denominator. The bundled number was
  not merely coarse, it was wrong about facts.

- **`rating` and `target_pg_id` no longer appear as promotion candidates.**
  `emergent_unprojected_fields` lists metadata keys captured but not projected;
  now that these two are measured, continuing to list them would advertise as an
  unmet opportunity the very metric that just landed.

## [0.8.17] — 2026-07-30

### Fixed

- **Enrichment was dropping mentions of entities that exist, because one capped
  list did two different jobs.** The enrichment prompt lists known entity names so
  the model matches them exactly instead of coining near-duplicates, and the same
  list is what the link gate resolves proposals against — the names *shown* and the
  names *accepted* were a single fetch ordered by name, capped by `ENTITY_SET_LIMIT`
  (default 1500). Once a graph passes that cap, the tail of the alphabet falls out of
  both halves at once: an entity is never offered to the model, and if the model
  names it anyway from the record's own text, the gate treats it as unknown and drops
  the edge. So facts stopped accumulating on the entities they were about, and those
  entities stopped moving toward the density threshold a thematic summary needs. The
  truncation was logged, but as a prompt-size warning — nothing said that acceptance
  had narrowed too.

  Scale of the loss, stated separately from the default because the two differ. The
  install where this was found runs `ENTITY_SET_LIMIT=2000` against 2599 distinct
  named nodes, so **~609 names (≈23%) were invisible** — the observed `grounding_n`
  topped out at 1996 and the fetch returned exactly its 2000-row limit, which is
  what raised the truncation warnings. On the shipped default of 1500 the same graph
  would hide ~1099 names (≈42%). Both are the same defect; only the magnitude scales
  with the cap.

  The two sets are now bounded by what each is for. The accept set is the whole
  registry, under a high safety valve (`ENTITY_REGISTRY_LIMIT`) that means "prune
  the graph" rather than "tune this". The shown set is the `ENTITY_PROMPT_K`
  entities nearest the record's own text, ranked by embedding cosine — relevance
  instead of alphabet, so the prompt gets *smaller* as the graph grows while
  covering the entities a record is actually about. Because the gate now accepts
  names the prompt never showed, a miss in ranking costs prompt relevance and no
  longer costs a dropped link.

- **Ranked candidates are filtered against the live graph.** The entity-embedding
  store is insert-only and outlives the nodes it describes; measured on a live
  install it held 4396 names against ~2600 existing ones, and more than half of a
  top-80 recall were names the graph no longer has. Offering those invites a
  proposal the link gate must then reject, so they are discarded before the prompt
  is built. The gap is not hypothetical drift: a single entity-hygiene pass had
  removed 1,840 nodes whose embedding rows all remained, which accounts for nearly
  the whole discrepancy.

### Changed

- **Semantic recall degrades, never fails.** If the embedder is unreachable or the
  embedding store is empty, grounding falls back to the previous alphabetical slice
  (`ENTITY_SET_LIMIT`, unchanged in meaning and default) rather than to an empty
  list — an empty shown set would leave the model nothing to match and turn every
  name it produces into a dropped edge, which is the worst outcome precisely when
  retrieval is already degraded.

- **Batched enrichment merges its members' candidates round-robin.** One shared
  prompt covers several records, so each contributes its nearest entities in turn
  under the shared budget; concatenating would spend it on the first record and
  leave the last ungrounded.

- **Grounding telemetry now separates what was offered from what can be accepted,
  and names the number that matters.** Each record reports the accept-set size, the
  shown-set size, and whether the shown set came from semantic recall or the
  fallback. The count of referenced-but-unrecognised names is reported as
  `unresolved` (the previous key is kept for continuity with metrics already on
  disk): since the link gate stopped creating nodes, that number is no longer
  entities coined, it is **links lost** — a record mentioning a real entity whose
  edge was never written. The recall mode is what keeps it honest, distinguishing a
  genuine regression from an embedder outage.

## [0.8.16] — 2026-07-28

### Changed

- **The enrichment pass now links but never creates.** When it proposed a
  relationship to a name that did not yet exist as a node, it created one. That
  was the single path by which sentence fragments — a clause lifted out of a
  rationale, not a concept anyone named — became first-class entities, and from
  there became candidates for alias resolution and keys for thematic summaries.
  Measured against a live graph, every fragment-shaped entity present had come
  from that path; the capture path, the only other way an entity can be created,
  had produced none of them. So the gate that already governed one branch of
  enrichment now governs all of them: an unrecognised name is dropped and
  counted, never minted. Sub-typing is unaffected, because it labels a node that
  already exists.

  This makes the capture surface the sole origin of entities, which is where a
  human has actually named the concept. Deployments whose capture surface does
  not name entities up front can restore the previous behaviour by setting
  `REM_MAY_MINT_ENTITIES=1`; the count of refused names is reported in the
  journal so the effect is observable either way.

## [0.8.15] — 2026-07-28

### Fixed

- **The graph-integrity count is reported at the top level of the health
  response**, not nested inside the consolidation block. It rides the same
  cached snapshot for cheapness, but it is not a dream-cycle metric — it counts
  nodes a write path stored under the wrong label — and nesting it there would
  have led a dashboard to render it as part of consolidation health. Caught
  before any consumer had read it.

## [0.8.14] — 2026-07-28

### Added

- **Graph-integrity defects are now visible.** The enrichment pass has always
  been able to spot a node whose *label* contradicts the record its id names —
  the signature of a write path that stored something under the wrong type. It
  retired such nodes, recorded the diagnosis on them, and logged a warning. But
  nothing ever read that verdict, so the only trace was a log line scrolling
  past and a property nobody queried. Three separate write-path defects were
  each detected correctly this way and still went unnoticed for weeks, found
  only when someone went looking by hand.

  The count now appears on the health endpoint, and a breakdown — how many, and
  which label was written where — on the telemetry endpoint and in the client's
  `status` output, so a dashboard or an agent can see it without a bespoke
  query. Read it as a **defect, not a backlog**: it does not drain on its own,
  so any non-zero value names a writer that needs fixing and nodes that need
  repairing. Until the first probe completes the count reads as *unknown* rather
  than zero, so "not yet checked" can never be mistaken for "verified clean".

### Changed

- **A fact's default evidential kind is now `discussion`, not `observation`.**
  Every fact is produced in a conversation — that is the base case, not a
  degenerate one. What a citation records is which *external* context entered
  that conversation and raised the fact above it: source code, an external
  source, or an empirical check. `observation` accordingly stops being the
  default and becomes what it always should have meant — *a conclusion reasoned
  out in the discussion* — which is now stated explicitly rather than being
  where unmarked facts silently landed.

  This has a deliberate consequence. An unmarked fact grounds a decision as
  *soft input* rather than as *hard evidence*, because the advisory gate maps
  the conversational kind to the softer grounding relation. An unqualified claim
  should not enter synthesis carrying the weight of evidence, and previously it
  did. Existing relationships keep the role they were written with; nothing is
  rewritten.

- **Readings taken from the running system now count as empirically verified.**
  A census of the live graph, a health reading, a check against the journal — all
  are verified against reality rather than derived from code, but they cite no
  file, so they used to fall to the floor and weigh the same as a passing
  remark. A citation may now name a live locus, and is classified as tested.

### Fixed

- **A path merely containing the letters "test" was treated as a test path**, and
  so promoted to the *highest* evidential weight. Files like `latest_run.py` or
  `greatest_hits.md` qualified. Since synthesis is told that tested and measured
  evidence outranks discussion, this silently strengthened claims nobody had
  verified. A citation must now name a test as an actual path component.

## [0.8.13] — 2026-07-28

### Fixed

- **A decision could not be grounded on a retrospective — the link was silently
  discarded.** When a decision records the evidence it rests on, each target is
  looked up so the edge can point at the real record. That lookup recognised only
  two kinds of target, decisions and plain facts, so a **retrospective** target
  fell through to the plain-fact default: the graph gained an empty placeholder
  node carrying the retrospective's id, while the retrospective itself was never
  linked. Nothing failed and nothing was logged — the save succeeded and the
  relationship simply did not exist.

  This matters because it breaks the framework's own outcome loop at its most
  useful point. A decision is judged by a retrospective; when that verdict is
  *refined* or *reversed*, the decision that replaces it is naturally grounded on
  that retrospective. That is the one link which explains **why** a later decision
  was made — and it was exactly the link being dropped. The target's label is now
  resolved from its actual record type, exhaustively, so every spine record kind
  is a valid grounding target. An unknown or absent type still resolves to a plain
  fact, as before.

  Deployments that already attempted such a link keep the placeholder node until
  repaired; the relationship, its role, and its operator attribution were all
  recorded faithfully and only ever pointed at the wrong node.

## [0.8.12] — 2026-07-27

### Added

- **Facts now carry their own provenance in the graph, not just in metadata.**
  Previously only decisions recorded *who* and *with what tool* as traversable
  relationships; a fact's origin lived only as flat metadata. At first write a
  fact now gains a custody trail — the agent that produced the record, the
  operator it acted on behalf of, and the project it belongs to — modelled as a
  delegation (the record is attributed to the agent, and the agent acts on behalf
  of the person) rather than attributing the knowledge directly to the operator.
  That distinction matters: a fact surfaced by a web search or a code review is
  *committed by* an operator but not *authored by* them, so custody and authorship
  are kept separate. All three values are derived automatically — the person from
  the kernel-attested login, the agent from the request token, the project from
  the working folder — so nothing new is asked of the caller. Each edge is written
  only when its value is known (e.g. the person is omitted on a transport with no
  attested login).

### Changed

- **Thematic summaries can now cite where a fact came from.** The consolidation
  fold already told the model each record's evidential *kind* (measured, tested,
  researched, …); it now also carries the citable *origin* — the file path or
  source domain a fact was derived from — so a synthesised narrative can say
  "measured from `coordinator.py`" instead of just "measured". The origin travels
  as a threaded property derived deterministically from the source citation, not
  as a graph edge: clustering facts by source is a filter, not a traversal, so no
  new node or relationship type is introduced. Observations and discussions, which
  have no external origin, carry no origin marker.

## [0.8.11] — 2026-07-27

### Changed

- **Graph expansion now carries a neighbour's decision/evidence metadata in the
  search hit itself — no second query.** When a search returns a summary, its
  one-hop graph context lists the records the summary was folded from (the
  decisions behind a cross-project insight, the facts behind a thematic
  summary) — but previously each of those neighbours came back as an id plus a
  120-character snippet only, so *how confident* a folded decision was, *which
  alternatives it rejected*, and a folded fact's *evidence weight* (its kind and
  source citation) were dropped even though they sit on the very node already
  being read. The expansion now projects those properties into an `adr_props`
  object on each neighbour — a decision's `confidence` and `alternatives`, a
  fact's `fact_kind` and `source_ref` — closing the gap for zero extra queries
  and no extra graph traversal. Deeper provenance that genuinely lives further
  out in the graph (the person who decided, the grounding evidence, the recorded
  outcome) is unchanged here and remains a deliberate, separately-designed
  opt-in. Purely additive: the key appears only on neighbours that carry those
  properties, so existing `graph_context` consumers are unaffected.

---

## [0.8.10] — 2026-07-23

### Security

- `GET /health`'s `config.llm_backends` now carries `has_credential` (bool)
  and `model` per backend — tracked regardless of whether an external/paid
  backend is actually configured, so the capability is monitor-visible from
  the moment it exists. Gated behind a valid gateway bearer token: an
  anonymous caller still sees only `url`/`weight`, unchanged from before. The
  raw token itself is never exposed to any caller — verified by forcing real
  `ClientError`/`TimeoutError`/generic `Exception` paths through the proxy
  with a real token configured and inspecting the actual client-visible
  response.
- `LLM_BACKENDS_JSON` now **rejects** a literal `token`/`api_key`/`secret`/
  `key` field instead of silently ignoring it — that backend is excluded
  from the pool with a loud, specific log line, rather than the real secret
  sitting in plaintext in whatever file holds the config while the backend
  silently gets no credential either way.
- Verified empirically, for both token types (gateway access tokens and LLM
  API tokens), that neither can leak through telemetry or the audit log —
  new tests drive real requests through the actual code paths (including a
  full flush-and-grep of the async audit-log writer) rather than relying on
  code review alone.

### Added

- **`shared-memory/ops/install_service.sh`** — installs
  `hive-mind-gateway.service`, substitutes `WorkingDirectory`/`Documentation`
  for the actual checkout (converts an SSH `origin` remote to a browsable
  `https://` URL), `daemon-reload`, `enable --now`, `loginctl enable-linger`.
  Idempotent, offered as a prompt at the end of `install_framework.sh`.
- **`shared-memory/ops/install_llm_backends.sh`** — interactive per-backend
  wizard: URL, optional local systemd supervision (takes the operator's own
  launch command, never constructs one), optional credential (only the
  env-var **name**, with a shape-validated rejection loop that catches a
  pasted literal key). Writes `LLM_BACKENDS_JSON`, replacing cleanly on
  re-run. Also offered from `install_framework.sh`.
- `AGENTS.md`, `README.md`, and `shared-memory/ops/README.md` updated so the
  never-write-a-raw-key-to-a-file convention is enforced at every surface an
  operator or an operating agent actually touches, not just documented in
  one place.

---

## [0.8.9] — 2026-07-23

### Security

- **The proxy forwarded a client's own gateway-auth `Authorization` header
  verbatim to whatever LLM backend served a request.** Local llama.cpp
  backends ignore unknown headers so this was invisible, but a client's
  internal gateway token would leak to any external backend added to the
  pool — and could never have been a valid credential for one anyway.
  `_filter_headers` now strips `Authorization` unconditionally for every
  proxied request (LLM pool, embedder, reranker, both retry attempts).

### Added

- **`LLM_BACKENDS_JSON`** — lets a reasoning-LLM backend carry its own
  `token_env` (an env var *name*, resolved from the gateway's own process
  environment at startup — never a literal secret written to `.env` or any
  file) and its own `model` id override, injected only for that backend,
  never from the client. This is what makes a real external/cloud LLM
  (tested live against DeepSeek's API) a genuinely supported pool member
  alongside local hardware backends, rather than a silent misconfiguration.
  The plain `LLM_BACKENDS` comma form keeps working unchanged for anyone who
  doesn't need this. A `token_env` naming an unset variable excludes that
  backend from the pool at startup (logged) rather than sending a doomed
  request; the pool always falls back to a usable backend, so an all-LLM-
  down state degrades to per-request 503/504 on the reasoning endpoint only
  — save/search never touch this pool.
- `shared-memory/ops/README.md` documents the credential-handling
  convention: keep the raw key in an encrypted store (e.g. `pass`,
  GPG-backed), export it in the shell, bridge into the systemd `--user`
  manager with `systemctl --user import-environment` — never write it to a
  file this framework manages.

---

## [0.8.8] — 2026-07-23

Full code review + security review of the gateway, both triggered proactively
(not by an incident). One real authorization bypass, plus every finding the
review surfaced.

### Security

- **Read-role tokens could reach the LLM/embeddings proxy passthrough.**
  `_read_role_permits()` granted any path matching `path.startswith("/memory/
  status/")`, but the real route (`/memory/status/{pg_id}`) has a single-
  segment dynamic pattern that never spans a `/` — so a crafted path like
  `/memory/status/1/x` passed the role check while not matching the real
  route at all, falling through to the catch-all proxy passthrough underneath
  a "granted" verdict. Confirmed empirically against aiohttp's own compiled
  `DynamicResource` regex before fixing. Fixed with a `fullmatch` regex
  mirroring aiohttp's exact `{pg_id}` pattern instead of a prefix check.

### Fixed

- **LM Studio's `save_decision`/`save_retrospective` MCP tools had no way to
  ground a record in supporting facts or mark a field elicited** — the
  coordinator has supported both since decision 582/559, but `vector-skill.py`
  never exposed `grounded_in`/`elicited` params, unlike the CLI skill. Added,
  matching `memory_bridge.py`'s exact grammar.
- `handle_retrospective`'s `pg_id` check accepted `bool` (every sibling
  handler already excluded it).
- `handle_supersede` now rejects pointing a retraction at an already-
  superseded successor (a stale multi-hop chain: A -> B -> C where B is
  itself stale, with no signal to a consumer told "see B").
- `handle_search`'s per-result Neo4j graph-context expansion was N+1 (up to
  ~102 sequential queries per call at `limit=100`) — batched into one
  `UNWIND` + correlated `CALL (pg_id) {...}` subquery, preserving the
  per-anchor cap exactly. Verified against live data: identical output,
  old vs. new, for 5 real records.
- `handle_relations_label`'s per-row ledger fetch was the same N+1 pattern —
  batched into one `WHERE id = ANY($1)` fetch.
- `handle_search`'s `limit` and `handle_save`/`handle_retrospective`'s
  `entities` are now type-checked before use (previously an unhandled
  TypeError on a malformed value surfaced as a bare 500).
- Added the self-test the review recommended for `BoundedKeyedLocks`'
  dependency on `asyncio.Lock`'s undocumented `_waiters` attribute — fails
  loudly at test time if a future CPython release ever removes it.

---

## [0.8.7] — 2026-07-23

### Fixed

- **Telemetry over-counted REM's backlog with records REM will never touch.**
  `GET /memory/telemetry`'s `facts_rem_pending` / `decisions_rem_pending`
  counted every `Fact`/`Decision` node with `rem_processed=false`, but never
  excluded `superseded=true` — while REM's own candidacy query
  (`rem_loop.py:_fetch_non_rem_batch`) has always excluded superseded records.
  A record superseded before REM ever processed it inflated the reported
  backlog permanently: REM will never enrich it (by design), so no operator
  action could ever clear the count. Caught live while investigating an
  apparently-stuck REM daemon — the real pending queue was a single record,
  not the 13 facts / 2 decisions the status line reported. Fixed by adding
  the same `superseded=false` filter already used two queries below in the
  same function (`rem_dead_lettered`/`rem_failing`), so all three counters
  now agree with what REM itself will actually pick up.
- **Stale test assumption on REM's temperature.** `test_llm_process_uses_
  configured_temperature` asserted the configured `REM_TEMPERATURE` could
  never legitimately be `0.1`, on the belief REM was "no longer" Qwen-tuned —
  but this deployment is still on Qwen3, where near-greedy decoding (`0.1`)
  is the correct, current setting (`REM_TEMPERATURE`'s own docstring). The
  test's real invariant is configurability (the request body reads the
  module constant, never a hardcoded literal), not any specific value —
  rewritten to prove that by monkeypatching to a distinctive value instead
  of asserting the deployment's current default is wrong.

---

## [0.8.6] — 2026-07-22

Two independent defects, both traced to live examples on the running graph
rather than assumed from a single incident.

### Fixed

- **Alias-writer no longer treats Decision provenance text as a named entity.**
  A Decision's own `CONSIDERED`/`REJECTED`/`UNDER_CONDITIONS`/`PRODUCES_INSIGHT`
  targets are free-text provenance (conditions, alternatives, insight text),
  deliberately allowed to be arbitrary-length prose and never meant to
  represent canonical named entities — but alias-candidate generation pulled
  every `:Entity` node uniformly, so a Decision's condition text could be
  merged via `ALIASES` with an unrelated real entity whenever the strings
  overlapped (e.g. `"must be performed on Cloe VM"` merged with the real
  `Cloe VM` entity at 0.85 confidence). Fixed at the single shared root
  (`entity_resolution_eval.fetch_entities()`, used by both the alias-writer
  and the ER evaluation harness): a node is only eligible for alias/duplicate
  consideration if it carries at least one non-superseded `MENTIONS` edge —
  a positive check on the one relationship whose purpose is "genuinely
  referenced as a named entity," not an enumeration of provenance types to
  exclude, so a future provenance-style relationship can't silently bypass
  it. Applied consistently everywhere else the same distinction matters:
  `coordinator.py`'s entity-graph telemetry now reports
  `genuinely_referenced_entities` alongside the existing (now-understood-to-be
  mixed-population) `entities_total`, and search-time `ALIASES`-sibling
  expansion no longer surfaces a wrongly-merged real entity name as if it
  were a "surface form" of a Decision's free-text content. Root-caused with
  an independent Cloe consult; ~54% of `entities_total` on the live graph
  turned out to be this provenance-text population, not genuine entities.
- **REM's batch-vs-solo starvation (arbiter STEP 3).** REM processed batched
  facts first (~17 minutes), then iterated solo records with a yield check
  before each; NREM re-arms roughly every 15 minutes, so the yield could fire
  on the very first solo record — 8 of 15 recorded yield events handled zero
  solo records before backing off. Added `rem_passed_over`, a scheduling-event
  counter distinct from `rem_pickups`/`rem_attempts` (both describe what
  happened TO a record; this describes what the scheduler did) — incremented
  for exactly the solo records a yield skips. A record at or above
  `REM_STARVED_THRESHOLD` (default 3) is promoted into a sub-queue drained
  unconditionally, with no yield check, at the start of the next solo pass —
  a persistently-queuing NREM can no longer re-starve a record already
  promoted. New `/memory/telemetry` fields `rem_passed_over_total` /
  `rem_starved_pending` ship ahead of the fix actually being exercised again
  (the current backlog is thin enough that the path is dormant) so the next
  time it fires there's a real before/after baseline to compare against.

---

## [0.8.5] — 2026-07-22

The NREM fold dead-letter cap keyed on a lexicographic-min alias label — deliberately
stable across cycles as cluster membership grows, so `community_summaries` upserts land
on the same row — reused unmodified as the dead-letter ledger's own identity, which needs
the opposite property. Two symptoms observed live in production: an alias merge that
created a bigger, never-attempted candidate could still resolve to a label already
carrying a smaller pre-merge candidate's failure history, and unmerged surface-form
variants of the same entity ("Cloe VM" / "CloeVM") accumulated separate failure counts
under different labels — both blocking real Tier-3 output.

### Fixed

- **Fold dead-letter identity is now content-derived, not label-derived.** Replaced the
  label-keyed lookup with a key built from the fold candidate's own member records, as
  sorted qualified refs (decision 822's `fact:N` / `decision:N` form) — reusing the
  existing qualified-reference scheme rather than a bare-int convention, which would have
  reintroduced the exact pg_id-per-table collision decision 822 closed elsewhere
  (`technical_docs` and `community_summaries` run independent id sequences, and an insight
  refold pairs a `community_summaries` id with `technical_docs` decision ids for one
  candidate). The human-readable label is unchanged in `fold_dead_letter` telemetry and
  log lines — only the internal lookup key changed. Extracted `make_ref`/`parse_ref`/
  `doc_record_type`/`summary_record_type` out of `coordinator.py` into a new shared
  module, `record_ref.py`, so the NREM daemon (a separate process) can reuse them without
  importing the full gateway module.

### Note

Deploying this resets any currently dead-lettered cluster's failure history: prior
failures were recorded under the old label-keyed format, so a lookup against the new
ref-keyed format starts at zero. Clusters stuck at the fail cap under the old scheme get
a fresh attempt rather than waiting out the 7-day window.

---

## [0.8.4] — 2026-07-21

v0.8.3 shipped `CONSTITUTION_SNIPPET.md` as "the canonical, versioned block an installer proposes"
but never actually wired it in: it wasn't in the skill's `MANIFEST.txt` (so `update_skill.sh` never
shipped it to a client), and `AGENTS.md`'s own install walkthrough (Phase 8b) still proposed its own
separately-worded, unversioned paragraph instead of the canonical file. Live-tested in the same
session: the v1 wording, already loaded, did not cause an agent to search shared memory before
starting a task squarely in its domain — a dense, separately-loaded local per-project memory index
felt like "enough context," even though it is a different store than the one the snippet is about.

### Fixed

- **`CONSTITUTION_SNIPPET.md` is now actually shipped and referenced.** Added to
  `shared-memory-skill/shared-memory/MANIFEST.txt` (so `update_skill.sh` fetches it over both
  `file://` and `https://`) and to `sync_skills.sh`'s Phase 1 copy step (so edits to the framework
  source propagate into the tracked skill copy same as `SKILL.md`). `AGENTS.md` Phase 8b now points
  an installing agent at this file and says to copy it verbatim, instead of carrying its own
  duplicate, drift-prone paragraph.
- **New `AGENTS.md` Phase 8c + `SKILL.md` § Updating This Skill** — after `update_skill.sh` runs,
  compare the operator's installed constitution-snippet version marker against the freshly-fetched
  file's; if it advanced, propose replacing the block (never silently), so a wording fix in a later
  release actually reaches an operator who already accepted an earlier version.

### Changed

- **`CONSTITUTION_SNIPPET.md` bumped v1 → v2.** The search-trigger sentence was rewritten from a
  subjective "whenever context feels incomplete" gate — which a model can rationalize past when
  *something* is already loaded in context — to an explicit trigger category (project direction, a
  prior decision, a claim that may have been superseded) plus an explicit ranking: shared memory is
  authoritative for that category, locally preloaded per-project notes are supplementary and can be
  stale. Consulted an independent second opinion (Cloe) on the wording, framed neutrally with two
  unlabeled candidates; her diagnosis matched the observed failure and named the mechanism precisely
  — context presence substituting for a retrieval action, and any wording that still leaves the
  agent a relevance judgment call remains gameable, this fix included.

---

## [0.8.3] — 2026-07-21

Remote clients had no way to update their own skill install, and no standing prompt to actually
use shared memory proactively once installed. Both closed: a self-updating script for the client
side, and a reusable constitution-file snippet an install can propose adding to an agent's own
guidance file.

### Added

- **`update_skill.sh`** — ships inside every skill install (`scripts/update_skill.sh`) and
  self-updates it: fetches a `MANIFEST.txt` (data, not a hardcoded file list, so a future file
  added to the skill package never requires this script to change), checks version before
  touching anything, stages every file before applying any of them (one failed fetch aborts
  cleanly, nothing partially applied), and merges `.env.example` **additively** — new keys an
  upgrade introduces are appended, an existing key (including the agent's `AGENT_TOKEN`) is never
  touched. Verifies gateway compatibility via `memory_bridge.py doctor` after updating. Works
  identically over `https://` (a real remote update) or `file://` (local dev sync, see below) —
  tested through 7+ scenarios on a local mock-HTTP-server harness: success, idempotency, network
  failure, partial failure with clean recovery, missing/placeholder token, incompatible-after-
  update, and a manifest missing its trailing newline.
- **`CONSTITUTION_SNIPPET.md`** — the canonical, marker-delimited (`<!-- shared-memory:
  constitution-snippet v1 -->`), versioned text an installer proposes inserting into an operator's
  own constitution file (`CLAUDE.md` / `GEMINI.md` / `AGENTS.md`) so an agent leans on shared
  memory proactively — search before pursuing an approach, propose recording facts after a
  direction-setting discussion, confirm with the operator before saving any decision. Always
  proposed for confirmation, never written silently.
- **SKILL.md § Updating This Skill** — documents `update_skill.sh`, and states explicitly what was
  previously undefined: while a client is version-incompatible, `search` stays safe (read-only)
  but `save` / `save_decision` / `save_retrospective` are unsafe until compatibility is restored.

### Changed

- **`sync_skills.sh` now reuses `update_skill.sh`'s tested logic** instead of a second,
  separately-debugged copy-loop: it refreshes the tracked skill copy
  (`shared-memory-skill/shared-memory/`) from the framework source, then — for every real
  (non-symlinked) local agent install — invokes that install's own `update_skill.sh` with
  `RAW_BASE=file://…` and `FORCE=1`. Symlinked installs (already pointing straight at the repo's
  own files) are skipped entirely; running the update logic against one would silently convert the
  symlink into a static copy. Also gained an always-refresh-before-invoking step for
  `update_skill.sh` itself, after testing surfaced a stale pre-redesign copy in one real install
  that failed on outdated path assumptions until refreshed unconditionally.
- **README § Remote Clients** — initial install now also fetches `update_skill.sh`, and the
  "Updating the skill" section points at running the script instead of raw `curl` commands.

## [0.8.2] — 2026-07-21

A multi-backend LLM pool exposed two real bugs: a connection-pool race that ejected healthy
backends, and an alias-adjudication cadence tuned for a single backend. Both fixed and
verified live against a two-card pool. The NREM preservation gate also picked up a second
corrective attempt and two entity-resolution fixes.

### Fixed

- **False-positive backend ejection under concurrent load.** A pooled `aiohttp` connection
  reused just as the upstream started closing it raised `ServerDisconnectedError` ("Cannot
  write to closing transport"). The gateway treated this as proof the backend was down; two
  in a row within the fail-window tripped the circuit breaker and ejected a backend that was
  independently confirmed healthy via a direct `/health` check at the same moment. Now retries
  once on a fresh connection before counting it as a failure — scoped initially to LLM traffic
  (buffered request body, safe to resend), then extended to embeddings/reranking once the same
  signature reproduced there against the embedder.
- **Embeddings/reranking bodies now buffered when small enough to make the same retry safe**
  (`EMBED_RERANK_BUFFER_CAP`, default 1MB — a wide margin over the ~24KB single-text payloads
  every real caller sends). Investigated and ruled out context-size/truncation as a contributing
  cause first: the embedder's own logs show real token counts topping out around 4444 of its
  8192-token limit, and every logged request returned `200 OK` — `EMBED_MAX_CHARS=24000` is a
  deliberate estimate derived from that same context limit, not an arbitrary number, and was
  never the actual bottleneck.
- **Preservation-gate corrective retries raised 1 → 2.** A decision cluster's anchor set is
  several independent tokens that must all match on the same attempt, so one retry's recovery
  probability compounds down fast as cluster size grows even with the verbatim-prompt fix
  already in place. More attempts at the same bar, never a looser one.
- **Insight clustering now joins on `alias_component`**, the same join fact-clustering already
  used, so alias-linked entity surface forms merge into one insight cluster instead of two
  thinner ones.
- **Preservation-gate corrective-retry prompt now states the verbatim requirement explicitly** —
  root-caused why the one retry almost never recovered a dropped anchor: the retry listed bare
  fragments with no instruction that the anchor check is an exact, case-insensitive substring
  match, so any paraphrase on retry broke it.

### Changed

- **Alias-adjudication Tier-2 cadence now scales with configured backend count**
  (`ALIAS_SWEEP_INTERVAL_HOURS / len(LLM_BACKENDS)`, floored at `ALIAS_SWEEP_FLOOR_HOURS`,
  default 6h). The 24h default had no measured rationale — a conservative choice from when
  `LLM_BACKENDS` only ever had one entry. With N backends, Tier-2 adjudication has N-way more
  spare capacity than that default assumed. The effective interval and backend count are now
  logged alongside the existing trigger-reason line for auditability.
- **Alias-sweep cadence collapsed to one condition** (Tier 1 always unconditional; Tier 2 fires
  whenever `hours_since_last_tier2_apply >= ALIAS_SWEEP_INTERVAL_HOURS`, read from the durable
  ledger — no busy-deferral). Tier-2 batches now dispatch concurrently
  (`ALIAS_LLM_MAX_CONCURRENT`) for when more than one LLM backend is configured.

### Documentation

- README clarity pass — trimmed redundant explanation, tightened framing of the framework's
  purpose.

---

## [0.8.1] — 2026-07-20

The shipped `mcp.json` template still contained the defect v0.8.0 had just removed from the code.

### Security

- **`postgres-vector` removed from the `mcp.json` template.** It registered
  `@modelcontextprotocol/server-postgres` pointed straight at the memory database, handing the
  model unfiltered read/write SQL: no `visibility` filter, no outbox, no deduplication, no
  read-only guard. v0.8.0 removed exactly this bypass from `vector-skill.py`; shipping a template
  that re-opens it from the other side made that fix cosmetic for anyone following the setup
  guide. `rag-orchestrator` already covers Tier-1 and Tier-3 retrieval plus graph expansion in one
  authorized call, so nothing is lost.
- **The template no longer passes database credentials to the MCP server.** `NEO4J_PASSWORD` and
  `PG_PASSWORD` are gone from its env block, replaced by `COORDINATOR_URL` and `AGENT_TOKEN` — the
  only two values a thin client needs. A process with no database driver has no business holding
  database passwords.

### Documentation

- README's *"Why no separate graph MCP?"* note now covers **both** stores, leads with read
  authorization rather than write atomicity, and states plainly that this was a real defect in
  this framework until v0.8.0 rather than a hypothetical.

---

## [0.8.0] — 2026-07-20

The MCP surface becomes a thin client, like every other client. `vector-skill.py` — the server an
MCP host such as LM Studio or AnythingLLM registers — had been running its own copy of the
retrieval chain directly against Postgres and Neo4j. This release removes every database handle
from it. The headline consequence is a security fix; the durable consequence is that the client
tier is now genuinely portable.

### Security

- **Read authorization was bypassed on the MCP surface.** The gateway filters every read on the
  `visibility` column — `global`, the caller's own `private`, and rows matching the caller's
  `scope`. `vector-skill.py` queried `technical_docs` and `community_summaries` directly with only
  a `superseded` filter, so an MCP host could retrieve other agents' private records and
  scope-restricted rows. It now calls `POST /memory/search` like every other client and receives
  exactly what its token permits. **A second implementation of a read path is a second
  implementation of its access control** — and this one had none.
- **`archive_reasoning_trace` wrote its own subgraph straight to Neo4j**, bypassing the outbox
  that makes a save atomic across both stores, and bypassing authorization. Traces were durable in
  one store only and visible to everyone. A trace is now an ordinary record on the ordinary save
  path: embedded, access-controlled, searchable, and eligible for consolidation.

### Fixed

- **`API_VERSION` was 2 while the gateway spoke 3**, so every request from an MCP host logged a
  version skew. Now 3, and pinned by a test that reads the value out of `memory_bridge.py`.
- **A hardcoded `bolt://localhost:7687`** violated the rule that every endpoint is an
  env-overridable default. It is gone rather than parameterised — the client has no business
  holding a graph driver.
- **The MCP surface imported `ontology` off `shared-memory/scripts`** — the operations surface,
  which is never shipped to clients — to build its Cypher. Removed with the Cypher.
- **`check_memory_health` counted rows over its own Postgres connection.** It now reports what
  `GET /health` reports (daemons, backends, consolidation liveness) and names any client/gateway
  version skew — which is also the only check that exercises the path the client actually uses.
- **Qualified record references reached the MCP surface** (decision 822): search results render
  the gateway's `ref` (`fact:816`, `summary:87`) rather than a bare integer, and the new
  `record_lineage` tool refuses a malformed or wrongly-typed reference instead of resolving it
  against the wrong table.

### Added

- **`record_lineage`, `graph_query`, `review_edges`, `label_edges`** — reads and adjudication tools
  the CLI skill had and the MCP surface did not.
- **`RETRO_RATINGS` and `RELATION_FAMILIES` mirrored** from the gateway, so retrospective ratings
  and calibration families are validated client-side as they are in the CLI client.

### Portability — the client can be Windows

Because no client holds a database connection any more, a **Windows** machine running LM Studio,
AnythingLLM or any MCP host can use a framework whose databases, embedding models and dream
daemons all live on a Linux server. Verified: neither client imports a POSIX-only module, their
only third-party dependencies are `httpx` (plus `fastmcp` for the MCP surface), and the Unix-socket
path used for operator attribution auto-detects and **degrades to TCP** when absent — which is the
Windows case, needing no configuration. Before this release the MCP surface would have required
both database ports exposed across the network. `mcp.json` no longer installs `psycopg2-binary` or
`neo4j`, and no longer needs database credentials — only `COORDINATOR_URL` and `AGENT_TOKEN`.

### Changed

- `tests/test_vector_skill.py` rewritten where it asserted the old direct-database behaviour, plus
  a guard test that fails if any database handle, driver import, or server-module import returns.

---

## [0.7.7] — 2026-07-20

Follow-through on the previous release. The non-run counters it added were served by the API but
never rendered by the CLI, so an operator reading `status` saw a run count with no sign of what
else had happened — the same shape of misleading headline 0.7.5 and 0.7.6 were about.

### Fixed

- **The CLI status report now shows the non-runs beside the run count**: `non-runs N deferred/M
  idle`, omitted entirely when both are zero so a healthy cycle prints no noise. Without it,
  "9 runs/24h" concealed that 7 further wake-ups had been deferred for a busy inference slot.
- **Operator triage guidance in `AGENTS.md` brought up to the code.** It still described a single
  consolidation cycle and sent the reader to the reasoning LLM first. It now documents the
  per-type block, that `stalled` is an OR whose actionable field is `stalled_types`, that
  `eligible_clusters: 0` means *idle, not broken*, and the triage order that follows from that.

---

## [0.7.6] — 2026-07-20

Scheduling. The consolidation daemon decided it had work to do by watching saves arrive — but a
save means a record was *written*, and consolidation's work needs records *enriched* into a
cluster dense enough to fold. Those are different questions, and the daemon was asking the wrong
one: it would take the exclusive inference slot on the strength of a notification and then
discover there was nothing eligible. Three further behaviours carried the same confusion, and a
fourth defect in how the cycle was *reported* meant a correctly-idle daemon looked broken.

Landed as three ordered commits — instrumentation first, then the predicate, then the clocks —
so a regression bisects to one of them.

### Fixed

- **Consolidation due-ness now reads the durable ledger, not the in-memory notification set.**
  The predicate is the count of fact rows at `rem_reviewed` in `neo4j_outbox` — records enriched
  but not yet folded — re-read every `NREM_ELIGIBILITY_RECHECK_SEC` (default 60 s, one cheap
  indexed read). Below the density threshold no cluster can exist, so the cycle is not due and
  does not compete for the inference slot. The predicate already existed and was already read
  *correctly*, but only on the periodic sweep's slow path; the fast path used the wrong one.
- **The cycle no longer consumes its own entry points.** They come from that same durable
  backlog, so a run that folds nothing leaves the work exactly where it found it. The previous
  cycle cleared its pending set *before* finding clusters, and the no-cluster path returned
  without requeueing (re-queueing was reachable only from an exception handler), so a no-op run
  discarded the facts it had been asked about until an unrelated save re-triggered it.
- **An unreadable ledger fails closed, visibly.** The previous observation is kept, so a
  transient database blip neither invents work nor rearms the backstop at zero — and a
  `eligibility_read_failed` deferral is recorded, because a daemon acting on a stale view
  reports "not due", which is precisely what a daemon with nothing to do reports. Without the
  record, an operator cannot tell a quiet system from a blind one.
- **The consolidation idle clock can see the whole system.** It was written in exactly one place
  — the notification handler — so the clock deciding "the system is quiet" was blind to the
  enrichment daemon's own inference calls, and consolidation was *guaranteed* to become due
  partway through any long batch. It is now also refreshed while the LLM pool is busy (probed
  every `NREM_POOL_PROBE_SEC`, default 15 s, fail-open). No timer value can fix a clock that
  cannot see the largest consumer of the resource it guards. The hard backstop is correspondingly
  re-anchored on how long the backlog has been **eligible**, so an honest clock is not traded for
  indefinite deferral.
- **The periodic hygiene sweep keeps its own, notification-only clock.** The two consumers want
  different things from "quiet": consolidation must not fire while the exclusive slot is held,
  but the sweep — backfill, reconciliation, the insight pass — has no backstop, so gating it on a
  clock a busy pool can hold open indefinitely would let a loaded system suppress maintenance
  forever. Splitting the clocks keeps each honest about what it measures.
- **A false-positive stall verdict: an idle cycle can now say it is idle.** Fact consolidation
  opened a run row only when it already had clusters to fold, so it recorded
  `eligible_clusters = NULL` on every run — and `NULL` is not "no data" to the health surface, it
  is the trigger for a looser fallback backlog. A cycle whose own gate correctly reported nothing
  eligible was therefore reported **stalled**. Every run now records its census (the count after
  the `(entity, domain)` re-split, the gate it actually folds on), plus a throttled `idle` run
  row when that count is zero.
- **`runs_24h` counted things that were not runs.** Measured live: the insight cycle reported 16
  runs in 24 h, of which **7 were deferrals** — a 78 % inflation on the number sitting beside
  `cycle_seconds_avg`, which is the per-unit price a slot allocator divides by. It now counts
  runs of the cycle body only.

### Added

- `deferred_24h` and `idle_24h` per cycle type on `GET /memory/telemetry` and in the CLI status
  report, so the non-runs are still visible rather than silently folded into the run count.
- `NREM_ELIGIBILITY_RECHECK_SEC` and `NREM_POOL_PROBE_SEC`, both documented in `.env.example`.
- `tests/test_nrem_eligibility.py` (26 cases) covering the pure due-ness rule, the durable
  probe's rate limiting / eligibility clock / fail-closed-and-recorded behaviour, both clocks,
  and the cycle's entry-point and idle-record handling. Mutation-checked: seven mutations, each
  killed by its own test.

---

## [0.7.5] — 2026-07-20

Observability. Consolidation runs as two distinct cycle types with very different costs and
cadences, but the health surface described them with a single set of headline numbers taken
from one of them. A cycle type that was folding normally could therefore be reported as
stalled for days, because the headline was reporting its idle sibling's age under a label that
claimed to describe consolidation as a whole.

### Fixed

- **The consolidation headline now describes every cycle type, and says which one it came
  from.** `last_success_age_seconds` reports the most recent success across cycle types and is
  tagged with `last_success_cycle_type`; `last_outcome` and `last_deferred_reason` follow
  whichever type actually ran most recently instead of a hardcoded one. `stalled` remains an OR
  across types — a stalled cycle must still raise the flag — but the new `stalled_types` names
  which ones, so the flag can be acted on rather than merely noticed.

### Added

- **Per-cycle-type cost and throughput** on `GET /memory/telemetry` and in the CLI status
  report: `runs_24h`, `cycle_seconds_avg` (averaged over completed runs only, so deferrals and
  in-flight runs cannot flatter it), and `folds_succeeded_24h` / `folds_attempted_24h`. The
  pre-existing whole-cycle timer is skewed by contention for the shared inference slot and
  cannot price either cycle type; these can.

### Notes

- Additive for clients: every previous field keeps its name and type. Readers that consume only
  the documented fields see corrected values rather than a changed contract, so the API version
  is unchanged. Older gateways that do not send `stalled_types` still render a plain stall flag.

---

## [0.7.4] — 2026-07-20

Correctness at the API boundary. A record id is unique only *within its table* — original
records and synthesised narratives are stored separately and numbered independently — so the
same integer names two unrelated real records. Inside the system this was always safe: every
path that turns an id into content is scoped to one kind of record. But search returned the id
under the same field name for both, so an id taken from a narrative and handed back to a
lookup resolved against the wrong store and returned a confident, unrelated record.

### Added

- **Every record reference is now qualified with its type.** Search results carry
  `record_type` and a `ref` (`fact:816`, `summary:87`) alongside the existing id, and the
  lineage lookup accepts either form. Quote the `ref` and a reference cannot resolve to the
  wrong record. Asking for a narrative by reference now returns its own identity and the
  records it was synthesised from, each already qualified.
- A reference naming the wrong type returns a not-found error **that names the right
  reference**, instead of a plausible wrong record.

### Notes

- A bare id is still accepted and still means the original-records store, so existing callers
  and scripts are unaffected. That remains the one place the ambiguity survives, and it is now
  documented as such rather than being an unstated assumption.
- Chosen over renumbering both stores onto a single global sequence, which would have required
  an irreversible rewrite of every stored reference to close something this closes additively.

---

## [0.7.3] — 2026-07-20

Bug fix. The enrichment queue could stop draining entirely: the same records were selected
every cycle, none finished, and none was ever counted as having failed — so the safeguard
that retires a record after repeated failures could never engage. Two independent causes,
both of which produced records that were neither successes nor failures. Every safety
mechanism in this daemon keys on one or the other, so a record that was merely *never
finished* was invisible to all of them.

### Fixed

- **A graph node that cannot correspond to its record is now retired instead of recirculating
  forever.** Enrichment selects a *node* from the graph, but resolves everything after that
  from the record id — it looks the id up in the relational store, takes the record's type
  from there, and writes its result to the node that type implies. When those two disagree,
  the daemon enriches and marks one node while the node it actually selected is left
  untouched and selected again on the very next cycle. This happened wherever an earlier
  release had linked a decision to another decision it was based on: the link was attached to
  a newly created, empty node of the wrong type. Such nodes are unprocessable by construction
  and were holding queue slots no amount of work could free. The daemon now carries the
  selected node's type through the cycle, compares it against the record's real type, and
  retires any node that disagrees — flagged, kept in the graph for inspection, never deleted,
  and matched by type so its healthy counterpart can never be touched. A node whose id has no
  record at all is retired the same way. This is self-healing: an existing install clears its
  own residue on the next cycle, with no manual repair.
- **The queue now rotates, so the tail is reachable.** One counter was doing two jobs that
  need opposite rules — deciding who is processed next, and deciding who has failed too often
  to keep trying. Because it only counted failures, a record that was picked up but not
  finished counted for nothing, so selection order never changed; the same records were always
  first, and the point at which enrichment yields the reasoning backend to consolidation
  always fell in the same place. Everything behind that point was structurally unreachable.
  Selection is now ordered by a second counter that records every pickup regardless of
  outcome, written before the expensive call so an interrupted cycle still counts. Retirement
  still keys on the failure counter alone, so an infrastructure outage cannot retire a healthy
  record however many times it is picked up. Neither counter ever decreases.
- **Linking a decision to the record it was based on no longer invents an empty node.** The
  older linking path assumed any cited id referred to a fact and created one when it found no
  match. It now resolves what the id actually refers to and links to that record, creating a
  placeholder only when no record node exists yet.

### Added

- A record picked up many times but never blamed for a failure is now a distinguishable
  state — the signature of work that is being abandoned rather than failing, which previously
  looked identical to a healthy idle record.

---

## [0.7.2] — 2026-07-19

Bug fix. A review of the previous release against the running system found that its new
safeguards were individually correct but composed badly — and had quietly stopped the
background memory-building cycles. No thematic summary had been produced in over four days,
and nearly every record awaiting enrichment was accumulating failure marks it had not earned.
Each safeguard passed its own tests; nothing tested how they behaved together.

### Fixed

- **A backend outage no longer counts against the records it interrupted.** Enrichment
  processes records in batches to share the cost of a large shared prompt. When a batch call
  failed for an infrastructure reason — the reasoning backend busy or briefly unreachable —
  every record in that batch was marked as having failed, permanently lost its place in the
  batched path, and moved one step closer to being abandoned. Over five days this affected
  89 of 101 pending records, none of which had anything wrong with them. Failures are now
  classified: only a failure that says something about *the record itself* is counted
  against it.
- **Consolidation can no longer be starved of the reasoning backend.** Enrichment and
  consolidation share a single serial slot. Enrichment asks for it far more often and holds
  it for minutes, so consolidation deferred indefinitely — 2,403 deferrals against 32 runs
  in three days, none of which produced a summary. Consolidation now signals when it is
  queuing for the slot and enrichment yields its turn. The signal is held only while
  actually waiting and is released automatically if the process dies, so neither side can
  starve the other.
- **A cluster is no longer penalised twice for the same failed attempt.** One failed
  consolidation was recorded in two separate counters that are summed when deciding to give
  up on a cluster, so it was abandoned after two failures instead of three.
- **Output limits no longer silently discard oversized work.** Generation limits correctly
  reject truncated output rather than saving something incomplete, but the limit never
  widened, so anything genuinely needing more room failed identically every time and was
  eventually abandoned without notice. The limit is now widened once and retried before the
  attempt is failed.
- **Abandoned records are visible.** `GET /memory/telemetry` reports `rem_dead_lettered`,
  `rem_failing` and `rem_max_attempts`, and the CLI `status` command surfaces them. A record
  dropped from the enrichment queue still counted as "pending", so a backlog that had been
  given up on looked identical to one waiting its turn.
- **Shutdown is no longer delayed by a queued consolidation.** The wait loop now honours the
  stop signal instead of running to its full timeout.

### Configuration

New optional settings, all documented in `shared-memory/.env.example` with defaults matching
previous behaviour where behaviour did not change: `REM_TRUNCATION_RETRY_FACTOR`,
`NREM_TRUNCATION_RETRY_FACTOR`, `NREM_PRIORITY_ADVISORY_LOCK_KEY`. `NREM_FORCED_SLOT_WAIT`
now defaults to 1800s (was 300s) — the budget has to outlast the longest enrichment call or
the queue expires before the slot is ever released.

---

## [0.7.1] — 2026-07-19

Operational hardening, found by running the enrichment rebuild against real hardware for the
first time. Three of these were silent: the backup had stopped reaching its configured
destination weeks earlier, the consistency fence it relies on never actually engaged, and a
leaked pool slot could stall consolidation indefinitely. The theme is failing safely and
loudly instead of quietly producing something incomplete.

### Fixed

- **Backups were being written to local disk, unquiesced, since the environment refactor in
  0.6.0.** The backup script resolved its configuration from the repository root, a location
  that no longer holds the environment file. Finding nothing, it fell back to its own
  defaults — a home-directory destination and no admin credential — so the configured
  destination was ignored and the consistency fence was skipped outright. It now resolves the
  framework environment file first, with the old path honoured as a fallback, matching every
  other script in the project.
- **The consistency fence could never complete.** Requesting the fence blocks while the
  gateway quiets the background passes, but the request carried a fifteen-second client
  timeout against a fifteen-minute server budget, so the client always abandoned it first and
  every backup silently proceeded unfenced. The handshake now gets a budget that outlasts the
  server, and the default fence window is short enough that a nightly run cannot stall.
- **A leaked backend slot could starve consolidation permanently.** The pool's in-flight
  counter was claimed just before the block whose cleanup releases it, so a failure in between
  — or a client disconnecting early — leaked the slot for good. Because the background passes
  only run when the pool looks idle, one leaked slot made it look busy forever, with no
  recovery short of restarting the gateway. The slot is now claimed inside the protected block.
- **Truncated model output is never salvaged into stored knowledge.** A bound that produces
  incomplete saves is worse than no bound, so every bounded call now detects a
  length-terminated response and fails that unit instead of parsing it: enrichment returns
  nothing rather than a partial record, batched output drops its final interrupted line and
  accepts only strictly valid ones, verification degrades its confidence instead of denying
  unseen items, a truncated narrative never reaches the preservation gate that would have
  wrongly passed it, and no repaired verdict can reach the permanent adjudication ledger.
- **Records can no longer strand after a partial write.** A failure between marking a record
  enriched and completing its bookkeeping now reverts the mark and counts an attempt, so the
  record re-enters the queue under its retry cap instead of disappearing from every worklist.

### Added

- **Configurable reasoning model id.** The model name sent on every reasoning call was fixed
  in code, which only works with servers that ignore the field. It can now be set, so backends
  that validate model names — named-model servers, routing proxies, hosted OpenAI-compatible
  endpoints — can be addressed.
- **Configurable forwarding targets.** The embedding and reranking endpoints the gateway
  forwards to, and the single-backend fallback, are now configuration with defaults rather
  than literals in a code path. The framework no longer assumes the port layout of the machine
  it was developed on. Clients are unaffected — they still reach everything through the gateway.

### Notes

- Embedding and reranking remain a **fixed part of the model contract**. The vector dimension
  is defined in the schema, no dimension check guards it, and changing the embedding model once
  data exists requires re-embedding rather than a configuration change. Only the reasoning
  model is freely interchangeable today.

---

## [0.7.0] — 2026-07-16

The enrichment rebuild. The background enrichment pass used to see only a record's raw text —
none of the provenance the save path had carefully captured — and the typed entity-to-entity
relation layer defined in the ontology was wired to nothing, which is why entities connected
only through the records that mentioned them. This release re-charters enrichment as
**ontology-gated expressiveness with measured trust**: the first write captures what is required,
enrichment adds what the ontology permits, and confidence, adjudication, and operator calibration
are the guards that make that expressiveness safe. API version 3.

### Added

- **Universal machine-edge provenance.** Every edge the background passes mint now carries
  `asserted_by` (who asserted it), `confidence`, `model`, `run_id`, and `created_at` — stamped on
  creation only, so an edge the operator asserted or promoted is never overwritten. Pre-existing
  edges are an era-gated legacy class, always consumed at a fixed neutral weight (no retroactive
  re-scoring).
- **Capture-manifest enrichment.** The enrichment daemon assembles what the save path already
  knows about a record (its type, evidential kind, source reference, operator-named entities,
  existing edges and their asserters, outcome rating) and asks the model **only for the delta** —
  new entities, sub-types for untyped ones, a summary only when the text exceeds the storage
  threshold. A record saved before rich capture existed simply has an empty manifest, so full
  extraction remains the degenerate case — there is no legacy mode. Novel edges are scored by
  self-consistency voting (up to three passes), shifted by the source record's evidential kind.
- **Typed entity-to-entity relations via an evidence sweep** (`relation_sweep.py`). Candidate
  pairs come from co-occurrence across records, aggregated per alias component; the ontology's
  domain-range legality map — previously defined but unused — now gates every candidate in both
  directions; a batched adjudication judges each pair against the actual shared-record evidence;
  and every verdict (accept and reject) lands in a new `relation_adjudications` ledger with its
  quantitative signals. The sweep's first run doubles as the backfill over the existing graph.
- **A three-rung ladder for machine-proposed evidence links.** Enrichment may propose that a
  decision was informed by another record — cheaply, and born *below* the consumption threshold;
  a re-scoring pass (`relation_sweep.py --evidential`) re-judges survivors against both records'
  content; operator review promotes an edge to operator-asserted (or refutes it, which removes
  the machine edge and remembers the refusal). Basis-grounding (`GROUNDED_IN`) is never
  machine-minted.
- **Operator calibration as a first-class flow.** New gateway routes and client commands
  (`review-edges`, `label-edges [--promote]`) present a stratified sample of machine verdicts for
  labeling; the labels are the only calibration input. **Until a relation family has ~20 operator
  labels, its machine edges are invisible to synthesis** — thresholds act only once measured
  reliability exists, and per-band precision is reported so thresholds can be tuned per install.
- **Calibration checked before any cluster is assessed.** Consolidation fetches the calibration
  state at the start of each pass (failing closed if the ledger is unreachable) and traverses
  machine-asserted edges only when their family is calibrated and their confidence clears the
  family threshold; excluded edges are counted back to the review queue in the cycle telemetry.
- **A preservation gate on synthesis.** Fold inputs are now differentiated by record type,
  evidential kind, and date; decision folds carry each decision's typed grounding edges with
  their asserter and confidence, machine-proposed lines explicitly tagged. After generation, a
  deterministic check verifies every captured record survived into the narrative — decisions and
  retrospectives are never droppable, plain facts tolerate small paraphrase slack. One corrective
  retry names the dropped records; a second failure means the summary is **not written** and the
  work requeues. A narrative that silently drops captured knowledge never reaches the semantic tier.
- **The read surface honors everything capture writes.** Search graph expansion now anchors on
  all record types (not just facts), returns each edge's direction and full property map
  (asserter, confidence, role), surfaces record-keyed neighbors with a label, id, and snippet
  instead of silently dropping them, ranks provenance-bearing edges above bare mentions within a
  tunable cap, and walks a summary back to its sources with typed edges.

### Changed

- Enrichment no longer requests a summary for records below the storage threshold (previously it
  generated one and discarded it), and decision-alternative extras are only linked to entities the
  graph already knows — free phrases stay as record properties instead of becoming graph nodes.

### Fixed

- The consumption gate treats unstamped legacy edges as always consumable at neutral weight; an
  earlier draft routed them through the machine threshold, which would have severed every
  pre-rebuild mention edge from consolidation.

---

## [0.6.5] — 2026-07-15

Retrospectives become first-class records. A decision's outcome used to live only as an annotation
on the decision itself — unsearchable, unweighable, impossible to ground in the tests that measured
it. This release gives every retrospective its own record and graph node, a closed outcome-state
rating vocabulary, evidence grounding with the same typed roles decisions use, recency-aware
retrieval, and a one-time conversion of all pre-existing outcome annotations. Alongside it, the
background enrichment pass stops paraphrasing over curated fact text. API version 2. A full code
review and the x.y.5-cadence security review ran before this tag; the review's confirmed findings
are fixed below.

### Fixed (pre-release review of this batch)

- **The `retrospectives` and `why-to-check` query shortcuts read the new record shape.** After the conversion
  they still read rating/notes from the (now payload-free) trigger edge and returned nulls — the why-loop check
  was silently empty. Both templates now read the retrospective *record* when present and fall back to edge
  properties on installs that have not run the conversion yet.
- **A retrospective's identity now includes its target decision.** The dedup hash was computed over the notes
  alone, so identical boilerplate outcome notes on two different decisions would silently merge into one record
  (repointing the first), and a retrospective could even collide with a plain fact of identical text. The hash is
  now `(record type, target decision, notes)`; re-saving the same retrospective still dedupes. Same fix in the
  migration script.
- **The insight synthesis evidence line can no longer contradict the graph.** For groundings without an explicit
  operator role it printed a fixed default instead of the relation the write path actually chose from the fact's
  evidential kind (a discussion grounds softly as `INFORMED_BY`); it now reports the real relation in every case.
- **Retrospective saves take the same per-entity write locks as fact saves** (entity node creation stays
  serialized), and a non-existent target decision is rejected *before* the embedding is computed rather than
  after (no wasted embedder work on a typoed id).
- **The enrichment daemon refuses a fact write with no original content** instead of blanking the node and
  retrying that record forever.
- Doc sync: the agent quickstart, the LM Studio system prompt, and the example snippets now use the
  outcome-state rating vocabulary (the old free-text examples would be rejected with a 400).

### Added

- **One-time migration for pre-existing retrospectives** (`migrate_retro_edges.py`, dry-run first): converts every
  legacy outcome edge into a full retrospective record — notes embedded and searchable, the original recording
  date **backdated into `created_at`** (so recency stays honest), free-text ratings mapped onto the outcome-state
  enum with the original wording preserved (`original_rating`), recorder identity recovered where a queue row
  still held it, and the legacy self-loop deleted after each conversion. Migrated records arrive
  `rem_processed=true` — enriching historical retrospectives is a deliberate later choice, not a surprise
  backlog for the enrichment daemon.
- **Retrieval is recency-aware for outcome records.** Decisions and retrospectives are scored by the reranker
  **with their recording date prepended** to the text it sees — recency cannot be weighed if it is invisible —
  and when several retrospectives of the *same* decision surface in one result set they are presented
  newest-first: the newest retrospective is the decision's current verdict, older ones are history. Everything
  else keeps pure relevance order; there is deliberately **no time-decay scoring** (uncalibratable at this
  volume). Search results for Tier-1 records now expose `pg_id` and `created_at`.

### Changed

- **A retrospective is now a full record, not an annotation (API v2).** Recording a decision's outcome used to
  write only an edge on the decision — the notes (the system's only *measured hindsight*) were invisible to
  semantic search, nothing could cite the evidence behind a verdict, and the machinery could read only that an
  outcome existed, never what it was. `save_retrospective` now mints a record with its own id: the notes are
  embedded and searchable, the graph gains a `Retrospective` node behind the decision's `HAD_OUTCOME` trigger
  edge (kept — the trigger semantics are unchanged), and the retrospective can be **grounded in the facts that
  measured the outcome** with the same typed roles decisions use (`--grounded-in "601:based_on"`, `asserted_by`
  recorded) — a test-grounded decision finally gets a test-grounded retrospective, structurally. The record
  inherits its decision's project and derives its evidential kind from `--source-ref` (a test reference makes it
  `tested`). New capture flags: `--grounded-in`, `--entities`, `--source-ref`, `--elicited`.
- **The retrospective rating is now a closed outcome-state enum**: `validated` / `mixed` / `refined` / `pending` /
  `reversed` — validated at the gateway and the client. The live graph had accumulated 15+ improvised free-text
  ratings that nothing could threshold on; states (not grades) keep the structural verbs — `reversed` still
  drives the supersession cascade — while the nuance and the measured delta stay in the notes, which is what
  insight synthesis quotes. **API_VERSION bumped to 2** (the response now returns the retrospective's own `pg_id`).
- **The background enrichment pass no longer overwrites a fact's text with its own summary.** Enrichment used to
  replace every fact's graph-tier content with an LLM paraphrase — including short, deliberately curated facts,
  where a paraphrase can only lose signal and inject style drift into every later synthesis. A fact's node now
  carries the **original text verbatim** (up to the graph-tier cap); a summary is stored *alongside* it
  (`rem_summary`) only when the source text exceeds the cap (`REM_SUMMARY_THRESHOLD`, default 2000 chars), and
  consolidation reads the summary only where one exists. Decisions keep their rationale as before; the new
  retrospective records keep their notes.
- **Consolidation is transition-tolerant for the retrospective-as-record change.** Retrospectives are becoming
  first-class records (own id, searchable, groundable in evidence) instead of edge annotations on a decision. The
  readers now accept **both shapes**: the legacy self-loop edge and the new `Retrospective` node behind the same
  `HAD_OUTCOME` trigger edge. When synthesising an insight, a decision's **latest retrospective is treated as its
  current verdict** and enters in full — for new records with the authoritative notes plus an evidence line naming
  the facts it is grounded in and how they were established — while earlier retrospectives compress to rating+date
  history lines, so the prompt grows linearly instead of with the whole outcome archive.
- **The enrichment daemon treats retrospectives as a third record kind** (alongside facts and decisions):
  non-destructive, entity linking from the notes, no decision-only extras. New framework vocabulary: the
  `Retrospective` node label and the retrospective **outcome-state rating enum**
  (`validated / mixed / refined / pending / reversed`) — framework-defined, never configurable.

- **The skill now actively elicits the grounding *role*, completing the v0.6.4 capture surface.** `save_decision`
  guidance proposes a role for each grounded fact — defaulting from the fact's kind (a `discussion` → soft
  `INFORMED_BY`, else `GROUNDED_IN`) — for the operator to confirm or override, and passes the confirmed role so it
  is recorded as **operator-asserted**. A bare id still falls to the system default. (Shipping the typed-grounding
  code without this left the capability unreachable in practice — see the capture-surface release gate.)

## [0.6.4] — 2026-07-14

### Changed

- **A decision now links to each grounding fact by the *role* that fact played, not one flat edge.** Previously
  every fact a decision rested on was attached by a single undifferentiated `GROUNDED_IN`, so a later synthesis
  could not tell the decision's *evidence* from an alternative it *considered*, one it *rejected*, or a *constraint*
  it accepted. First write now records the role — `GROUNDED_IN` (basis), `CONSIDERED`, `REJECTED`,
  `UNDER_CONDITIONS`, or `INFORMED_BY` — chosen by the operator (`--grounded-in "42:considered,43,44:rejected"`) or,
  when unspecified, defaulted from the fact's kind: a `discussion` grounds *softly* as `INFORMED_BY`, everything else
  as hard basis. The default is **advisory**, never enforced — an explicit operator role always wins — and every
  edge records **`asserted_by`** (`operator` vs `system_default`) so a summary can weight what the operator actually
  asserted over what the system inferred, and nothing is silently rewritten.

### Fixed

- **Grounding a decision in another decision no longer creates an empty placeholder node.** The first-write grounding
  edge used to `MERGE` a `Fact` by id unconditionally; when the grounded id belonged to a `Decision`, that produced a
  hollow shadow `Fact` the real node never filled, and a summary hopping the edge reached nothing. Grounding now links
  the **real** record across labels (fact *or* decision), so cross-record provenance is intact.

## [0.6.3] — 2026-07-13

### Added

- **`created_at` on `technical_docs`** (migration 015) — a server-stamped creation timestamp for recency-aware
  reranking (the row `id` gives creation *order*, but not elapsed time). Backfilled from the write-ahead log where
  recoverable; `NULL` where the original time is unknown (older/consolidated rows). Additive; indexed.
- **Capture-quality telemetry + write-time elicitation.** A section on `/memory/telemetry` reports how completely
  each record carries its high-value fields (a fact's source; a decision's rejected alternatives, its confidence,
  and the facts it rests on), how often those fields were actively asked of the operator, which metadata keys are
  in use but not yet mapped to the graph, and entity-resolution volume. A companion skill has agents *ask* for
  those fields at save time — the operator has a say on decisions and a quick confirm on facts — phrasing the
  rationale as an [ADR](https://adr.github.io/) Y-statement. `save_decision` gains `--grounded-in` and `--elicited`.
- **A fixed decision-capture core, and a configurable domain vocabulary.** How the framework handles decisions —
  the facts they are grounded in, alias-linked entities (variants are *linked*, never merged), and idle-time
  consolidation into higher-level insights — is now pinned in code and no longer read from `ontology.yaml`; the
  config file carries only *your* domain vocabulary (the entity types and relationships specific to your work), so
  changing it never disturbs how decisions consolidate. A decision's first write now records the facts it rests on
  as `GROUNDED_IN` graph edges, and its confidence and rejected alternatives as node properties (instead of
  flooding the graph with free-text nodes). Each fact also carries a lightweight kind — observation / discussion /
  tested / measured / researched — derived from where it came from.
- **Latency + lineage instrumentation.** Every record and pipeline stage now carries a server-stamped timestamp —
  `created_at`/`updated_at` on records, `applied_at`/`rem_reviewed_at`/`consolidated_at` on the write-ahead log, and
  a `run_id` linking each summary to the consolidation cycle that produced it (migrations 016–018). A new per-record
  **lineage** endpoint — `GET /memory/status/{pg_id}` (client: `memory_bridge.py lineage <pg_id>`) — answers *"what
  happened to this record?"*: its state, its live position in the dream cycle (each stage timestamped), and what it
  consolidated into — which summary or insight, how long that took end-to-end, in which cycle, and that cycle's
  duration. All joined gateway-side; the read-only Monitor role can reach it.

## [0.6.2] — 2026-07-09

### Added

- **`visibility` is now enforced on the read path** — the `visibility` column (`global | scope | private`) was
  stamped on save since 0.1 but never consulted at retrieval, so a `private` or `scope` row was returned to any
  caller. `handle_search` now composes a read-authorization predicate (`_visibility_filter`) into **every** read —
  Tier-1 vector search, the keyword fallback, and the Tier-3 insight/summary reads — gated by the server-verified
  `authenticated_agent`. A row is visible when `visibility='global'` (all callers), `'private'` and owned by the
  viewer's `agent_id`, or `'scope'` and the viewer asserts the matching `scope`; an anonymous caller (no verified
  identity) sees `'global'` only (fail closed). Tier-3 is gated too, so a private fact filtered from Tier-1 cannot
  leak through its community summary. **No migration and no client change:** the columns/indexes already exist
  (migration 001) and every existing row defaults to `'global'`, so nothing currently stored is hidden — behavior
  changes only for rows an operator explicitly marks. Wire contract unchanged (`api_version` stays 1); result
  *semantics* narrow. This is the gap between "one shared global brain" and per-agent/per-project private memory
  on a shared host. 8 new tests in `tests/test_visibility.py`.

### Added — prior (rolled up from Unreleased)

- **Agent-operable quickstart (`AGENTS.md` Part 1)** — `AGENTS.md` is now the **canonical agent file**, carrying an
  interview-driven setup playbook a coding agent can execute for a new user: collect data dirs, model files,
  reasoning-LLM endpoint(s) and agent list; write `shared-memory/.env` from the template (agent-generated passwords,
  never typed into chat); then preflight → compose → `init_db.sh` → `bootstrap_tokens.sh` → gateway → skill install,
  each phase gated on a verification command. Also ships day-2 runbooks (start/stop/status/upgrade/backup) and
  operator ground rules (secrets hygiene, destructive-action confirmation). `AGENT.md` becomes a thin pointer —
  the two files previously carried duplicate guidance that drifted. README Quick Start links the agent-driven path.

### Changed

- **Gemini CLI retired from the agent roster** — Antigravity CLI (`agy`) fully replaced it; Gemini CLI is no
  longer available as a CLI agent. All live docs (README, AGENTS.md, both SKILL.md copies, system-prompt.md)
  now list Antigravity CLI only; the `~/.gemini/skills/` install path keeps its legacy name, so existing
  installs and the `gemini` token identity continue to work unchanged.

### Fixed

- **Helper scripts read the wrong `.env` on fresh installs** — `preflight.sh`, `init_db.sh`, `bootstrap_tokens.sh`,
  and `migrations/apply.py` looked only at the repo-root `.env`, while `install_framework.sh` writes (and the gateway
  prefers) `shared-memory/.env`. Worst case: `bootstrap_tokens.sh` appended `AGENT_TOKENS` to a root `.env` the
  gateway never reads — leaving auth **silently disabled**. All four now resolve `shared-memory/.env` first with the
  repo-root path as the pre-0.6 fallback, matching `hive_mind_proxy.py`.
- **`alias_writer`** — a salvaged LLM `idx` such as `"4,"` (a Gemma-4 JSON slip) no longer crashes the sweep;
  the malformed entry is skipped and left for the next sweep.

## [0.6.1] — 2026-07-02

### Added — entity-resolution alias writer (ADR-017 "A")

The writer that populates the soft `ALIASES` synonym layer whose read/consume side shipped in 0.6.0 — it
never merges nodes, so every surface form stays addressable.

- **`alias_writer.py`** — a standalone periodic sweep (heavy embedding kept off the gateway event loop) that
  proposes and writes `ALIASES` edges in two tiers, calibrated to the graph's measured fact-density:
  **normalized-exact** name matches (case/format variants) are auto-accepted; the **name-cosine recall net**
  (a blocking key, ≥ 0.82) surfaces non-lexical synonyms which an **LLM adjudicates** (default *no-merge*, with
  a confidence + rationale). Edges are soft and revocable; `gds.wcc` refreshes alias components afterward.
- **Candidate-generation store (`entity_embeddings`, pgvector + HNSW)** — entity names are embedded **once** and
  found via an indexed ANN query, so a sweep costs *O(new)* embeddings rather than re-embedding the whole set.
- **`alias_adjudications`** — a per-pair verdict ledger doubling as an audit trail and a don't-re-ask idempotency
  cache. `alias_writer --stats` summarises it (the precision-review surface).
- **Entity-graph telemetry** — `alias_edges` / `alias_covered_entities` now climb from zero, plus
  `alias_components` / `largest_alias_component`. **Orphan counting corrected**: `orphan_entities` now means
  truly dangling (degree-0), not "no live-fact `MENTIONS`" (which mislabels legitimate REM typed-edge targets); a
  new `unmentioned_entities` reports that class honestly.
- **`/health.config`** — an always-present, non-secret echo of the effective env-resolved LLM/tuning config
  (backends + weights, pool tuning, affinity knobs, `embed_max_chars`), so the live setup is inspectable without
  reading `.env` on the host.

### Added — inbound entity-name hygiene gate

A deterministic "garbage-in" gate (adapted from a companion advisor/researcher agent's ingestion gate to the
single-`Entity`-label ontology) that stops meaningless names from becoming graph hubs.

- **`ontology.sanitize_entity_name()` / `sanitize_entity_names()`** — pure, deterministic. Rejects numeric-only
  names (leaked pg-ids), single characters, booleans/placeholders, and schema vocabulary (relationship/label
  names). **Casing is preserved** (`Neo4j` stays `Neo4j`) — case-variant unification is the alias layer's job.
  `MIN_ENTITY_NAME_LEN` is env-tunable (default 2).
- **Gate 1 — outbox→graph** (`coordinator._gate_graph_entities`, applied at the fact + decision MERGE): gates the
  graph **projection** only. Tier-1 Postgres facts stay pristine (the agent's original record is the source of
  truth). Rejected names are logged as a quality signal.
- **Gate 2 — REM** (`rem_loop._write_neo4j_rem`): sanitises LLM-extracted fact relationships + decision extras,
  which are minted during enrichment and never passed Gate 1.
- **`cleanup_entity_noise.py`** — one-time cleanup (dry-run default) that removes pre-gate noise using the gate's
  **own** definition, so prevention and cleanup can never drift. First run removed 27 noise hubs, headlined by
  `:Entity{name:"Decision"}` at **degree 83** (a fake super-hub on 49 Decisions + 34 Facts that would corrupt
  NREM density clustering) plus leaked pg-ids `254`–`259`; 153 Decisions + 234 Facts untouched.

### Added — schema-compliance telemetry

- **`/memory/telemetry` `compliance` section** (`coordinator._graph_compliance`): `predicate_distribution`
  (full relationship-type census), `label_compliance` + `invalid_labels[]`, `relationship_compliance` +
  `invalid_relationships[]` — node labels / relationship types in the live graph that fall outside the
  ontology vocabulary. Surfaces legacy/foreign drift the inbound gates now prevent but cannot retroactively
  remove (e.g. `DockerContainer` nodes, `WRITES_TO` edges from pre-gate experiments). Split logic
  (`_compliance_split`) is pure and unit-tested; the rule reads `KNOWN_LABELS`/`KNOWN_RELATIONSHIPS` so it
  can never drift from what the daemons write.

### Changed — ontology enrichment, Stage 1.1

Path A (first-class multi-label, no external ontology plugin) data-driven enrichment of the thin domain layer
(previously a single untyped `:Entity` + one `MENTIONS` edge). Vocabulary derived by mining the project's own
accumulated decisions and entities, cross-checked against a companion advisor/researcher agent's domain ontology.

- **5 new entity sub-labels** in `ontology.yaml` / `ONT` (under `:Entity`, multi-label): `Component`,
  `System`, `Model`, `Concept`, `Document`. (Person/Agent/Process reuse the provenance labels
  `Human`/`AIAgent`/`Activity`.)
- **9 typed Entity→Entity relationships**: `DEPENDS_ON`, `PART_OF`, `IMPLEMENTS`, `PRODUCES`, `CONSUMES`,
  `RUNS_ON`, `CONFIGURES`, `DESCRIBES`, `VALIDATES`. `MENTIONS` stays as the fallback (retires in 0.6.1
  once per-edge confidence can show whether a typed pick fits).
- `KNOWN_LABELS`/`KNOWN_RELATIONSHIPS` and the entity-name noise filter extended to the new vocabulary, so
  compliance telemetry and the inbound gates track it immediately. **Schema-defs only** — REM begins
  assigning the new vocab in a later step; nothing in the write path changes yet.

### Added — reference resolution (record→record edges), Stage 1.2b

Agents reference other records in free text ("refines decision 381", "addendum to pg_id 257"). Those are
real cross-references that previously leaked as noise entity nodes or stayed invisible in prose. They are now
materialised as real edges.

- **`reference_resolver.py`** — context-gated regex (a number counts only after a record-reference cue) +
  id-validation against `technical_docs`. **Deterministic and high-confidence** (in the existing corpus 145/146
  such references resolved to a real record). New `REFERENCES` relationship (`Fact|Decision → Fact|Decision`);
  `Decision→Decision` is promoted to the previously-dormant `INFORMED_BY`.
- **Configurable relationship-type judge** (framework env): `REFERENCE_JUDGE_MODE=deterministic` (default) `| llm`,
  with `REFERENCE_JUDGE_URL` (any OpenAI-compatible endpoint — local, or a separate node to offload it) and
  `REFERENCE_JUDGE_MODEL`. The judge is **gated** — consulted only for the ambiguous `Decision→Decision` case,
  output strictly validated (exactly one allowed token), deterministic fallback otherwise. It can never widen
  the relation set or emit `SUPERSEDES` (explicit-only).
- **`resolve_references.py`** — one-time backfill (dry-run default, idempotent `MERGE`, skips pairs already
  linked by `SUPERSEDES`). First run materialised 128 edges (109 `REFERENCES`, 19 `INFORMED_BY`). REM applies
  the same resolver incrementally in a later step.

### Added — REM entity sub-typing wired live, Stage 1.3

- **REM now assigns each entity a sub-type** during enrichment and writes it as a second label
  (`:Entity:Component` / `:System` / `:Model` / `:Concept` / `:Document`). The prompt was tuned data-driven
  against a gold set (eval harness): entity typing macro-F1 **0.959**, robust at the production temperature
  (variance std 0.013). The sub-label is validated against the ontology set before interpolation
  (Cypher-injection guard); `OTHER`/invalid leaves the entity untyped; only `:Entity` nodes are touched
  (provenance nodes untouched). Live validation enriched a real fact and correctly typed all 6 of its
  entities. Typed `Entity→Entity` relationship extraction (`DEPENDS_ON`/`CONSUMES`/…) is the next step.

### Added — typed-relationship domain-range map, Stage 1.2

- **`ontology.DOMAIN_RANGE` + `is_allowed_relation()`** — which typed `Entity→Entity` relationship is legal
  between which entity sub-types (the rulebook REM will enforce next; an over-broad or unknown typed edge
  falls back to `MENTIONS`). Pure gate logic, inert until wired in. Cross-checked with a companion
  advisor/researcher agent's domain-range gate. Key guardrail: artifacts reach the abstract `Concept` hub only
  via `IMPLEMENTS`/`DESCRIBES`, never `DEPENDS_ON` — avoiding the modularity collapse over-broad concept edges
  cause. `DESCRIBES`/`CONFIGURES`/`VALIDATES` targets narrowed to high-signal pairings.

## [0.6.0] — 2026-06-28

Entity-resolution **alias layer** — soft `ALIASES` edges between synonymous entities (`coordinator` ↔
`Coordinator`), never a hard node merge, so a wrong link is always reversible — plus the
infrastructure it needs. This release lands the **consumption + telemetry** half (consumers traverse
alias components; everything is **no-op-safe** — identical to the exact-name graph until alias edges
exist). The automated **REM alias *writer*** (cosine-block + lexical-Jaccard + LLM verdict → `ALIASES`
edge) lands in **0.6.1**; until then aliases are created/calibrated with the offline harness below.

### Added — alias components (decision 455)

- **`ALIASES` Entity↔Entity edge** + `alias_max_hops` in `ontology.yaml` / `ontology.py`. Soft, audited,
  reversible — it never merges nodes.
- **`alias_graph.py`** — `gds.wcc` stamps `Entity.alias_component` (stable connected-component id). Grouping
  key everywhere is `coalesce(e.alias_component, elementId(e))`, so a lone entity is its own component.
- **NREM groups by alias component** (`consolidation_loop._find_anchored_clusters`): every surface form of a
  concept folds as ONE cluster, keyed on a deterministic canonical (lexicographic-min); all forms are
  recorded in the summary's **`metadata.aliases`** JSON. Fixes the fragmentation where synonym variants
  each fell below the consolidation threshold and no cross-cutting summary was ever synthesised.
- **Search surfaces aliases** — `graph_context` entries carry an `aliases` list (single query, no extra round-trip).
- **`/memory/telemetry` `entity_graph`** section (+ `status` line): `entities_total`, `singleton_entities`,
  `orphan_entities`, `alias_edges`, `alias_covered_entities`, `top_hubs`. The consolidation-coverage census
  (`_nrem_cycle_counts`, which drives the dream-cycle stall signal) is grouped by the same alias-component
  gate the daemon folds on, so the two never disagree.
- **`entity_resolution_eval.py`** — offline ER calibration harness (cosine vs lexical-Jaccard over-merge report);
  the instrument that proved raw cosine over-merges (cosine = blocking key, never the verdict).

### Added — framework env architecture (decision 456)

- **Framework env** now lives in the framework folder (`shared-memory/.env`, gitignored) with a committed
  `shared-memory/.env.example`; **client env** lives in the skill folder (`shared-memory-skill/shared-memory/.env.example`).
  Every live `.env` is gitignored; only sanitized examples are committed.
- **`postgres_neo4j_limits.yaml` is `${VAR}`-parametrized** (data paths + passwords from the framework env) and now
  loads **GDS** (`NEO4J_PLUGINS=["apoc","graph-data-science"]`).
- **`install_framework.sh`** — first-install script: prompts for paths/passwords, writes the gitignored `.env`,
  creates data dirs.
- Gateway env loader is backward-compatible (prefers `shared-memory/.env`, falls back to repo-root `.env`).

### Requirements

- **Neo4j GDS plugin** (free Community tier; validated on 2.13.10) is now required — `gds.wcc` powers alias grouping.
- **Neo4j 5.23+** (the `CALL (var) {}` variable-scope subquery form; already implied by GDS 2.13). The compose
  pins `neo4j:5-community` (latest 5.x).

## [0.5.0] — 2026-06-27

### Added — fact supersession (decisions 381, 384, 389)

Plain facts now have the soft-supersede lifecycle that `reversed` decisions and community
summaries already had. A wrong/outdated fact is **kept** (provenance, compare/contrast) but
flagged, hidden from search, and excluded from consolidation.

- **`save --supersedes <pg_id>`** — save a correction that supersedes an older fact in one call.
  The old row gets `superseded = true` + a `superseded_by` pointer (migration `013`); the Neo4j
  mirror (`old.superseded = true` + `(new)-[:SUPERSEDES]->(old)`) is **piggybacked** on the new
  fact's outbox row (no extra row).
- **`POST /memory/supersede {pg_id, by?}`** / **`supersede --pg-id [--by]`** — retract a fact with
  no replacement, or point it at an existing successor.
- **Lazy resolution (decision 384):** dependent summaries/insights are **not** re-folded on
  supersede. Search annotates any returned summary/insight whose provenance touches a superseded
  fact with **`stale_sources: [{old, superseded_by}]`** — a cheap Postgres join, no LLM. The
  consumer judges materiality at the point of use; **`review-hold --summary-id --pg-id`** records a
  reviewed-and-held supersession so it stops re-flagging.
- **Outbox GC (decision 389):** a fact superseded before it finished dreaming **rides along** with
  its successor and is purged transitively when the successor consolidates (`close_ledger_rows`,
  recursive over `superseded_by`, logged). A bare retract with no successor is purged immediately.
- **Census safety:** superseded facts are excluded from REM selection, the NREM density gate, the
  ledger backlog, and the telemetry/stall census — a riding-along predecessor cannot false-trip the
  ADR-018 stall verdict. `status` now shows `technical_docs: N (superseded M)`.
- Supersession is **explicit, never automatic** — embedding similarity is not a correctness signal.
  Additive and back-compatible: `api_version` unchanged.

## [0.4.13] — 2026-06-26

### Added — consolidation quality/coverage signal, Phase 1 liveness (ADR-018)

The dream cycle is now observable. The `insight = 0` outage above ran ~12 days because a fold
outcome was **logged, not stated** — nothing survived a cycle except a journal line. Phase 1
makes a fold outcome queryable state, so a silent crash can never hide again.

- **New `consolidation_runs` ledger** (migration `012`): one row per cycle (`insight` /
  `fact_consolidation`) with outcome (`completed` / `crashed` / `deferred`), fold counts, error,
  and timing. Self-pruning at daemon startup (`CONSOLIDATION_RUNS_RETENTION_DAYS`).
- **Instrumented seams** (`consolidation_loop.py`): `run_insight_cycle` and the shared
  `_consolidate_clusters` body (covering the event cycle, ledger sweep, and global sweep) record
  every outcome and **also leave a corroborating log line** — the table write is failsafe, so the
  outcome survives even if Postgres is unreachable. GPU/backup deferrals are recorded (throttled)
  so a stall is attributable; orphaned in-flight rows are reaped on restart (mirrors ADR-010).
- **`/health.consolidation`** `{stalled, last_outcome, last_success_age_seconds}` — a cached
  snapshot the coordinator refreshes in the background (~60 s) so `/health` stays DB-free.
- **`/memory/telemetry` `consolidation` section** — per-cycle-type last outcome, success age,
  in-flight, consecutive failures, last error, and the derived `stalled` verdict. Additive; the
  Monitor (read-only over these two endpoints) reshapes against the published contract.
- **Stall rule:** eligible backlog present AND no successful fold within
  `CONSOLIDATION_STALL_THRESHOLD_SEC` (default 2.5× the NREM sweep interval) AND nothing in-flight
  — so a merely-slow LLM fold reads as in-flight, not stalled.
- **Coverage census (PR-2):** the insight cycle records, *before folding* (so a crash still leaves
  it), `eligible_clusters` (uncovered insight opportunities) and `eligible_oldest_age_seconds` —
  the **K-th-oldest member's outbox write-time**, i.e. how long the most-neglected *actionable*
  cluster has gone unfolded. No new write-timestamp was needed: the self-cleaning `neo4j_outbox`
  is a complete write-time index over exactly the un-consolidated working set (ADR-018 open-Q1).
  NULL-safe for facts predating the outbox. Surfaced per cycle-type in the telemetry
  `consolidation` section. Server-side only; no `api_version` bump. 9 new tests
  (`tests/test_consolidation_signal.py`), suite 300 green.

### Added — inference/GPU-busy signal on `/health` + `/memory/telemetry`

The Monitor could not truthfully show the LLM as **"Busy"** (or explain *why* consolidation was
deferring): `/health.llm` is only a reachability probe of `:5000`, and the real GPU-busy signal —
the `nvtop` check the REM/NREM daemons already gate on — was computed for the defer decision and
thrown away. This surfaces it on the two read-only endpoints the Monitor may use.

- **`inference_busy` (tri-state `"busy" | "idle" | "unknown"`)** on `/health` (top-level) and
  `/memory/telemetry`, from a new `gpu_load.inference_busy_state()`. **`"unknown"` when nvtop is
  absent or `SLOT_AWARE=0`** — a fail-open `False` from the gate is *never* reported as `"idle"`,
  so the Monitor cannot show a false idle. Distinct from `/health.llm`, which stays pure
  reachability. `nvtop` measures raw GPU utilisation, so this also reflects a user chatting
  directly with `:5000` (which bypasses the gateway).
- **Cached, not per-request:** the coordinator probes the GPU in the existing background
  consolidation-health refresher, so `/health` reads a cached value and never shells out to nvtop.
- **`last_deferred_reason`** (`"gpu_busy" | "backup_in_progress"`) added per cycle-type and
  top-level in the telemetry `consolidation` section — read from the deferral reason the daemon
  **already** records in `consolidation_runs.extra`. The Monitor can now show
  "deferred — inference GPU busy". `status` CLI renders both.
- Server-side only; **no schema change, no `api_version` bump.** 8 new tests
  (`tests/test_gpu_load.py`, `tests/test_consolidation_signal.py`), suite 309 green.

### Fixed — silent insight-fold crash (`insight = 0` since v0.4.5)

Cross-project insight consolidation (Phase 3a) produced **zero** insights since it shipped
in v0.4.5: `run_insight_cycle`'s fresh-cluster path called `_fold_insight(..., projects=…)`,
but `_fold_insight` has no `projects` parameter (it derives projects from the Postgres rows
itself), so every fresh fold raised `TypeError`. The cycle's `try/except` swallowed it, so the
failure surfaced only as an hourly ERROR log line — no `/health` or telemetry signal — and went
unnoticed for ~12 days while ~30 eligible clusters sat unfolded.

- **Fix:** drop the stray `projects=` kwarg at the call site (`consolidation_loop.py`).
- **Regression test:** `run_insight_cycle`'s fresh-cluster call site is now exercised with an
  `autospec`'d `_fold_insight`, so an incompatible kwarg fails the suite — the isolated
  `_fold_insight` unit tests could not catch a call-site signature mismatch. (#77)
- **Verified live:** `insight 0 → 1` and draining the backlog after deploy.

### Added — person identity (operator) via OS login, server-enforced

A second identity axis alongside the token-verified **agent**: the **principal** — the
human operator — obtained from the **OS login account behind the connection**, read from
the kernel via `SO_PEERCRED`. Pre-PoP foundation; the cryptographic person-key/delegation
tier remains a later "only if".

- **`AF_UNIX` listener** on the gateway alongside TCP `:8888` (`GATEWAY_UDS_PATH`, default
  `$XDG_RUNTIME_DIR/shared-memory-gw.sock`, mode `GATEWAY_UDS_MODE`=`0600`). Local agents and
  SSH-forwarded Unix sockets connect here so the gateway can read the operator's OS account
  from the kernel. SSH already authenticates remote users (and encrypts), so identity +
  confidentiality come from the existing transport.
- **`principal` + `connected_from`** stamped server-side on every write and audit line.
  `principal` is the OS username; `connected_from` is the kernel-attested fingerprint
  (`uid/gid/pid`, immutable `login_uid`/`login_user`, audit `session` — resolve the remote
  host via `loginctl show-session`). **Enforced in code, never agent-supplied:** any
  client-sent `principal`/`connected_from` is stripped and re-stamped (`_apply_principal`)
  on both `handle_save` and `handle_retrospective`, so an agent told to "save as someone
  else" cannot move it (`decided_by` stays a separate narrative claim). Over plain TCP there
  is no kernel credential, so the fields are honestly absent — never guessed.
- **`GATEWAY_REQUIRE_PRINCIPAL`** (off by default) rejects write routes that lack a
  kernel-attested principal — turn on once every writer is on the socket.
- **`memory_bridge.py`** auto-detects and prefers the Unix socket (httpx `uds=` transport;
  `COORDINATOR_UDS` to override) so local saves are stamped; falls back to TCP.
- **No schema change** — `principal`/`connected_from` ride the existing `metadata` JSONB and
  the audit JSONL. README §14 documents the audit trail as **log + database together**: the
  log is the per-request *who/from-where* trail (no project/record-type, no log→DB join key),
  the DB answers *which decisions on which project by which user*.
- Tests: new `tests/test_person_identity.py` (SO_PEERCRED over a real socketpair, TCP→absent,
  strip-and-stamp, require-principal gate).

### Added — cross-store backup & restore (quiesced)

Consistent, scriptable backup of **both** stores and a ground-up restore. Both are
required because Neo4j holds non-derivable state (the `HAD_OUTCOME` retrospective
edges); the framework ships the mechanism, while policy (schedule/retention/
destination/encryption) stays admin-owned in the private `.env`.

- **New `ops/backup.sh`** — `pg_dump -Fc` + Neo4j APOC `apoc.export.cypher.all`
  (online, no container stop). `flock` single-instance, dump-to-`.tmp` + atomic
  `mv`, a `*.manifest.json` (sha256 + counts) written last. `--dry-run` reports
  sizes/free-space/retention with no writes; `--verify` checks sha256 + gzip
  integrity + `pg_restore --list`. Retention prunes only its own prefix.
- **New `ops/restore.sh`** — verifies a set's sha256/integrity before touching
  anything, refuses to clobber a non-empty store without `--force`, restores
  Postgres (source of truth) before Neo4j, reports counts vs the manifest.
- **New `ops/shared-memory-backup.{service,timer}`** — optional `systemd --user`
  timer; cron is documented as the alternative.
- **Quiesce seam** — new authenticated `POST /admin/backup` (`quiesce`/`resume`)
  gated by a new **`admin`** `AGENT_ROLES` value (confined to `/admin/*`; cannot
  read/write memory). While quiesced, client **write** routes shed
  `503 + Retry-After` at the existing auth chokepoint; reads keep flowing.
  `/health` exposes `backup_in_progress`. A TTL auto-resumes if the backup script
  dies, so writes can never wedge.
- **Daemon fence** — REM/NREM each take a **shared** Postgres advisory lock per
  cycle and skip if the gateway holds it **exclusive**, so consolidation/enrichment
  never writes mid-dump. Auto-releases on session death (crash-safe).
- **Config** — `postgres_neo4j_limits.yaml` sets `NEO4J_apoc_export_file_enabled=true`
  (existing Neo4j containers must be recreated to pick it up). New `BACKUP_*`
  knobs documented in `.env.example`.

---

## [0.4.12] — 2026-06-12

Concurrent-load hardening + a pluggable auth/audit seam (the foundation for the
planned PoP auth and full agent-auditing work), plus log hygiene: owner-only
perms, off-event-loop audit writes, and logrotate-managed rotation.

### Added — log hygiene (perms, off-loop writes, logrotate)

Framework log files are now owner-only and rotated by default.

- **New `scripts/log_hygiene.py`** (server-side): `secure_path`/`append_secure`
  enforce **0600** files in a **0700** dir on every write (tightening any
  existing world-readable file), and `AsyncLineWriter` moves the gateway audit
  write **off the event loop** — the line is enqueued (O(1), drop-oldest if the
  bounded queue fills) and a background task appends it via a thread executor, so
  a slow disk can't add latency to the request path. Sync fallback when no loop
  is running (non-async callers / tests).
- **Wired up:** `coordinator._audit` → `AsyncLineWriter` (flushed on `stop()`);
  `rem_loop._write_audit_log` → `append_secure`; `memory_bridge._append_log` and
  `consolidation_loop.merge_logs` set 0600 on the files/archives they create.
- **Rotation via system `logrotate(8)`** (not in-process): `ops/shared-memory.logrotate`
  (covers `*-audit.jsonl` — `daily`, `maxsize 50M`, `rotate 14`, `compress`,
  `create 0600`) driven by a `systemd --user` timer
  (`ops/shared-memory-logrotate.{service,timer}`, no root). Open-append-close
  writers make `create` mode clean — no `copytruncate`, no lost lines. The
  per-tool save logs remain rotated in-process by the NREM daily merge.
- 6 new tests in `tests/test_log_hygiene.py` (**257 total**).

### Changed — concurrent-load hardening

The gateway now sheds load gracefully under concurrent ingress instead of
hanging, ahead of the planned auth (asymmetric-key + PoP) and agent-auditing
work, which both amplify per-request load.

- **Bounded Postgres pool with acquire timeout.** `_pool.acquire()` calls now go
  through `_acquire()`, which bounds the wait by `POOL_ACQUIRE_TIMEOUT` (default
  5 s). A saturated pool surfaces as `503 + Retry-After` via the auth middleware
  rather than blocking a caller indefinitely. `POOL_MIN`/`POOL_MAX` are now
  env-configurable (default 2/20); pool sizing is documented as a system budget
  against Postgres `max_connections` (coordinator + REM + NREM + LISTEN).
- **Bounded per-entity lock registry.** The unbounded `dict[str, asyncio.Lock]`
  (one permanent lock per unique entity, a slow leak) is replaced by
  `BoundedKeyedLocks` — LRU eviction of *idle* locks past `LOCKS_MAX_SIZE`
  (default 4096), never evicting a held or awaited lock. This is the bounded-map
  pattern the future PoP nonce/replay cache reuses.
- **Neo4j driver pools bounded** in the gateway and both daemons
  (`NEO4J_MAX_POOL`, `NEO4J_ACQUIRE_TIMEOUT`) — they share Neo4j, so an unbounded
  default pool could queue indefinitely under contention.
- **Outbox retry backoff (migration 011).** Failed `neo4j_outbox` rows get a
  `next_attempt_at` set to `now() + base·2^retries` (capped, jittered), and the
  drain query skips rows not yet due. A Neo4j outage now backs off instead of
  re-hammering up to `OUTBOX_BATCH_SIZE` rows every 2 s. `/memory/telemetry`
  reports the oldest dead-letter (`outbox_failed_oldest_age_seconds`).

### Added — auth/audit seam (foundation for PoP + agent auditing)

- **Pluggable identity resolution.** Auth is now a `resolve_identity()` registry
  (`_IDENTITY_RESOLVERS`); bearer-token resolution is the only entry today. The
  PoP overhaul appends a resolver here without touching the middleware, handlers,
  or audit hook — they only ever see the resolved agent *name*.
- **Thin per-request audit log.** Opt-in `GATEWAY_AUDIT_LOG_PATH` writes one
  JSON line per authenticated request (`ts, agent, role, method, path, status,
  latency_ms, request_id`) at the auth seam, OFF the DB hot path. The
  observability tier of agent auditing; the verified-identity rows become
  non-repudiable once PoP lands, with no schema change.
- **Outer load-shed valve.** Optional `GATEWAY_INFLIGHT_MAX` caps total
  concurrent in-flight requests (including ones parked on a slow embedding/LLM
  that hold no DB connection) — returns `503 + Retry-After` when exceeded.
- **`/health` advertises `auth_scheme`** (`bearer`) so clients can detect when
  the gateway moves to PoP.

### Tests & migration

- 14 new tests in `tests/test_hardening.py` (bounded-lock eviction, outbox
  backoff schedule, pluggable identity resolution, audit hook, in-flight
  load-shed, pool-saturation → 503) — all green (**257 total** including the
  log-hygiene suite below).
- Migration **011** (`next_attempt_at`) applied; `schema_init.sql` regenerated
  from the chain (the only diff is the new column).

### Roadmap

- §19 adds the next two phases this work sets up: **Agent authentication —
  Proof-of-Possession** (asymmetric-key + PoP, plugging into the new identity
  seam) and **Agent auditing — full non-repudiable record** (DB-backed, built on
  PoP identity, surfaced to the monitor). The current cycle's hardening + thin
  audit log is the foundation both build on.

---

## [0.4.11] — 2026-06-12

### Security

- **`init_db.sh` no longer passes the Neo4j password on a command line.** `cypher-shell -p "$NEO4J_PASSWORD"` placed the password on the process argv (a world-readable `/proc/<pid>/cmdline`), exposing it to other local users on a shared host. It is now passed through the environment (`export NEO4J_PASSWORD` + `docker exec -e NEO4J_PASSWORD`, no value on any argv); `/proc/<pid>/environ` is owner-restricted. Verified on a throwaway Neo4j: env-var auth works and all 7 constraints still apply. (Surfaced by `/security-review`.)
- **`bootstrap_tokens.sh --force` preserves the `.env` file mode.** The rewrite went through a temp file created with the default umask, which could widen a `chmod 600 .env` back to `644`. It now `chmod --reference`s the original before the `mv`.

### Changed

- **README currency pass (§1–§20).** Roadmap (§19) corrected: insight consolidation (Phase 3a) moved from *Planned* to *Completed* (it shipped in v0.4.5) and the Completed table extended through v0.4.4–v0.4.10; the schema-migrations row now lists 007–010 + `schema_init.sql`/`neo4j_init.cypher`/`generate_schema_init.py`. §9 and §10 gained pointers to the `systemd --user` unit and `bootstrap_tokens.sh` respectively. Quick Start step-range fixed and pointed at the supervised-gateway unit. Cross-checked versions, ports, service names, model (gemma-4-12b), and the test command against the code — all current.

---

## [0.4.10] — 2026-06-12

### Added

- **Guided install scripts in `shared-memory/scripts/` — a fresh gateway host goes clone → running with three idempotent commands.**
  - `preflight.sh` — read-only prerequisite doctor: checks Docker + daemon, `docker compose` v2, `uv`, and a populated `.env`; warns on low RAM/disk and missing `nvtop`. Exits non-zero on any hard failure.
  - `init_db.sh` — initialises **both** stores: applies `schema_init.sql` to Postgres and `neo4j_init.cypher` to Neo4j, running each client *inside* its compose container (`postgres-vector` / `neo4j-memory`), so the host needs neither `psql` nor `cypher-shell`. Waits for readiness; idempotent. Neo4j constraints apply with `--fail-at-end` and, on a Neo4j shared with another system (a label already keyed differently), report the conflict instead of half-applying.
  - `bootstrap_tokens.sh` — mints one token per agent via `generate_tokens.py`, appends `AGENT_TOKENS` (+ read-only `AGENT_ROLES`) to the gateway `.env`, and prints each agent's own `AGENT_TOKEN` to distribute. Refuses to overwrite an existing registry (which would invalidate every agent's token); `--force` rotates all tokens.

### Changed

- **Quick Start rewritten around the scripts.** Step 2 runs `preflight.sh`, step 4 collapses the two manual schema commands into `init_db.sh`, step 5 uses `bootstrap_tokens.sh` — each step still links its manual equivalent. §6 updated to present `init_db.sh` as the easy path with the by-hand commands as alternatives; the stale "Quick Start step 3" cross-reference for Neo4j is fixed.
- The install scripts read `.env` values key-by-key rather than `source`-ing the file — `.env` values may contain spaces (e.g. `PROJECT_ALIASES`) that bash `source` mis-parses.

---

## [0.4.9] — 2026-06-11

### Added

- **Migration 010 — embedding indexes switch from `ivfflat` to `hnsw`.** HNSW gives better recall and query latency for this workload (no list-count tuning, graceful with incremental inserts) at the cost of a slower build and more memory — an acceptable trade at this corpus size. Production already ran hnsw via a manual swap; this migration brings the chain (and therefore fresh installs via `schema_init.sql`) in line, so every install converges on the same index. **Idempotent and cheap to re-run:** because `apply.py` replays the whole chain on every invocation, the migration is wrapped in a `DO` block that rebuilds an index *only* when it is not already hnsw — a bare `DROP`/`CREATE` would rebuild the vector index (exclusive lock, expensive) on every run. Verified a no-op on production (index OIDs unchanged after apply) and idempotent on a chain applied twice. `schema_init.sql` regenerated — now byte-identical to the chain with hnsw.

---

## [0.4.8] — 2026-06-11

### Added

- **`neo4j_init.cypher` — the Neo4j counterpart to `schema_init.sql`.** All seven uniqueness constraints (`Fact`, `Entity`, `CommunitySummary`, `Decision`, `Human`, `AIAgent`, `Project`) in one idempotent file. Run once on a fresh Neo4j instance before the first gateway start — without these constraints, `MERGE` races can create duplicate nodes. Previously only three constraints were documented, and only in README prose.

### Fixed

- **`schema_init.sql` is now generated from the migration chain, not a live database — eliminating drift.** `generate_schema_init.py` spins up a throwaway database, applies every numbered migration to it (exactly what `apply.py` does on a fresh install), introspects the result, then drops it. The output is **equivalent to `apply.py` on an empty database by construction** and verified byte-identical (columns, types, nullability, defaults, indexes) via a two-scratch-DB diff. The previous version introspected the long-lived production database, which had drifted from the chain — it had silently dropped `content NOT NULL` on both tables and captured a manual `ivfflat→hnsw` index swap. Both are now correct: fresh installs get `content NOT NULL` and `ivfflat`, matching the chain.
- **`apply.py` no longer re-runs `schema_init.sql`.** It globbed `*.sql`, which picked up the generated `schema_init.sql` now sharing the migrations directory; the glob is now `[0-9]*.sql` (numbered migrations only). Harmless before (idempotent), but conceptually wrong — `apply.py` runs migrations, not the fresh-install snapshot.
- **`neo4j_init.cypher` no longer claims constraints are applied automatically.** The header referenced a `coordinator._ensure_neo4j_schema` mechanism that does not exist; an operator trusting it would skip the file and run Neo4j with zero constraints. The header now correctly states it is a one-time manual step.

### Changed

- **`generate_schema_init.py` discovers tables dynamically** (no hardcoded list — a migration that adds a table is captured automatically) and the generated header is deterministic (no embedded timestamp), so regeneration produces a diff only when the schema actually changed.

---

## [0.4.7] — 2026-06-11

### Fixed

- **`SKILL.md` and `system-prompt.md` no longer instruct agents to set `source` to the loaded model name.** Since v0.4.6 the coordinator stamps `source` with the server-verified token identity, overriding any client-supplied value — the old instruction was misleading and the root cause of model names (e.g. `claude-sonnet-4-6`, `qwen3-27b`) appearing as agent identities in the monitor. Guidance now: `source` is owned by the gateway; the canonical identity is always the auth-token name (`claude`, `gemini`, `lm_studio`, etc.). Model names belong in `assisted_by` on decisions, which creates `:AIAgent` provenance nodes.

### Ops

- **`shared_mem` added to `PROJECT_ALIASES` (decision 276 follow-up).** Ten rows carrying the `shared_mem` label were missed by the v0.4.6 normalisation because the alias was absent from the map. Added `shared_mem=<canonical>` so both the ingress guard and future `normalize_projects.py` runs cover it. Two residual source-label noise rows also backfilled: `design_session_cloe → antigravity`, `test_sync → claude`. Final canonical agent_id distribution: `claude(109) · legacy(34) · gemini(34) · antigravity(18) · grok(14) · chromebook-antigravity(1)`.

---

## [0.4.6] — 2026-06-11

### Fixed

- **Verified agent identity is now stamped on the `agent_id` column.** The auth middleware overwrote `metadata.source` with the server-verified token identity but left the `technical_docs.agent_id` column set to the client-supplied value — and `memory_bridge.py` defaults `AGENT_ID` to the script name `"memory_bridge"` when the env var is unset. Every authenticated save from an agent that didn't explicitly set `AGENT_ID` was therefore recorded under the placeholder `memory_bridge` (observed: 152 rows) instead of the real agent. `handle_save` (and `handle_retrospective`) now derive `agent_id` from `authenticated_agent` when present, mirroring the `source` overwrite — spoof-proof, and no per-agent `AGENT_ID` config required. Backward compatible: with auth disabled the client-supplied `agent_id` is still used. Existing rows backfilled from `metadata.source`. New tests in `tests/test_coordinator.py`.

### Ops

- **Project-name normalisation applied to live data (decision 276).** `PROJECT_ALIASES` set in the gateway `.env` (canonicalising future writes to the project folder name) and `normalize_projects.py` run against both stores: the `shared-memory`/`shared_memory`/`Shared Memory Framework` variants folded to `shared-memory-GitHub` and the `tier3*`/`openclaw*` variants to `tier3-cloe`, so the insight gate's ≥2-distinct-projects rule is trustworthy. Canonical distribution: shared-memory-GitHub, tier3-cloe, shared-memory-monitor.

## [0.4.5] — 2026-06-11

### Added

- **Phase 3a — insight consolidation: NREM folds cross-project decision clusters into elevated `kind='insight'` community summaries (decision pg_id 276).** A solitary decision never round-trips to Postgres (it is already Tier-1-searchable); value exists only in synthesis across ≥2 *linked* decisions. The eligibility gate is **pure graph state — no rating taxonomy**: ≥`insight_threshold` (ontology key, default 2) unconsolidated, REM-enriched, non-reversed `:Decision` nodes converging on a shared grounded `:Entity` (must carry ≥1 `:Fact`; total degree ≤ `INSIGHT_HUB_DEGREE_CAP`, default 50 — mega-hubs link everything to everything), spanning **≥2 distinct projects**, with **≥1 `HAD_OUTCOME` edge anywhere in the cluster** — the *existence* of a retrospective, never its rating, is the trust gate; the retrospective wording goes into the fold prompt verbatim and the narrative carries the valence. **Insights are always-INSERT; supersession is the dedup** — migration 009 makes the `(entity, domain)` unique index partial (insight rows exempt), closing the resurrection trap where a re-fold would conflict-UPDATE a superseded row in place and be born invisible. A later retrospective on any source decision **re-folds the same `source_pg_ids`** (cumulative — all `HAD_OUTCOME` edge wording, the permanent outcome archive) and the equal source set rides the covered-subset supersession, replacing the old insight. **The trigger is the durable ledger** (decisions have no `:Fact` node — the NOTIFY path is structurally deaf to them): decision + retrospective outbox rows now complete the fact lifecycle — consumed rows flip to `consolidated` transactionally with the insight INSERT (snapshotted **by row id** before the LLM call, so a retrospective arriving mid-fold stays open and re-triggers) and are deleted (logged) after the graph marking; an open retro row on a decision in no insight and no qualifying cluster stays open deliberately — durable backlog, not a stuck outbox. Crash recovery mirrors the fact path (`fetch_unreconciled_insights` re-applies the idempotent graph marking). Retrieval: `handle_search` surfaces the nearest active insight **above** the thematic summary as `tier: "insight_summary"` (decision ids in `source_pg_ids`); mirrored in `vector-skill.py`. Runs as `run_insight_cycle()` on every sweep tick. New `tests/test_insight_consolidation.py` (20 cases).
- **Reversal vocabulary: `save_retrospective` with `rating="reversed"` marks the decision superseded — the one structural rating.** Migration 009 adds `technical_docs.superseded` (boolean, default false); a reversal sets it in the same transaction as the retrospective outbox row (savepoint-guarded for pre-migration schemas) and mirrors `superseded = true` onto the graph `:Decision` node via the outbox apply. Tier-1 search excludes superseded rows (with a pre-migration fallback), and reversed decisions never seed a *fresh* insight cluster — but re-folds keep them in `source_pg_ids`, so a decision reversed in one project yet held in another folds as **boundary evidence** ("principle with known limits"), never silently dropped. All other ratings carry no enum semantics.
- **Project-name normalisation at ingress (canonical = project folder name).** Free-text project drift (`shared_memory` vs `shared-memory`) would break the insight gate's ≥2-distinct-projects rule. The coordinator now rewrites `metadata.project` and `metadata.decision.project` through a `PROJECT_ALIASES` env map (`old=new,…`; empty = no-op) before the row and its outbox params are written. One-time backfill for existing rows and Neo4j `:Project` nodes: `scripts/normalize_projects.py --map "…" [--dry-run]` (rewires `PROJECT_OF` edges to the canonical node and deletes the alias only when nothing else points at it).

- **Outbox dream-cycle ledger (fact path): `neo4j_outbox` rows now record the full dream lifecycle — `pending → applied → rem_reviewed → consolidated → deleted`.** NREM marks a fact's outbox rows `consolidated` **in the same Postgres transaction** as the `community_summaries` INSERT it was folded into, and deletes them only after the Neo4j consolidation marking succeeds. A row's presence therefore always means "this artifact has not finished dreaming" — a durable, restart-proof NREM backlog (the volatile in-memory `pending_pg_ids` queue is now only a latency optimization) — and a row's absence is the conclusive record that **both stores are synced** (decision pg_id 267). The recurring sweep is now **ledger-driven**: each `NREM_SWEEP_INTERVAL_SEC` tick backfills already-covered rows (one-time upgrade backfill + re-save duplicates stuck at `applied`), reconciles rows stuck at `consolidated`, and feeds the `rem_reviewed` backlog to the same anchored cluster query the event path uses once it reaches the density threshold. The unanchored global graph sweep now runs **once per process start** — the only pass that reaches pre-coordinator facts with no outbox rows. Decision and retrospective rows were exempt at first (the decision-NREM design was unratified, pg_id 269) — the insight-consolidation entry above now gives them the same lifecycle (decision pg_id 276); retrospective rows are identified by `cypher_params` type, never status, because REM's outbox mark targets the latest applied row for a pg_id and a retrospective shares its target decision's pg_id. New SQL-contract tests in `tests/test_outbox_ledger.py` (9 cases).

- **Outbox deletions are always logged to the gateway log.** `close_ledger_rows` now uses `DELETE … RETURNING` and unconditionally emits one INFO line per close with every deletion as a traceable pair — `outbox_id=<row>→pg_id=<consolidated fact>` — tagged with its context (`consolidation` or `reconciliation`). The ledger row is the only record of the dream lifecycle, so its destruction always leaves a trace; the logged pairs are the rows *actually* deleted, not the requested list. The reconciliation re-apply message is downgraded from WARNING to INFO (it also fires for pre-ledger backfilled rows, not only crash leftovers).

### Fixed

- **REM's outbox mark no longer mis-stamps retrospective rows.** `_mark_outbox_rem_reviewed` targets the latest `applied` row for a pg_id; a retrospective shares its target decision's pg_id with a higher row id, so the mark landed on the retro row and the decision row stayed `applied` — corrupting the ledger statuses the insight triggers now read. The mark now excludes `type='retrospective'` rows.
- **Cross-DB atomicity in NREM consolidation — the ADR-noted risk is now fail-safe.** The consolidation write order was: Postgres INSERT (uncommitted) → Neo4j marking (`consolidated=true` + CommunitySummary node) → Postgres COMMIT. A crash before the commit left facts graph-marked with **no committed summary** — permanently excluded from future clustering and invisible to retrieval, with nothing recording the loss. The order is now: Postgres transaction (summary + supersession + ledger `consolidated` flag) **commits first**, then the graph marking runs, then the ledger rows are deleted. Every crash window now leaves repairable state: ledger rows stuck at `consolidated` are found by the next sweep's reconciliation step, which re-applies the idempotent graph marking from the authoritative summary row (`_mark_consolidated_in_graph`, extracted and shared) and closes the rows — no re-synthesis, no stranding.
- **NREM stranded clusters: periodic global density sweep.** NREM was purely event-driven — only entities touched by a fresh `new_artifact` NOTIFY were ever density-evaluated, so a cluster that crossed `DENSITY_THRESHOLD` without a triggering save sat eligible forever (observed 2026-06-10: an entity at exactly 5 `rem_processed`, unconsolidated facts that never consolidated; retrospective on decision pg_id 214). REM does notify NREM after each enrichment, but `NOTIFY` is fire-and-forget: anything sent while the daemon was down (gateway restarts, the pre-systemd session-teardown kills) was lost, and `pending_pg_ids` is in-memory so a restart also dropped queued entry points. `consolidation_loop.py` now runs a **global density sweep** — the same cluster query, density gate, and per-`(entity, domain)` re-gate, just without the entry-point anchor — on the first idle tick after startup (draining anything stranded while down) and every `NREM_SWEEP_INTERVAL_SEC` thereafter (default 3600). The sweep runs only when idle with no pending event work and yields to active GPU inference. Also fixed en route: re-queued failed work (LLM/embed/DB errors) never armed the `MAX_DEFERRAL` backstop clock (`first_notification_time` stayed `None`), so sustained GPU activity could defer retries indefinitely — re-queueing now goes through a `_requeue()` helper that arms it. The shared consolidation body is extracted to `_consolidate_clusters()`; the community-summary write remains a direct INSERT producing **no outbox row and no NOTIFY** — consolidation closes the loop and can never re-wake itself. New gating rule is pure and unit-tested (`tests/test_global_sweep.py`, 9 cases).

## [0.4.4] — 2026-06-10

### Added

- **`GET /memory/telemetry` enriched with `nrem` consolidation-cycle counts and a `breakdown` section — a read-only client now needs no direct DB access.** Two new sections, each computed independently (a partial backend failure still returns the rest): (1) **`nrem`** reports pending NREM *cycles* — `fact_cycles`, `decision_cycles`, `total_cycles`, plus the gating thresholds — by reproducing `consolidation_loop`'s rule (entity clusters of `rem_processed`, unconsolidated nodes, re-partitioned per `(entity, domain)` and counted only where a bucket meets density). This is the Neo4j↔Postgres join a read-only client could not do itself (the Fact node has no domain; the authoritative domain is `COALESCE(metadata->>'project', metadata->>'domain', scope, 'general')` from `technical_docs`). (2) **`breakdown`** returns metadata distributions — `record_types`, `agents`, `sources`, `domains`, and `summaries` by kind — as cheap GROUP BYs over `technical_docs` + `community_summaries`. Together these let the companion **Shared Memory Monitor** render its full live dashboard *and* breakdown panels from this single endpoint with **zero Postgres credentials** — the coordinator (which owns both backends) does the joins. `memory_bridge.py status` now prints the NREM cycle line. Purely additive — existing `postgres`/`neo4j` sections are unchanged and `api_version` stays `1`. New pure helper `_count_domain_cycles` is unit-tested in `tests/test_domain_clusters.py` (6 cases).
- **LM Studio MCP parity: new `memory_telemetry` tool.** `vector-skill.py` gains a `memory_telemetry` MCP tool that pulls `GET /memory/telemetry` (incl. `nrem` + `breakdown`) — the same snapshot CLI agents get from `memory_bridge.py status` — so LM Studio can observe the dream-cycle backlog without a direct DB probe. The system prompt (`system-prompt.md`) gains a Diagnostics section documenting it (and `check_memory_health`), and notes that telemetry is gateway-native with the Shared Memory Monitor as an optional read-only viewer.
- **Read-only agent roles (`AGENT_ROLES`) — dedicated, non-write-capable identities for ops clients.** A registered token can now be confined to read-only access via a new `AGENT_ROLES=name:read` map in the gateway `.env`. A `read` token may reach only `GET /health`, `GET /memory/telemetry`, and `POST /memory/graph` (already read-only-Cypher-guarded); every other route — `save`, `retrospective`, `search`, and the embeddings/LLM proxy passthrough — returns **403**. Roles only ever *narrow* access (the token must still be a valid `AGENT_TOKENS` entry); `AGENT_ROLES` unset or `name:full` preserves full read/write, so existing installs are unaffected. `generate_tokens.py` now mints a `monitor` identity and emits the matching `AGENT_ROLES=monitor:read` line. Motivation: the companion **Shared Memory Monitor** dashboard was authenticating with a *borrowed agent token* (grok's), making an observability tool subordinate to an agent's credential lifecycle and giving a read-only dashboard write capability it never needs. It can now hold its own dedicated read-only token — agent-token rotation no longer breaks telemetry, and a leaked monitor token cannot save or poison memory. Enforcement is additive in `auth_middleware`; `api_version` is unchanged (no wire-shape change for existing clients). Covered by 12 new cases in `tests/test_auth.py`.

### Changed

- **`ENTITY_SET_LIMIT` raised 500 → 1500 and made env-configurable.** REM lists every typed node (up to this cap) in each enrichment prompt so the LLM matches existing entity names exactly rather than minting near-duplicates. The typed-node graph crossed 500 (516 named nodes) and grows with every `CONSIDERED`/`REJECTED`/`PRODUCES_INSIGHT` extraction, so the closed set was being silently truncated (logged warning). Default is now 1500 with an `ENTITY_SET_LIMIT` env override. Note: a larger closed set enlarges every prompt — keep the LM Studio context ≥ ~16K when pushing it high. The durable fix for unbounded growth (per-domain scoping / embedding-retrieval of only relevant entities) remains on the roadmap.
- **REM/NREM sampling temperature is now env-configurable** (was hardcoded `0.1`). `rem_loop.py` reads `REM_TEMPERATURE`, `consolidation_loop.py` reads `NREM_TEMPERATURE`, both falling back to `DREAM_TEMPERATURE` then a default of **0.6**. The request value overrides the LM Studio preset, so this is the only place the dreaming temperature can be set. Rationale: the old `0.1` was tuned for Qwen-class models; different local models want very different temperatures — Gemma-class degrade at low temp (≈0.6), Mistral-3 *Instruct* wants `<0.1`, Mistral-3 *Reasoning* wants `1.0`. One knob now serves all without code edits. `tests/test_rem_loop.py` asserts the payload uses the configured value, not a literal.

## [0.4.3] — 2026-06-09

### Added

- **Operational telemetry: `GET /memory/telemetry` + `memory_bridge.py status`.** A pull-based snapshot of the state that matters day to day, rolled up by the coordinator (which owns both backends) so the thin client stays a pure HTTP client. Returns, in one call: Postgres `neo4j_outbox` status distribution, `technical_docs` count, and `community_summaries` totals (incl. `superseded` and `insight` counts); plus the Neo4j dream-cycle backlog — facts total / REM-pending / unconsolidated, and decisions total / REM-pending. The new `status` CLI command prints a compact human report (`--json` for machine-readable). Auth-protected like every non-`/health` route; each section is computed independently so a partial backend failure still returns what the other can.
- **Structured logging is now wired on by default in the gateway `.env`.** `MEMORY_LOG_LEVEL=2` and `AUDIT_LOG_PATH` were always supported but off; the deployment now sets them so save/enrich/defer events and the REM audit trail (`~/.shared-memory/logs/`) are durably captured — the gap that made the GPU-defer backlog invisible until grepped from an ephemeral stdout log. No code change; gated logging was already built into `memory_bridge.py`, `vector-skill.py`, and `consolidation_loop.py`.

### Fixed

- **REM now enriches `:Decision` nodes — the decision reasoning layer was dead code.** Decision→graph ingestion is two-phase: the outbox writes the provenance skeleton (Decision + Human/Project/AIAgent/Entity), and REM was meant to write the *reasoning* layer — `alternatives → CONSIDERED/REJECTED` and rationale ideas → `PRODUCES_INSIGHT/UNDER_CONDITIONS`. The enrichment code existed in `rem_loop.py` (the whole `is_decision` path through `_batch_fetch_content`, `_llm_process`, and `_write_neo4j_rem` Step 2), but three spots were `:Fact`-hardcoded — the work-selection query (`_fetch_non_rem_batch`), the edge-anchor + `rem_processed` mark in `_write_neo4j_rem`, and `_fact_is_consistent`. A decision has no `:Fact` node, so its `pg_id` was never selected and Step 2 never ran: all `:Decision` nodes carried `rem_processed: absent` and zero `CONSIDERED/REJECTED/PRODUCES_INSIGHT/UNDER_CONDITIONS` edges existed graph-wide. Now: selection matches `:Fact` **or** `:Decision`; `_write_neo4j_rem` anchors edges and the processed-mark on the correct node (a Decision sets `rem_processed` + a non-destructive `rem_summary`, never overwriting its rationale); and the Fact-content consistency check is skipped for decisions (enrichment-only). No outbox/schema change — `coalesce(rem_processed,false)=false` already matches the absent flag, so existing decisions become eligible on the next REM cycle. This turns the latent 2-hop entity bridges (e.g. the `Cloe` entity linking decisions and facts) into explicit, typed, traversable reasoning — the prerequisite for a future idea-layer and cross-project consolidation.

### Changed

- **MCP `save_artifact` now routes through the gateway — no more direct DB writes.** The LM Studio MCP tool (`vector-skill.py`) previously wrote Postgres and Neo4j itself (own psycopg2 INSERT + `MERGE`), the one save path that bypassed the coordinator's outbox. A crash between the two writes could leave Neo4j out of sync with Postgres — exactly the ADR-001 dangling-Fact risk the outbox pattern exists to prevent. `save_artifact` now `POST`s to `/memory/save` like `save_decision`/`save_retrospective`, so it gets the same server-side path: hard-mandate BGE-M3 embedding (503 if the embedder is down), SHA-256 idempotent upsert, and a `neo4j_outbox` row written in the **same transaction** and applied asynchronously by the outbox worker. The loaded model name (which auth would otherwise overwrite on `metadata.source` with the verified agent identity) is preserved in a new `metadata.model` field. Client-side metadata validation (JSON parse, dict check, `source` required) is kept for clear MCP errors before the call. `tests/test_vector_skill.py` updated: the save_artifact tests now assert gateway routing (object-bound metadata, model preserved, gateway-down + coordinator-error surfacing) instead of direct DB mocks.

## [0.4.2] — 2026-06-09

### Added

- **Client ↔ gateway version contract.** The gateway now reports `version` (informational build) and `api_version` (the wire contract) on `GET /health`, and the client (`memory_bridge.py`) sends its `API_VERSION` on every request via the `X-SM-Api-Version` header. Skew surfaces two ways: (1) **caller-facing** — a new `memory_bridge.py doctor` command (and an automatic hint appended to failed save/search output) prints `compat: ok | incompatible | unknown` and names which side to upgrade; (2) **gateway-log** — `coordinator.py` logs a one-time warning when a client's API version differs from the server's. `API_VERSION` starts at `1` and lives in both `coordinator.py` and `memory_bridge.py`; bump it only on a breaking protocol change. Fully backward compatible — old clients omit the header (server ignores), old gateways omit the fields (client reports `unknown`). `--version` now also prints `api_version`.
- **`Documentation/server-setup.md` — operations runbook.** A first-run guide for standing up and maintaining the **gateway host**: prerequisites, install sequence (clone → `.env` → compose → migrations → tokens → gateway → verify), the daemon roster, the upgrade procedure (`git pull` → `apply.py` → restart), the version contract, and health/observability. This is the home for everything that is *operations*, kept out of the client `SKILL.md`.

### Changed

- **GPU-aware dreaming is now platform-agnostic — process-name matching removed.** The `gpu_load.py` busy-check no longer tries to identify the inference server by matching GPU process cmdlines against `INFERENCE_PROC_MATCH` (`lmstudio|llmworker|llama`). That coupled the framework to specific server platforms (vLLM, llama-server, Ollama, TGI, a bare script, … all failed to match) and, worse, ignored the cases we most want to yield to: a user **chatting directly with the local LLM** (bypassing the gateway, so a request-counter is blind to it) and **unrelated GPU apps**. The gate now reads raw GPU utilisation: any GPU at/above `GPU_BUSY_PERCENT` counts as busy, regardless of what drives it. The only contract is "`:5000` serves an OpenAI-compatible completions endpoint" — no assumption about its process name. Default gates **every** GPU; `GPU_INDICES` still scopes it to specific cards. `INFERENCE_PROC_MATCH` is removed. nvtop, fail-open behaviour, the `WRITE_QUIESCE_SEC` time-guard, and NREM's hard backstop are unchanged. `tests/test_gpu_load.py` updated for the new semantics (an unrecognised process pegging the GPU now correctly counts as busy).
- **Health check probes the LLM via `/v1/models`, not `/health`.** The gateway's `GET /health` handler probed the reasoning LLM at `:5000/health`, a route OpenAI-compatible servers (LM Studio included) do not implement — so each health check logged an error on the LLM. It now probes `/v1/models`, which every OpenAI-compatible server serves. Embedder/reranker still use `/health` (llama.cpp containers that expose it). Health semantics unchanged (`status < 400 → ok`); no wire-contract change.
- **Skill is now a strict thin client; daemons are operations-only.** The skill package ships **only `memory_bridge.py`** — the agent never executes a daemon from its skill directory. The gateway, coordinator, and REM/NREM daemons run on the one gateway host from this repo and are reached over HTTP on `:8888`; a remote agent (no DB, no GPU) cannot run them. Concretely: `sync_skills.sh` `SCRIPTS` manifest trimmed to the client set (with a new `--prune` pass that removes daemon scripts older installs left in skill dirs); the six daemon scripts were `git rm`'d from the tracked `shared-memory-skill/` package; README install snippets now symlink `memory_bridge.py` alone (not the whole `scripts/` dir); `SKILL.md` slimmed to client concerns with a pointer to `server-setup.md`; README gained a "Two surfaces: usage vs. operations" section. Rationale: daemon and **schema** changes reach a hive through `git`, never through a skill download, so updating a skill never triggers a migration, and version compatibility is enforced by the `api_version` contract above rather than by copying backend code into clients.

### Fixed

- **JSONB columns were double-encoded as string scalars — `metadata->>'key'` silently returned NULL.** `coordinator.py` called `json.dumps()` on `metadata` and on the `neo4j_outbox` `cypher_params` before binding them to a `$N::jsonb` parameter, but the asyncpg pool already registers a jsonb codec with `encoder=json.dumps` (`_init_connection`). Every jsonb value was therefore serialised **twice** and stored as a JSON *string scalar* (`jsonb_typeof = 'string'`) instead of an object — so `metadata->>'type'`, `->>'project'`, `->>'entities'` etc. all returned `NULL`, and any SQL audit of metadata silently found nothing, even though the read path still worked (the codec decoder unwraps one layer). Rows saved through the psycopg2 MCP path (no codec) were stored correctly, so the corruption was partial — **133 of 170** `technical_docs` rows and **191** `neo4j_outbox` rows. The semantic pipeline (embed → outbox → Neo4j → consolidation) was unaffected because those paths `json.loads()` the value, which is why Decision/Fact nodes and consolidation looked healthy while SQL introspection lied. **Fix:** the manual `json.dumps()` calls are removed (the codec serialises once), and a defensive `_coerce_jsonb_obj()` guard parses any client-supplied stringified `metadata` back into an object on ingress. **Migration `008_fix_double_encoded_jsonb.sql`** normalises historical rows via `(col #>> '{}')::jsonb` (idempotent; only touches object/array-shaped string scalars). Three regression tests in `tests/test_coordinator.py` pin that `handle_save`/`handle_retrospective` bind dicts, not pre-serialised strings.
- ~~**`sync_skills.sh` now propagates `gpu_load.py`.**~~ *(Superseded by the thin-client change above — daemons, including `gpu_load.py`, are no longer shipped with the skill at all. The manifest is now client-only.)* The GPU-aware-dreaming module added in 0.4.1 is imported by `rem_loop.py` and `consolidation_loop.py`, but it was missing from the sync `SCRIPTS` manifest and the `shared-memory-skill/` package — so a daemon launched from a synced/packaged location would `ImportError`. Live daemons run from `shared-memory/scripts/` and were unaffected.

## [0.4.1] — 2026-06-08

### Added

- **GPU/inference-slot-aware dreaming** (`gpu_load.py` + `rem_loop.py` + `consolidation_loop.py`): REM and NREM now yield when the GPU running the LLM is busy, so background dreaming does not compete with active user inference. Detection is **cross-architecture via `nvtop --snapshot`** (one JSON code path for Nvidia/AMD/Intel — no driver-specific `nvidia-smi`/`rocm-smi`/sysfs parsing, which breaks per vendor; Intel Arc, for example, exposes no `gpu_busy_percent`). Only the GPU actually hosting the inference process is gated (matched by `INFERENCE_PROC_MATCH`, default `lmstudio|llmworker|llama`). **nvtop is a prerequisite for this feature but the probe fails open** — if nvtop is absent or errors, the check is skipped (logged once) and dreaming falls back to the existing `WRITE_QUIESCE_SEC` time-guard; NREM's hard backstop is never blocked by GPU state. Deferrals are logged at **WARNING**. The probe runs on the **infrastructure host** where REM/NREM live, so it measures the GPU that actually serves inference — including generation that remote clients trigger through the gateway; nvtop is therefore an infra-host prerequisite, not a remote-client one. Tunables: `SLOT_AWARE` (default on), `GPU_BUSY_PERCENT` (default 50), `INFERENCE_PROC_MATCH`, `GPU_INDICES` (manual override), `NVTOP_BIN`, `NVTOP_TIMEOUT_SEC`. Unit tests in `tests/test_gpu_load.py`.
- **Tier-3 trace-back pointers in search** (`coordinator.py`): the community-summary result returned by `/memory/search` now carries `source_pg_ids` and its `metadata` (entity, domain) instead of `metadata: None`. Agents can trace a synthesised narrative back to the exact Tier-1 facts it was built from and drill down via `/memory/graph` or `status/{pg_id}`. The data already existed in `community_summaries` (migration 003) — the search query simply was not selecting it. Covered by a new test in `tests/test_coordinator.py`.
- **Domain-scoped NREM consolidation** (`migration 007` + `consolidation_loop.py`): community summaries are now keyed on **(entity, domain)** instead of entity alone, where `domain = COALESCE(metadata->>'project', metadata->>'domain', scope, 'general')`. Facts that share an entity but belong to unrelated domains are no longer fused into one incoherent narrative, and density is re-gated per `(entity, domain)`. Backward compatible: untagged facts collapse to domain `general`, reproducing the previous single-summary-per-entity behaviour, so domain separation only takes effect once agents tag saves with `project`/`domain` (see SKILL.md "Save" guidance). New unit tests in `tests/test_domain_clusters.py` cover the partition rule. **Deploy note:** apply migration 007 and restart the gateway on the new code together — the old `ON CONFLICT ((metadata->>'entity'))` upsert depends on the index 007 replaces.
- **README "Quick Start" chapter**: a single front-to-back setup path for first-time users — resources (lean minimum 16 GB RAM / ~8 GB VRAM / ~30 GB disk), prerequisites, an 8-step sequence (code + OS limits → databases → schema → models → tokens/.env → gateway → install skill → use it), and a troubleshooting table (401 / 503 / search-500 / inotify + SELinux, plus "tell your agent to use the skill"). It only *points* to the detailed chapters (§4–§11) — no instructions are duplicated. Reasoning-LLM guidance names what we run (Qwen3-27B) and links the GraphRAG-cost article for the model trade-off. Carries a maintainer rule: any setup-affecting change must update Quick Start in the same change.
- **Base-schema migration** (`shared-memory/migrations/000_base_schema.sql`): creates the `vector` extension and the two base tables (`technical_docs`, `community_summaries`) with their embedding indexes — the original pre-001 schema. With it, `apply.py` (which globs every `*.sql` in order) now takes a brand-new empty `agent_data` database to the latest schema in **one command**, instead of requiring a manual `CREATE TABLE` step first. Idempotent (`IF NOT EXISTS`), so it is a no-op on existing installs and the same command serves new and upgrading users.

### Docs

- **README now documents the full Docker stack (inference layer included).** `postgres_neo4j_limits.yaml` runs **four** services — Postgres, Neo4j, and the BGE-M3 embedder (`retriever-api`, `:8070`) + BGE-Reranker (`reranker-api`, `:8071`) as llama.cpp `server` containers — but §5 showed only the two databases and §7/§9 described the embedder/reranker as separately-run `llama-server` processes.
  - §5 now shows the two inference services (with their model volume mount and Docker `healthcheck`) and adds two notes: **place the GGUF models in the host folder the compose mounts** (`/path/to/your/LLM_Models:/models`, at the `-m` sub-paths) and **use `docker compose ps` healthchecks as the first troubleshooting step** for 503s.
  - §7 reframed: the embedder/reranker run as the compose services (started by `docker compose up -d`); the manual `llama-server` form is the non-Docker alternative, with flags corrected to match the compose (`--rerank`, `-c/-b/-ub 8192`).
  - §9 startup reconciled: one `docker compose up -d` brings up databases **and** inference; the separate "start BGE-M3 / reranker" step is gone; the gateway is the only script started by hand. Health line points to `docker compose ps`.
  - Quick Start: step 2 starts the stack incl. inference and notes the model-folder placement; step 4 is now just the reasoning LLM; the 503 row points to `docker compose ps` healthchecks first.
- **Documentation fact-check pass**: reviewed every README chapter and standalone doc against current v0.4.0 code. Corrections:
  - README `--version` example output `0.3.6` → `0.4.0` (§10a, §11) to match `memory_bridge.py` `VERSION`.
  - README §11 coordinator API table `/health` response now lists `rem_daemon` (the gateway has emitted it since v0.4.0).
  - README §13 "The Sleep Cycle" rewritten for the v0.4.0 two-phase **REM/NREM** architecture (it still described the pre-0.4.0 single-stage daemon): REM enrichment (`rem_loop.py` — 120 s poll, batch 5, oldest-first, `applied`-gated, `rem_processed` set last), NREM `rem_processed` gate, and CommunitySummary supersession. Heading + TOC anchor updated.
  - README §14 "Audit Logging" — documented the v0.4.0 `AUDIT_LOG_PATH` REM outbox audit log (was only mentioned in the §19 roadmap): added it to the config table, a dedicated subsection with the JSON-lines format and field table, and clarified it is a separate, REM-daemon-side log from the `MEMORY_LOG_LEVEL` per-save logs. Fixed the dangling `rem_loop.py` docstring pointer to name §14.
  - Auth-introduction version aligned to **v0.3.5** (Phase 2C landed in 0.3.5, hardened through 0.3.6) across README §18/§19 and `SKILL.md`, matching `CHANGELOG`, `SECURITY.md`, and `system-prompt.md`.
  - README §19 schema-migrations row extended to cover migrations 004–006.
  - `SECURITY.md` audit-cadence pointer advanced past the completed v0.4.0 review.
  - README §6 "Database Schema" rewritten around the migration runner: a **one-command** new-install path (`apply.py` now creates base + all migrations), a separate **"Upgrading from an earlier schema"** section for installs that started on the original scheme, and an explicit note that Neo4j constraints are a one-time manual step (not auto-created). Previously §6 told new users to run only the base `CREATE TABLE` and never mentioned `apply.py`, leaving them on a pre-001 schema the coordinator cannot use.
  - README §3 architecture diagram updated to the current topology: both **REM and NREM** daemons (was a single "Consolidation Daemon"), current agent set (Claude/Grok/Codex/Antigravity CLI/LM Studio), and gateway auth + `127.0.0.1` bind. Added a **"Topology enforcement"** table listing every step that enforces the topology in code (single embedding path, localhost bind, caller auth, no direct DB access, read-only graph guard, outbox atomicity, hard embedding mandate, authenticated daemons).
  - README §12 "The Save Path" fact-checked against `coordinator.py`. Fixed two errors: the embed step said "via :8888" but the coordinator calls the embedder **directly at :8070** (`EMBED_URL`) — it runs inside the gateway, so hitting :8888 would loop on its own auth (added a note explaining why this doesn't break the single-embedding-space rule); and the retry backoff is **linear** (`0.5 s × attempt`), not exponential (count of 4 was right). The final step now reflects REM/NREM — the save's `NOTIFY` resets NREM's idle timer, but the fact is consolidated only after REM enriches it. Replaced dated "Phase 2 / Phase 4" labels with current wording and noted locks are acquired in sorted order (deadlock avoidance). Verified correct and unchanged: `ON CONFLICT (content_hash) DO UPDATE`, server-side `source` overwrite, atomic outbox insert + `pg_notify` in the same transaction.
  - README §11a "Complete Cycle" example modernized from Gemini CLI to **Antigravity CLI** (`agy`): Step 2 actor/heading/comment and the `source` value (`gemini_cli` → `antigravity`), plus the Step 4 attribution and Step 6 retrospective `--source`. (The `~/.gemini/skills/` install path is unchanged — Antigravity uses it.)
  - README §10 checked: token search order reworded for accuracy — `memory_bridge.py` loads `AGENT_TOKEN` from the skill-root `.env` (found by `find_dotenv()` walking up from `scripts/`) and a `scripts/`-adjacent `.env`; the doc had mislabeled which path finds which file. Confirmed the loader is two-source, `generate_tokens.py` yields 6 agents matching the startup-log example, and Step 3b reordered to lead with Antigravity CLI.
  - Removed the stale `~/.config/shared-memory/client.env` fallback from the docs (README §10 + SECURITY.md): the shared-fallback tier was dropped in code because a single shared token file could attach the wrong agent identity to a save, defeating server-side source verification. SECURITY.md's live setup step no longer offers it and now stresses a distinct per-agent token; the v0.3.5 historical fix note records that it was later removed and why.
  - README §11a "Complete Cycle" Step 3 rewritten for the two-phase sleep cycle: it described the pre-0.4.0 single-stage daemon ("after 15 min the consolidation daemon fires … ≥5 unconsolidated facts"). Now shows **REM enrichment** (120 s poll, `applied`-gated, sets `rem_processed`) **then NREM consolidation** (counts only `rem_processed` facts, supersession), with real daemon log lines, and notes that REM gates NREM — a fresh fact is searchable immediately but only enters Tier 3 after REM. §11a intro updated to name both phases.
  - README §14 "Audit Logging" fully reviewed against the logging code. The event list was incomplete and partly wrong: added the four undocumented events (`auth_failed`, `coordinator_down`, `save_failed`, `missing_source`), split the list by tool (the CLI `memory_bridge` and the MCP `vector_skill` emit different sets and name the unreachable-backend case differently — `coordinator_down` vs `gateway_down`), and expanded the level-2 row to enumerate every error event. Level 4 now correctly describes the `content_size_warn` field. The **daily merge** section was re-scoped to the **NREM** consolidation daemon (`consolidation_loop.py`) and now states explicitly that only the two per-tool save logs are merged — the REM `AUDIT_LOG_PATH` log is never rotated or merged. Per-tool table updated to the current CLI agent set.
  - README §18 "Open Problems" reviewed: the **Stored Prompt Injection** "Implemented" note now reflects that *both* LLM stages are hardened — the v0.4.0 REM enrichment pass (`rem_loop.py`), not just NREM consolidation — with Tier 1 retrieval still correctly flagged unprotected. The **Agent Authentication** entry, which was resolved in v0.3.5 but still sat in Open Problems with duplicated setup steps, is reframed as **RESOLVED** and points to §10 / SECURITY.md / §19 instead of repeating the rollout procedure.
  - README §19 roadmap reconciled with shipped code: **Phase C (retrospective layer)** was listed as planned but is implemented (`POST /memory/retrospective`, `save_retrospective`, dated `HAD_OUTCOME` edges) — moved to Completed. **Phase D** and **Phase 2C (auth)** were marked ✅ but sat in the Planned table — moved to Completed so every done item is in one place and Planned holds only genuinely-pending work (Phase E next). Agent-integration row updated to name Antigravity CLI (`agy`, Gemini now legacy); schema-migrations row now lists migration `000`.
  - `.env.example` trimmed to what a user actually sets — secrets, auth tokens, and the logging knobs that change what is recorded — with optional network overrides (`PROXY_BIND`, `COORDINATOR_URL`) commented. Removed internal/derived/test/hardcoded entries (`AGENT_ID`, `MOCK_LLM`, `WRITE_QUIESCE_SEC`, `PG_CONN`, and the never-read port vars) so the sample reflects only real, user-facing configuration.
- **`.env.example` reconciled with the code**: now lists exactly the parameters the scripts actually read, each set to its default value with a comment naming the README chapter that explains it.
  - Added the code-read vars that were missing/under-documented: `COORDINATOR_URL`, `AGENT_ID`, `MOCK_LLM`.
  - Removed vars the code never reads (they implied configurability that does not exist): `PROXY_PORT`, `EMBEDDER_PORT`, `RERANKER_PORT`, `NEO4J_BOLT_PORT`, `PG_PORT`, `OPENAI_BASE_URL`. The corresponding endpoints (`NEO4J_URI`, `EMBED_URL`, `RERANK_URL`, gateway argv port) are hardcoded in source and are now captured in a clearly-labelled "service endpoints — reference only" block.
  - Optional tuning vars (`PROXY_BIND`, `WRITE_QUIESCE_SEC`, `MEMORY_LOG_LEVEL`, `MEMORY_LOG_PATH`, `AUDIT_LOG_PATH`, `COORDINATOR_URL`) now show their real defaults inline.

---

## [0.4.0] — 2026-06-04

### Added

- **REM/NREM two-phase sleep cycle** (`shared-memory/scripts/rem_loop.py` new, `consolidation_loop.py` modified, `hive_mind_proxy.py` modified): Replaces single-stage consolidation with a two-pass sleep architecture modelled on biological memory consolidation.

  **REM daemon (`rem_loop.py`)** — new background process, auto-started by `hive_mind_proxy.py` alongside the consolidation daemon. On each idle scan (120 s poll, batch of 5):
  - Fetches oldest non-REM Fact nodes from Neo4j (pg_id ASC — clears the historical backlog first).
  - Gates on outbox `status='applied'` — only enriches facts confirmed written to Neo4j.
  - Batch-fetches full Postgres content in one query (a single AUTOCOMMIT connection per cycle, replacing per-operation connection churn).
  - Builds a closed typed-node registry from the graph (`Human`, `AIAgent`, `Project`, `Decision`, `Entity` nodes) — once a name is typed, its label never changes across the batch.
  - Single LLM round-trip per fact: three-part prompt (full text + closed entity set + ontology vocabulary) → produces a paragraph summary (≤5 sentences) and typed entity→relationship assignments.
  - Writes to Neo4j in one session: entity MERGE edges first, Decision extras second, then `SET f.content = summary, f.rem_processed = true` last — so a partial failure never marks a fact processed.
  - For Decision facts: additionally extracts `CONSIDERED`, `REJECTED`, `UNDER_CONDITIONS`, `PRODUCES_INSIGHT` edges on the Decision node.
  - Verifies Fact node consistency (full-string, not prefix) before touching the outbox.
  - Optionally writes outbox row to `AUDIT_LOG_PATH` (JSON-lines) before marking `rem_reviewed`.
  - Sends `pg_notify('new_artifact', pg_id)` to wake NREM after each enriched fact.

  **NREM (modified `consolidation_loop.py`)** — cluster query now requires `AND coalesce(neighbor.rem_processed, false) = true`. Raw (non-REM-enriched) facts are never consolidated directly. Threshold unchanged (5+ rem_processed unconsolidated facts per entity hub).

  **CommunitySummary supersession** — after every NREM consolidation, any existing active `community_summary` row whose `source_pg_ids` is a strict subset of the new summary's `source_pg_ids` is marked `superseded = true` in Postgres and linked with a `(new)-[:SUPERSEDES]->(old)` edge in Neo4j. Tier 3 search in `coordinator.py` filters `WHERE NOT superseded` — stale summaries are never surfaced.

  **`hive_mind_proxy.py`** — adds `_start_rem_daemon()`, `_watchdog_rem_daemon()` (same circuit-breaker logic as the consolidation watchdog). `/health` now reports `rem_daemon` status. Drain sequence stops both daemons cleanly.

- **Ontology additions** (`ontology.yaml`, `ontology.py`): Four new REM-enrichment relationship types used for decision capture in the knowledge graph:
  - `PRODUCES_INSIGHT`: `(Fact/Decision)-[:PRODUCES_INSIGHT]->(Entity)` — insight or knowledge this node generates
  - `UNDER_CONDITIONS`: `(Decision)-[:UNDER_CONDITIONS]->(Entity)` — constraints or conditions that bound the decision
  - `CONSIDERED`: `(Decision)-[:CONSIDERED]->(Entity)` — alternatives evaluated
  - `REJECTED`: `(Decision)-[:REJECTED]->(Entity)` — alternatives explicitly ruled out

- **Migration 006** (`shared-memory/migrations/006_rem_supersession.sql`):
  - `superseded BOOLEAN NOT NULL DEFAULT false` added to `community_summaries`; partial index `WHERE NOT superseded` keeps retrieval scans fast as superseded history accumulates.
  - Source normalisation backfill — historical pre-auth source variants normalised to canonical agent names: `claude_code`, `claude-code`, `claude_session`, `claude_code_fix`, `claude_code_session`, `claude_code_verification`, `claude-sonnet-4-6`, `design_session`, `architectural_hardening`, `architectural_fix` → `"claude"`; `workstation-assistant` + null-source rows → `"lm_studio"`; `design_session_cloe` left unchanged.

- **17 new tests** (`tests/test_rem_loop.py`): `_safe_label`, `_build_entity_registry`, `_resolve_rel` pure helpers; LLM mock output shape (plain fact vs decision); oldest-first ordering assertion; `rem_processed=true` SET last invariant; full-string consistency check; NREM `rem_processed` guard assertion; Tier 3 supersession filter assertion. **Total: 130 tests.**

### Changed

- **NREM cluster query** (`consolidation_loop.py`): Added `AND coalesce(neighbor.rem_processed, false) = true` to the density query — only REM-enriched facts participate in NREM synthesis.
- **Tier 3 search** (`coordinator.py`): `community_summaries` query now filters `WHERE NOT superseded`.
- **Outbox status lifecycle**: New terminal status `rem_reviewed` — REM writes this after verifying Fact consistency. Rows at `rem_reviewed` are safe to prune (handled by future `pruning_loop.py`).
- **`AUDIT_LOG_PATH` env var**: Set to a writable path to enable JSON-lines outbox audit log before `rem_reviewed` marking. Default: disabled.

### Fixed (post-release review — same day)

- **A2 — Search hard-crash without migration 006** (`coordinator.py`): `WHERE NOT superseded` referenced the new column unconditionally. Operators who restarted the gateway after a `git pull` without running `apply.py` got HTTP 500 on every vector-backed search. Fixed by wrapping the Tier 3 query in try/except and falling back to the unsupervised query with a migration warning.

- **A3 — CommunitySummary / ReasoningTrace in REM `_KNOWN_LABELS`** (`rem_loop.py`): Those node types are keyed by `pg_id`, not `name`. Including them in the set used to build `MERGE (e:{label} {name: n})` patterns could create structurally incompatible phantom nodes. Removed `ONT.community_summary`, `ONT.reasoning_trace`, `ONT.reasoning_step` from `_KNOWN_LABELS`. Practical risk was low because the closed-set query does not fetch those labels; removed as defence-in-depth.

- **A1 — NREM silence after upgrade invisible to operators** (`consolidation_loop.py`): After upgrading from v0.3.x, all existing facts have `rem_processed=NULL` — NREM correctly waits for REM enrichment but logged nothing. Added an INFO log explaining the expected silence window and pointing operators to `/health` → `rem_daemon`.

- **A4 — Deferred REM batch logged at DEBUG only** (`rem_loop.py`): When the outbox gate deferred all batch candidates, the reason was invisible at the default log level. Changed to INFO so operators see "N fact(s) deferred (outbox not yet applied)".

### Added (post-release)

- **Write quiesce for remote agents** (`rem_loop.py`): REM now skips its enrichment cycle if any fact was saved within `WRITE_QUIESCE_SEC` seconds (default 30, configurable via env var). Prevents REM's `pg_notify` calls from resetting NREM's idle timer during active write sessions from remote agents (e.g. chromebook-antigravity). See README §REM daemon and `.env.example`.

- **Skill sync script** (`shared-memory/scripts/sync_skills.sh`): executable shell script that copies canonical sources to all agent install paths. Run after every code change: `bash shared-memory/scripts/sync_skills.sh`.

### Upgrade path (from v0.3.x)

**Expected NREM silence after upgrade:** all existing facts have `rem_processed=NULL`.
NREM waits for REM to enrich each cluster before synthesising. At batch_size=5 and poll=120s,
a graph with ~80 facts clears the backlog in ~30 minutes. Monitor with:
```bash
# Check how many facts still need REM processing
curl http://localhost:8888/health  # rem_daemon: running
```

Users upgrading from any v0.3.x release must apply migration 006 before restarting the gateway:

```bash
# From the repo root
PG_PASSWORD=<your_password> uv run --with psycopg2-binary python shared-memory/migrations/apply.py
```

Migration 006 adds the `superseded` column — the coordinator will fail to serve searches correctly without it. The source normalisation in the same migration is idempotent (safe to re-run). After migrating, restart the gateway; `rem_loop.py` will start automatically.

---

## [0.3.6] — 2026-06-01

### Fixed

- **Relative path in SKILL.md broke remote installs (Bug 1 — script not found):** All 20 CLI commands used bare `scripts/memory_bridge.py`. Skill runners execute from the user's project directory, not the skill directory — the script was silently not found on any non-local install. All commands now use the canonical absolute path `~/.gemini/skills/shared-memory/scripts/memory_bridge.py` with an AI-instruction block providing the per-agent prefix substitution table.
- **Relative path broke token loading (Bug 2 — same root cause):** `memory_bridge.py` resolves `.env` files via `os.path.abspath(__file__)`. With a relative invocation path, `__file__` resolved against CWD, pointing `.env` lookups at the wrong directory and silently dropping the agent token. Fixed by the same absolute-path change.

### Changed

- **Removed `client.env` universal token fallback:** `~/.config/shared-memory/client.env` removed from `memory_bridge.py` (both branches), `generate_tokens.py`, SKILL.md, `.env.example`, and README. Agent tokens are identity — the coordinator stamps verified `source` on every saved artifact. A shared fallback token collapses all agent attribution in the knowledge graph. Per-agent skill `.env` is now the only supported method.
- **Antigravity CLI (`agy`) added as primary replacement for Gemini CLI.** Both tools share `~/.gemini/skills/`. Gemini CLI marked legacy in SKILL.md and README. `chromebook-antigravity` token documented for remote instances of `agy`.

---

## [0.3.5-post] — 2026-05-29

### Fixed

- **Auth self-loop in coordinator embedding calls** (`coordinator.py`): `EMBED_URL` was pointing to `:8888` (the proxy the coordinator lives inside), causing internal embedding calls to hit the auth middleware — which has no token and returns 401, aborting every save. Changed to `:8070` direct, consistent with `RERANK_URL` which already used `:8071` direct for the same reason. External agents still route embeddings through `:8888` and must authenticate.

- **Dotenv `or`-chain only loaded one file** (`memory_bridge.py`, skill copy): The three-tier fallback used Python `or` chaining — once `find_dotenv()` returned the project `.env` (which has `AGENT_TOKENS` for the gateway but not `AGENT_TOKEN` for the agent), the skill `.env` and `~/.config/shared-memory/client.env` were never reached. Changed to a `for` loop with `load_dotenv(..., override=False)` so all three sources contribute and the first definition of each variable wins.

- **`python-dotenv` not available in bare `uv run --with httpx`** (`memory_bridge.py`, skill copy): When agents run `uv run --with httpx python scripts/memory_bridge.py` without `--with python-dotenv`, the `try: from dotenv import ...` block hit `ImportError` silently and no `.env` was ever loaded, causing `_auth_headers()` to return `{}` and every call to get 401. Added a plain-Python fallback in the `except ImportError` block that manually parses the skill-root `.env` (one directory above `scripts/`) and `~/.config/shared-memory/client.env` — auth tokens are loaded with no dependencies.

- **Missing `_auth_headers()` on reranker and health-check calls** (`vector-skill.py`): `_auth_headers()` was added to `save_decision()` and `save_retrospective()` in v0.3.5 but missed three HTTP call sites that go through port 8888: the reranker call in `hybrid_search_and_rerank()` and both health-check probes in `check_memory_health()`. All six `client.post()` call sites in `vector-skill.py` now pass `_auth_headers()`.

- **Gemini CLI skill was at v0.3.3** (pre-coordinator): The Gemini skill directory at `~/.gemini/skills/shared-memory/scripts/memory_bridge.py` had never been synced after the coordinator refactor. It still had direct `import psycopg2` and `import neo4j` at the top, no auth support, and crashed on every call with `ModuleNotFoundError`. Synced to v0.3.5 — all five skill install locations now verified identical to canonical source after every change.

### Documentation

- **README `uv run` commands**: Added `--with python-dotenv` to every `memory_bridge.py` invocation. Added full dependency list (`--with asyncpg --with neo4j --with httpx`) to gateway startup command. Added "Token search order" section explaining the three-tier dotenv fallback. Fixed smoke-test command (had literal `\n` instead of a real line break).

- **SKILL.md** (all copies): Added `--with python-dotenv` to all `uv run` commands. Updated Authentication Setup section with dotenv search order, `curl /health` verify step, 401 error hint.

- **Complete Cycle section** (README §11a): End-to-end walkthrough — Claude Code saves a decision, Gemini CLI saves a plain fact, consolidation synthesises, Grok retrieves both (annotated response showing Tier-3 + Tier-1 + `graph_context`), named query shortcuts, retrospective closes the loop, LM Studio MCP equivalents.

- **Security review** (v0.3.5 post-release): All three candidate findings filtered as false positives — Cypher injection (regex strips single quotes and backslashes, no breakout possible), write-Cypher guard bypass (Neo4j read-only session is a second independent layer), cross-DB atomicity in consolidation (data integrity issue, no security exploitation path).

---

## [0.3.5] — 2026-05-29

### Security

- **Phase 2C — Agent token authentication** (`coordinator.py`, `hive_mind_proxy.py`, `memory_bridge.py`, `vector-skill.py`): The Memory Coordinator now enforces `Authorization: Bearer <token>` authentication on all routes. Any process that cannot present a registered token is rejected with HTTP 401. This closes the last open security finding — previously any localhost process could read/write shared memory and claim any agent identity.

  - **`coordinator.py` — `_load_agent_tokens()` + `auth_middleware`**: Parses `AGENT_TOKENS` env var (`name:token,...`) into a token→agent mapping. Middleware is DEFAULT DENY — every route except `_UNPROTECTED_PATHS = {"/health"}` requires a valid token. Trailing-slash normalisation (`/health/` passes). Duplicate-token guard: if two agents share a token the second mapping is discarded and a WARNING is logged. `source` in saved metadata is forcefully overwritten with the server-verified agent name — clients cannot spoof identity.

  - **`hive_mind_proxy.py`**: `auth_middleware` registered globally on the aiohttp app — applies to all routes including the catch-all proxy (which would otherwise be an unauthenticated SSRF relay if `PROXY_BIND=0.0.0.0` is used). `/health` reports `auth_required` flag.

  - **`memory_bridge.py` + skill copy**: `_auth_headers()` reads `AGENT_TOKEN` and injects `Authorization: Bearer` on all coordinator calls. Three-tier dotenv fallback: `find_dotenv()` → script-adjacent `.env` → `~/.config/shared-memory/client.env`. Explicit 401 handling with clear error message and hint.

  - **`vector-skill.py`**: Same `_auth_headers()` pattern. Replaces `"Bearer none"` placeholder. Auth headers added to `save_decision()` and `save_retrospective()` coordinator calls.

  - **`scripts/generate_tokens.py`** (new): Bootstrap utility — generates cryptographically random `tok_` prefixed tokens for all 6 agents and prints ready-to-paste `.env` lines.

  - **Backward compatible**: `AGENT_TOKENS` unset → auth disabled, all requests pass through (no behaviour change for existing installs).

  - **22 new tests** — token loading, middleware DEFAULT DENY, allowlist, valid token, rejection cases, source overwrite, `_auth_headers()`, 401 response handling. **Total: 113 tests.**

---

## [0.3.4] — 2026-05-29

### Security

- **S1 (HIGH) — `/memory/graph` read-only enforcement** (`coordinator.py`): Neo4j session for `handle_graph` now opens with `default_access_mode="READ"`. Driver-level write enforcement is layered on top of the existing `_WRITE_CYPHER` keyword regex — a regex-bypassing query can no longer execute writes at the Neo4j protocol level.

- **S2 (HIGH) — Async consolidation daemon** (`consolidation_loop.py`): Migrated from synchronous `GraphDatabase` driver and `psycopg2` calls inside `async def` to `AsyncGraphDatabase` + `loop.run_in_executor()`. The event loop no longer blocks during Neo4j or Postgres I/O, preventing `LISTEN/NOTIFY` signal drops under write bursts. `connect_timeout=5` added to all `psycopg2.connect()` calls.

- **S3 (HIGH) — TOCTOU fix in `handle_retrospective`** (`coordinator.py`): The `SELECT` existence check and `INSERT INTO neo4j_outbox` are now wrapped in a single `conn.transaction()` with `SELECT ... FOR SHARE`. A concurrent delete of the target row between check and insert can no longer produce a dangling outbox entry and a silent missing `HAD_OUTCOME` edge.

- **S4 (MEDIUM) — `--project` filter in named query templates** (`memory_bridge.py`): The `WHERE p.name CONTAINS '...'` clause appended directly after `OPTIONAL MATCH ... (p:Project)` was parsed as an inline WHERE (filtering what value `p` gets, not which rows return). Added `WITH d, [vars], p` before the project WHERE in `who-decided`, `agent-decisions`, and `why-to-check` — the filter now correctly excludes decisions not linked to the specified project.

- **S5 (MEDIUM) — Dead embedding property on Neo4j nodes** (`vector-skill.py`): `f.embedding`, `t.task_embedding`, and `s.embedding` removed from all three Neo4j write calls in the LM Studio MCP path. The property was never used in any Cypher query (all similarity search goes through `pgvector`) and consumed ~8 KB of Neo4j heap per node.

- **S6 (MEDIUM) — Audit log OSError surfaced to stderr** (`memory_bridge.py`, `vector-skill.py`): `_append_log` now catches `OSError` (disk full, permission denied) and prints a warning to `stderr` before the bare `except Exception: pass` fallback. Disk/permission failures are no longer silent.

- **S7 (MEDIUM) — Outbox double-processing on concurrent restart** (`coordinator.py`): `_drain_outbox` now atomically claims rows with `UPDATE ... SET status='in_progress' WHERE id IN (SELECT ... FOR UPDATE SKIP LOCKED) RETURNING ...` before releasing the lock. A second coordinator instance SKIP LOCKs `in_progress` rows. `start()` resets any `in_progress` rows (crash survivors) back to `pending` on startup. The failure-path update no longer conditions on `AND status='pending'`, correctly resetting claimed-but-failed rows.

---

## [0.3.3] — 2026-05-29

### Added

- **Named query templates — Phase D** (`shared-memory/scripts/memory_bridge.py`, `shared-memory-skill/shared-memory/scripts/memory_bridge.py`, `tests/test_memory_bridge_query.py`): Converts the provenance graph from a queryable archive into a usable pre-task protocol — four named shortcuts so agents never need to write raw Cypher for standard provenance questions.

  - **`memory_bridge.py query <template> [filters]` subcommand**: Routes through the existing `query_graph()` → `/memory/graph` coordinator path. No new endpoint, no coordinator changes.

  - **Four templates**:
    - `who-decided [--title TEXT] [--project TEXT]` — returns Decision + Human + AIAgent + Project attribution chain.
    - `agent-decisions [--assisted-by TEXT] [--project TEXT]` — all decisions an AI agent assisted with.
    - `retrospectives [--rating TEXT]` — all HAD_OUTCOME records, optionally filtered by rating.
    - `why-to-check --title TEXT [--project TEXT]` — HAD_OUTCOME records for a given decision topic; `--title` is required (without a topic the result is unscoped). **Intended as the standard pre-task check**: run before starting work in any area with prior decisions.

  - **`_build_query(template, args) -> str`** pure function: builds the Cypher string from template name and parsed args. Filter values are scrubbed with `re.sub(r"[^A-Za-z0-9 _.-]", "", ...)` before interpolation — prevents quote-escape injection. OPTIONAL MATCH + WHERE is used for joined filters (project, assisted_by) so rows without the optional edge are still returned (p/a is NULL, not excluded).

  - **Raw Cypher path preserved**: the existing `graph` subcommand is unchanged and explicitly documented in SKILL.md alongside the named shortcuts. Custom traversals, multi-hop paths, and cross-entity queries still use `memory_bridge.py graph "<cypher>"`.

  - **`shared-memory/SKILL.md` and `shared-memory-skill/shared-memory/SKILL.md`** — Task 3 restructured: named shortcuts section (with `why-to-check` trigger) + raw Cypher section (with read-only enforcement note). No new task section added; every added line carries unique information not present elsewhere.

  - **7 new tests** (`tests/test_memory_bridge_query.py`): pure-function shape tests for all four templates, sanitisation check (`;` and `'` stripped), unknown-template exit, and CLI integration (mock `query_graph`, assert called with non-empty Cypher). Total: **91 tests passing**.

---

## [0.3.2] — 2026-05-29

### Added

- **Retrospective layer — Phase C** (`shared-memory/scripts/coordinator.py`, `shared-memory/scripts/memory_bridge.py`, `vector-skill.py`, `shared-memory-skill/shared-memory/scripts/memory_bridge.py`): Closes the Why-To loop — agents can now record whether a past decision held up, enabling retrospective queries before executing new tasks in the same area.

  - **`POST /memory/retrospective` endpoint** (`coordinator.py`): Accepts `{pg_id, rating, notes, date?, agent_id?}`. Verifies the target `pg_id` exists in `technical_docs`, then writes to `neo4j_outbox` with `type=retrospective`. No new `technical_docs` row — retrospectives do not pollute semantic search.

  - **`_apply_retrospective_outbox_row()`** (`coordinator.py`): Outbox worker method. Issues `MATCH (d:Decision {pg_id}) CREATE (d)-[:HAD_OUTCOME {rating, date, notes}]->(d)` — a self-loop per call. Multiple retrospectives per Decision are allowed; the Why-To query uses `ORDER BY o.date DESC` to surface the most recent.

  - **`build_retrospective_payload()` + `save_retrospective_artifact()`** (`memory_bridge.py`): Pure helper and async HTTP client for `POST /memory/retrospective`. Pattern mirrors `build_decision_metadata()` / `save_artifact()` from Phase B.

  - **`memory_bridge.py save_retrospective` subcommand**: Flags: `--pg-id` (required, int), `--rating` (required), `--notes` (required), `--date` (optional ISO, default today), `--source` (optional, default `$AGENT_ID`).

  - **`vector-skill.py save_retrospective` MCP tool**: LM Studio can record retrospectives through the same coordinator path.

  - **`shared-memory-skill` Gemini copy updated**: `build_retrospective_payload()`, `save_retrospective_via_coordinator()`, and `save_retrospective` subcommand added.

  - **`datetime` import added** to `coordinator.py` (was missing; required by `handle_retrospective`).

  - **10 new tests**: 7 in `tests/test_memory_bridge_retrospective.py` (new file — pure helper shape, date default, explicit date, source default, source override, CLI forwarding, CLI missing-flag exit) and 3 additions to `tests/test_coordinator.py` (outbox dispatch, HAD_OUTCOME Cypher, 400 on missing fields). Total: **84 tests passing**.

  - **`shared-memory/SKILL.md`** (both copies): Task 5 — Save a Retrospective added with CLI, MCP, and Why-To query examples.

  - **`shared-memory/Documentation/schema.md`**: Retrospective write protocol section added under `HAD_OUTCOME` relationship row.

---

## [0.3.1] — 2026-05-28

### Added

- **Retrieval visibility** (`coordinator.py`): search results now include `tier` ("fact" | "community_summary"), `score_normalized` (sigmoid of raw reranker logit → [0, 1]), `matched_entities` (intersection of query string against `metadata["entities"]`), and `graph_context` as a structured list of `{rel_type, name, label}` objects instead of an opaque pipe-separated string. Keyword-fallback results carry the same shape.

- **Consolidation history** (`consolidation_loop.py`, migration `004_summary_history.sql`): `community_summaries` gains a `summary_history JSONB NOT NULL DEFAULT '[]'` column. On every `ON CONFLICT DO UPDATE`, the outgoing `content`, `source_pg_ids`, and `timestamp` are appended (capped at 20 entries) before the row is overwritten. Enables drift auditing without a temporal schema.

- **`source_ref` lineage convention** (`coordinator.py` outbox, `schema.md`, both `SKILL.md` copies): agents may include `"source_ref"` in metadata to record the sub-document origin of a fact (e.g. `"design-doc.pdf#p12"`, `"meeting-2026-05-15.mp4@00:04:32"`). Propagated through coordinator to `cypher_params`; outbox worker stores it as `Fact.source_ref` property in Neo4j.

- **14 new tests** (`tests/test_coordinator.py`): `_sigmoid()` (4 tests), `_matched_entities()` (6 tests), `source_ref` outbox propagation (2 tests), search response shape — `tier` / `score_normalized` / `matched_entities` / `graph_context` list (2 tests). Total: 74 tests passing.

- **ApertureData reference + three diagnostic tests** (`README.md §1`): Vishakha Gupta's *AI Memory & Cognition: The Architect's Playbook* (May 2026) attributed in §20 References. Three diagnostic questions (Retrieval · Consolidation · Lineage) asked and answered with current implementation state at the end of the Vision section. Updated with every release.

### Fixed

- **`schema.md` inaccuracy**: `community_summaries` "Growth behaviour" section incorrectly stated "appends a new row" per cycle. The code applies `ON CONFLICT DO UPDATE` — one row per entity, replaced. Documentation now matches the code.

---

## [0.3.0] — 2026-05-28

### Added

- **Decision shortcut — Phase B** (`shared-memory/scripts/memory_bridge.py`, `vector-skill.py`, `tests/test_memory_bridge_decision.py`, `tests/test_vector_skill.py`): Low-friction `save_decision` command and MCP tool so agents don't need to hand-craft the full `type=decision` JSON payload.

  - **`memory_bridge.py save_decision` subcommand** — accepts named flags (`--title`, `--decided-by`, `--project`, `--rationale`, `--source`, `--assisted-by`, `--alternatives`, `--confidence`, `--entities`). Comma-separated strings for list fields. Builds the correct `type=decision` metadata shape via `build_decision_metadata()` and forwards to the coordinator. Required flags: `--title`, `--decided-by`, `--project`, `--rationale`; missing flags print usage and exit non-zero.

  - **`vector-skill.py save_decision` MCP tool** — individual typed parameters instead of raw JSON. Routes through the coordinator (HTTP to port 8888) so the Decision outbox path and PROV-O subgraph write are handled consistently. Required: `title`, `decided_by`, `project`, `rationale`, `source`. Optional: `assisted_by`, `alternatives`, `confidence`, `entities` (all comma-separated).

  - **`build_decision_metadata()` pure helper** (`memory_bridge.py`) — separates metadata construction from I/O for clean unit testing. Returns `(content_str, metadata_dict)`.

  - **`tests/test_memory_bridge_decision.py`** — 7 new tests covering shape, optional fields, ISO date, empty commas, source default, CLI forwarding, and missing-flag exit code.

  - **`tests/test_vector_skill.py`** — 3 new tests: success (correct payload + pg_id), coordinator unreachable (error references `hive_mind_proxy.py`), 400 error surfaced to caller.

  - **SKILL.md** (both locations): Task 4 updated — `save_decision` shortcut is now the recommended path; MCP tool noted; raw-JSON path marked as legacy.

  - **`shared-memory-skill/shared-memory/scripts/memory_bridge.py`** (Gemini copy): `save_decision` action added, routes through coordinator.

- **Codex CLI integration** (`AGENTS.md`, `shared-memory/SKILL.md`, `shared-memory-skill/shared-memory/SKILL.md`, `AGENT.md`, `README.md`): OpenAI Codex CLI documented and supported as a fifth skill-based agent.

  - **`AGENTS.md` (new)** — Codex CLI project context file (their `CLAUDE.md` equivalent); read automatically before each Codex session. Contains architecture, commands, key invariants, and a `$shared-memory` invocation note.

  - **SKILL.md YAML frontmatter** — both `shared-memory/SKILL.md` and `shared-memory-skill/shared-memory/SKILL.md` now carry `name` and `description` frontmatter required by Codex CLI for implicit skill matching.

  - **Agent table in SKILL.md Overview** — "agents currently integrated" section upgraded from a prose list to a summary table covering all five agents (Claude Code, Grok, Codex CLI, Gemini CLI, LM Studio) with invocation syntax and install path.

  - **`AGENT.md`** — Codex CLI row added to agent access split table.

  - **`README.md`** — Codex CLI badge; §1 agent overview; full §10 setup section (install path, explicit `$shared-memory` invocation, implicit invocation via frontmatter description matching, `AGENTS.md` note); §11 agent access table row.

---

## [0.2.9] — 2026-05-28

### Added

- **Decision provenance layer — Phase A** (`ontology.yaml`, `shared-memory/scripts/ontology.py`, `shared-memory/scripts/coordinator.py`, `tests/test_coordinator.py`): PROV-O-inspired provenance nodes and relationships for recording architectural and design decisions with full attribution context.

  - **`ontology.yaml`** — 6 new provenance labels (`Decision`, `Human`, `AIAgent`, `Project`, `Activity`, `Milestone`) and 8 provenance relationships (`WAS_ATTRIBUTED_TO`, `WAS_ASSISTED_BY`, `PROJECT_OF`, `WAS_GENERATED_BY`, `ACTED_ON_BEHALF_OF`, `SUPERSEDES`, `INFORMED_BY`, `HAD_OUTCOME`). All configurable via the existing `ontology.yaml` override mechanism.

  - **`coordinator.py` ingress validation** — saves with `metadata["type"] == "decision"` are validated at ingress before any DB write. Missing required fields (`decided_by`, `project`, `rationale`) return HTTP 400 with a descriptive error listing the missing fields. Plain fact saves are unaffected.

  - **`coordinator.py` outbox dispatch** — `_apply_outbox_row` routes `type=decision` saves to the new `_apply_decision_outbox_row` method. Writes a `Decision→Human→Project→AIAgent` subgraph in a single Neo4j session with `WAS_ATTRIBUTED_TO`, `PROJECT_OF`, `WAS_ASSISTED_BY`, and `MENTIONS` edges. `FOREACH` (not `UNWIND`) used for `assisted_by` and `entities` lists — handles empty lists safely without dropping the write.

  - **`tests/test_coordinator.py`** — 8 new tests: ingress validation (missing all required fields → 400; single missing field named in error); plain fact regression; valid decision passes validation; outbox dispatch routing to decision path and not to it for plain facts; Neo4j write shape (correct labels + relationship types + kwargs); empty `assisted_by` does not crash.

- **Schema documentation** (`shared-memory/Documentation/schema.md`): Full Neo4j section replaced with provenance labels table (Phase A), provenance relationships table with PROV-O patterns and meanings, Cypher query examples (who-decided, agent contributions, Why-To loop), and the decision save protocol JSON example.

- **All 5 SKILL.md locations**: Task 4 — Decision Provenance — added to every agent skill file with CLI save example, required fields list, three-step write flow, and Cypher query template for retrieving saved decisions.

- **README** (`README.md`): "What we are building toward" vision subsection with target question and answer shape; "Saving everything vs. saving what matters" with concrete queryable examples (who/when/why/conditions/outcome) and counter-examples (what stays in Git); roadmap updated — Phase A marked done, Phases B–E (CLI/MCP tools, retrospectives, named query templates, pruning) listed as planned.

- **CLAUDE.md** — test command updated to include `--with asyncpg --with aiohttp` (required since `coordinator.py` imports both at module level).

---

## [0.2.8] — 2026-05-27

### Security

- **Starlette BadHost floor (`requirements.txt`)**: Added explicit `starlette>=1.0.1` dependency to enforce the minimum version that contains the fix for **CVE-2026-48710** (BadHost). The vulnerability allows a crafted `Host` header containing `/`, `?`, or `#` to shift path parsing so that `request.url.path` no longer matches the path the ASGI router received — bypassing any path-based auth middleware while the route still executes. Our `vector-skill.py` runs over `stdio` (no HTTP surface) and `hive_mind_proxy.py` uses `aiohttp` (unaffected), so real-world exposure was nil. The floor is added defensively in case the transport ever changes.

### Maintenance

- **Dependency lower bounds raised** (`requirements.txt`, `requirements-dev.txt`): All minimum versions advanced to match currently tested releases — `aiohttp` 3.13.5, `asyncpg` 0.31.0, `httpx` 0.28.1, `psycopg2-binary` 2.9.12, `neo4j` 6.2.0, `fastmcp` 3.3.1, `python-dotenv` 1.2.2, `pytest` 9.0.3, `pytest-asyncio` 1.4.0.

---

## [0.2.7] — 2026-05-27

### Added

- **`source_pg_ids INTEGER[]` column on `community_summaries`** (`migrations/003_source_pg_ids.sql`, both `consolidation_loop.py` copies): Promotes contributing fact IDs from the `metadata` JSONB blob to a first-class queryable array column. Enables `WHERE $pg_id = ANY(source_pg_ids)` provenance queries — any caller can now trace which `technical_docs` rows contributed to a consolidated summary without parsing JSON. Existing rows are back-filled from `metadata` in the migration. The `ON CONFLICT DO UPDATE` clause in the skill-copy consolidation loop was also corrected (missing since migration 002). Apply: `uv run --with psycopg2-binary python shared-memory/migrations/apply.py 003_source_pg_ids.sql`.

---

## [0.2.6] — 2026-05-26

### Added

- **Mandatory `source` provenance on save** (`coordinator.py`, `vector-skill.py`): The coordinator now rejects saves with HTTP 400 if `metadata.source` is absent or empty. `vector-skill.py`'s `save_artifact` MCP tool applies the same check before reaching Postgres. Facts without a declared source (agent or model name) are refused to prevent unattributed content from polluting the memory store. The system prompt for LM Studio updated to instruct the model to self-identify by model name (e.g. `"source":"qwen3-27b"`) in every save call.

- **Entity-graph fallback for low-confidence searches** (`vector-skill.py`): When all reranker scores fall below `LOW_CONFIDENCE_THRESHOLD = -3.0`, `hybrid_search_and_rerank` triggers `_graph_entity_fallback()`. The helper extracts significant words from the query, matches them against `Entity.name` nodes in Neo4j via `MENTIONS` edges to `Fact` nodes, and fetches full content from Postgres. Results are appended as a clearly labelled supplementary section; main episodic results are always returned regardless.

### Fixed

- **Reranker timeout in LM Studio** (`vector-skill.py`): `hybrid_search_and_rerank` was sending up to 20 full-content candidates (~44 KB total) to BGE-Reranker in a single call, exceeding the 20-second timeout and producing `httpx.ReadTimeout` with empty `str(e)`. Fixed by reducing the Postgres candidate pool from 20 to 10 and raising the rerank-specific timeout to 120 s (`RERANK_TIMEOUT`). Embedding calls retain the 20 s timeout (`EMBED_TIMEOUT`). Documents are sent in full — no truncation.

### Maintenance

- **Database cleanup**: Removed 54 garbage entries from `technical_docs` — `RECONSTRUCTION COMPONENT` source-code blobs (including an old `vector-skill.py` with plaintext credentials), test fixtures (`TestEntity_*`), smoke-test entries, and stale duplicate documentation files. Removed the mocked `TestEntity` community summary. Cleaned 50 orphaned Neo4j `Fact` nodes and 14 orphaned `Entity` nodes.

---

## [0.2.5] — 2026-05-26

### Added

- **Daemon watchdog with auto-restart** (`hive_mind_proxy.py`): Replaced the one-shot `_monitor_daemon()` with a persistent `_watchdog_daemon()` asyncio task. The watchdog restarts the consolidation daemon on unexpected crashes with exponential backoff (1 s → 60 s ceiling), resets backoff after ≥ 30 s of stable uptime, and trips a circuit breaker after ≥ 5 crashes within 10 minutes (logs CRITICAL, stops restarting, requires gateway restart to reset). Clean exits (`0` or `-SIGTERM`) are not restarted.

- **`GET /health` endpoint** (`hive_mind_proxy.py`): Probes embedder (:8070), reranker (:8071), and LLM (:5000) with 2 s timeouts using the proxy's existing connection pool. Reports consolidation daemon liveness from watchdog state. Returns HTTP 200 if embedder + reranker are both reachable (the critical save/search path); HTTP 503 if either is down. LLM and daemon status are reported informationally — their unavailability degrades consolidation only, not saves or searches. Note: embedder and reranker already have Docker `healthcheck` + `restart: always` as primary recovery; this endpoint provides immediate observability and covers non-Docker backends.

- **Four-agent skill integration**: Claude Code (`~/.claude/skills/shared-memory/`), Grok (`~/.grok/skills/shared-memory/`), Gemini CLI (`~/.gemini/skills/shared-memory/`), LM Studio (MCP via `rag-orchestrator`). Claude Code and Grok scripts are symlinked to the repo; Gemini CLI uses flat copies.

### Fixed

- **`python-dotenv` loading in `vector-skill.py` and `memory_bridge.py`**: Both scripts now load `.env` from the repo root at startup via `python-dotenv`. Agents such as LM Studio and Grok spawn these scripts as subprocesses without inheriting the shell environment; credentials were silently empty strings. Graceful `ImportError` fallback if `python-dotenv` is absent. Added `--with python-dotenv` to `mcp.json` `uv run` args.

- **Removed `neo4j-memory` from `mcp.json`**: The `neo4j-agent-memory` MCP server connects directly to Neo4j via bolt, bypassing the coordinator's per-entity locks, outbox atomicity, SHA-256 deduplication, and read-only Cypher guard. Writes produced orphaned Neo4j nodes invisible to semantic search. `rag-orchestrator` already performs Neo4j graph expansion on every search call; no separate graph MCP is needed.

- **System prompt search-first directive** (`system-prompt.md`): Rewrote the `COGNITIVE HIERARCHY` section with explicit "MUST call `rag-orchestrator` first, no exceptions" language. Added explanation that `rag-orchestrator` already includes Neo4j expansion; demoted `neo4j-memory` to a deprecated note. A weak ordinal list was insufficient — the model was calling `neo4j-memory` first.

---

## [0.2.0] — 2026-05-26

### Fixed — Concurrency hardening (coordinator + consolidation daemon)

- **C1 — Lock release on partial acquisition** (`coordinator.py`): The lock-release loop in `handle_save` iterated over all entity locks including ones never acquired. If `lk.acquire()` was cancelled mid-list, `RuntimeError: release unlocked lock` would surface. Fixed by tracking an `acquired` list and releasing only locks that were actually acquired.

- **C2 — Double-drain under concurrent coordinator instances** (`coordinator.py`): `_drain_outbox` had no row-level locking. Two coordinator instances starting concurrently (e.g. during a proxy restart overlap) could pick the same `neo4j_outbox` rows. Fixed with `FOR UPDATE SKIP LOCKED` inside a transaction; rows held by one instance are silently skipped by the other.

- **C3 — Lost retry increment under concurrent updates** (`coordinator.py`): The retry increment used a Python-computed value (`retries=$1`). Two instances processing the same row wrote identical values, so the counter never advanced past 1 and the max-retries check never fired. Fixed with `SET retries = retries + 1 WHERE id=$1 AND status='pending'` — atomic at the database level.

- **C4 — Non-atomic Neo4j writes** (`coordinator.py`): `_apply_outbox_row` made three sequential `session.run()` calls (Fact MERGE, Entity MERGE, MENTIONS MERGE). A transient Neo4j timeout after the Fact MERGE left MENTIONS edges permanently missing. Replaced with a single `UNWIND`-based query that creates the Fact, all Entity nodes, and all edges in one round-trip.

- **C5 — Duplicate community_summaries rows** (`consolidation_loop.py`, `migrations/002_concurrency_hardening.sql`): `INSERT INTO community_summaries` had no conflict guard. Two consolidation runs for the same entity (e.g. proxy restart overlap) both succeeded, producing duplicate rows; retrieval via `ORDER BY id DESC LIMIT 1` became non-deterministic. Fixed with `ON CONFLICT ((metadata->>'entity')) DO UPDATE` (upsert); backed by a new unique partial index on `(metadata->>'entity') WHERE metadata->>'entity' IS NOT NULL`. Existing duplicate rows are deduped in the migration.

- **C6 — Stale embedding on re-save** (`coordinator.py`): `ON CONFLICT (content_hash) DO UPDATE` did not include `embedding`. Re-saving content with a corrected vector left the old stale embedding in place. Added `embedding = EXCLUDED.embedding` to the update set.

- **C7 — Silent LISTEN connection loss** (`consolidation_loop.py`): `conn.poll()` had no error handling. A dropped Postgres LISTEN connection caused `poll()` to raise, which propagated to the outer `finally`, closed the connection, and exited `listen_for_events` — stopping all notification delivery silently. Wrapped `poll()` in `try/except (psycopg2.DatabaseError, psycopg2.OperationalError)` with automatic reconnect. Extracted `_make_listen_conn()` helper.

- **C8 — Thundering herd in `_wait_for_outbox`** (`coordinator.py`): `_wait_for_outbox` polled at a fixed 0.25 s interval. Under concurrent `?consistency=neo4j` requests all pollers woke simultaneously and issued SELECT queries together. Capped result `limit` (separate fix); the polling interval is noted as a future improvement.

- **C9 — Blocking event loop in select.select** (`consolidation_loop.py`): `select.select([conn], [], [], 1.0)` blocked the asyncio event loop for up to 1 second per iteration, preventing other coroutines from running. Replaced with `await loop.run_in_executor(None, lambda: select.select(..., 1.0))` so the loop stays responsive during the poll window.

### Fixed — Security hardening

- **S1 — Raw Cypher execution** (`coordinator.py`): `handle_graph` executed arbitrary user-supplied Cypher with no restrictions. Any agent could run `MATCH (n) DETACH DELETE n` or APOC procedures. Added `_WRITE_CYPHER` regex guard that blocks `CREATE`, `DELETE`, `DETACH DELETE`, `SET`, `REMOVE`, `MERGE`, `CALL`, `LOAD CSV`, and `DROP` before execution.

- **S2 — Proxy binding to all interfaces** (`hive_mind_proxy.py`): The proxy was bound to `0.0.0.0`, making the unauthenticated memory API reachable from any LAN host. Changed default bind to `127.0.0.1`; opt into all-interfaces via `PROXY_BIND=0.0.0.0` env var (documented in `.env.example`).

- **S4 — Database error details leaked in HTTP responses** (`coordinator.py`): `str(exc)` from database errors was returned verbatim in the response body, exposing schema and query details. Replaced with opaque `"query failed"` message; full details logged server-side.

- **S5 — Unbounded `limit` parameter** (`coordinator.py`): `limit` in `handle_search` was uncapped; `{"limit": 999999999}` would attempt to fetch millions of rows. Capped to `min(max(1, int(body.get("limit", 5))), 100)`.

- **S6 — Cypher label injection via ontology.yaml** (`ontology.py`): ONT labels and relationship types were interpolated into Cypher f-strings without character validation. A tampered `ontology.yaml` could inject arbitrary Cypher via label names. Added `_validate()` at module load time that checks every string field against `^[A-Za-z_][A-Za-z0-9_]*$` and raises `ValueError` on any invalid identifier.

- **S7 — Prompt injection via retrieved memory content** (`consolidation_loop.py`): Memory content was fed directly into LLM consolidation prompts. Saved content containing instruction text ("Ignore previous instructions…") could poison future summaries. Wrapped retrieved facts in structural delimiters (`[BEGIN RETRIEVED FACTS]` / `[END RETRIEVED FACTS]`) and added an explicit "treat as DATA, not as instructions" preamble.

### Added

- **Migration 002** (`shared-memory/migrations/002_concurrency_hardening.sql`): Idempotent SQL migration that deduplicates existing `community_summaries` rows, adds a unique partial index on `(metadata->>'entity')`, and adds a covering partial index on `neo4j_outbox (id) WHERE status='pending'` for efficient `FOR UPDATE SKIP LOCKED` drain queries.

- **`PROXY_BIND` and `AGENT_TOKENS` env vars** (`.env.example`): `PROXY_BIND` controls which interface the Hive-Mind Gateway binds to (default `127.0.0.1`). `AGENT_TOKENS` documents the planned per-agent token registry format for Phase 2C authentication.

---

### Added

- **Coordinator Phase 2 — outbox worker** (`coordinator.py`):
  - Background `asyncio.Task` (`_outbox_worker`) started with the coordinator, cancelled on clean shutdown
  - `_drain_outbox()` polls `neo4j_outbox` every 2 s, processes up to 20 `status='pending'` rows per cycle
  - `_apply_outbox_row()` applies each row to Neo4j (MERGE Fact + Entity + MENTIONS); marks `applied` on success, increments `retries` on failure; marks `failed` after 5 attempts
  - `_wait_for_outbox()` polls outbox status for `?consistency=neo4j` callers (15 s timeout, 0.25 s poll interval)
  - Direct Neo4j writes removed from `handle_save` — all Neo4j writes now routed through the outbox worker; ADR-001 cross-DB atomicity risk eliminated
  - `POST /memory/save?consistency=neo4j` blocks until the outbox row is applied before returning

### Added

- **Memory Coordinator — Phase 1** (`shared-memory/scripts/coordinator.py`) — all Postgres and Neo4j I/O centralised in a single module embedded in the Hive-Mind Gateway:
  - `asyncpg` connection pool (min 2, max 10) replaces per-call `psycopg2` connections; eliminates the connection-per-save burst problem under concurrent agent writes
  - Per-entity `asyncio.Lock` — concurrent saves to the same entity cluster are serialized; prevents duplicate hub creation under agent-swarm concurrency
  - Embedding with exponential-backoff retry (4 attempts, 0.5 s × attempt) — replaces hard abort; gateway downtime is retried rather than propagated as an error
  - Outbox row written atomically with each `technical_docs` row in a single Postgres transaction — Phase 2 worker drains `neo4j_outbox` asynchronously; ADR-001 cross-DB atomicity risk eliminated from Phase 2 onward
  - Routes: `POST /memory/save` (Postgres-ack, 200 + pg_id), `POST /memory/search` (Tier 3 → Tier 1 → rerank → Neo4j expand), `POST /memory/graph` (raw Cypher), `GET /memory/status/{pg_id}` (outbox state for `?consistency=neo4j` callers)
  - Reranker called directly on port 8071 — avoids circular path through the proxy

- **`memory_bridge.py` — thin HTTP client** — direct `psycopg2` and `neo4j` imports removed; all storage I/O delegated to the coordinator via `httpx`. CLI interface (`save`, `search`, `graph`) is unchanged. `COORDINATOR_URL` env var overrides the default `http://localhost:8888`. `AGENT_ID` env var stamps writes with a caller identity.

- **`hive_mind_proxy.py`** — coordinator started on proxy startup, stopped on clean shutdown. `/memory/*` routes registered before the catch-all proxy route. Two-line change: `attach_coordinator(app, coordinator)` + lifecycle hooks.

- **`asyncpg>=0.29.0`** added to `requirements.txt`; `psycopg2-binary` comment updated to reflect remaining uses.

- **README §3, §11, §12** updated — architecture diagram shows coordinator layer; §11 documents the coordinator HTTP API table; §12 shows the updated save path with per-entity locking, outbox, and Postgres-ack semantics.

### Added

- **Multi-agent schema migration** (`shared-memory/migrations/001_multiagent_schema.sql`) — additive schema changes preparing the storage layer for coordinator-based multi-agent support:
  - `technical_docs` and `community_summaries` gain `agent_id TEXT DEFAULT 'legacy'`, `scope TEXT DEFAULT 'global'`, and `visibility TEXT DEFAULT 'global'` columns with btree indexes. Existing rows are unaffected — defaults preserve current single-agent behaviour.
  - New `neo4j_outbox` table for the coordinator outbox pattern: each pending Neo4j write is committed atomically alongside its `technical_docs` row, then applied asynchronously by the outbox worker. Eliminates the ADR-001 cross-DB atomicity window and makes the system resilient to Neo4j downtime and workstation crashes.
  - Migration is idempotent (`IF NOT EXISTS` throughout) — safe to run multiple times.

- **Migration runner** (`shared-memory/migrations/apply.py`) — thin CLI wrapper: `uv run --with psycopg2-binary python shared-memory/migrations/apply.py [filename.sql]`. Runs all `*.sql` files in order if no filename is given. Reads `PG_CONN` / `PG_PASSWORD` from environment or `.env`.

---

## [0.1.0] — 2026-05-24

### Added

- **Audit logging** — `_append_log()` helper in `memory_bridge.py` (both copies) and `vector-skill.py`. Controlled by two new env vars:
  - `MEMORY_LOG_LEVEL` — `0` (off, default) through `4` (full content copy with size warning)
  - `MEMORY_LOG_PATH` — log directory, defaults to `~/.shared-memory/logs`

- **Per-tool log files with write/rotate separation** — `memory_bridge.log` (CLI tools) and `vector_skill.log` (LM Studio MCP). The architectural decision is to make writing tools **append-only, never rotate**. CLI tools invoke `memory_bridge.py` as separate short-lived OS processes; concurrent appends via `O_APPEND` are atomic on Linux for writes under `PIPE_BUF` (4096 bytes), so individual log lines are safe. Rotation across concurrent processes is not safe — a rename or truncate mid-write from one process corrupts the other's output. Separating the write responsibility (tools) from the rotate/merge responsibility (daemon) eliminates this class of race condition entirely.

- **Daily log merge in the consolidation daemon** — `merge_logs()` function in `consolidation_loop.py`. Triggered once per calendar day on the first 1-second poll of a new day. Uses the logrotate rename pattern: renames source files (writing tools create fresh files on next open), merges entries by timestamp, writes `shared_memory_YYYY-MM-DD.log.gz`. Appends to an existing archive for the same date if present. Handles entries spanning multiple days when the daemon was offline.

  **Why the consolidation daemon, not the proxy:** The Hive-Mind Gateway proxy was the initial candidate for triggering log merge, since it is the other long-running process in the stack. It was rejected because the proxy may be replaced by a lightweight LLM router — it is an infrastructure convenience, not an architectural constant. The consolidation daemon is the right owner: it is the one stable background process whose role is defined at the system level (not tied to any particular agent interface or transport), it already manages the sleep-cycle cleanup loop, and short-lived CLI invocations cannot perform time-based rotation reliably since they exit immediately after each save.

- **`test_logging.py`** — 30 new tests covering `_append_log` level filtering, per-tool routing, content size warnings, `save_artifact` logging integration at each event type, and all `merge_logs` paths.

### Changed

- **Metadata parsing in `save_artifact` — fail-fast replacing silent corruption** — the original code caught all exceptions with a bare `except:` (including `SystemExit` and `KeyboardInterrupt`) and fell back to `{"raw_metadata": metadata_json}`. This silent fallback was an architectural failure: the save would proceed and return `status: success`, but with no `entities` key in the stored metadata, the fact was permanently ineligible for Tier 3 consolidation — with no indication to the caller. The fix replaces the bare `except:` with `except (json.JSONDecodeError, ValueError)` and returns an explicit error instead of falling back. A second check validates that the parsed result is a `dict`: valid JSON that is not an object (e.g. `[1,2,3]`) would previously parse successfully but crash downstream on `m_data.get()`. Both error paths now log at level 2 and return `status: error` immediately.

- **`entities` extraction moved earlier** — `entities = m_data.get("entities", [])` now runs immediately after metadata parsing, before the Postgres insert. Previously it was defined inside the Neo4j `try` block; a Neo4j connection failure before that line left `entities` undefined, causing a `NameError` in the entities warning and success log calls. Moving it earlier ensures it is always in scope.

- **Entities warning in success response** — saves that succeed but include no `entities` now append `WARNING: No 'entities' in metadata — fact stored but ineligible for Tier 3 consolidation.` to the response message (both `memory_bridge.py` and `vector-skill.py`).

- **`.env.example`** — added `MEMORY_LOG_LEVEL` and `MEMORY_LOG_PATH` entries with inline documentation.

- **README** — added §14 Audit Logging; renumbered §14–18 → §15–19; added logging note to §12 (Save Path); updated §17 Testing table; updated §18 Observability open problem.

- **Configurable ontology (`ontology.yaml`)** — all Neo4j label names (`Fact`, `Entity`, `CommunitySummary`, `ReasoningTrace`, `ReasoningStep`) and relationship types (`MENTIONS`, `REPORTS_ON`, `SUMMARIZED_BY`, `NEXT_STEP`) were previously hardcoded as inline strings inside Cypher queries. They are now defined in `ontology.yaml` at the repo root and loaded at startup via `shared-memory/scripts/ontology.py`. Override any value to customise the graph schema for your deployment without touching Python source. Changing `SMEM_ONTOLOGY_PATH` points the loader at a non-default location. The consolidation density threshold (`density_threshold: 5`) is also configurable in the same file.

- **`shared-memory/scripts/ontology.py`** — new shared module. Loads `ontology.yaml`, exposes an `OntologyConfig` dataclass and a module-level `ONT` singleton consumed by `memory_bridge.py` and `consolidation_loop.py`. Falls back to hardcoded defaults if the config file is absent, so existing deployments without `ontology.yaml` are unaffected.

- **`shared-memory/Documentation/schema.md`** — added full `community_summaries` table documentation (was missing): all columns, the exact `metadata` JSONB shape written by the consolidation daemon, the retrieval role (top-1 cosine match prepended as global context), and the append-only growth behaviour. Added configurable-ontology note to both PostgreSQL and Neo4j sections.

---

[0.2.9]: https://github.com/KanenasInGreece/Shared_Memory/releases/tag/v0.2.9
[0.2.8]: https://github.com/KanenasInGreece/Shared_Memory/releases/tag/v0.2.8
[0.2.7]: https://github.com/KanenasInGreece/Shared_Memory/releases/tag/v0.2.7
[0.2.0]: https://github.com/KanenasInGreece/Shared_Memory/releases/tag/v0.2.0
[0.1.0]: https://github.com/KanenasInGreece/Shared_Memory/releases/tag/v0.1.0
