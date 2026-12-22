# Shared Memory — USAGE

Load this when `SKILL.md` is not enough to make the call. The commands and the refusal codes stay there. This file is the next example. It is not a second index. MCP hosts do not load it.

## Elicitation

Fact, one line, then the call:

```
save "Lock acquisition sorts names first." '{"source":"grok","source_ref":"src/locks.py","entities":["LockOrder"]}'
```

No entities: ask once, accept none, and send the save without `entities`. Do not invent one.

Decision, after one batched ask (facts and roles, alternatives, confidence, conditions):

```
save_decision --title "Sort locks by name" --decided-by "Xenofon" --rationale "Two locks caused deadlocks. We sort locks by name and do not use a global lock. We accept a sort on the hot path." --grounded-in "601:based_on" --alternatives "one global lock" --confidence high --elicited
```

`--assisted-by` is the model. `--decided-by` is the person. The gateway overwrites `source`.

Retrospective, after you confirm the decision id:

```
save_retrospective --pg-id 42 --rating validated --notes "No deadlocks in the soak." --grounded-in "601" --source-ref tests/test_locks.py --elicited
```

"No alternatives" is a choice. Skipping the question is not. `--elicited` only if you asked.

## Grounding

```
--grounded-in "601:based_on,602:rejected"
```

| Role | Use it when |
|---|---|
| `based_on` | The evidence the choice rests on |
| `considered` | Weighed, not the basis |
| `rejected` | Set aside |
| `under_conditions` | The choice holds only under this |
| `informed_by` | Soft input |

A bare `601` becomes `based_on`, or `informed_by` when that fact's `fact_kind` is `discussion`. Name the role when the operator has one. A retrospective with no `--grounded-in` is refused.

```
--alternatives "one global lock" --alternatives "no lock, retry on conflict"
```

One flag, one option, stored verbatim. Why-not stays in `--rationale`.

## Entities

```
save "…" '{"source":"grok","entities":["LockOrder"],"new_entities":["LockOrder"],"entities_provenance":{"LockOrder":"operator"}}'
```

