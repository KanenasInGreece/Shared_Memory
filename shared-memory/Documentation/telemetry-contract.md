<!-- GENERATED FROM shared-memory/scripts/telemetry_contract.py — DO NOT EDIT BY HAND. -->
<!-- Regenerate: uv run python shared-memory/scripts/telemetry_contract.py > shared-memory/Documentation/telemetry-contract.md -->

# The Telemetry Contract

Contract version **1.2.14**. Every key the gateway emits on `GET /health` and `GET /memory/telemetry`, what it means, what it is measured in, when it arrived, and where it is going.

## The roles

**Rule of thumb:** up/down → health · a number → telemetry · number > limit → telemetry keeps the number, health raises the warning, the log records the crossing.

`GET /health` answers *can I use it now, and what should I expect*: one status enum, one enum per dependency, the warnings a limit crossing raised, identity/version, and the sizing a client needs to set its own timeouts. It is served from a short TTL cache over a 60-second refresher and **makes no database call at request time**.

`GET /memory/telemetry` is **the numbers**: counters, gauges, percentiles and censuses, with the limit stated next to the number it bounds. Bounded cost per request — the whole payload is cached for `TELEMETRY_CACHE_S`, and the unbounded insight walk is computed by the refresher, not per request.

The logs are the final word on *what happened at 03:12*: every dependency state transition and every warning raised or cleared writes one line named after the key that changed (the **log twin** column). Never a line per poll.

## Warning keys

`warnings[].key` (CG, OBS round) is one of this enumerated set — never a free string. Each is produced by exactly one `_warning(...)` call site in `hive_mind_proxy.py`'s health-build function; the log line it writes when raised or cleared is `health.warning.<key>`.

- `gateway_shed_503_total`
- `outbox_oldest_pending_age_s`
- `rem_dead_lettered`
- `token_verify_failed_per_min`

## HTTP status codes — unchanged by this release

`/health` returns **503 if and only if the embedder or the reranker is down**. That is the save mandate: without an encoder a save cannot produce a vector, and a row with no vector is invisible to semantic search. **Every other verdict — a degraded encoder, a dead Postgres, a failing outbox, a stalled daemon — is served 200 with the enum in the body.** A consumer that inferred the verdict from the status code must read `status` and `dependencies` instead.

An anonymous caller on an auth-configured install receives exactly `{status, version, api_version}` and nothing else.

## Meaning changes

A key whose **value** changed meaning while its **name** stayed. Enumerated because a consumer reading only the key list would see nothing wrong.

