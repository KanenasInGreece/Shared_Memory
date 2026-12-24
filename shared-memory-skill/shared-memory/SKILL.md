---
name: shared-memory
description: The team's permanent memory of facts, decisions and retrospectives across sessions. Use before every memory search, status or lineage check; before answering about prior work, a past decision ("what did we decide", "why did we"), whether something was tested, tried, rejected or done ("did we try"), "is this still true", or a fact:N, decision:N, retrospective:N or summary:N; and when saving a result, decision or outcome, when the user says "remember this", or at handoff. Search this store first; never answer those from chat or local notes. Not for reading or editing current files, running code or tests, web research, git history, or what the code does now.
---

# Shared Memory

Other agents and later sessions know only what is in this store. Search this store first; never answer history questions from chat or local notes. Leave behind what you learned.

Run every command in this form, from the project folder:

`uv run --with httpx python <skill-dir>/scripts/memory_bridge.py <argv>`

`<skill-dir>` is the directory of this file. It is not an environment variable. Do not guess it from a home directory. The client reads `AGENT_TOKEN` itself.

## Find

A worked session. The question is "did we ever raise the upload limit?"

```
search "upload size limit" 5 --project project-a
lineage fact:41
search --ref fact:57
```

1. Search with the subject as the query. Pass `--project`, `--domain` and `--since` as flags, not as words in the query.
2. Read the `content` of each hit and the `text` of each `graph_context` entry. Then do the life checks below. If the text answers the question, answer and stop. Do not run `search --ref` only to confirm it.
3. A hit cites fact:41. `lineage` shows that fact:57 superseded it.
4. Read fact:57 whole, answer from it, and name the record: "Yes, the cap was raised (fact:57)."

**Reading is two steps.** Step one ranks and expands. Step two is `search --ref <ref>`, and `read_with` names that call. Any entry can be expanded by its ref, and a pointer entry must be. A pointer (`text_is: pointer`) has no text, so you cannot judge it without reading it.

**Check the life of a record before you rely on it.**

- On `stale_sources` or `retired_summaries`, run `lineage`. On `retired_grounds`, read the successor.
- Give `lineage` a qualified ref: `fact:N`, `decision:N`, `retrospective:N`, `summary:N` or `insight:N`.
- If an index or a handoff still shows the old id, rewrite the index line to the current id. The next session then reads the right record.

**Before you say "not found":**

1. Judge by the content, not by the score. A score ranks the topic, not whether the text answers.
2. Rephrase the query once.
3. Remove your filters once. `--domain` misses retrospectives, decisions without sections, and thematic summaries.
4. Expand each on-topic `summary` or `pointer` entry. A full record can hold an answer that its summary does not show.
5. Say "not found in the store" and name the searches that you ran.

One shortcut: if every hit of an unfiltered, ranked search scores near zero on `score_normalized`, say "not found" and give the scope. An empty result is not a near-zero result.

`ranked: false` means that the search is not ranked. With `EMBEDDING UNAVAILABLE` or `fallback: keyword`, an empty reply does not mean that nothing is known, and you do not run `lineage` on a keyword-fallback row.

A summary hit (`insight_summary`, `community_summary`) answers a question about a pattern or a history. For an exact number or decision, open its `graph_context` refs, or run `lineage summary:N` or `lineage insight:N`.

## Save

Write records in Simplified Technical English. Another agent reads your record with no memory of your session.

- Put the point in the first sentence. Put one idea in each sentence, in active voice.
- Aim for 25 words or fewer in a sentence, and 20 in an instruction. Use one term for one thing.
- Keep quotes, commands, numbers and error text exactly as they are. Do not drop evidence to make a record shorter.
- Cite other records as `fact:N`, `decision:N` or `retrospective:N`.

**A fact** says what happened, why, and how you know:

```
save "Uploads over 2 MB failed because the proxy capped the body size. A higher cap fixed it: 20 of 20 test uploads passed." '{"source":"agent-x","source_ref":"proxy/nginx.conf"}' --domain delivery
```

**A decision** records the choice of the operator, the reason and the cost. Ask first:

```
save_decision --title "Cap uploads at 20 MB in the proxy" --decided-by "<operator name>" --rationale "Users send scans up to 15 MB. We cap at 20 MB. No cap fills the small disk. A cap in the application still receives the whole file. We accept that video uploads fail. Conditions: scans stay under 20 MB." --grounded-in "57:based_on" --alternatives "no cap" --alternatives "cap in the application" --confidence high --elicited
```

**A retrospective** records what was measured after the work:

```
save_retrospective --pg-id 60 --rating validated --notes "30 days, 1,204 uploads, none refused below 20 MB." --grounded-in "73" --source-ref logs/upload-report.txt --elicited
```

In a rationale, say why you rejected each alternative and under which conditions the choice holds. Write "conditions: none" if there are none. Use `--elicited` only if you asked.

`source_ref` says where the knowledge came from, and never carries a secret. Use a path, a URL, a local endpoint without a password, or `discussion_context`.

Do not invent a `source_ref` to get a `fact_kind`. The gateway derives `tested`, `measured` and the other kinds; they are not sources.

- Right: `live:postgresql://localhost/agent_data`
- Wrong: `live:postgresql://<user>:<password>@localhost/agent_data` (the store keeps a source permanently)

A source is support for a fact, not an order to fetch it. Open it only when the answer needs its detail. If it moved or died, say "fact:N cites X, which is gone". Then offer the operator three choices (supersede the fact, trust it anyway, search again), and keep using the fact as unverified. Do not supersede the fact or save anything about the missing source until the operator chooses.

**Correcting.** A record is never overwritten.

- A wrong fact: save the new one with `--supersedes PG_ID`.
- A wrong decision: `save_retrospective --rating reversed`. `--supersedes` does not overturn a decision.

## Ask the operator

Some choices belong to the operator. Never decide for them. Ask one clear question, then pass what they said.

| Before you | Ask |
|---|---|
| `save_decision` | The facts and their roles, the alternatives, the confidence, the conditions. |
| `save_retrospective` | The `--rating` and the facts in `--grounded-in`. |
| Use a new project or domain | "Is this a new name, and is the spelling right?" In `save`: `"new_project":true` or `"new_domain":true` in the metadata JSON. In `save_decision`: `--new-project` or `--new-domain`. |
| Use `new_entities` | "Is this concept new?" |

## Gotchas

- `--grounded-in` takes bare ids. `fact:41` is dropped, and you get no error.
- A bare number to `lineage` means a fact. Never give it a bare `summary_id` or `source_pg_ids` number. The sources of an insight are decisions and retrospectives.
- `save` has no `--project` flag. The client derives the project from the folder. `"project"` in the metadata JSON, or `SHARED_MEMORY_PROJECT`, overrides it.
- Without `--domain`, a record has no section. It inherits none.
- A decision and a retrospective have no entities. A retrospective has no domain either.
- The gateway replaces `source` with the agent of your token.
- Saving the same content again does not move it to another project or section.
- Agent shells often lack `$HOME/.local/bin`. If `uv` is not found, fix PATH. Do not answer from another source, and do not skip the save.
- The gateway is on `:8888`. Do not call the embedder `:8070` or the reranker `:8071`.
- Do not source (`.`), print or share a skill `.env` or a token.

## Commands

| Need | argv |
|---|---|
| Search | `search "<query>" [limit] [--project NAME] [--domain NAME] [--since ISO]` |
| Read records whole | `search --ref fact:N [--ref decision:M]` |
| What happened to a record | `lineage fact:N` |
| Save a fact | `save "<content>" ['<metadata-json>'] [--domain NAME] [--supersedes PG_ID]` |
| Save a decision | `save_decision --title "…" --decided-by "…" --rationale "…" [--project NAME] [--domain NAME] [--grounded-in "N:role"] [--alternatives "…"] [--confidence high]` |
| Save an outcome | `save_retrospective --pg-id N --rating STATE --notes "…" --grounded-in "N[:role]" [--source-ref PATH]` |
| Retract a fact, no replacement | `supersede --pg-id N [--by SUCCESSOR] [--acknowledge-standing ID "operator's words"]` |
| Dismiss an immaterial stale flag | `review-hold --summary-id S --pg-id N` |
| Named graph lookup | `query why-to-check\|who-decided\|agent-decisions\|retrospectives` |
| Raw read-only Cypher | `graph "<cypher>"` |
| Health | `status`, `doctor`, `--version` |

`graph` and named CLI `query` templates require `full` or `admin`. The role `read` keeps `search`, `lineage`, `status` and `telemetry`. A `/health` reply without a token gives no role.

| Flag | Meaning |
|---|---|
| `--acknowledge-standing` | Once per decision: `--acknowledge-standing ID "operator's words"`. A bare id, an empty string or a placeholder is refused. |
| `--alternatives` | One option per flag. Commas do not split it. |
| `--confidence` | `high`, `medium` or `low`. |
| `--domain` | A project section. Repeat the flag. A filter on `search`. |
| `--grounded-in` | `id[:role],…`. Required on a retrospective. |
| `--rating` | `validated` (held), `mixed` (partly), `refined` (evolved), `pending` (not yet judged), `reversed` (withdrawn; supersedes the decision). |
| `--ref` | On `search`: read records by ref, with no query. |
| `--since` | An ISO date or datetime. |
| `--source-ref` | On a retrospective: the instrument that measured the outcome. |
| `--supersedes` | Facts only. The old fact is kept and hidden from search. |

