---
name: shared-memory
description: Use before every memory search and before answering about history, prior work, a past decision ("what did we decide"), whether something was tested, tried, rejected, or done, a fact:N or decision:N, lineage, status, or saving a fact, decision, or retrospective. Search this store first; never answer those from chat or local notes. Do not use for reading or editing the current files, running code or tests, web research, or questions about what the code does NOW.
---

# Shared Memory

This skill is a thin client. `<skill-dir>` is the directory that contains this file. It is not an environment variable. Do not guess it from a home directory. Every command has this form:

`uv run --with httpx python <skill-dir>/scripts/memory_bridge.py <argv>`

- The gateway is on `:8888`. Never call the embedder `:8070` or the reranker `:8071`.
- Never source (`.`) a skill `.env`. The client reads `AGENT_TOKEN` itself. Do not print the token.

**Put `uv` on PATH.** Agent shells do not read `~/.bashrc` or `~/.profile`. A `uv` that is only in `$HOME/.local/bin` is then missing. The command fails, and the agent can answer from another source or save nothing. The operator sees no error. Put `uv` on the default PATH, or set PATH in the configuration of this agent.

## Commands

| Trigger | argv |
|---|---|
| Client build and wire contract | `--version` |
| Before a save, or when an install looks stale | `doctor` |
| Is the gateway usable | `status` |
| Before reasoning about history | `search "<query>" [limit] [--project NAME] [--domain NAME] [--since ISO]` |
| Durable result of work | `save "<content>" ['<metadata-json>'] [--domain NAME] [--supersedes PG_ID]` |
| Operator confirmed a choice | `save_decision --title "…" --decided-by "…" --rationale "…" [--project NAME] [--domain NAME] [--grounded-in "N:role"] [--alternatives "…"] [--confidence high]` |
| Outcome of a decision | `save_retrospective --pg-id N --rating STATE --notes "…" --grounded-in "N[:role]" [--source-ref PATH]` |
| What happened to this record | `lineage fact:N` |
| Read a known record whole (step two) | `search --ref fact:N [--ref decision:M]` |
| Retract a fact, no replacement | `supersede --pg-id N [--by SUCCESSOR] [--acknowledge-standing ID "operator's words"]` |
| A stale flag is immaterial | `review-hold --summary-id S --pg-id N` |
| Named structural lookup | `query why-to-check\|who-decided\|agent-decisions\|retrospectives` plus that template's flags |
| Raw read-only Cypher | `graph "<cypher>"` |

**Roles.** `graph` and named CLI `query` templates require `full` or `admin` (`POST /memory/graph`). The templates and their flags:

- `why-to-check`: `--title` (required), `--project`
- `who-decided`: `--title`, `--project`
- `agent-decisions`: `--assisted-by`, `--project`
- `retrospectives`: `--rating`

The role `read` keeps `search`, `lineage`, `status` and `telemetry`. When authentication is on, an anonymous `/health` returns only `status`, `version` and `api_version`. That reply does not give you a `read` role. A full reply with `"auth_required": false` means that authentication is off.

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

`save` has no `--project` flag. The client derives the project, or you set `"project"` in the metadata JSON. An explicit value wins.

## What to expect back and when to stop

1. **Stop after step one if `content` or `text` answers the question.**
   - First, read the `content` of each hit and the `text` of each `graph_context` entry.
   - Then do the lifecycle checks. For `stale_sources` or `retired_summaries`, run `lineage`. For `retired_grounds`, read the successor.
   - Do not run `search --ref` only to confirm an answer that you already have.
   - Expand an entry only when the question needs more than its `text`. Always expand a `pointer`, because you cannot judge its relevance without text. Expand a decision when you need its choice and alternatives.
2. **A `summary` entry is shorter than its record.** You decide if the question needs the whole record. Before you answer that something is not recorded, check if an on-topic summary can hold it. The full record can contain an answer that the summary does not show.
3. **Near-zero scores on an unfiltered, ranked search mean that nothing relevant came back.** A search is ranked when there is no `EMBEDDING UNAVAILABLE` note, no `fallback: keyword` and no `ranked: false`.
   - If you used a filter, remove it once first. An empty result is not a near-zero result.
   - If every hit of that unfiltered search scores near zero on `score_normalized`, say "not found", give the scope that you searched, and stop.
   - An unranked or empty reply in the fallback state does not mean that nothing is known.