| endpoint | key | version | was | now | what to do |
|---|---|---|---|---|---|
| health | `rem.dead_lettered` | 1.0.44 | records past the REM attempt cap | pending records holding a row in llm_backlog | read llm_backlog reasons in ops/README.md to release them |
| health | `neo4j.rem_dead_lettered` | 1.0.44 | records past the REM attempt cap | pending records holding a row in llm_backlog | same as rem.dead_lettered |
| health | `rem.failing` | 1.0.44 | records with some failed REM attempts | always 0: there are no attempts, one try per item | stop reading it; the monitor drops it with the v1.0.45 contract change |
| health | `rem.max_attempts` | 1.0.44 | the REM attempt cap | always 0: the cap is gone | stop reading it; the monitor drops it with the v1.0.45 contract change |
| telemetry | `dead_lettered_clusters` | 1.0.44 | folds past the fold failure cap | folds excluded this cycle by an llm_backlog row | read llm_backlog reasons in ops/README.md to release them |
| health | `dependencies.rem_daemon.reason` | 1.0.44 | named dead letters or a missing dream slot | also llm_backlog unreadable, with state down and both daemons held stopped | apply the migration; the daemons start with no restart |
| health | `dependencies.embedder` | 1.0.42 | down meant only that the liveness probe failed | down also means a configured key was refused on a real route, reason auth_failed. A refused reranker key is degraded with the same reason | read reason to tell a refused key from a dead encoder |
| telemetry | `breakdown.domains` | 0.9.74 | the PROJECT distribution (it was built from PROJECT_SQL) | the DOMAIN distribution, from metadata->'domains' | read breakdown.projects for the old value |
| health | `role` | 0.9.74 | two-valued: read | write — an admin token reported `write` | three-valued: read | write | admin | a consumer testing `role == 'write'` for may-I-save now correctly excludes an admin token, which cannot save |
| health | `llm_backends.*` | 0.9.74 | a 401/403 from a CREDENTIALED backend was reported `ok` — the bare probe carries no key, so the rejection was read as 'the server answered' | http_401 / http_403 for that backend, and it counts as down | expect a credentialed backend that rejects the liveness probe to read down rather than ok |
| health | `status` | 0.9.74 | ok | degraded — degraded iff embedder or reranker was not ok | ok | degraded | down, derived from `dependencies` and `warnings`; a degraded encoder, a failed outbox row, a REM dead-letter or an unreadable registry all reach it | ⛔ THE HTTP CODE IS UNCHANGED — 503 still means exactly 'embedder or reranker is down'. A consumer that inferred the code from the enum must now read the code itself. |
| health | `dependencies.llm_pool.state` | 0.9.79 | `ok` whenever a probed backend answered — including a zero-config install where NOTHING was declared and the built-in fallback (LLM_DEFAULT_TARGET) happened to be serving, and including a fleet where every backend answers but NONE is eligible for any traffic class (role+privacy empty for role-less traffic and every ROUTING_ROLE_NAMES role — fit is NOT evaluated here, the check runs at 0/0 tokens, so it is vacuous; this is visibility, not a fit gate) | `degraded` in both of those cases, each with its own reason. Liveness is also now checked BEFORE configuration: every probed backend down reads `down` unconditionally — a config-empty or fallback-exclusion reason no longer softens it to `degraded` the way it could before | a consumer treating `ok` as 'nothing to look at' on llm_pool must now read `reason` — an undeclared fleet and a fleet-wide eligibility hole both surface here for the first time |
| health | `dependencies.rem_daemon.state` | 0.9.79 | `ok` whenever the REM process was running and dead-letters were zero — a fleet where NO backend counts toward /pool/status free_slots (warn_if_dream_slots_impossible's own condition) read `ok` while REM structurally never ran a single job | `degraded`, naming the same fact the startup warning already logs ('no backend counts toward dream slots...'); appended after a dead-letter reason when both apply | a consumer alerting on rem_daemon != ok for the first time will see this reason on any fleet with a partial-role or private_ok=false-only configuration — the daemon's own PID was never the problem |
| health | `dependencies.nrem_daemon.state` | 0.9.79 | the same dream-slots-impossible fleet read `ok` (or `unknown` before the first consolidation snapshot) with no indication NREM could never run either | `degraded` with the same reason — and because the condition is a config fact knowable before any probe, it now WINS OVER the `unknown` 'not yet probed' state rather than waiting behind it: not-yet-probed AND slots-impossible together read `degraded` | a consumer that treated nrem_daemon:unknown as merely 'still starting up' must check whether a `reason` is already present even during that window |
| health | `config.llm_backends[].private_ok` | 0.9.81 | default TRUE for an uncredentialed backend, FALSE for a credentialed one (the absent-key case) — `false` on this field meant the operator had EITHER explicitly scoped a backend away from role-less traffic, or simply attached a provider token and never answered the M-5 access choice | default FALSE unconditionally, credentialed or not — `false` now means UNDECLARED (no explicit private_ok/roles was ever stated for this backend), not 'operator scoped away'; an explicit `true` or `false` still always wins over the default either way | a consumer reading `private_ok: false` as 'the operator chose to restrict this backend' must now also read `private_ok_explicit`-adjacent context (check_config.py's per-backend census, or the absence of `roles`) to tell an undeclared backend apart from a deliberately-scoped one — the bare bool no longer carries that distinction |
| health | `dependencies.llm_pool.state (legacy-CSV population)` | 0.9.81 | `ok` for a live legacy `LLM_BACKENDS` CSV (or the bare `LLM_DEFAULT_TARGET` fallback) serving role-less traffic — a descriptor-less fleet was eligible for everything (I-5a) | `degraded` for the same population — a descriptor-less fleet is now eligible for NOTHING under default-deny, surfaced by the widened `_all_roles_ineligible` trigger; measured: `test_declared_fleet_healthy_still_reads_ok_unchanged` flips ok→degraded for exactly this shape | a consumer that treated a live legacy-CSV install as healthy-by-construction must now read `reason` — it names the fix (declare `LLM_BACKENDS_JSON` explicitly) rather than the install being silently fine |
| health | `dependencies.rem_daemon.state / dependencies.nrem_daemon.state` | 0.9.81 | the 0.9.79 `degraded` reason (no backend counts toward /pool/status free_slots) fired only for a genuinely partial-role or private_ok=false-only configuration — a deliberate, already-narrow population | the SAME reason string now also fires for every UNDECLARED fleet (legacy CSV, bare `LLM_DEFAULT_TARGET`, or an explicitly-declared-but-never-opted-in JSON fleet) — W4's default-deny flip means none of them count a free dream slot any more either, widening the population this reason composes for without changing the reason's own wording | a consumer alerting on rem_daemon/nrem_daemon `degraded` will now see this reason far more often post-upgrade — it is the expected, honest surfacing of a fleet that was silently never dreaming before, not a regression |
| health | `dependencies.llm_pool.reason` | 0.9.81 | the config-empty reason and `_all_roles_ineligible`'s reason each named only the bare fact (no backend declared / configured but ineligible), with no remedy | both reason strings, when a legacy declaration key (`LLM_BACKENDS` CSV or bare `LLM_DEFAULT_TARGET`) is present, APPEND a remedy clause naming `check_config.py` and "declare LLM_BACKENDS_JSON explicitly" (§6.5, decision:1824) — deliberately NOT `migrate_env.py`, whose same-generation planning gate (§6.4) means it would correctly no-op for this population at runtime | a consumer doing exact-string matching on either reason must now match a PREFIX, not the whole string — the remedy clause is additive text, appended, never a replacement of the original fact |
| health | `warnings[] (key=token_verify_failed_per_min)` | 0.9.88 | a counter delta extrapolated over the gap between health-cache BUILDS (HEALTH_CACHE_TTL_S) — poll-cadence-dependent: one event read ~24/min at the 3 s TTL default and ~0.1/min under 600 s polling of the exact same single event | the count of token_verify_failed events in a true 60 s monotonic window, capped at 256 (the coordinator ring's fixed bound — a flood inside one 60 s window reads exactly 256, not the true rate; the warning still fires at a saturated reading) | a consumer alerting on this warning's `observed` value now reads an honest per-minute count instead of a number that moved with how often something else polled /health; the warning key name and the `> TOKEN_VERIFY_WARN_PER_MIN` comparison, including its threshold-0 semantics, are unchanged |
| telemetry | `gateway.requests_total` | 0.9.88 | counted only AUTHENTICATED, handler-reached requests — the gateway's own 401/403/503 responses (load-shed, role denial, backup-quiesce) and all auth-off traffic never reached the single `_record_gateway_request` call site | counts every request entering the gateway, at every exit the middleware can take — exactly one `_record_gateway_request` per request | expect this counter to STEP UP on deploy — health polls and previously-invisible gateway-issued 401/403/503 now count. Magnitude is unmeasured; observe post-deploy rather than predicting |
| telemetry | `gateway.by_status.*` | 0.9.88 | only the authenticated, handler-reached path's own status was ever counted — a gateway-issued 401/403/503 (load-shed, role denial, backup-quiesce) was invisible here | every exit the middleware can take is counted, so `by_status.401` now includes protected-path bearer failures, `by_status.403` includes role denials, and `by_status.503` now includes load-shed and backup-quiesce alongside pool-saturated — `shed_503_total` is therefore only `<= by_status.503` from now on, no longer equal-by-construction on the shed class alone | a consumer that treated `shed_503_total == by_status.503` as an invariant must drop that assumption; a 401 from a protected path now shows up here AND in the D1 rate window AND in `credentials.token_verify_failed` — same event, three surfaces. The v0.9.87 stale-token-monitor `/health` case is unaffected here: it serves 200, so it moves only the D1 window and `requests_total`/`by_status.2xx`, never `by_status.401` |
| health | `llm / llm_backends.*` | 0.9.97 | the reasoning-LLM probe ran inline on the /health request path, so a backend read ok, timeout, down or http_<code> the moment /health answered | the probe runs in a background daemon (S7); before its first cycle lands a backend reads `unknown`, and the top-level `llm` reads `unknown` rather than `down` (the unknown-never-elevates contract) | a consumer reading `llm`/`llm_backends.*` must accept `unknown` as 'not yet probed', never a failure; it clears within one probe cycle (~3 s) of gateway start |
| health | `status` | 1.0.17 | degraded whenever dependencies.nrem_daemon was degraded, including a consolidation stall alone | a consolidation stall alone (nrem_daemon degraded with reason exactly stalled:insight, stalled:fact_consolidation or both) no longer degrades it; the stall shows on nrem_daemon only | alert on a consolidation stall from dependencies.nrem_daemon.reason, not from status |
| telemetry | `gateway.by_status.503` | 1.0.18 | on an install without auth, the load-shed valve and pool saturation only; writes were never shed during a backup quiesce there | also every write refused during a quiesce on an install without auth (auth-on installs already counted them) | read gateway.shed_503_total for the load-shed valve alone; a quiesce 503 is the difference |
| telemetry | `gateway.by_status.403` | 1.0.18 | role and principal refusals; a TCP write during a quiesce was a 503 | with GATEWAY_REQUIRE_PRINCIPAL set, a TCP write during a quiesce is refused by the principal check first and counts here as 403 | expect fewer 503 and more 403 during a quiesce on such installs |
| telemetry | `neo4j.decisions_rem_pending` | 1.1.2 | decisions whose stored rem_processed flag was false | live decisions not yet REM-processed by the computed rule: every fact and retrospective they point to is processed (fact:3541); not REM work | never sum it with facts_rem_pending; expect a drop at deploy |
| telemetry | `neo4j.rem_passed_over_total` | 1.1.2 | passed-over count over facts, decisions and retrospectives | facts and retrospectives only: REM no longer selects a decision | expect a step down at deploy |
| telemetry | `neo4j.rem_starved_pending` | 1.1.2 | starved records over facts, decisions and retrospectives | facts and retrospectives only: REM no longer selects a decision | expect a step down at deploy |

## Removed outright in 0.9.74

Not moved — **removed**. Each had no writer and had therefore read `0` since it shipped.

| endpoint | key | why |
|---|---|---|
| telemetry | `entity_graph.alias_edges` | no writer — the ALIASES relationship was never emitted by any code path, and the name collides with the live alias TABLES |
| telemetry | `entity_graph.alias_covered_entities` | same writer-less ALIASES relationship |
| telemetry | `entity_graph.alias_components` | read Entity.alias_component, which the retired gds.wcc caller was the only writer of |
| telemetry | `entity_graph.largest_alias_component` | same retired gds.wcc stamp |

## Removed outright in 0.9.88

Not moved — **removed**. Each had no writer.

| endpoint | key | why |
|---|---|---|
| health | `config.llm_pool_tuning.max_tries` | no writer — LLM_MAX_TRIES was read by nothing but this render; the comments beside it promised cross-backend failover the pool never implemented |
| telemetry | `config.llm_pool_tuning.max_tries` | same dead LLM_MAX_TRIES constant, dual-emitted copy |

## Removed outright in the declaration release

Not moved. Role counters and privacy flags left the payload. VERSION in this file is still the previous stamp; the coordinator stamps the release.

| endpoint | key | why |
|---|---|---|
| health | `llm_routing.routed_role_extract` | role routing is gone; /health no longer emits this counter |
| health | `llm_routing.routed_role_extract_last_ts` | same role counter, removed rather than moved |
| health | `llm_routing.routed_role_judge` | same role counter, removed rather than moved |
| health | `llm_routing.routed_role_judge_last_ts` | same role counter, removed rather than moved |
| telemetry | `llm.routing.routed_role_extract` | role routing is gone; a declared backend serves both daemons |
| telemetry | `llm.routing.routed_role_extract_last_ts` | same role counter |
| telemetry | `llm.routing.routed_role_judge` | same role counter |
| telemetry | `llm.routing.routed_role_judge_last_ts` | same role counter |
| telemetry | `config.llm_backends[].roles` | roles is no longer a declaration field |
| telemetry | `config.llm_backends[].private_ok` | private_ok is no longer a declaration field |
| refusal | `role` | a routing refusal no longer names a role |
| refusal | `declaration` | a routing refusal no longer names a declaration gap |
| /pool/status | `backends.*.serves_all` | free_slots is availability only |
| /pool/status | `backends.*.counts_free_slot` | free_slots is availability only |

## Removed outright in 1.2.5

Not moved. `GET /pool/status` no longer probes a backend, so its entries no longer carry the probe's verdict.

| endpoint | key | why |
|---|---|---|
| /pool/status | `backends.*.suspect_wedged` | this route no longer probes a backend; `/memory/telemetry` `llm.suspect_wedged` reports the diagnostic |

## Dual-emitted copies dropped

Each key below was moved to a new home and served from both places while consumers migrated; from the release its table names, only the new path is served. This is the map — read the right-hand column.

### Dropped in 0.9.90

| endpoint | old key | read instead |
|---|---|---|
| `GET /health` | `capacity.derived.payload_basis` | `telemetry:capacity.derived.payload_basis` |
| `GET /health` | `capacity.derived.payload_basis_sample_count` | `telemetry:capacity.derived.payload_basis_sample_count` |
| `GET /health` | `capacity.derived.payload_max_chars_measured` | `telemetry:capacity.derived.payload_max_chars_measured` |
| `GET /health` | `capacity.derived.payload_mean_chars_measured` | `telemetry:capacity.derived.payload_mean_chars_measured` |
| `GET /health` | `capacity.derived.queue_bound` | `telemetry:capacity.derived.queue_bound` |
| `GET /health` | `capacity.derived.recommended_reranker_mem_limit_bytes` | `telemetry:capacity.derived.recommended_reranker_mem_limit_bytes` |
| `GET /health` | `capacity.derived.s_mean_measured_s` | `telemetry:capacity.derived.s_mean_measured_s` |
| `GET /health` | `capacity.derived.single_search_exceeds_wait` | `telemetry:capacity.derived.single_search_exceeds_wait` |
| `GET /health` | `capacity.derived.tolerable_wait_s` | `telemetry:capacity.derived.tolerable_wait_s` |
| `GET /health` | `capacity.fingerprint.encoder_config.cpu_encoder_replicas` | `telemetry:capacity.fingerprint.encoder_config.cpu_encoder_replicas` |
| `GET /health` | `capacity.fingerprint.encoder_config.embedder_url` | `telemetry:capacity.fingerprint.encoder_config.embedder_url` |
| `GET /health` | `capacity.fingerprint.encoder_config.gpu_encoder_replicas` | `telemetry:capacity.fingerprint.encoder_config.gpu_encoder_replicas` |
| `GET /health` | `capacity.fingerprint.encoder_config.rerank_max_doc_chars` | `telemetry:capacity.fingerprint.encoder_config.rerank_max_doc_chars` |
| `GET /health` | `capacity.fingerprint.encoder_config.reranker_url` | `telemetry:capacity.fingerprint.encoder_config.reranker_url` |
| `GET /health` | `capacity.fingerprint.encoder_config.search_candidate_floor` | `telemetry:capacity.fingerprint.encoder_config.search_candidate_floor` |
| `GET /health` | `capacity.fingerprint.hardware.gpu_present` | `telemetry:capacity.fingerprint.hardware.gpu_present` |
| `GET /health` | `capacity.fingerprint.hardware.mem_total_bytes` | `telemetry:capacity.fingerprint.hardware.mem_total_bytes` |
| `GET /health` | `capacity.fingerprint.hardware.nproc` | `telemetry:capacity.fingerprint.hardware.nproc` |
| `GET /health` | `capacity.probe.embedder_chars_per_s` | `telemetry:capacity.probe.embedder_chars_per_s` |
| `GET /health` | `capacity.probe.embedder_measured_at` | `telemetry:capacity.probe.embedder_measured_at` |
| `GET /health` | `capacity.probe.probed_at` | `telemetry:capacity.probe.probed_at` |
| `GET /health` | `capacity.probe.reranker_chars_per_s` | `telemetry:capacity.probe.reranker_chars_per_s` |
| `GET /health` | `capacity.probe.reranker_measured_at` | `telemetry:capacity.probe.reranker_measured_at` |
| `GET /health` | `capacity.probe.reranker_status` | `telemetry:capacity.probe.reranker_status` |
| `GET /health` | `capacity.trigger` | `telemetry:capacity.trigger` |
| `GET /health` | `config.allow_unauthenticated_provider_keys` | `telemetry:config.allow_unauthenticated_provider_keys` |
| `GET /health` | `config.embed_max_chars` | `telemetry:config.embed_max_chars` |
| `GET /health` | `config.llm_affinity.prefix_chars` | `telemetry:config.llm_affinity.prefix_chars` |
| `GET /health` | `config.llm_affinity.ttl_s` | `telemetry:config.llm_affinity.ttl_s` |
| `GET /health` | `config.llm_backends[]` | `telemetry:config.llm_backends` |
| `GET /health` | `config.llm_backends[].has_credential` | `telemetry:config.llm_backends[].has_credential` |
| `GET /health` | `config.llm_backends[].max_inflight` | `telemetry:config.llm_backends[].max_inflight` |
| `GET /health` | `config.llm_backends[].model` | `telemetry:config.llm_backends[].model` |
| `GET /health` | `config.llm_backends[].n_ctx` | `telemetry:config.llm_backends[].n_ctx` |
| `GET /health` | `config.llm_backends[].price_per_mtok_in` | `telemetry:config.llm_backends[].price_per_mtok_in` |
| `GET /health` | `config.llm_backends[].price_per_mtok_out` | `telemetry:config.llm_backends[].price_per_mtok_out` |
| `GET /health` | `config.llm_backends[].private_ok` | `telemetry:config.llm_backends[].private_ok` |
| `GET /health` | `config.llm_backends[].roles` | `telemetry:config.llm_backends[].roles` |
| `GET /health` | `config.llm_backends[].url` | `telemetry:config.llm_backends[].url` |
| `GET /health` | `config.llm_backends[].weight` | removed, no replacement |
| `GET /health` | `config.llm_pool_tuning.cooldown_s` | `telemetry:config.llm_pool_tuning.cooldown_s` |
| `GET /health` | `config.llm_pool_tuning.fail_threshold` | `telemetry:config.llm_pool_tuning.fail_threshold` |
| `GET /health` | `config.llm_pool_tuning.fail_window_s` | `telemetry:config.llm_pool_tuning.fail_window_s` |
| `GET /health` | `config.llm_pool_tuning.http_fail_threshold` | `telemetry:config.llm_pool_tuning.http_fail_threshold` |
| `GET /health` | `daemon` | `health:nrem_daemon_process` |
| `GET /health` | `domain_identity.complete` | `telemetry:axes.domain_identity.complete` |
| `GET /health` | `domain_identity.mismatched` | `telemetry:axes.domain_identity.mismatched` |
| `GET /health` | `domain_identity.nodes` | `telemetry:axes.domain_identity.nodes` |
| `GET /health` | `domain_identity.registry_rows` | `telemetry:axes.domain_identity.registry_rows` |
| `GET /health` | `domain_identity.unattached` | `telemetry:axes.domain_identity.unattached` |
| `GET /health` | `domain_identity.unregistered` | `telemetry:axes.domain_identity.unregistered` |
| `GET /health` | `gpu_probe.consecutive_hangs` | `telemetry:gpu_probe.consecutive_hangs` |
| `GET /health` | `gpu_probe.leaked_children` | `telemetry:gpu_probe.leaked_children` |
| `GET /health` | `gpu_probe.state` | `telemetry:gpu_probe.state` |
| `GET /health` | `graph_invalid_nodes` | `telemetry:graph_integrity.invalid_nodes` |
| `GET /health` | `llm_affinity.hit_rate` | `telemetry:llm.affinity.hit_rate` |
| `GET /health` | `llm_affinity.hits` | `telemetry:llm.affinity.hits` |
| `GET /health` | `llm_affinity.hot_prefixes` | `telemetry:llm.affinity.hot_prefixes` |
| `GET /health` | `llm_affinity.hot_prefixes.*.backend` | `telemetry:llm.affinity.hot_prefixes.*.backend` |
| `GET /health` | `llm_affinity.hot_prefixes.*.hits` | `telemetry:llm.affinity.hot_prefixes.*.hits` |
| `GET /health` | `llm_affinity.misses` | `telemetry:llm.affinity.misses` |
| `GET /health` | `llm_latency.*.latency_last_ts` | `telemetry:llm.latency.*.latency_last_ts` |
| `GET /health` | `llm_latency.*.latency_max_s` | `telemetry:llm.latency.*.latency_max_s` |
| `GET /health` | `llm_latency.*.latency_sum_s` | `telemetry:llm.latency.*.latency_sum_s` |
| `GET /health` | `llm_latency.*.requests_failed_total` | `telemetry:llm.latency.*.requests_failed_total` |
| `GET /health` | `llm_latency.*.requests_total` | `telemetry:llm.latency.*.requests_total` |
| `GET /health` | `llm_oldest_inflight_age_s` | `telemetry:llm.oldest_inflight_age_s` |
| `GET /health` | `llm_pool.*.cooldown` | `telemetry:llm.pool.*.cooldown` |
| `GET /health` | `llm_pool.*.fails` | `telemetry:llm.pool.*.fails` |
| `GET /health` | `llm_pool.*.inflight` | `telemetry:llm.pool.*.inflight` |
| `GET /health` | `llm_pool.*.reserved` | `telemetry:llm.pool.*.reserved` |
| `GET /health` | `llm_pool.*.routed` | `telemetry:llm.pool.*.routed` |
| `GET /health` | `llm_pool.*.routed_pct` | `telemetry:llm.pool.*.routed_pct` |
| `GET /health` | `llm_pool.*.weight` | removed, no replacement |
| `GET /health` | `llm_reserved[]` | `telemetry:llm.reserved` |
| `GET /health` | `llm_routing.routing_backend_at_capacity` | `telemetry:llm.routing.routing_backend_at_capacity` |
| `GET /health` | `llm_routing.routing_backend_at_capacity_last_ts` | `telemetry:llm.routing.routing_backend_at_capacity_last_ts` |
| `GET /health` | `llm_routing.routing_fit_rejected` | `telemetry:llm.routing.routing_fit_rejected` |
| `GET /health` | `llm_routing.routing_fit_rejected_last_ts` | `telemetry:llm.routing.routing_fit_rejected_last_ts` |
| `GET /health` | `llm_routing.routing_no_eligible_backend` | `telemetry:llm.routing.routing_no_eligible_backend` |
| `GET /health` | `llm_routing.routing_no_eligible_backend_last_ts` | `telemetry:llm.routing.routing_no_eligible_backend_last_ts` |
| `GET /health` | `llm_suspect_wedged[]` | `telemetry:llm.suspect_wedged` |
| `GET /health` | `llm_token_usage.*.tokens_completion_total` | `telemetry:llm.token_usage.*.tokens_completion_total` |
| `GET /health` | `llm_token_usage.*.tokens_last_ts` | `telemetry:llm.token_usage.*.tokens_last_ts` |
| `GET /health` | `llm_token_usage.*.tokens_prompt_total` | `telemetry:llm.token_usage.*.tokens_prompt_total` |
| `GET /health` | `pgvector.iterative_scan` | `telemetry:postgres.pgvector.iterative_scan` |
| `GET /health` | `pgvector.version` | `telemetry:postgres.pgvector.version` |
| `GET /health` | `project_identity.complete` | `telemetry:axes.project_identity.complete` |
| `GET /health` | `project_identity.mismatched` | `telemetry:axes.project_identity.mismatched` |
| `GET /health` | `project_identity.nodes` | `telemetry:axes.project_identity.nodes` |
| `GET /health` | `project_identity.unidentified` | `telemetry:axes.project_identity.unidentified` |
| `GET /health` | `project_identity.unregistered` | `telemetry:axes.project_identity.unregistered` |
| `GET /health` | `rem_daemon` | `health:rem_daemon_process` |

### Dropped in 0.9.91

| endpoint | old key | read instead |
|---|---|---|
| `GET /memory/telemetry` | `axis_registry_read_failures_total` | `telemetry:registry.read_failures_total` |
| `GET /memory/telemetry` | `llm_faults` | `telemetry:llm.faults` |
| `GET /memory/telemetry` | `llm_faults.*.gateway.count` | `telemetry:llm.faults.*.gateway.count` |
| `GET /memory/telemetry` | `llm_faults.*.gateway.last` | `telemetry:llm.faults.*.gateway.last` |
| `GET /memory/telemetry` | `llm_faults.*.llm.credential.count` | `telemetry:llm.faults.*.llm.credential.count` |
| `GET /memory/telemetry` | `llm_faults.*.llm.credential.last` | `telemetry:llm.faults.*.llm.credential.last` |
| `GET /memory/telemetry` | `llm_faults.*.llm.transient.count` | `telemetry:llm.faults.*.llm.transient.count` |
| `GET /memory/telemetry` | `llm_faults.*.llm.transient.last` | `telemetry:llm.faults.*.llm.transient.last` |
| `GET /memory/telemetry` | `neo4j.rem_dead_lettered` | `telemetry:rem.dead_lettered` |
| `GET /memory/telemetry` | `neo4j.rem_failing` | removed, no replacement |
| `GET /memory/telemetry` | `neo4j.rem_max_attempts` | removed, no replacement |
| `GET /memory/telemetry` | `neo4j.rem_passed_over_total` | `telemetry:rem.passed_over` |
| `GET /memory/telemetry` | `neo4j.rem_starved_pending` | `telemetry:rem.starved_pending` |
| `GET /memory/telemetry` | `postgres.outbox` | `telemetry:outbox` |
| `GET /memory/telemetry` | `postgres.outbox.*` | `telemetry:outbox` |
| `GET /memory/telemetry` | `postgres.outbox_failed_oldest_age_seconds` | `telemetry:outbox.oldest_failed_age_s` |

### Dropped in 1.0.45

| endpoint | old key | read instead |
|---|---|---|
| `GET /memory/telemetry` | `config.llm_backends[].weight` | removed, no replacement |
| `GET /memory/telemetry` | `llm.pool.*.weight` | removed, no replacement |
| `GET /memory/telemetry` | `rem.failing` | removed, no replacement |
| `GET /memory/telemetry` | `rem.max_attempts` | removed, no replacement |

### Dropped in 1.2.0

| endpoint | old key | read instead |
|---|---|---|
| `GET /health` | `backend_capability.*.ceiling_s` | removed, no replacement |
| `GET /health` | `backend_capability.*.serves_full_payload` | removed, no replacement |
| `GET /memory/telemetry` | `encoders.limit_ms` | removed, no replacement |

## `GET /health`

Paths are relative to the response object.

### liveness

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `agent` | str | — | <=0.9.73 | — | — | — | authenticated callers only |
| `auth_required` | bool | — | <=0.9.73 | — | — | — | — |
| `auth_scheme` | str | — | <=0.9.73 | — | — | — | — |
| `backup_in_progress` | bool | — | <=0.9.73 | — | — | — | — |
| `role` | str | — | <=0.9.73 | — | — | — | read \| write \| admin. `admin` since 0.9.74 — an admin token is confined to /admin/* and cannot save either, so reporting it as `write` overstated it. |
| `status` | str | — | <=0.9.73 | — | — | — | ok \| degraded \| down. down if any dependency is down; degraded if any dependency is degraded OR warnings is non-empty, except `nrem_daemon` whose reason is exactly a consolidation stall (`stalled:insight`, `stalled:fact_consolidation` or both), which shows only on that dependency; else ok. ⛔ THE HTTP CODE IS A DIFFERENT QUESTION: 503 iff embedder or reranker is down (the save mandate) — every other verdict is served 200 with the enum. |

### dependencies

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `dependencies.embedder.last_completed_at` | str/null | — | 1.2.0 | — | — | — | Reports the ISO UTC wall time when an upstream POST last returned a response (including an error response), or null if none has completed yet. It complements the waiting-age fields that replace a gateway timeout. |
| `dependencies.embedder.last_deadline_cancelled_at` | str/null | — | 1.2.0 | — | — | — | Reports the ISO UTC wall time of the last caller-deadline cancellation, or null if none has occurred. Client disconnects do not update this timestamp. |
| `dependencies.embedder.oldest_outstanding_age_s` | float/null | — | 1.2.0 | — | — | — | Reports in seconds how long the oldest in-flight call, raw /v1/embeddings passthrough calls included, has been waiting on this encoder, rounded to one decimal, or null when none is waiting. The gateway publishes this age instead of imposing a gateway timeout; it never changes health state or triggers a warning. |
| `dependencies.embedder.outstanding_count` | int | — | 1.2.0 | — | — | — | Reports how many calls are currently waiting on this encoder (0 means none), including raw passthrough calls to /v1/embeddings. The gateway publishes this count and the waiting age instead of imposing a gateway timeout. |
| `dependencies.embedder.reason` | str/null | — | 0.9.74 | — | — | — | — |
| `dependencies.embedder.state` | str | — | 0.9.74 | — | — | `health.embedder` | ok \| degraded \| down. down when the liveness probe failed, or when a configured key is refused (the probe or the capability status is auth_failed). degraded when the encoder is live but capability is failing, or the window is short or overrun. A refused key is judged before the window, so a window verdict cannot mask it. |
| `dependencies.llm_pool.reason` | str/null | — | 0.9.74 | — | — | — | — |
| `dependencies.llm_pool.state` | str | — | 0.9.74 | — | — | `health.llm_pool` | ok \| degraded \| down \| unknown. unknown iff no backend has been probed at all. down iff every probed backend is down — liveness is never softened by configuration. degraded: some (not all) backends down, OR a declared fleet was entirely excluded (the legacy fallback is serving instead), OR nothing was declared at all (W2, decision:1832 — the built-in fallback IS serving), OR every probed backend answers but none is ELIGIBLE for any traffic class (W2, fleet-wide only — see MEANING_CHANGES) |
| `dependencies.neo4j.reason` | str/null | — | 0.9.74 | — | — | — | — |
| `dependencies.neo4j.state` | str | — | 0.9.74 | — | — | `health.neo4j` | ok \| down \| unknown — unknown before the background refresher's first Neo4j probe completes |
| `dependencies.nrem_daemon.reason` | str/null | — | 0.9.74 | — | — | — | — |
| `dependencies.nrem_daemon.state` | str | — | 0.9.74 | — | — | `health.nrem_daemon` | ok \| degraded \| down \| unknown. down iff the NREM process is not running. unknown iff dream slots ARE possible but the consolidation snapshot has not been probed yet. degraded: stalled, OR folds attempted with none succeeded, OR no backend counts toward dream slots (W2, decision:1832 — this last one WINS OVER unknown, since it is a config fact knowable before any probe) |
| `dependencies.outbox.reason` | str/null | — | 0.9.74 | — | — | — | — |
| `dependencies.outbox.state` | str | — | 0.9.74 | — | — | `health.outbox` | ok \| degraded \| unknown — unknown before the first outbox census; degraded iff failed rows > 0 or the oldest pending row exceeds the age limit. Never down: an outbox backlog is not a liveness fact |
| `dependencies.postgres.reason` | str/null | — | 0.9.74 | — | — | — | — |
| `dependencies.postgres.state` | str | — | 0.9.74 | — | — | `health.postgres` | ok \| down \| unknown — unknown before the background refresher's first Postgres probe completes |
| `dependencies.registry.reason` | str/null | — | 0.9.74 | — | — | — | — |
| `dependencies.registry.state` | str | — | 0.9.74 | — | — | `health.registry` | ok \| degraded \| unknown — unknown before the first registry census; degraded iff a read failure or a census failure has been counted. Never down: an unreadable registry degrades axis resolution, it does not take the gateway down |
| `dependencies.rem_daemon.reason` | str/null | — | 0.9.74 | — | — | — | — |
| `dependencies.rem_daemon.state` | str | — | 0.9.74 | — | — | `health.rem_daemon` | ok \| degraded \| down. down when the REM process is not running, or when llm_backlog cannot be read (reason: llm_backlog unreadable; the daemons stay stopped). degraded: dead_letters:N counts pending records with a backlog row, OR no backend counts toward dream slots (REM structurally cannot run against this fleet) — both reasons appear together when both apply |
| `dependencies.reranker.last_completed_at` | str/null | — | 1.2.0 | — | — | — | Reports the ISO UTC wall time when an upstream POST last returned a response (including an error response), or null if none has completed yet. It complements the waiting-age fields that replace a gateway timeout. |
| `dependencies.reranker.last_deadline_cancelled_at` | str/null | — | 1.2.0 | — | — | — | Reports the ISO UTC wall time of the last caller-deadline cancellation, or null if none has occurred. Client disconnects do not update this timestamp. |
| `dependencies.reranker.oldest_outstanding_age_s` | float/null | — | 1.2.0 | — | — | — | Reports in seconds how long the oldest in-flight call, raw /v1/reranking passthrough calls included, has been waiting on this encoder, rounded to one decimal, or null when none is waiting. The gateway publishes this age instead of imposing a gateway timeout; it never changes health state or triggers a warning. |
| `dependencies.reranker.outstanding_count` | int | — | 1.2.0 | — | — | — | Reports how many calls are currently waiting on this encoder (0 means none), including raw passthrough calls to /v1/reranking. The gateway publishes this count and the waiting age instead of imposing a gateway timeout. |
| `dependencies.reranker.reason` | str/null | — | 0.9.74 | — | — | — | — |
| `dependencies.reranker.state` | str | — | 0.9.74 | — | — | `health.reranker` | ok \| degraded \| down. down when the liveness probe failed for a reason other than a refused key. A configured key the reranker refuses (probe or capability auth_failed, including /health 401 or 403) is degraded, not down. Any other probe failure is still down. |

### warnings

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `warnings[]` | list | — | 0.9.74 | — | — | — | One entry per limit crossing. The THRESHOLD lives server-side so every consumer sees the same verdict — the monitor stops deriving health from telemetry numbers client-side. |
| `warnings[].key` | str | — | 0.9.74 | — | — | `health.warning.<key>` | one of WARNING_KEYS — see that constant's docstring |
| `warnings[].limit` | int/float | — | 0.9.74 | — | — | — | — |
| `warnings[].observed` | int/float | — | 0.9.74 | — | — | — | — |
| `warnings[].unit` | str | — | 0.9.74 | — | — | — | — |

### capacity

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `capacity.derived.client_ceiling_s` | float/null | _s | <=0.9.73 | — | — | — | — |
| `capacity.derived.s_max_measured_s` | float/null | _s | <=0.9.73 | — | — | — | — |
| `capacity.derived.s_mean_s` | float/null | _s | <=0.9.73 | — | — | — | — |
| `capacity.probe.probe_stale` | bool | — | <=0.9.73 | — | — | — | — |
| `capacity.timestamp` | str | — | <=0.9.73 | — | — | — | — |

### encoders

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `backend_capability.*.last_ok_at` | str/null | — | <=0.9.73 | — | — | — | — |
| `backend_capability.*.latency_s` | float | _s | <=0.9.73 | — | — | — | — |
| `backend_capability.*.probe_chars` | int | _chars | <=0.9.73 | — | — | — | — |
| `backend_capability.*.probe_outstanding_age_s` | float/null | _s | 1.2.0 | — | — | — | Reports in seconds how long a capability probe request has been waiting, or null when no probe is in flight. It replaces a probe timeout; while it exceeds the probe interval, a measured projection reports projection_stale=true. |
| `backend_capability.*.projected_full_payload_s` | float | _s | <=0.9.73 | — | — | — | Projects the full-payload duration in seconds from measured throughput; the gateway compares no timeout limit against it. |
| `backend_capability.*.projection_age_s` | float/null | _s | <=0.9.73 | — | — | — | — |
| `backend_capability.*.projection_stale` | bool | — | <=0.9.73 | — | — | — | — |
| `backend_capability.*.status` | str | — | <=0.9.73 | — | — | — | ok \| failing \| auth_failed. auth_failed means a configured key was refused on the probe POST. With no key configured, a 401 stays failing. |
| `backend_capability.*.throughput_chars_s` | int/float | — | <=0.9.73 | — | — | — | — |
| `backend_capability.gateway_host_load1` | float/null | — | <=0.9.73 | — | — | — | — |
| `backend_capability.probed_at` | str/null | — | <=0.9.73 | — | — | — | — |
| `backend_capability.status` | str/null | — | <=0.9.73 | — | — | — | — |
| `embedder` | str | — | <=0.9.73 | — | — | — | ok \| timeout \| down \| auth_failed \| http_<code>. auth_failed is a configured key the encoder refused (401 or 403). With no key configured, 401 stays http_401. |
| `encoder_window.*.advertised_tokens` | int/null | — | 0.9.104 | — | — | — | — |
| `encoder_window.*.full_payload_ok` | bool/null | — | 0.9.104 | — | — | — | — |
| `encoder_window.*.source` | str/null | — | 0.9.104 | — | — | — | — |
| `encoder_window.embed_max_chars` | int | — | 0.9.104 | — | — | — | — |
| `encoder_window.required_tokens` | int | — | 0.9.104 | — | — | — | — |
| `encoder_window.special_token_reserve` | int | — | 0.9.104 | — | — | — | — |
| `reranker` | str | — | <=0.9.73 | — | — | — | ok \| timeout \| down \| auth_failed \| http_<code>. auth_failed is a configured key the encoder refused (401 or 403). With no key configured, 401 stays http_401. |

### llm

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `consolidation.gpu_probe.consecutive_hangs` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.gpu_probe.leaked_children` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.gpu_probe.state` | str | — | <=0.9.73 | — | — | — | — |
| `consolidation.inference_busy` | str | — | <=0.9.73 | — | — | — | the top-level inference_busy, inside the cached snapshot |
| `inference_busy` | str | — | <=0.9.73 | — | — | — | busy \| idle \| unknown |
| `llm` | str | — | <=0.9.73 | — | — | — | ok \| degraded \| unknown \| down — degraded when no backend is declared or the whole fleet is excluded; ok iff any serving backend answered |
| `llm_backends.*` | str | — | <=0.9.73 | — | — | — | per-backend enum: ok \| unknown \| timeout \| down \| http_<code> |
| `llm_backends_excluded[]` | list | — | 1.0.41 | — | — | — | declared backends the gateway did not load, each {url, reason}. Empty when every declaration loaded. |
| `llm_backends_excluded[].reason` | str | — | 1.0.41 | — | — | — | — |
| `llm_backends_excluded[].url` | str | — | 1.0.41 | — | — | — | — |

### rem

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `rem_daemon_process` | str | — | 0.9.74 | — | — | — | running \| stopped — a PID check, nothing more |

### nrem/consolidation

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `consolidation.fresh` | bool | — | <=0.9.73 | — | — | — | false means the 60 s refresher's last pass FAILED — the snapshot is stale, not a verdict about the system |
| `consolidation.last_outcome` | str/null | — | <=0.9.73 | — | — | — | — |
| `consolidation.last_success_age_seconds` | int/null | _seconds | <=0.9.73 | — | — | — | — |
| `consolidation.last_success_cycle_type` | str/null | — | <=0.9.73 | — | — | — | — |
| `consolidation.stalled` | bool | — | <=0.9.73 | — | — | — | — |
| `consolidation.stalled_types[]` | list | — | <=0.9.73 | — | — | — | — |
| `nrem_daemon_process` | str | — | 0.9.74 | — | — | — | running \| stopped — a PID check, nothing more |

### axes/registry

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `consolidation.domain_identity.complete` | bool | — | <=0.9.73 | — | — | — | — |
| `consolidation.domain_identity.mismatched` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.domain_identity.nodes` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.domain_identity.registry_rows` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.domain_identity.unattached` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.domain_identity.unregistered` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.project_identity.complete` | bool | — | <=0.9.73 | — | — | — | — |
| `consolidation.project_identity.mismatched` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.project_identity.nodes` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.project_identity.unidentified` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.project_identity.unregistered` | int | — | <=0.9.73 | — | — | — | — |

### credentials

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `config.embedder_key_configured` | bool | — | 1.0.42 | — | — | — | true when EMBEDDER_API_KEY resolves or EMBEDDER_API_KEY_FILE is set. The token is not a config value. |
| `config.reranker_key_configured` | bool | — | 1.0.42 | — | — | — | true when RERANKER_API_KEY resolves or RERANKER_API_KEY_FILE is set. The token is not a config value. |

### versions

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `api_version` | int | — | <=0.9.73 | — | — | — | — |
| `version` | str | — | <=0.9.73 | — | — | — | — |

### graph

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `consolidation.graph_invalid_nodes` | int/null | — | <=0.9.73 | — | — | — | — |

## `GET /memory/telemetry`

The envelope is `{"status": "success", "telemetry": {…}}`; paths below are relative to the `telemetry` wrapper. Every section is computed independently and degrades to `{"error": "…"}` on its own failure, so one dead backend never blanks the payload.

### liveness

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `generated_at` | str | — | 0.9.74 | — | — | — | when this payload was BUILT. Differs from `timestamp` by up to TELEMETRY_CACHE_S — a cached payload is served stale on purpose, and a reader must be able to tell how stale. |
| `timestamp` | str | — | <=0.9.73 | — | — | — | when this payload was SERVED |

### capacity

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `capacity` | null | — | 0.9.74 | — | — | — | null until the first derivation of this deployment's lifetime |
| `capacity.derived.client_ceiling_s` | float/null | _s | 0.9.74 | — | — | — | — |
| `capacity.derived.payload_basis` | str | — | 0.9.74 | — | — | — | — |
| `capacity.derived.payload_basis_sample_count` | int | — | 0.9.74 | — | — | — | — |
| `capacity.derived.payload_max_chars_measured` | int/null | _chars | 0.9.74 | — | — | — | — |
| `capacity.derived.payload_mean_chars_measured` | int/float/null | _chars | 0.9.74 | — | — | — | — |
| `capacity.derived.queue_bound` | int/null | — | 0.9.74 | — | — | — | — |
| `capacity.derived.recommended_reranker_mem_limit_bytes` | int/null | _bytes | 0.9.74 | — | — | — | — |
| `capacity.derived.s_max_measured_s` | float/null | _s | 0.9.74 | — | — | — | — |
| `capacity.derived.s_mean_measured_s` | float/null | _s | 0.9.74 | — | — | — | — |
| `capacity.derived.s_mean_s` | float/null | _s | 0.9.74 | — | — | — | — |
| `capacity.derived.single_search_exceeds_wait` | bool | — | 0.9.74 | — | — | — | — |
| `capacity.derived.tolerable_wait_s` | float/null | _s | 0.9.74 | — | — | — | — |
| `capacity.fingerprint.encoder_config.cpu_encoder_replicas` | str/int/null | — | 0.9.74 | — | — | — | — |
| `capacity.fingerprint.encoder_config.embedder_url` | str | — | 0.9.74 | — | — | — | — |
| `capacity.fingerprint.encoder_config.gpu_encoder_replicas` | str/int/null | — | 0.9.74 | — | — | — | — |
| `capacity.fingerprint.encoder_config.rerank_max_doc_chars` | int | _chars | 0.9.74 | — | — | — | — |
| `capacity.fingerprint.encoder_config.reranker_url` | str | — | 0.9.74 | — | — | — | — |
| `capacity.fingerprint.encoder_config.search_candidate_floor` | int | — | 0.9.74 | — | — | — | — |
| `capacity.fingerprint.hardware.gpu_present` | bool | — | 0.9.74 | — | — | — | — |
| `capacity.fingerprint.hardware.mem_total_bytes` | int | _bytes | 0.9.74 | — | — | — | — |
| `capacity.fingerprint.hardware.nproc` | int | — | 0.9.74 | — | — | — | — |
| `capacity.probe.embedder_chars_per_s` | int/float/null | — | 0.9.74 | — | — | — | — |
| `capacity.probe.embedder_measured_at` | str/null | — | 0.9.74 | — | — | — | — |
| `capacity.probe.probe_stale` | bool | — | 0.9.74 | — | — | — | — |
| `capacity.probe.probed_at` | str/null | — | 0.9.74 | — | — | — | — |
| `capacity.probe.reranker_chars_per_s` | int/float/null | — | 0.9.74 | — | — | — | — |
| `capacity.probe.reranker_measured_at` | str/null | — | 0.9.74 | — | — | — | — |
| `capacity.probe.reranker_status` | str/null | — | 0.9.74 | — | — | — | — |
| `capacity.timestamp` | str | — | 0.9.74 | — | — | — | — |
| `capacity.trigger` | str | — | 0.9.74 | — | — | — | — |

### encoders

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `config.embed_max_chars` | int | _chars | 0.9.74 | — | — | — | — |
| `encoders.embed.calls` | int | — | 0.9.74 | — | — | — | — |
| `encoders.embed.errors` | int | — | 0.9.74 | — | — | — | — |
| `encoders.embed.last_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `encoders.embed.last_payload_chars` | int/null | _chars | 0.9.74 | — | — | — | — |
| `encoders.embed.max_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `encoders.embed.p50_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `encoders.embed.p95_ms` | float/null | _ms | 0.9.74 | — | — | — | Reports the measured call-latency percentile, which is distinct from the full-payload throughput projection. |
| `encoders.embed.window` | int | — | 0.9.74 | — | — | — | observations the percentiles were computed over — NOT the ring's capacity. p95 over 3 calls is not a p95. |
| `encoders.embed_window_overruns_last_ts` | str/null | — | 0.9.104 | — | — | — | — |
| `encoders.embed_window_overruns_total` | int | _total | 0.9.104 | — | — | — | every overshoot the gateway snapped and retried |
| `encoders.rerank.calls` | int | — | 0.9.74 | — | — | — | — |
| `encoders.rerank.errors` | int | — | 0.9.74 | — | — | — | — |
| `encoders.rerank.last_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `encoders.rerank.last_payload_chars` | int/null | _chars | 0.9.74 | — | — | — | — |
| `encoders.rerank.max_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `encoders.rerank.p50_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `encoders.rerank.p95_ms` | float/null | _ms | 0.9.74 | — | — | — | Reports the measured call-latency percentile, which is distinct from the full-payload throughput projection. |
| `encoders.rerank.window` | int | — | 0.9.74 | — | — | — | — |
| `rerank_fallbacks_last_ts` | str/null | — | <=0.9.73 | — | — | — | — |
| `rerank_fallbacks_total` | int | _total | <=0.9.73 | — | — | — | — |
| `rerank_payload_chars_max` | int | _chars | <=0.9.73 | — | — | — | — |
| `rerank_payload_chars_total` | int | _total | <=0.9.73 | — | — | — | — |
| `rerank_payload_docs_total` | int | _total | <=0.9.73 | — | — | — | — |
| `rerank_successes_total` | int | _total | <=0.9.73 | — | — | — | — |

### gateway

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `gateway.by_status.2xx` | int | — | 0.9.74 | — | — | — | — |
| `gateway.by_status.401` | int | — | 0.9.74 | — | — | — | — |
| `gateway.by_status.403` | int | — | 0.9.74 | — | — | — | — |
| `gateway.by_status.409` | int | — | 0.9.74 | — | — | — | — |
| `gateway.by_status.4xx` | int | — | 0.9.74 | — | — | — | — |
| `gateway.by_status.503` | int | — | 0.9.74 | — | — | — | — |
| `gateway.by_status.5xx` | int | — | 0.9.74 | — | — | — | — |
| `gateway.client_disconnects_total` | int | _total | 0.9.88 | — | — | — | D9 (OBS round): a CALLER of this gateway aborted an LLM-proxy request — before response headers could be sent, or partway through the streamed body. ⛔ NEVER conditional, 0 when none, same contract as shed_503_total: incremented from hive_mind_proxy.py's dispatch loop, never a verdict on any backend — neither _llm_mark_ok nor _llm_mark_fail fires for it, and its duration is excluded from the latency ring entirely (a client hang-up is not a service time) |
| `gateway.inflight` | int | — | 0.9.74 | — | — | — | — |
| `gateway.inflight_max` | int | — | 0.9.74 | — | — | — | GATEWAY_INFLIGHT_MAX; 0 = valve disabled |
| `gateway.latency_p50_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `gateway.latency_p95_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `gateway.latency_window` | int | — | 0.9.74 | — | — | — | — |
| `gateway.requests_total` | int | _total | 0.9.74 | — | — | — | — |
| `gateway.shed_503_total` | int | _total | 0.9.74 | — | — | `health.warning.gateway_shed_503_total` | — |

### outbox

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `outbox.age_limit_s` | int | _s | 0.9.74 | — | — | — | OUTBOX_AGE_WARN_S — the limit oldest_pending_age_s is compared against |
| `outbox.applied` | int | — | 0.9.74 | — | — | — | Decision outbox rows are no longer advanced to rem_reviewed, so a decision's apply lands here and outbox.rem_reviewed does not grow for it. A decision's lineage rem_reviewed_at stays null. |
| `outbox.apply_latency_p50_s` | float/null | _s | 0.9.74 | — | — | — | — |
| `outbox.apply_latency_p95_s` | float/null | _s | 0.9.74 | — | — | — | — |
| `outbox.apply_latency_window` | int | — | 0.9.74 | — | — | — | — |
| `outbox.drain_rate_per_min` | float/null | — | 0.9.74 | — | — | — | — |
| `outbox.error` | str | — | 0.9.74 | — | — | — | present only when this section's own query failed |
| `outbox.failed` | int | — | 0.9.74 | — | — | `health.outbox` | ⛔ ALWAYS PRESENT, 0 when zero. The pre-0.9.74 `postgres.outbox` census omitted the key entirely at zero, so absence and zero were indistinguishable to every consumer. |
| `outbox.oldest_failed_age_s` | int/null | _s | 0.9.74 | — | — | — | — |
| `outbox.oldest_pending_age_s` | int/null | _s | 0.9.74 | — | — | `health.warning.outbox_oldest_pending_age_s` | — |
| `outbox.pending` | int | — | 0.9.74 | — | — | — | — |
| `outbox.rem_reviewed` | int | — | 0.9.74 | — | — | — | REM no longer moves a Decision outbox row to rem_reviewed. The count is Fact and Retrospective reviews. A decision stays on applied. |

### postgres

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `postgres.community_summaries.superseded` | int | — | <=0.9.73 | — | — | — | — |
| `postgres.community_summaries.total` | int | — | <=0.9.73 | — | — | — | — |
| `postgres.error` | str | — | <=0.9.73 | — | — | — | present only when this section's own query failed |
| `postgres.pgvector.iterative_scan` | bool | — | 0.9.74 | — | — | — | — |
| `postgres.pgvector.version` | str/null | — | 0.9.74 | — | — | — | — |
| `postgres.pool_free` | int | — | 0.9.74 | — | — | — | — |
| `postgres.pool_in_use` | int | — | 0.9.74 | — | — | — | — |
| `postgres.pool_size` | int | — | 0.9.74 | — | — | — | — |
| `postgres.pool_wait_p50_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `postgres.pool_wait_p95_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `postgres.pool_wait_window` | int | — | 0.9.74 | — | — | — | — |
| `postgres.technical_docs` | int | — | <=0.9.73 | — | — | — | — |
| `postgres.technical_docs_superseded` | int | — | <=0.9.73 | — | — | — | — |

### neo4j

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `neo4j.cypher_rejected_total` | int | _total | 0.9.74 | — | — | — | queries the DATABASE refused because the CALLER wrote them wrong (/memory/graph only — the outbox apply has no caller to blame). Counted apart from tx_failures_total so a user's typo cannot read as an outage |
| `neo4j.decisions_total` | int | — | <=0.9.73 | — | — | — | — |
| `neo4j.error` | str | — | <=0.9.73 | — | — | — | present only when this section's own query failed |
| `neo4j.facts_total` | int | — | <=0.9.73 | — | — | — | — |
| `neo4j.query_p50_ms` | float/null | _ms | 0.9.74 | — | — | — | over BOTH Neo4j callers — the /memory/graph route and the outbox apply — so the write path that actually blocks the pipeline is in scope, not only ad-hoc read Cypher |
| `neo4j.query_p95_ms` | float/null | _ms | 0.9.74 | — | — | — | — |
| `neo4j.query_window` | int | — | 0.9.74 | — | — | — | — |
| `neo4j.tx_failures_total` | int | _total | 0.9.74 | — | — | — | OUR failures, from both callers: a failed /memory/graph query and a failed outbox apply. Non-zero with cypher_rejected_total flat means Neo4j, not the caller |

### llm

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `config.llm_affinity.prefix_chars` | int | _chars | 0.9.74 | — | — | — | — |
| `config.llm_affinity.ttl_s` | float/int | _s | 0.9.74 | — | — | — | — |
| `config.llm_backends[]` | list | — | 0.9.74 | — | — | — | — |
| `config.llm_backends[].max_inflight` | int/null | — | 0.9.74 | — | — | — | — |
| `config.llm_backends[].max_output_tokens` | int/null | — | 1.0.41 | — | — | — | declared ceiling |
| `config.llm_backends[].model` | str/null | — | 0.9.74 | — | — | — | — |
| `config.llm_backends[].n_ctx` | int/null | — | 0.9.74 | — | — | — | — |
| `config.llm_backends[].price_per_mtok_in` | float/null | — | 0.9.74 | — | — | — | — |
| `config.llm_backends[].price_per_mtok_out` | float/null | — | 0.9.74 | — | — | — | — |
| `config.llm_backends[].priority` | int | — | 1.0.41 | — | — | — | lower is tried first |
| `config.llm_backends[].url` | str | — | 0.9.74 | — | — | — | — |
| `config.llm_pool_tuning.cooldown_s` | float/int | _s | 0.9.74 | — | — | — | — |
| `config.llm_pool_tuning.fail_threshold` | int | — | 0.9.74 | — | — | — | — |
| `config.llm_pool_tuning.fail_window_s` | float/int | _s | 0.9.74 | — | — | — | — |
| `config.llm_pool_tuning.http_fail_threshold` | int | — | 1.0.2 | — | — | — | Upstream 429 and 5xx count toward a backend's cooldown on this threshold rather than the transport one; a success clears the streak, so it counts consecutive failures rather than a rate. |
| `gpu_probe` | null | — | 0.9.74 | — | — | — | null until the first probe |
| `gpu_probe.consecutive_hangs` | int | — | 0.9.74 | — | — | — | — |
| `gpu_probe.leaked_children` | int | — | 0.9.74 | — | — | — | — |
| `gpu_probe.state` | str | — | 0.9.74 | — | — | — | — |
| `inference_busy` | str | — | <=0.9.73 | — | — | — | busy \| idle \| unknown |
| `llm.affinity.hit_rate` | float/null | — | 0.9.74 | — | — | — | — |
| `llm.affinity.hits` | int | — | 0.9.74 | — | — | — | — |
| `llm.affinity.hot_prefixes` | dict | — | 0.9.74 | — | — | — | empty when no prefix is hot |
| `llm.affinity.hot_prefixes.*.backend` | str | — | 0.9.74 | — | — | — | — |
| `llm.affinity.hot_prefixes.*.hits` | int | — | 0.9.74 | — | — | — | — |
| `llm.affinity.misses` | int | — | 0.9.74 | — | — | — | — |
| `llm.backends` | dict | — | 0.9.74 | — | — | — | empty when no backend is configured |
| `llm.backends.*` | str | — | 0.9.74 | — | — | — | — |
| `llm.backends_excluded[]` | list | — | 1.0.41 | — | — | — | declared backends the gateway did not load, each {url, reason}. Empty when every declaration loaded. |
| `llm.backends_excluded[].reason` | str | — | 1.0.41 | — | — | — | — |
| `llm.backends_excluded[].url` | str | — | 1.0.41 | — | — | — | — |
| `llm.faults` | dict | — | 0.9.74 | — | — | — | empty until a fault occurs |
| `llm.faults.*.gateway.count` | int | — | 0.9.74 | — | — | — | — |
| `llm.faults.*.gateway.last` | str/null | — | 0.9.74 | — | — | — | — |
| `llm.faults.*.llm.transient.count` | int | — | 0.9.74 | — | — | — | — |
| `llm.faults.*.llm.transient.last` | str/null | — | 0.9.74 | — | — | — | — |
| `llm.latency` | dict | — | 0.9.74 | — | — | — | empty when no backend is configured |
| `llm.latency.*.latency_last_ts` | str/null | — | 0.9.74 | — | — | — | — |
| `llm.latency.*.latency_max_s` | float | _s | 0.9.74 | — | — | — | — |
| `llm.latency.*.latency_sum_s` | float | _s | 0.9.74 | — | — | — | — |
| `llm.latency.*.requests_failed_total` | int | _total | 0.9.74 | — | — | — | — |
| `llm.latency.*.requests_total` | int | _total | 0.9.74 | — | — | — | — |
| `llm.oldest_inflight_age_s` | float/null | _s | 0.9.74 | — | — | — | — |
| `llm.pool.*.cooldown` | float | _s | 0.9.74 | — | — | — | — |
| `llm.pool.*.fails` | int | — | 0.9.74 | — | — | — | — |
| `llm.pool.*.inflight` | int | — | 0.9.74 | — | — | — | — |
| `llm.pool.*.last_call.origin` | str/null | — | 1.0.41 | — | — | — | upstream when the backend answered, gateway when this process recorded the status because no upstream status arrived, null before any call |
| `llm.pool.*.last_call.status` | int/null | — | 1.0.41 | — | — | — | HTTP status of that call, or null when this process has not forwarded one. A 2xx is upstream. 500, 503 and 504 may be gateway-made; origin distinguishes them. |
| `llm.pool.*.last_call.ts` | str/null | — | 1.0.41 | — | — | — | UTC time of the last chat status, or null when this process has not forwarded one. 503 and 504 can be the status this gateway returned when no upstream status arrived; last_call.origin says which. |
| `llm.pool.*.max_wait_expired` | int | — | 1.0.45 | — | — | — | cumulative count of requests that exceeded max_wait_s on this backend |
| `llm.pool.*.max_wait_expired_last_ts` | str/null | — | 1.0.45 | — | — | — | UTC timestamp of the last max_wait_s expiration on this backend, or null if none |
| `llm.pool.*.priority` | int | — | 1.0.41 | — | — | — | lower is tried first |
| `llm.pool.*.reserved` | bool | — | 0.9.74 | — | — | — | — |
| `llm.pool.*.routed` | int | — | 0.9.74 | — | — | — | — |
| `llm.pool.*.routed_pct` | float | _pct | 0.9.74 | — | — | — | — |
| `llm.reserved[]` | list | — | 0.9.74 | — | — | — | — |
| `llm.routing.routing_backend_at_capacity` | int | — | 0.9.74 | — | — | — | — |
| `llm.routing.routing_backend_at_capacity_last_ts` | str/null | — | 0.9.74 | — | — | — | — |
| `llm.routing.routing_fit_rejected` | int | — | 0.9.74 | — | — | — | — |
| `llm.routing.routing_fit_rejected_last_ts` | str/null | — | 0.9.74 | — | — | — | — |
| `llm.routing.routing_no_eligible_backend` | int | — | 0.9.74 | — | — | — | — |
| `llm.routing.routing_no_eligible_backend_last_ts` | str/null | — | 0.9.74 | — | — | — | — |
| `llm.status` | str/null | — | 0.9.74 | — | — | — | ok \| down — ok iff ANY backend answered. Read off the /health probe cache, so it is null until the first /health build of this process: a telemetry request must never fire the backend fan-out itself. |
| `llm.suspect_wedged[]` | list | — | 0.9.74 | — | — | — | — |
| `llm.token_usage` | dict | — | 0.9.74 | — | — | — | empty when no backend is configured |
| `llm.token_usage.*.tokens_completion_total` | int | _total | 0.9.74 | — | — | — | — |
| `llm.token_usage.*.tokens_last_ts` | str/null | — | 0.9.74 | — | — | — | — |
| `llm.token_usage.*.tokens_prompt_total` | int | _total | 0.9.74 | — | — | — | — |

### rem

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `latency.error` | str | — | <=0.9.73 | — | — | — | present only when this section's own query failed |
| `latency.rem_ms.by_model[]` | list | — | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].backend` | str/null | — | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].contention_ms.p50` | float/null | _ms | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].contention_ms.p95` | float/null | _ms | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].max_batch_size` | int/null | — | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].model` | str/null | — | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].n` | int | — | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].n_service` | int | — | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].service_ms.p50` | float/null | _ms | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].service_ms.p95` | float/null | _ms | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].timing_source` | str | — | <=0.9.73 | — | — | — | server \| wall \| mixed |
| `latency.rem_ms.by_model[].wall_ms.p50` | float/null | _ms | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.by_model[].wall_ms.p95` | float/null | _ms | <=0.9.73 | — | — | — | — |
| `latency.rem_ms.note` | str | — | <=0.9.73 | — | — | — | — |
| `neo4j.decisions_rem_pending` | int | — | <=0.9.73 | — | — | — | live decisions not ready by the computed builder (decision:3582); not REM work; never sum with facts_rem_pending |
| `neo4j.facts_rem_pending` | int | — | <=0.9.73 | — | — | — | — |
| `neo4j.retrospectives_rem_pending` | int | — | 1.1.2 | — | — | — | live Retrospective nodes that are not rem_processed |
| `rem.backlog_older_prompt` | int | — | 1.1.2 | — | — | — | live, valid, not-withheld Fact\|Retrospective nodes still carrying an older or no rem_prompt_version stamp. Absent when llm_backlog is unreadable |
| `rem.backlog_withheld` | int | — | 1.1.2 | — | — | — | older-stamp Fact\|Retrospective nodes withheld by a rem backlog row. Absent when llm_backlog is unreadable |
| `rem.dead_lettered` | int | — | 0.9.74 | — | — | `health.rem_daemon` | pending records that have a backlog row; a superseded record is excluded. A withheld record shows degraded. |
| `rem.degeneration_firings` | int/null | — | 0.9.74 | — | — | — | Null. The loop check runs in the gateway on a cut-off reply and writes a log line. This key does not count those lines. Reporting 0 would say the check never fired. |
| `rem.error` | str | — | 0.9.74 | — | — | — | present only when this section's own query failed |
| `rem.passed_over` | int | — | 0.9.74 | — | — | — | Fact and Retrospective only; decisions are not counted (brief §8) |
| `rem.starved_pending` | int | — | 0.9.74 | — | — | — | Fact and Retrospective only; decisions are not counted (brief §8) |
| `rem.throughput_per_hour` | float/null | — | 0.9.74 | — | — | — | batched facts REM stamped in the last hour, from the durable technical_docs.rem_timing clock, including batched backlog facts; solo work writes no timing |

### nrem/consolidation

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `breakdown.summaries[]` | list | — | <=0.9.73 | — | — | — | — |
| `breakdown.summaries[].active` | int | — | <=0.9.73 | — | — | — | — |
| `breakdown.summaries[].kind` | str | — | <=0.9.73 | — | — | — | — |
| `breakdown.summaries[].superseded` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.backlog` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.consecutive_failures` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.cycle_seconds_avg` | float/null | _seconds | <=0.9.73 | — | — | — | — |
| `consolidation.*.dead_lettered_clusters` | int | — | <=0.9.73 | — | — | — | folds excluded this cycle, including a refold withheld by a backlog row |
| `consolidation.*.deferred_24h` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.eligible_clusters` | int | — | <=0.9.73 | — | — | — | groups seeded by REM-processed facts; an insight census also excludes sets deferred because a carried record is not REM-processed |
| `consolidation.*.eligible_oldest_age_seconds` | int/null | _seconds | <=0.9.73 | — | — | — | — |
| `consolidation.*.folds_attempted_24h` | int | — | <=0.9.73 | — | — | `health.nrem_daemon` | — |
| `consolidation.*.folds_succeeded_24h` | int | — | <=0.9.73 | — | — | `health.nrem_daemon` | — |
| `consolidation.*.idle_24h` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.in_flight` | bool | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.insight_gate_skips` | int/null | — | 0.9.114 | — | — | — | groups the insight gate skipped; null until a cycle records it; not backlog |
| `consolidation.*.last_deferred_reason` | str/null | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.last_error` | null | — | <=0.9.73 | — | — | — | null when no error is on record |
| `consolidation.*.last_error.age_seconds` | int/null | _seconds | <=0.9.73 | — | — | — | — |
| `consolidation.*.last_error.class` | str/null | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.last_error.msg` | str/null | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.last_error.superseded` | bool | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.last_outcome` | str/null | — | <=0.9.73 | — | — | — | per cycle type — `insight` and `fact_consolidation` today |
| `consolidation.*.last_started` | str/null | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.last_success_age_seconds` | int/null | _seconds | <=0.9.73 | — | — | — | — |
| `consolidation.*.rem_pending_clusters` | int/null | — | 1.0.46 | — | — | — | insight only: distinct judgement sets the latest finished insight cycle deferred because a carried record is not REM-processed. Null on fact cycles, before 1.0.46, and when that cycle's first readiness check failed. When rem_pending_incomplete is true the cycle stopped before it had checked every set, so this is the count observed until then: at least this many, possibly more. |
| `consolidation.*.rem_pending_incomplete` | bool/null | — | 1.0.46 | — | — | — | insight only: true when the latest finished insight cycle stopped after its first readiness check and before checking every candidate set, so rem_pending_clusters is a lower bound; false when every set was checked; null exactly when rem_pending_clusters is null. |
| `consolidation.*.runs_24h` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.singleton_clusters` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.slot_failures` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.slot_failures_24h` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.stalled` | bool | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.truncation_failures` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.truncation_failures_24h` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.*.unchanged_clusters` | int | — | <=0.9.73 | — | — | — | — |
| `consolidation.error` | str | — | <=0.9.73 | — | — | — | present only when this section's own query failed |
| `consolidation.last_active_cycle_type` | str/null | — | <=0.9.73 | — | — | — | — |
| `consolidation.last_deferred_reason` | str/null | — | <=0.9.73 | — | — | — | — |
| `consolidation.last_outcome` | str/null | — | <=0.9.73 | — | — | — | — |
| `consolidation.last_success_age_seconds` | int/null | _seconds | <=0.9.73 | — | — | — | — |
| `consolidation.last_success_cycle_type` | str/null | — | <=0.9.73 | — | — | — | — |
| `consolidation.stall_threshold_seconds` | int | _seconds | <=0.9.73 | — | — | — | — |
| `consolidation.stalled` | bool | — | <=0.9.73 | — | — | — | — |
| `consolidation.stalled_types[]` | list | — | <=0.9.73 | — | — | — | — |
| `latency.nrem_cycle_seconds` | dict | — | <=0.9.73 | — | — | — | empty dict when no cycle has finished |
| `latency.nrem_cycle_seconds.n` | int | — | <=0.9.73 | — | — | — | — |
| `latency.nrem_cycle_seconds.note` | str | — | <=0.9.73 | — | — | — | — |
| `latency.nrem_cycle_seconds.p50` | float/null | _seconds | <=0.9.73 | — | — | — | — |
| `latency.nrem_cycle_seconds.p95` | float/null | _seconds | <=0.9.73 | — | — | — | — |
| `latency.nrem_cycle_seconds.window_days` | int | — | <=0.9.73 | — | — | — | — |
| `neo4j.facts_unconsolidated` | int | — | <=0.9.73 | — | — | — | — |
| `nrem.as_of` | str/null | — | 0.9.74 | — | — | — | when the 60 s refresher last computed this section. MEASURED 2026-08-28 on this corpus: the insight walk is 149 SEQUENTIAL Neo4j round-trips (8 gating groups x 9-26 BFS layers each, unbounded by construction — the walk has no hop cap), so it moved out of the request path. |
| `nrem.error` | str | — | <=0.9.73 | — | — | — | present only when the refresher's last pass failed |
| `nrem.fact_cycles` | int | — | <=0.9.73 | — | — | — | groups seeded by REM-processed facts only |
| `nrem.fact_threshold` | int | — | <=0.9.73 | — | — | — | ONT.density_threshold |
| `nrem.total_cycles` | int | — | <=0.9.73 | — | — | — | — |

### insight

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `nrem.decision_cycles` | int | — | <=0.9.73 | — | — | — | candidate-group gauge seeded by REM-processed facts; admit_members drops an unconsolidated decision that is not ready (decision:3582); a component waiting on an unprocessed fact is still counted |
| `nrem.insight_excluded_pending_rem` | int | — | 1.1.2 | — | — | — | insight groups or components that fail the gate only because admit_members dropped a fresh decision (decision:3582). Absent until an insight cycle records the count |
| `postgres.community_summaries.insight` | int | — | <=0.9.73 | — | — | — | — |
| `refold_ledger.by_status_reason[]` | list | — | <=0.9.73 | — | — | — | — |
| `refold_ledger.by_status_reason[].closed_reason` | str/null | — | <=0.9.73 | — | — | — | — |
| `refold_ledger.by_status_reason[].count` | int | — | <=0.9.73 | — | — | — | — |
| `refold_ledger.by_status_reason[].status` | str | — | <=0.9.73 | — | — | — | — |
| `refold_ledger.by_trigger_kind` | dict | — | <=0.9.73 | — | — | — | — |
| `refold_ledger.by_trigger_kind.*` | int | — | <=0.9.73 | — | — | — | — |
| `refold_ledger.error` | str | — | <=0.9.73 | — | — | — | present only when this section's own query failed |
| `refold_ledger.insight_reconciliation_stuck` | int | — | <=0.9.73 | — | — | — | — |

### axes/registry

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `axes.domain_identity` | null | — | 0.9.74 | — | — | — | null until the first refresher pass |
| `axes.domain_identity.complete` | bool | — | 0.9.74 | — | — | — | — |
| `axes.domain_identity.mismatched` | int | — | 0.9.74 | — | — | — | — |
| `axes.domain_identity.nodes` | int | — | 0.9.74 | — | — | — | — |
| `axes.domain_identity.registry_rows` | int | — | 0.9.74 | — | — | — | — |
| `axes.domain_identity.unattached` | int | — | 0.9.74 | — | — | — | — |
| `axes.domain_identity.unregistered` | int | — | 0.9.74 | — | — | — | — |
| `axes.project_identity` | null | — | 0.9.74 | — | — | — | null until the first refresher pass |
| `axes.project_identity.complete` | bool | — | 0.9.74 | — | — | — | — |
| `axes.project_identity.mismatched` | int | — | 0.9.74 | — | — | — | — |
| `axes.project_identity.nodes` | int | — | 0.9.74 | — | — | — | — |
| `axes.project_identity.unidentified` | int | — | 0.9.74 | — | — | — | — |
| `axes.project_identity.unregistered` | int | — | 0.9.74 | — | — | — | — |
| `axis_registry_read_failures_last_ts` | str/null | — | <=0.9.73 | — | — | — | — |
| `breakdown.domains[]` | list | — | <=0.9.73 | — | — | — | ⚠ MEANING CHANGED IN 0.9.74 — see _meaning_changes. Before 0.9.74 this carried the PROJECT distribution; it now carries the DOMAIN distribution from metadata->'domains'. The project distribution is breakdown.projects. |
| `breakdown.domains[].count` | int | — | <=0.9.73 | — | — | — | — |
| `breakdown.domains[].key` | str | — | <=0.9.73 | — | — | — | — |
| `breakdown.projects[]` | list | — | 0.9.74 | — | — | — | the PROJECT distribution, under its true name |
| `breakdown.projects[].count` | int | — | 0.9.74 | — | — | — | — |
| `breakdown.projects[].key` | str | — | 0.9.74 | — | — | — | — |
| `breakdown.records_total` | int | — | 0.9.74 | — | — | — | records in technical_docs, so the coverage above can be read as a fraction without a second query |
| `breakdown.records_with_domains` | int | — | 0.9.74 | — | — | — | how many records carry a non-empty `domains` array — the DENOMINATOR for breakdown.domains. Live 2026-08-28: 629 of 1691, so 62.8% of the corpus carries none and the distribution describes a 37% subset |
| `registry.aliases` | int | — | 0.9.74 | — | — | — | ACTIVE alias BINDINGS — `project_aliases` + `domain_aliases` — not rows in `aliases`, which is the shared NAME POOL. A pooled name no active binding points at resolves nothing |
| `registry.as_of` | str/null | — | 0.9.74 | — | — | — | when the census last SUCCEEDED. null before the first success |
| `registry.census_failures_total` | int | _total | 0.9.74 | — | — | `health.registry` | failures of the row-count query behind registry.*. Deliberately SEPARATE from read_failures_total: a failed census means these numbers are stale, a failed axis read means a SEARCH silently answered from the literal string — same subsystem, different incidents |
| `registry.domains` | int | — | 0.9.74 | — | — | — | rows in `project_domains`. A domain is (project_id, name), so the same NAME under two projects is two rows — they are different sections |
| `registry.error` | str | — | 0.9.74 | — | — | — | two different producers, same key, never both at once: _registry_telemetry() (coordinator.py) sets it while the LAST CENSUS attempt failed — the counts beside it are the last good ones; the try/except wrapping that call's OWN invocation sets it instead, replacing the whole registry.* section with just {"error": ...}, when the section-query call itself raises (a bug in _registry_telemetry, not a failed census) |
| `registry.projects` | int | — | 0.9.74 | — | — | — | rows in `projects`. ⛔ NEVER NULL: on a failed census the LAST GOOD value is served with `as_of` and `error` beside it, because a null would make a failed query look like a deployment with no projects |
| `registry.read_failures_total` | int | _total | 0.9.74 | — | — | `health.registry` | the SEARCH path: a filter that could not be resolved |
| `registry.refusals.axis_conflict` | int | — | 0.9.74 | — | — | — | — |
| `registry.refusals.entities_not_allowed_on_judgement` | int | — | 0.9.74 | — | — | — | — |
| `registry.refusals.entity_confusable` | int | — | 0.9.74 | — | — | — | — |
| `registry.refusals.entity_reserved` | int | — | 0.9.74 | — | — | — | — |
| `registry.refusals.entity_unknown` | int | — | 0.9.74 | — | — | — | — |
| `registry.refusals.new_domain_refused` | int | — | 0.9.74 | — | — | — | aggregates the domain-naming refusals: domain_unnameable, domain_spelling_variant, domain_confusable, domain_unknown, domain_without_project, domain_not_allowed_on_judgement, domain_shape_invalid |
| `registry.refusals.new_project_refused` | int | — | 0.9.74 | — | — | — | aggregates the project-naming refusals: project_unnameable, project_spelling_variant, project_confusable |

### credentials

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `config.allow_unauthenticated_provider_keys` | bool | — | 0.9.74 | — | — | — | — |
| `config.embedder_key_configured` | bool | — | 1.0.42 | — | — | — | true when EMBEDDER_API_KEY resolves or EMBEDDER_API_KEY_FILE is set. The token is not a config value. |
| `config.llm_backends[].has_credential` | bool | — | 0.9.74 | — | — | — | — |
| `config.reranker_key_configured` | bool | — | 1.0.42 | — | — | — | true when RERANKER_API_KEY resolves or RERANKER_API_KEY_FILE is set. The token is not a config value. |
| `credentials.audit_log_dropped` | int | — | <=0.9.73 | — | — | — | — |
| `credentials.audit_log_dropped_last_ts` | str/null | — | <=0.9.73 | — | — | — | — |
| `credentials.credentialed_route_denied` | int | — | <=0.9.73 | — | — | — | — |
| `credentials.credentialed_route_denied_last_ts` | str/null | — | <=0.9.73 | — | — | — | — |
| `credentials.daemon_tokens_issued` | int | — | <=0.9.73 | — | — | — | — |
| `credentials.daemon_tokens_issued_last_ts` | str/null | — | <=0.9.73 | — | — | — | — |
| `credentials.token_verify_failed` | int | — | <=0.9.73 | — | — | `health.warning.token_verify_failed_per_min` | — |
| `credentials.token_verify_failed_last_ts` | str/null | — | <=0.9.73 | — | — | — | — |
| `credentials.token_verify_warn_per_min` | int/float | — | 0.9.74 | — | — | — | TOKEN_VERIFY_WARN_PER_MIN — the limit the warning is raised at |
| `llm.faults.*.llm.credential.count` | int | — | 0.9.74 | — | — | — | — |
| `llm.faults.*.llm.credential.last` | str/null | — | 0.9.74 | — | — | — | — |

### versions

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `clients.versions_seen` | dict | — | 0.9.74 | — | — | — | empty until a 0.9.74+ client calls |
| `clients.versions_seen.*` | int | — | 0.9.74 | — | — | — | {client VERSION string: requests seen this process}. Fed by the X-Shared-Memory-Client header both front doors now send. |

### spine

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `breakdown.agents[]` | list | — | <=0.9.73 | — | — | — | — |
| `breakdown.agents[].count` | int | — | <=0.9.73 | — | — | — | — |
| `breakdown.agents[].key` | str | — | <=0.9.73 | — | — | — | — |
| `breakdown.error` | str | — | <=0.9.73 | — | — | — | present only when this section's own query failed |
| `breakdown.record_types[]` | list | — | <=0.9.73 | — | — | — | — |
| `breakdown.record_types[].count` | int | — | <=0.9.73 | — | — | — | — |
| `breakdown.record_types[].key` | str | — | <=0.9.73 | — | — | — | — |
| `breakdown.sources[]` | list | — | <=0.9.73 | — | — | — | — |
| `breakdown.sources[].count` | int | — | <=0.9.73 | — | — | — | — |
| `breakdown.sources[].key` | str | — | <=0.9.73 | — | — | — | — |
| `spine.alternative_vectors.decisions` | int | — | <=0.9.73 | — | — | — | — |
| `spine.alternative_vectors.embedded` | int | — | <=0.9.73 | — | — | — | — |
| `spine.alternative_vectors.embedded_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.alternative_vectors.entries` | int | — | <=0.9.73 | — | — | — | — |
| `spine.alternative_vectors.failing` | int | — | <=0.9.73 | — | — | — | — |
| `spine.alternative_vectors.oldest_pending_age_s` | int/float/null | _s | <=0.9.73 | — | — | — | — |
| `spine.alternative_vectors.pending` | int | — | <=0.9.73 | — | — | — | — |
| `spine.decisions.alternatives_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.decisions.confidence_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.decisions.elicited_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.decisions.grounded_in_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.decisions.total` | int | — | <=0.9.73 | — | — | — | — |
| `spine.emergent_unprojected_fields[]` | list | — | <=0.9.73 | — | — | — | — |
| `spine.emergent_unprojected_fields[].key` | str | — | <=0.9.73 | — | — | — | — |
| `spine.emergent_unprojected_fields[].n` | int | — | <=0.9.73 | — | — | — | — |
| `spine.error` | str | — | <=0.9.73 | — | — | — | present only when this section's own query failed |
| `spine.facts.elicited_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.facts.source_ref_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.facts.total` | int | — | <=0.9.73 | — | — | — | — |
| `spine.retrospectives.elicited_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.retrospectives.grounded_in_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.retrospectives.rating_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.retrospectives.target_pg_id_pct` | float | _pct | <=0.9.73 | — | — | — | — |
| `spine.retrospectives.total` | int | — | <=0.9.73 | — | — | — | — |

### graph

| key | type | unit | since | moved to | removed in | log twin | notes |
|---|---|---|---|---|---|---|---|
| `compliance.error` | str | — | <=0.9.73 | — | — | — | present only when this section's own query failed |
| `compliance.invalid_labels[]` | list | — | <=0.9.73 | — | — | — | — |
| `compliance.invalid_labels[].count` | int | — | <=0.9.73 | — | — | — | — |
| `compliance.invalid_labels[].name` | str | — | <=0.9.73 | — | — | — | — |
| `compliance.invalid_relationships[]` | list | — | <=0.9.73 | — | — | — | — |
| `compliance.invalid_relationships[].count` | int | — | <=0.9.73 | — | — | — | — |
| `compliance.invalid_relationships[].name` | str | — | <=0.9.73 | — | — | — | — |
| `compliance.label_compliance` | str | — | <=0.9.73 | — | — | — | ok \| non-compliant |
| `compliance.label_distribution` | dict | — | 1.0.7 | — | — | — | every label in the graph with its node count; a node with several labels counts once under each |
| `compliance.label_distribution.*` | int | — | 1.0.7 | — | — | — | — |
| `compliance.predicate_distribution` | dict | — | <=0.9.73 | — | — | — | — |
| `compliance.predicate_distribution.*` | int | — | <=0.9.73 | — | — | — | a CENSUS of what is in the graph, not of what the ontology allows — a legacy predicate (ALIASES) shows here for as long as edges exist |
| `compliance.relationship_compliance` | str | — | <=0.9.73 | — | — | — | — |
| `compliance.top_paths[]` | list | — | 1.0.7 | — | — | — | the most frequent (label set, relationship type, label set) triples, at most 15; a label set is the node's labels sorted and joined with ':'. Computed in the background every GRAPH_TOP_PATHS_REFRESH_S, never on this request; empty until the first computation and when that setting is 0 |
| `compliance.top_paths[].count` | int | — | 1.0.7 | — | — | — | — |
| `compliance.top_paths[].from` | str | — | 1.0.7 | — | — | — | — |
| `compliance.top_paths[].rel` | str | — | 1.0.7 | — | — | — | — |
| `compliance.top_paths[].to` | str | — | 1.0.7 | — | — | — | — |
| `compliance.top_paths_as_of` | str/null | — | 1.0.7 | — | — | — | when the served top_paths were computed; null before the first success. A failed refresh leaves this at the last success |
| `compliance.top_paths_error` | str | — | 1.0.7 | — | — | — | present only when the last top_paths refresh failed |
| `entity_graph.entities_total` | int | — | <=0.9.73 | — | — | — | — |
| `entity_graph.error` | str | — | <=0.9.73 | — | — | — | present only when this section's own query failed |
| `entity_graph.genuinely_referenced_entities` | int | — | <=0.9.73 | — | — | — | — |
| `entity_graph.orphan_entities` | int | — | <=0.9.73 | — | — | — | — |
| `entity_graph.singleton_entities` | int | — | <=0.9.73 | — | — | — | — |
| `entity_graph.top_hubs[]` | list | — | <=0.9.73 | — | — | — | — |
| `entity_graph.top_hubs[].degree` | int | — | <=0.9.73 | — | — | — | — |
| `entity_graph.top_hubs[].name` | str | — | <=0.9.73 | — | — | — | — |
| `entity_graph.unmentioned_entities` | int | — | <=0.9.73 | — | — | — | — |
| `graph_integrity.by_label` | dict | — | <=0.9.73 | — | — | — | empty when clean |
| `graph_integrity.by_label.*` | int | — | <=0.9.73 | — | — | — | — |
| `graph_integrity.by_reason` | dict | — | <=0.9.73 | — | — | — | empty when clean |
| `graph_integrity.by_reason.*` | int | — | <=0.9.73 | — | — | — | — |
| `graph_integrity.clean` | bool | — | <=0.9.73 | — | — | — | — |
| `graph_integrity.error` | str | — | <=0.9.73 | — | — | — | present only when this section's own query failed |
| `graph_integrity.invalid_nodes` | int | — | <=0.9.73 | — | — | — | — |

