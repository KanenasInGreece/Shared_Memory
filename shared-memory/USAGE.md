# Shared Memory — USAGE

Load this file when `SKILL.md` is not enough to make the call. `SKILL.md` has the commands and the refusal codes. This file gives examples and detail. MCP hosts do not load it.

## Contents

- Reading replies
- Elicitation
- Grounding
- Entities
- Project and domain
- Search
- Lineage
- Supersede
- Telemetry
- Token and update

## Reading replies

Reading is two steps: step one ranks and expands, step two is `search --ref
<ref>`. `read_with` names that call. Every record entry on search
`graph_context`, `lineage` and `/memory/graph` is looked up in Postgres on each
call and carries `text` (never cut), `text_is` (`summary` = a whole shorter
summary, REM's or a decision's rationale; `full_record` = the whole record;
`pointer` = no text, the ref is the only context) and `full_record` `{ref,
chars, read_with}`. A decision's rationale is not the whole decision:
`read_with` gives its choice and alternatives. Any entry can be expanded by its
ref, and a `pointer` entry must be. Relations are triples `{relation: {from,
relation, to, props}, record}`; a null end is a record this caller cannot read.
A non-record far end is an object `{label, name}` and that item has no `record`
key. Search never returns superseded or reversed records. Explicit reads show
them with `obsolete` and `superseded_by` when the successor is readable.
`retired_grounds` on a decision hit means its evidence was retired: read the
successor before relying on it. Each `retired_grounds` item names a relation,
and `superseded_by` when that successor is readable. `latest_verdict` on a
retrospective names the verdict that counts most. `found: false` means there is
nothing to read. `lineage`, `search --ref` and a graph query are those reads. An
unprocessed fact or retrospective is a `pointer` whose ref must be expanded. On
`/memory/graph`, nodes inside paths and maps are resolved like any node. Only a
projected property is not the record. `grounded_in`, `consolidated_into` and a
summary's `sources` are references and carry no text.

Graph expansion on a judgement hit derives `belonging`: `{project, domains}` on read (never written; facts have no `belonging` key). `domains` is the same-project union of sections on the decision and sections reached through grounding; another project's facts contribute none.

## Elicitation

A fact is one line, then the call:

```
save "Lock acquisition sorts names first." '{"source":"agent-x","source_ref":"src/locks.py","entities":["LockOrder"]}'
```

If you have no entities, ask once. If there are none, save without `entities`. Do not invent one.

For a decision, ask one question that covers all of these: facts and roles, alternatives, confidence and conditions. Then save:

```
save_decision --title "Sort locks by name" --decided-by "<operator name>" --rationale "Two locks caused deadlocks. We sort locks by name. One global lock makes unrelated requests wait. We accept a sort on the hot path. Conditions: lock sets stay small." --grounded-in "601:based_on" --alternatives "one global lock" --confidence high --elicited
```

`--assisted-by` is the model. `--decided-by` is the person. The gateway replaces `source` with the agent of your token.

For a retrospective, confirm the decision id first. Then save:

```
save_retrospective --pg-id 42 --rating validated --notes "No deadlocks in the soak." --grounded-in "601" --source-ref tests/test_locks.py --elicited
```

"No alternatives" is an answer. A question that you did not ask is not. Use `--elicited` only if you asked.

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

A bare `601` becomes `based_on`. If the `fact_kind` of that fact is `discussion`, it becomes `informed_by`. Name the role when the operator gives one. The gateway refuses a retrospective without `--grounded-in`. It accepts a decision without it, and flags that decision.

```
--alternatives "one global lock" --alternatives "no lock, retry on conflict"
```

Use one flag for each option. The gateway stores the value verbatim. Put the reason against each option in `--rationale`.

## Entities

```
save "…" '{"source":"agent-x","entities":["LockOrder"],"new_entities":["LockOrder"],"entities_provenance":{"LockOrder":"operator"}}'
```

Entity refusals:

- `entities_not_allowed_on_judgement`: a decision or retrospective sent `entities`.
- `new_entities_invalid`: a name is only in `new_entities`.
- `entity_unknown`: ask the operator. Then send the save again with the new names in both `entities` and `new_entities`.
- `entity_confusable`: ask. Then send `confirm_distinct_from` with the near match, or use the existing name.
- `entity_reserved`: the name is a schema word or a project name, which includes the project of this record. Remove it, or name the concept.
- Limits: 50 names (`entities_list_too_long`) and 200 characters for a name (`entity_name_too_long`).

## Project and domain

```
save "…" '{"source":"agent-x","source_ref":"OPERATE.md"}'
```

Run the command from the project directory. The client searches upward and stops at `.git`, `CLAUDE.md`, `AGENTS.md` or `GEMINI.md`. It does not use `$HOME`. `SHARED_MEMORY_PROJECT=name` overrides the folder. An explicit `"project"` wins. Do not type a different name to correct the folder.