`query` flags: `why-to-check` takes `--title` (required) and `--project`; `who-decided` takes `--title` and `--project`; `agent-decisions` takes `--assisted-by` and `--project`; `retrospectives` takes `--rating`.

A judgement hit also carries `belonging`: its project and sections, derived on read.

## Refusals

Branch on the `error` field. Read `message` and follow it. Do not retry unchanged unless the table says so.

| Code | What to do |
|---|---|
| `project_required` | No project was sent. Run from the project folder, set `"project"`, or use `general_discussion`. |
| `project_unknown` `domain_unknown` `entity_unknown` | Ask: use a proposal, or confirm that the name is new (`new_project`, `new_domain`, `new_entities`). You can also use `general_discussion`, or omit the domain. |
| `project_confusable` `domain_confusable` `entity_confusable` | Ask: use the existing name, or name the near match in `confirm_distinct_from` (`--distinct-from` for a project in `save_decision`). |
| `decision_loses_last_ground` | Ask about each decision in `decisions_needing_answer`. See below. |
| `decision_not_visible` | You cannot read that decision. Remove its id and ask. |
| `project_spelling_variant` `domain_spelling_variant` | Use the registered spelling. It cannot be confirmed as new. |
| `project_unnameable` `domain_unnameable` | Use a name with a letter or a digit. |
| `domain_shape_invalid` | A section is a string or a list of strings. |
| `domain_without_project` `domain_not_allowed_on_judgement` | Remove the domain: `general_discussion` and retrospectives have none. |
| `entities_not_allowed_on_judgement` | Put the entities on a fact, and cite it. |
| `entities_list_too_long` `entity_name_too_long` `entity_reserved` `new_entities_invalid` `entities_provenance_invalid` | Fix the entities: at most 50 short concept nouns, not schema words or project names. `new_entities` and provenance keys must be in `entities`; provenance is `operator` or `agent`. |
| `filters_invalid` `refs_invalid` | Fix the list: at most 16 domains, or 16 refs of the form `type:id`. |
| `graph_row_cap_exceeded` | Narrow the Cypher. The default cap is 10,000 rows. |
| `cypher_rejected` | Fix the Cypher. |
| `unknown_type` `use_retrospective_endpoint` `fact_cannot_carry_decision` | In `save`, omit `type` or send `fact`; do not invent a type. Use `save_decision` or `save_retrospective` for those records. |
| `axis_conflict` | Project and section are fixed at the first save. Supersede instead. |
| `fact_already_superseded` | Nothing was written. Run `lineage`. |
| `embed_deadline_exceeded` | Nothing was saved. Retry. If it repeats, read the embedder's `oldest_outstanding_age_s` on `/health`. |
| `registry_unavailable` | Nothing was written. Retry. |
| `unavailable` | One telemetry probe (`encoders` or `gateway`) failed. Read the other blocks; they can be valid. |

**A supersession that leaves a decision without grounds.** ⛔ Refuse a supersession that removes a decision's last based-on fact until the operator answers (decision:2802); the operator's words are carried per decision (fact:2809).

- The decision still stands: `--acknowledge-standing ID "operator's words"`.
- A new fact supports or reverses it: Save the new fact first, without `--supersedes`. Then save a retrospective (`validated` or `refined` if the fact supports the decision, `reversed` if it overturns it) with `--grounded-in "NEW_ID:based_on"`. Then run `supersede --pg-id OLD_ID --by NEW_ID`.

## When the install is wrong

Run `doctor`. If `compat` is not `ok`, run `bash <skill-dir>/scripts/update_skill.sh`. Until then `search` is safe, and you do not save. `doctor` compares the `api_version` of the client and the gateway. An anonymous `/health` reply, then a `--version` reply:

```json
{"status":"ok","version":"1.2.21","api_version":7}
```

```json
{"version": "1.2.21", "api_version": 7, "tool": "shared-memory-framework"}
```

## Load when needed

- `USAGE.md`, "Reading replies": when a reply has a key that you do not know.
- `USAGE.md`, the other sections: before your first decision or retrospective, or after a refusal that this table does not settle.
- `Documentation/schema.md`: only to write Cypher.
- `CONSTITUTION_SNIPPET.md`: only when the operator wants the standing block. Ask before you add it to a constitution file.