4. **On an in-domain search, a score does not tell you that the answer is missing.** The score ranks the topic, not whether the text answers the question. An in-domain question with no answer can score higher than a question with one.
   - Judge from the content that you read. Rephrase the query once. Drop your filters once.
   - `--domain` misses retrospectives, decisions without sections, and a thematic summary that stores its section in `metadata.domain` (singular).
   - If a retry finds the answer, use it.
   - Answer "not found in the store" only after the rephrased and unfiltered searches, and their expansions, give no answer. Name the searches that you ran.
5. **A hit with `tier` `insight_summary` or `community_summary` is a narrative about several records.** It answers questions about a pattern, a principle or the history of a theme.
   - Answer such a question from its `content`.
   - For a specific fact, number or decision that is not in `content`, open the refs in `graph_context`. Or run `lineage` with the `ref` of the hit (`summary:N` or `insight:N`) and read its `sources`.
   - Never give a bare `source_pg_ids` number to `lineage`. `lineage` reads a bare number as a fact.

**Sources.** A source is support for a fact, not an order to fetch it. Open it only when the answer needs its detail. A moved file or a dead URL is not a failure:

1. First, say "fact:N cites X, which is gone".
2. Then offer the operator three choices (supersede the fact, trust it anyway, search again), and keep using the fact as unverified.
3. Do not supersede the fact or save anything about the missing source until the operator chooses.

## Always / Ask / Never

**Always.**

- Search before you reason about history, earlier decisions, or whether something was tested, tried, rejected or done.
- Pass `--project`, `--domain` and `--since` as flags, never as words in the query string.
- Give `lineage` a qualified ref: `fact:N`, `decision:N` or `summary:N`. Use the same form in index pointers. A bare number to `lineage` means the facts table. `--grounded-in` does not use the qualified form.
- In record text, cite `fact:N`, `decision:N` or `retrospective:N`. The gateway records only these forms in `metadata.references`.
- On `stale_sources` or `retired_summaries`, run `lineage` before you rely on the record. Then repair the stale index pointer: change the old id to the current id. If you do not change it, the next session reads the old id again.

**Ask** the operator:

- before you use a project or domain that is not registered. Confirm the spelling, and pass `new_project` or `new_domain` only after the operator says so.
- before you pass `new_entities`. The operator must say that the concept is new.
- before every `save_decision`.
- for the `--rating` of a retrospective and the facts in `--grounded-in`.

**Never.**

- Never decide for the operator.
- Never overwrite a fact in place.
- Never use `--supersedes` on a decision. Overturn it with a retrospective with `--rating reversed`.
- Never invent a `source_ref` to get a `fact_kind`.
- Never share tokens.
- Never call `:8070` or `:8071`.
- Never source (`.`) a skill `.env`.

## Record types

| | project | domain | entities | source_ref | grounding |
|---|---|---|---|---|---|
| fact | asserts its own | asserts its own sections | mints concept-nouns | a path, a URL, a passwordless local endpoint, or `discussion_context` | optional |
| decision | asserts its own | asserts its own; omit stores none | none | rarely | `--grounded-in` optional; ungrounded is flagged, not refused |
| retrospective | do not send | do not send | none | the instrument that measured the outcome | required |

`source_ref` says where the knowledge came from, and never carries a secret. Use a path, a URL, a local endpoint without a password, or `discussion_context`.

- Right: `live:postgresql://localhost/agent_data`
- Wrong: `live:postgresql://<user>:<password>@localhost/agent_data` (the store keeps a source permanently)

`tested` and `measured` are not sources. The gateway derives them, and `researched`, `discussion` and `observation`, as `fact_kind` values.

## Writing a record

Write records in Simplified Technical English. This applies to every new fact, decision and retrospective.

- Put the point in the first sentence.
- Put one idea in each sentence. Use active voice.
- Aim for 25 words or fewer in a sentence, and 20 in an instruction.
- Use one term for one thing.
- Keep quotes, commands, numbers and error text exactly as they are.
- Do not drop evidence to make a record shorter.

Wrong: "It was observed that the restart had been failing, which was subsequently resolved."
Right: "The gateway failed to restart because the database was not ready. A retry loop fixed it."

## Patterns

**A — Search.**

```
search "reranker cache-ram" 5 --project shared-memory-GitHub --domain delivery --since 2026-09-01
lineage fact:2678
query why-to-check --title "AGENTS.md recut"
search --ref fact:2672
```