```
save "…" '{"source":"agent-x","project":"new-name","new_project":true}'
```

- `project_required`: you supplied no project.
- `project_unknown`: the project is not registered. Do one of three things: use a proposal; send `new_project: true` after the operator confirms; or send `"project":"general_discussion"`. The gateway refuses the same unknown name again.
- `general_discussion` cannot be registered and has no sections.

```
save_decision --title "…" --decided-by "<operator name>" --rationale "…" --new-project --distinct-from "near-name"
```

- `project_spelling_variant`: save with the registered spelling.
- `project_confusable`: name the neighbour in `--distinct-from` (`save_decision`) or in `confirm_distinct_from` (`save` metadata).
- `project_unnameable`: use a letter or a digit.

```
save "…" '{"source":"agent-x","source_ref":"OPERATE.md"}' --domain delivery
save_decision --title "…" --decided-by "<operator name>" --rationale "…" --domain delivery --domain operations
```

Repeat the flag. Do not join sections with commas. Without `--domain`, the record has no section and inherits none. `--domain` on `search` matches the stored `metadata.domains` only.

```
save "…" '{"source":"agent-x","project":"new-name","new_project":true,"new_domain":true}' --domain delivery
```

Use `new_domain: true` or `--new-domain` only after the operator confirms.

- `domain_unknown`: use a proposal, or declare the new section.
- `domain_shape_invalid`: a section is a string or a list of strings.
- `domain_spelling_variant`: use the registered spelling.
- `domain_confusable`: name the near section in `confirm_distinct_from`.
- `domain_without_project`: `general_discussion` has no sections.
- `domain_not_allowed_on_judgement`: remove the domain from the retrospective.

```
save "same words" '{"source":"agent-x"}' --domain other
```

The same content with another project or section is `axis_conflict`. Supersede instead. Saving the same content again does not resolve a renamed section. `registry_unavailable` (503): nothing was written. Retry.

`use_retrospective_endpoint`: `POST /memory/save` got the type `retrospective`. Nothing was written. Use `save_retrospective` with the pg id of that decision (`POST /memory/retrospective`). Do not retry `save`.

`fact_cannot_carry_decision`: a fact has a `decision` object, even an empty one. Remove the object and save the fact. Or set `metadata.type` to `decision` and add `decided_by`, `project` and `rationale`.

## Search

```
search "lock acquisition order" 5 --project widget-line --domain operations --since 2026-08-01
```

- A project name in the query text ranks records that mention it above records that belong to it. Use `--project`.
- Repeat `--domain` to match any of several sections. More than 16 is `filters_invalid`. An unknown name matches nothing.
- `--domain` matches the stored `metadata.domains` only. It misses the `belonging` that a read derives, a retrospective, a decision without a section, and the `metadata.domain` string of a thematic summary. Without `--project`, it matches that name in every project.
- A smaller `limit` does not make the wait shorter. After a timeout, read `backend_capability` on the authenticated `/health`. Set `SEARCH_TIMEOUT_S` only if that estimate is above the ceiling.

`ranked: false` means that there is no Tier-3. After a reranker timeout, the order is the vector order and `score` is null. With `fallback: keyword` (stderr `EMBEDDING UNAVAILABLE`, the embedder is down), each row has `score` 0.0 and `score_normalized` 0.5. An empty result in that state does not mean that nothing is known.

```
lineage fact:816
lineage summary:87
review-hold --summary-id 12 --pg-id 42
```

`stale_sources` (`[{"old": N, "superseded_by": M}]`) and `retired_summaries` carry `superseded_by` only when the successor is readable. `retired_summaries` (on an insight) is `[{"summary_id": Y, "superseded_reason": "…", "superseded_by": Z, "unsupported": […]}]`.

- `superseded_by` is present only when you can read the successor. A null value in `stale_sources` is a retraction.
- `old` can be a fact, a decision or a retrospective. Run `lineage` with the qualified ref. A 404 names the correct ref. Do not assume `fact:`.
- A non-empty `unsupported` list on an insight means that a superseded fact left a decision without thematic support. To restore it, save a retrospective (`validated` or `refined`) on that decision, grounded on the new fact. Or reverse the decision.
- A null `superseded_by` in `retired_summaries` depends on `superseded_reason`. `'lineage'` with no successor: the group does not qualify any more, the insight still stands, review it. `'coverage'`: a larger summary replaced it.
- Run `lineage summary:Y` for the detail.
- The `source_pg_ids` of an insight are decisions and retrospectives. Those of a community summary are facts.

A `search --ref` entry has `by_ref: true`.

- A ref that is not returned says why: `found: false` with `reason` `missing`, `wrong_type` (`actual_ref` is the correct one) or `not_visible`.
- `obsolete: "superseded"` has `superseded_by` when you can read the successor (null when the record was retracted).
- `obsolete: "reversed"` has `superseded_by` with the reversing retrospective, when you can read it.
- `summary_refs` are the summaries of an insight, as refs. Never give `metadata.summary_ids` to `--ref`.