A decision or retrospective that sends `entities` is `entities_not_allowed_on_judgement`. A name only in `new_entities` is `new_entities_invalid`. `entity_unknown`: ask, then re-send `new_entities` for the new names, each also in `entities`. `entity_confusable`: ask, then `confirm_distinct_from` naming the near match, or save the existing name. `entity_reserved`: the name is schema vocabulary or a project name (including this record's own project). Drop it or name the concept. Caps: 50 names, 200 characters (`entities_list_too_long`, `entity_name_too_long`).

## Project and domain

```
save "…" '{"source":"grok","source_ref":"OPERATE.md"}'
```

Run from the project directory. The walk stops at `.git`, `CLAUDE.md`, `AGENTS.md`, or `GEMINI.md`, not `$HOME`. `SHARED_MEMORY_PROJECT=name` overrides it. An explicit `"project"` wins. Do not type a different name to fix the folder.

```
save "…" '{"source":"grok","project":"new-name","new_project":true}'
```

`project_required`: nothing supplied. `project_unknown`: not registered. Then one of three: a proposal, `new_project: true` after the operator confirms, or `"project":"general_discussion"`. The same unknown name again is refused. `general_discussion` cannot be registered and has no sections.

```
save_decision --title "…" --decided-by "Xenofon" --rationale "…" --new-project --distinct-from "near-name"
```

`project_spelling_variant`: save the registered spelling. `project_confusable`: `--distinct-from` names the neighbour. `project_unnameable`: use a letter or digit.

```
save "…" '{"source":"grok","source_ref":"OPERATE.md"}' --domain delivery
save_decision --title "…" --decided-by "Xenofon" --rationale "…" --domain delivery --domain operations
```

Repeat the flag. Do not comma-pack. Omit `--domain` and the record stores no section. It does not inherit one. `--domain` on search matches stored `metadata.domains` only.

```
save "…" '{"source":"grok","project":"new-name","new_project":true,"new_domain":true}' --domain delivery
```

`new_domain: true` and `--new-domain` only after the operator confirms. `domain_unknown`: pick a proposal or declare it. `domain_shape_invalid`: a section is a string or a list of strings. `domain_spelling_variant`: use the registered spelling. `domain_confusable`: `confirm_distinct_from` names the near section. `domain_without_project`: `general_discussion` has no sections. `domain_not_allowed_on_judgement`: drop the domain from the retrospective.

```
save "same words" '{"source":"grok"}' --domain other
```

Same content, other axes: `axis_conflict`. Supersede instead. A renamed section is not resolved on a re-save. `registry_unavailable` (503): nothing was written. Retry.

`use_retrospective_endpoint`: `POST /memory/save` was given type `retrospective`. Nothing was written. Send `save_retrospective` against that decision's pg id (`POST /memory/retrospective`). Do not retry the save.

`fact_cannot_carry_decision`: a fact carried a `decision` object, including an empty one. Drop the object and save the fact, or set `metadata.type` to `decision` and include `decided_by`, `project`, and `rationale`.

## Search

```
search "lock acquisition order" 5 --project widget-line --domain operations --since 2026-08-01
```

A project name inside the query ranks mentions above members. `--domain` is OR. Repeat it. More than 16 is `filters_invalid`. An unknown name matches nothing. `--domain` matches stored `metadata.domains` only (missing read-side `belonging`, a retrospective, a decision that omitted a section, and a thematic summary's `metadata.domain` string; without `--project`, it matches that literal in every project). A smaller `limit` does not make the wait shorter. On a timeout, read `backend_capability` on authenticated `/health`. `SEARCH_TIMEOUT_S` only when that projection exceeds the ceiling.

`ranked: false` drops Tier-3: on reranker timeout it is vector order with `score` null; on `fallback: keyword` (stderr `EMBEDDING UNAVAILABLE`, embedder down) rows carry `score` 0.0 and `score_normalized` 0.5. Empty in that state is not "nothing known".

```
lineage fact:816
lineage summary:87
review-hold --summary-id 12 --pg-id 42
```

`stale_sources` (`[{"old": N, "superseded_by": M}]`) and `retired_summaries`
(`[{"summary_id": Y, "superseded_reason": "…", "superseded_by": Z,
"unsupported": […]}]` on an insight) carry `superseded_by` only when the
successor is readable. `old` may be a fact, a decision, or a retrospective.
A null `superseded_by` is a retraction. `lineage` the qualified ref (a 404
names the real ref). Do not force `fact:`. An insight shows a non-empty
unsupported list when a superseded
fact left a decision without thematic support; restore it by a retrospective
on that decision grounded on the new fact (validated or refined), or reverse
the decision. A null `superseded_by` depends on `superseded_reason`:
`'lineage'` with no successor = the group no longer gates, the insight stands,
review it; `'coverage'` = retired by a larger summary. `lineage summary:Y`.
An insight's `source_pg_ids` are decisions and retrospectives. A community
summary's `source_pg_ids` are facts.

`search --ref` entries carry `by_ref: true`. One that was not returned says
why: `found: false` with `reason` `missing`, `wrong_type` (then `actual_ref`
is the real one) or `not_visible`. `obsolete: "superseded"` comes with
`superseded_by` when the successor is readable (null when retracted);
`obsolete: "reversed"` comes with `superseded_by` naming the reversing
retrospective when readable. `summary_refs` are an insight's summaries as
refs; never pass `metadata.summary_ids` to `--ref`.

## Lineage

```
lineage fact:816
lineage summary:87
lineage 816
```

`fact:816` is the fact. `summary:87` is the narrative. A bare `816` is the facts table, so a bare id copied off a summary is the wrong record. A qualified ref of the wrong type is a 404 that names the right ref.

`lineage <ref>` says what happened to a record. The entry shape is in `SKILL.md`.
An unprocessed fact or retrospective is a `pointer` whose ref must be expanded.
`related` is absent on a summary, and when the graph is unavailable; `related_more` means the list was cut. `grounded_in`, `consolidated_into` and a summary's `sources`: see `SKILL.md`.

## Supersede

```
save "Lock acquisition sorts names first." '{"source":"grok","entities":["LockOrder"]}' --supersedes 42
supersede --pg-id 42 --by 43
review-hold --summary-id 12 --pg-id 42
save_retrospective --pg-id 42 --rating reversed --notes "The global lock won." --grounded-in "601"
```

`--supersedes` and `supersede` refuse a decision or a retrospective. A new retrospective on the same `--pg-id` is the live verdict.

If superseding a fact would leave standing decisions with no other standing fact grounds, the gateway refuses with HTTP 409 `decision_loses_last_ground`. Ask the operator about each decision. The second submission depends on the operator's answer:
1. **Decision still stands:** re-send `--acknowledge-standing ID "the operator's words"` once per decision. A bare id, an empty string, or a placeholder is refused. There is no `id:answer` syntax.
2. **New fact supports the decision:** save the new fact first WITHOUT `--supersedes`, save a retrospective (`validated` or `refined`) grounded on the new fact as based_on (`--grounded-in "NEW_ID:based_on"`), then supersede the old fact with `--by <new_id>`. The thread now has a standing fact, so no acknowledgement is needed. A bare id on a discussion fact becomes `informed_by`, and the check would refuse again.
3. **New fact argues for reversal:** save the new fact first WITHOUT `--supersedes`, save a retrospective (`reversed`) grounded on the new fact as based_on (`--grounded-in "NEW_ID:based_on"`), then supersede the old fact with `--by <new_id>`. The decision is now superseded, so no acknowledgement is needed.

The 409 body lists those decisions under `decisions_needing_answer`. It does not list ids under `acknowledge_standing`, because that key is the map of the operator's words and a list is refused.

HTTP 403 `decision_not_visible` is not a role refusal. Drop that decision id from `acknowledge_standing` (the caller cannot read it) and ask the operator.

⛔ Refuse a supersession that removes a decision's last based-on fact until the operator answers (decision:2802); the operator's words are carried per decision (fact:2809).

If a fact is already superseded, the gateway refuses with HTTP 409 `fact_already_superseded`. Re-read `lineage fact:N` to inspect the successor or retraction.

```
graph "MATCH (n:Fact) RETURN n.pg_id LIMIT 5"
```

`CREATE`, `DELETE`, `DETACH DELETE`, `SET`, `REMOVE`, `MERGE`, `CALL`, `LOAD CSV`, and `DROP` are blocked. Neo4j's own refusal is `cypher_rejected`. More rows than the cap is `graph_row_cap_exceeded`.

## Telemetry

```
status
doctor
```

`status` is `/health` then `GET /memory/telemetry`. `doctor` exits non-zero when the client and gateway disagree. Anonymous `/health` is `status`, `version`, `api_version`. Which backend is down needs a bearer token. HTTP 503 from `/health` means a save cannot embed.

`consolidation.stalled: true` means at least one cycle type is stalled. `stalled_types` names which. `eligible_clusters: 0` on `GET /memory/telemetry` is idle. `backend_capability` can keep the previous encoder's numbers. Check `probed_at`. The field list is `Documentation/telemetry-contract.md`. Do not paste it into a prompt.

A non-null outbox `failed_age` is an operator statement in the runbook, not a client retry.

## Token and update

```
bash <skill-dir>/scripts/update_skill.sh
```

The token is `AGENT_TOKEN` in `<skill-dir>/.env`, mode 600. Do not `.` the file, `cat` it, or paste it. The script never overwrites `.env`. It appends any example key the file does not already name. If the secret is under another name, that append adds the placeholder `AGENT_TOKEN` and the client sends it. Move the real value onto `AGENT_TOKEN` before the next call.

While `doctor` says incompatible, `search` still works; pause writes — do not `save`, `save_decision`, or `save_retrospective` until updated.

After the update, compare `<!-- shared-memory:constitution-snippet vN -->` in the constitution with `<skill-dir>/CONSTITUTION_SNIPPET.md`. A newer marker: show the operator the new block and what changed. Do not overwrite it. No marker: ask before splicing one.