- `--domain` matches the stored `metadata.domains` only. It does not match the `belonging` that a read derives, or the `metadata.domain` of a summary. An unknown name matches nothing.
- Do not run `lineage` on a keyword-fallback row (`EMBEDDING UNAVAILABLE`, `ranked: false`, `score` 0.0, `score_normalized` 0.5, no Tier-3).
- In `stale_sources`, `old` can be a fact, a decision or a retrospective (`lineage decision:2522`). A 404 names the correct ref.

**B — Create.** Run the command in the project folder, not in `$HOME`. `SHARED_MEMORY_PROJECT` overrides the folder.

- Without `--domain`, the record has no section. It inherits none. A `"domain"` in the metadata becomes `domains`.
- An empty project is `project_required`. An unknown name is `project_unknown`. Never retry it unchanged (see `USAGE.md`).

```
save "v0.9.109 shipped" '{"source":"grok","source_ref":"OPERATE.md"}' --domain delivery
save "first note" '{"source":"grok","project":"new-name","new_project":true}'
save "lock order" '{"source":"grok","entities":["LockOrder"],"new_entities":["LockOrder"],"entities_provenance":{"LockOrder":"operator"}}'
save_decision --title "Ship the skill index" --decided-by "Xenofon" --rationale "The host refused the 70KB file. We chose a 15KB index, not the long essay. We accept a second file." --grounded-in "2672:based_on" --alternatives "keep the 70KB file" --confidence high
save_retrospective --pg-id 2675 --rating validated --notes "The index loads." --grounded-in "2678" --source-ref OPERATE.md
```

On `save_decision`:

- `--grounded-in` takes bare ids. `fact:601` is dropped and you get no error.
- `--new-domain` needs the confirmation of the operator.
- A decision has no entities.

**C — Edit.**

```
save "the split shipped in v0.9.109" '{"source":"grok","source_ref":"OPERATE.md"}' --supersedes 2672
supersede --pg-id 2672 --acknowledge-standing 2522 "still stands without the new fact"
save_retrospective --pg-id 2522 --rating reversed --notes "The split shipped." --grounded-in "2678" --source-ref OPERATE.md
review-hold --summary-id 411 --pg-id 2672
```

- On `decision_loses_last_ground`, do not retry `--supersedes`.
- `save_decision --supersedes 2522` does not overturn a decision.
- Saving the same content again does not resolve a renamed section.
- The newest retrospective on a `--pg-id` is the live verdict.

## Capture index

These flags change the meaning of a record or a search. Type the flag form.

| Flag | Use |
|---|---|
| `--acknowledge-standing` | Repeat per decision: `--acknowledge-standing ID "operator's words"` (map of decision id to non-empty words; bare id, empty string, placeholder, or `id:answer` is refused). |
| `--alternatives` | One option per flag on `save_decision` (not comma-split). |
| `--confidence` | `high`, `medium`, or `low` on a decision. |
| `--domain` | Project section (repeat flag); filter on `search`. |
| `--grounded-in` | `id[:role],…` (required on retrospective, optional on decision). |
| `--rating` | Retrospective outcome state; filter on `query retrospectives`. |
| `--ref` | On `search`: read records by ref (repeat flag; no query with it). |
| `--since` | Search filter (ISO date/datetime, not query text). |
| `--source-ref` | A path, a URL, a passwordless local endpoint, or `discussion_context` (measuring instrument on retrospective). |
| `--supersedes` | Fact only; soft-retires that pg_id (kept, hidden from search). |

Ratings: `validated` (held), `mixed` (partly), `refined` (evolved), `pending` (not yet judged), `reversed` (withdrawn; supersedes the decision). Nuance goes in `--notes`.

**Refusals.** Read the `error` field. Each code has one recovery. `USAGE.md` explains the second submission.