## Lineage

```
lineage fact:816
lineage summary:87
lineage 816
```

`fact:816` is the fact. `summary:87` is the narrative. A bare `816` means the facts table, so a bare id copied from a summary is the wrong record. A qualified ref with the wrong type gives a 404 that names the correct ref.

`lineage <ref>` tells you what happened to a record. An unprocessed fact or retrospective is a `pointer`: expand its ref. `related` is absent on a summary and when the graph is unavailable. `related_more` means that the list was cut.

## Supersede

```
save "Lock acquisition sorts names first." '{"source":"agent-x","entities":["LockOrder"]}' --supersedes 42
supersede --pg-id 42 --by 43
review-hold --summary-id 12 --pg-id 42
save_retrospective --pg-id 60 --rating reversed --notes "The global lock won." --grounded-in "601"
```

`--supersedes` and `supersede` refuse a decision or a retrospective. A new retrospective on the same `--pg-id` is the live verdict.

If a supersession would leave a standing decision with no other standing grounding fact, the gateway refuses with HTTP 409 `decision_loses_last_ground`. Ask the operator about each decision. What you send next depends on the answer:
1. **The decision still stands.** Send `--acknowledge-standing ID "the operator's words"` once for each decision. A bare id, an empty string or a placeholder is refused. There is no `id:answer` syntax.
2. **The new fact supports the decision.** Save the new fact WITHOUT `--supersedes`. Save a retrospective (`validated` or `refined`) grounded on the new fact as based_on (`--grounded-in "NEW_ID:based_on"`). Then supersede the old fact with `--by <new_id>`. The decision now has a standing fact, so no acknowledgement is necessary. Name the role: a bare id on a discussion fact becomes `informed_by`, and the gateway refuses again.
3. **The new fact argues for reversal.** Save the new fact WITHOUT `--supersedes`. Save a retrospective (`reversed`) grounded on the new fact as based_on (`--grounded-in "NEW_ID:based_on"`). Then supersede the old fact with `--by <new_id>`. The decision is now superseded, so no acknowledgement is necessary.

The 409 body lists the decisions in `decisions_needing_answer`. It does not use `acknowledge_standing`: that key is the map of the operator's words that you send, and a list is refused.

HTTP 403 `decision_not_visible` is not a role refusal. You cannot read that decision. Remove its id from `acknowledge_standing` and ask the operator.

⛔ Refuse a supersession that removes a decision's last based-on fact until the operator answers (decision:2802); the operator's words are carried per decision (fact:2809).

If a fact is already superseded, the gateway refuses with HTTP 409 `fact_already_superseded`. Run `lineage fact:N` to see the successor or the retraction.

```
graph "MATCH (n:Fact) RETURN n.pg_id LIMIT 5"
```

The gateway blocks `CREATE`, `DELETE`, `DETACH DELETE`, `SET`, `REMOVE`, `MERGE`, `CALL`, `LOAD CSV` and `DROP`. A refusal from Neo4j is `cypher_rejected`. More rows than the cap is `graph_row_cap_exceeded`.

## Telemetry

```
status
doctor
```

`status` reads `/health`, then `GET /memory/telemetry`. `doctor` exits with a non-zero code when the client and the gateway do not agree. An anonymous `/health` gives `status`, `version` and `api_version`. A full `/health` reply with `"auth_required": false` means that authentication is off. To see which backend is down, you need a bearer token. HTTP 503 from `/health` means that the embedder or the reranker is down. Without the embedder, a save cannot make a vector.

`consolidation.stalled: true` means that at least one cycle type is stalled. `stalled_types` names the stalled types. `eligible_clusters: 0` on `GET /memory/telemetry` means idle. `backend_capability` can keep the numbers of the previous encoder: check `probed_at`. `Documentation/telemetry-contract.md` lists the fields. Do not paste it into a prompt.

A non-null outbox `failed_age` is for the operator (see the runbook). The client does not retry it.

## Token and update

```
bash <skill-dir>/scripts/update_skill.sh
```

The token is `AGENT_TOKEN` in `<skill-dir>/.env`, mode 600. Do not source the file (`.`), print it with `cat`, or paste it. The script never overwrites `.env`. It appends each example key that the file does not have, except `AGENT_TOKEN`. If your token is under another name, the script warns that there is no `AGENT_TOKEN` line. Move the real value to `AGENT_TOKEN` before the next call.

While `doctor` says incompatible, `search` works. Do not `save`, `save_decision` or `save_retrospective` until you update.

After the update, compare `<!-- shared-memory:constitution-snippet vN -->` in your constitution file with `<skill-dir>/CONSTITUTION_SNIPPET.md`.

- If the marker is newer, show the operator the new block and what changed. Do not overwrite the old block.
- If there is no marker, ask before you add the block.