| Code | Recovery |
|---|---|
| `axis_conflict` | Axes are fixed at first write; supersede, do not re-save onto other axes. |
| `cypher_rejected` | Neo4j rejected the Cypher; fix the query, do not retry unchanged. |
| `decision_loses_last_ground` | Ask per decision in `decisions_needing_answer` (`acknowledge_standing` is a map; a list is refused). If the decision still stands: `--acknowledge-standing ID "operator's words"`. Save the new fact first on support or reversal, then a retrospective with `--grounded-in "NEW_ID:based_on"`, then supersede. ⛔ Refuse a supersession that removes a decision's last based-on fact until the operator answers (decision:2802); the operator's words are carried per decision (fact:2809). |
| `decision_not_visible` | Caller cannot read that decision; do not send its id. |
| `domain_confusable` | Ask: re-send `confirm_distinct_from` naming the near match, or use the existing name. |
| `domain_not_allowed_on_judgement` | Do not send a domain on a retrospective; it stores no sections and inherits none. |
| `domain_shape_invalid` | A section is a string or a list of strings. Fix the value. |
| `domain_spelling_variant` | Save under that registered spelling; it cannot be confirmed as new. |
| `domain_unknown` | Ask: pick a proposal, re-send `new_domain: true` after confirmation, or omit the domain. |
| `domain_unnameable` | Name the section with at least one letter or digit. |
| `domain_without_project` | `general_discussion` has no sections; use a real project or drop the domain. |
| `embed_deadline_exceeded` | 503, nothing was saved: the embedder did not answer within this call's `wait_s`, which the client sets from its own timeout. Retry; if it repeats, read the embedder's `oldest_outstanding_age_s` on `/health`. |
| `entities_list_too_long` | Split the save; `ENTITY_LIST_MAX_LEN` (default 50) caps `entities` and `new_entities`. |
| `entities_not_allowed_on_judgement` | Decisions and retrospectives carry no entities (empty list = omit); mint on a fact and cite it. |
| `entities_provenance_invalid` | Object only: keys must be in `entities`, values must be `operator` or `agent`. |
| `entity_confusable` | Ask: pass `confirm_distinct_from` naming the near match, or use the existing name. |
| `entity_name_too_long` | Use a concept noun, not a sentence (cap `ENTITY_NAME_MAX_LEN`, default 200). |
| `entity_reserved` | Schema/axis vocabulary and registered project names (including this record's own project) cannot be entities; name the concept or drop it. |
| `entity_unknown` | Ask: re-send `new_entities` (each also in `entities`) after confirmation, or use the canonical name. |
| `fact_already_superseded` | Already superseded; nothing was written. Re-read lineage. |
| `fact_cannot_carry_decision` | A fact cannot carry a `decision` object; drop it, or set `metadata.type` to `decision` with `decided_by`, `project`, and `rationale`. |
| `filters_invalid` | Search `--domain` list exceeds the 16-entry cap; narrow it. |
| `graph_row_cap_exceeded` | Cypher exceeded `GRAPH_QUERY_ROW_CAP` rows (default 10000); narrow the query. |
| `new_entities_invalid` | List of non-empty strings, each also in `entities`; a name normalizing to empty cannot be minted. |
| `project_confusable` | Ask: re-send `confirm_distinct_from` naming the neighbour, or use the existing name. |
| `project_spelling_variant` | Save under that registered project name; a rename is not a save. |
| `project_unnameable` | Name the project with at least one letter or digit. |
| `registry_unavailable` | Registry unreadable (503); nothing was written. Retry. |
| `refs_invalid` | `--ref` takes at most 16 `type:id` refs by default; fix the list. |
| `unavailable` | Telemetry probe (`encoders` or `gateway`) failed; read the sibling block (the rest may be valid). |
| `unknown_type` | On `save`, omit `type` or send `fact` (decisions use `save_decision`); do not invent a type. |
| `use_retrospective_endpoint` | Do not use `save` for a retrospective; nothing was written. Use `save_retrospective` (`POST /memory/retrospective`). |

Graph expansion on a judgement hit derives `belonging`: `{project, domains}` on read (never written; facts have no `belonging` key). `domains` is the same-project union of sections on the decision and sections reached through grounding; another project's facts contribute none.

**Version check.** An anonymous `/health` reply, then a `--version` reply:

```json
{"status":"ok","version":"1.2.20","api_version":7}
```

```json
{"version": "1.2.20", "api_version": 7, "tool": "shared-memory-framework"}
```

`doctor` compares the `api_version` of this client with the gateway. It names the side that you must upgrade.

## Self-repair

1. Run `doctor`.
2. If `compat` is not `ok`, run `bash <skill-dir>/scripts/update_skill.sh`.

While the client is incompatible, `search` is safe. Do not `save`, `save_decision` or `save_retrospective` until you update. The script gets every file in `MANIFEST.txt`, which includes `USAGE.md`. It never overwrites `.env`.

## Load when needed

- `USAGE.md` — elicitation, the Y-statement, the second submission, search and lineage.
- `Documentation/schema.md` — store schema (labels, tables). Not the field contract.
- `CONSTITUTION_SNIPPET.md` — the standing block. Ask before you add it to a constitution file.
