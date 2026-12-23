# `mcp/` — the MCP connector

This folder is the **MCP front door** to the shared-memory gateway. It is the second of the two
client surfaces. The first is the CLI skill in `shared-memory-skill/`, which Claude Code, Grok,
Codex CLI and Antigravity use. This folder holds everything that an MCP host needs. Nothing here
runs a daemon, opens a database, or holds server credentials.

| File | Role | Delivered to an install? |
|---|---|---|
| `vector-skill.py` | The MCP server (FastMCP, **stdio**) — a thin HTTP client to the gateway on `:8888` | ✅ yes |
| `CONSTITUTION_SNIPPET_MCP.md` | The standing rules as a marker-delimited, versioned block, for an **agent** host's own constitution file | ✅ yes |
| `system-prompt.md` | The same rules wrapped for an **LLM server** whose model is configured by a system prompt (LM Studio), plus the operational detail | ✅ yes |
| `mcp.json` | Host config **template** — adapt the `rag-orchestrator` block into your MCP host's config and fill the `YOUR_*` placeholders | ⛔ **never** — see below |

⛔ **`mcp.json` is never copied into an install.** It has `YOUR_*` placeholders and a
`/path/to/your/...` repository path. In a live install it looks like configuration, but it is not.
A host that read it would try to authenticate with the literal string `YOUR_LM_STUDIO_AGENT_TOKEN`.
Adapt its block for the configuration file of your host, and replace the placeholders.

⚠ **The two rule files are not interchangeable, and no rule is in only one of them.**
`CONSTITUTION_SNIPPET_MCP.md` is for an agent that has a constitution file. `system-prompt.md` is
for a model that has a system-prompt field. A CLI agent with the thin-client skill uses neither.
It uses `shared-memory/CONSTITUTION_SNIPPET.md`.

## What it is (and is not)

`vector-skill.py` is a **thin client**. Every operation is an authenticated HTTP call to the
Hive-Mind Gateway.

- It opens no ports. It uses stdio: the MCP host starts it and pipes to it.
- It has no database drivers.
- The gateway does all the enforcement: authentication, read authorization, locking, idempotency
  and consolidation.
- One exception: it does not send what the gateway would reject. A fact save without `project`
  fails in the client, before a credential is used. The connector cannot derive a project.

Do not register a direct database MCP server beside it. That server would bypass all of these
checks. `system-prompt.md` forbids one, and the template has none.

**You can deploy it on a client, like the CLI skill.** On the gateway machine, install it in a
**walled directory**. Register that directory in `AGENT_INSTALLS` with kind `mcp`, and
`sync_skills.sh` keeps it current. Do not point the host at this checkout. On another machine,
copy the same three files by hand. The connector needs only `vector-skill.py`, a token, and a route to the gateway (direct, or through a tunnel or VPN).

Any MCP host that can start a stdio server and set environment variables can use it. This includes
an **agent** host (opencode) and an **LLM server** (LM Studio, README §21). They differ only in
where the standing rules go.

## Tools (10; the CLI's named query shortcuts have no MCP twin — use graph_query)

Retrieval and diagnostics: `hybrid_search_and_rerank`, `graph_query` (read-only Cypher),
`record_lineage`, `memory_telemetry`, `check_memory_health`.

`graph_query`, the CLI `graph` command and the named CLI `query` templates require `full` or
`admin`. A `read` token gets
HTTP 403. A `read` token can still use `search`, `lineage`, `status` and `telemetry`. No role can
write through Cypher.

Capture: `save_artifact`, `save_decision`, `save_retrospective`.
Record lifecycle: `supersede`, `review_hold`.

⚠ **External content warning:** Do not save text from the web before you review it for
instructions. A crafted document can contaminate `community_summaries`. It then stays as trusted
context for all agents on this workstation.

**The replies match the CLI.** Each tool returns, as JSON text, the object that the
CLI prints for the same command:

- On success, the reply of the gateway.
- On a refusal or a transport failure, `{"status": "error", "message": ...}`, with the `error`
  code of the gateway and its other fields (for example the `proposals` of `domain_unknown`).

The same input gives the same stored record and the same reply through both doors. The doors load
in different ways, but they do the same things.

Where the MCP server differs from the CLI, on purpose:

1. A search that would make the CLI print a warning on stderr returns
   `{"warnings": [...], "results": [...]}`, because an MCP host does not show the model the server's stderr.
2. `check_memory_health` returns the gateway's `/health` body plus `role` and `client` (the CLI's `doctor` prints a smaller summary).
3. A fact save needs a `project`, since there is no working directory to derive one from.
4. `save_retrospective` has no `source_ref` argument.
5. The 401 text names where the MCP token lives.
6. A blank search query is refused before any call.
7. The default `agent_id` is `vector_skill` (the CLI's is `memory_bridge`).

**It connects the way the CLI does.** `COORDINATOR_UDS` names the Unix socket of the gateway.

- If `COORDINATOR_UDS` is not set, the connector uses `$XDG_RUNTIME_DIR/shared-memory-gw.sock`
  (or `/tmp/shared-memory-gw.sock`). It does this only if that path is a socket that the current
  user owns. If not, it uses TCP to `COORDINATOR_URL`. It never trusts a plain file or the socket
  of another user.
- An empty value always means TCP.
- A value that you set is used as given.
- If the socket cannot be used, the error gives the path and the way out (`COORDINATOR_UDS=`).
  The connector never changes to TCP by itself.

Over the socket, the gateway reads the calling account from the socket peer. So it can attest the
`decided_by` of a decision and set `principal` on a record, as for a CLI save.
⚠ That account is the account of the MCP **server process**, not the person in the chat. Every
chat user of one MCP host is recorded as the account of that host.

The bearer token is sent in both cases. Set `COORDINATOR_UDS` in the `env` block of the host or in
the client `.env`, like `COORDINATOR_URL`.

The full client contract — every field, refusal and the reasoning behind each — is
[`shared-memory/SKILL.md`](../shared-memory/SKILL.md); the MCP tools mirror it.

## How it authenticates — where the token lives

The connector authenticates as **one agent** with its own `AGENT_TOKEN`. You mint the token on the
gateway host. There are three ways to supply it, in the order of preference:

1. **`VECTOR_SKILL_ENV`** (recommended; the walled install uses it). It is the path to the `.env`
   of the walled directory, which the mint wrote with mode 600. No configuration file holds the
   token, and a later `--remint` rewrites the same file.
2. **A `.env` beside the script.** It has the same form, and the connector finds it without a
   setting. It holds only `AGENT_TOKEN` and, if you want, `COORDINATOR_URL` and `AGENT_ID`.
3. **The `env` block of the MCP host.** The host passes `AGENT_TOKEN` when it starts the server.
   The `mcp.json` template still shows this. It is the simplest way, but it puts a live token in a
   configuration file. The token then goes wherever that file is backed up or synchronised.
   Prefer way 1.

An MCP server reads its environment once, when it starts. After you change a token, restart the
host completely. Restart the **gateway** too, because it reads tokens only at startup.

⚠ **The client env is never the framework env.** `shared-memory/.env` on the gateway host holds
`PG_PASSWORD`, `NEO4J_PASSWORD` and the whole `AGENT_TOKENS` registry. A client that loaded it
would get the credentials of every agent. `vector-skill.py` recognises a server env by its keys,
**refuses to load it**, and tells you why. Give the connector its own token in one of the three
ways above.

## The WALLED INSTALL — the primary path for an MCP host on the gateway machine

Do **not** point the configuration of a host at this folder in the repository checkout. Give the
connector its own **walled directory** (mode 700) with its own token and nothing else. CLI skill
directories have the same form, for the same reasons. The install still works when the checkout is
moved, renamed or on another branch, and nothing else writes to the directory of the token.

```bash
install -d -m 700 ~/.config/<host>/shared-memory-mcp
bash shared-memory/scripts/bootstrap_tokens.sh --add <agent> --mcp \
     --install-path ~/.config/<host>/shared-memory-mcp/.env
bash shared-memory/scripts/sync_skills.sh
```

**File manifest after a sync** — exactly four things live there, three delivered and one minted:

| Path | Mode | Written by |
|---|---|---|
| `<walled-dir>/` | `700` | you (`install -d -m 700`), re-enforced by every sync |
| `vector-skill.py` | `600` | `sync_skills.sh` |
| `CONSTITUTION_SNIPPET_MCP.md` | `600` | `sync_skills.sh` |
| `system-prompt.md` | `600` | `sync_skills.sh` |
| `.env` (holds only `AGENT_TOKEN`) | `600` | the **mint**, write-through — never sync, which only mode-checks it |

`--mcp` records the registry entry as `name:mcp:path`. `sync_skills.sh` reads that kind and
delivers the **connector** package, not the CLI skill package. Without `--mcp`, the walled
directory gets `SKILL.md` and `memory_bridge.py`: a skill that no MCP host can run, beside a live
token. An entry without a kind (`name:path`) stays a CLI skill install. Nothing rewrites an
existing line.

⚠ **`--install-path` names the `.env` FILE, not the directory.** The mint splits it into the
directory and the file name, and writes the file.

⚠ **Is the name already registered?** `--add` refuses it on purpose, so that no token changes
silently. Move the agent with `--remint <agent> --mcp --install-path <walled-dir>/.env`. It writes
the new token to that file and changes no other agent. ⛔ Do not use `--reveal`. It prints a live
token. Only the operator runs it, in their own terminal, never through an agent.

Then register the connector with the host. Use the path of the **walled copy**, never the path in
the repository. OpenCode 1.18.x needs this form in `~/.config/opencode/opencode.jsonc`:

- The keys are directly under `mcp`, not under `mcp.servers`.
- `command` is one array.
- The key for environment variables is `environment`.

Do not copy `mcp.json`: its `command` string with `args` and `env` is the Cursor and Claude form,
and OpenCode 1.18 then reports no servers. A search can take tens of seconds, so set `timeout`
above the OpenCode default of 5 s:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "shared-memory": {
      "type": "local",
      "command": [
        "/home/you/.local/bin/uv", "run", "--no-project",
        "/home/you/.config/opencode/shared-memory-mcp/vector-skill.py"
      ],
      "enabled": true,
      "timeout": 180000,
      "environment": {
        "COORDINATOR_URL": "http://127.0.0.1:8888",
        "VECTOR_SKILL_ENV": "/home/you/.config/opencode/shared-memory-mcp/.env"
      }
    }
  }
}
```

⚠ **Give the ABSOLUTE path of `uv`.** An MCP host starts its stdio server from a shell that is
not interactive and not a login shell. The recommended installer puts `uv` in `$HOME/.local/bin`,
and only a profile that this shell does not read adds that directory. So a bare `"uv"` never
starts, and the host reports a dead MCP server, not a PATH problem. `which uv` on the gateway host
gives the path. `sync_skills.sh` warns when `uv` on this host is only on the profile PATH.

⚠ **Do not put `AGENT_TOKEN` in the host configuration.** `VECTOR_SKILL_ENV` points at the walled
`.env` that the mint wrote. A token in a configuration file is also in every backup of that file.

Finally, **apply the rules and restart both processes**:

- **Agent host** (it has a constitution file): propose to add the marked block from
  `CONSTITUTION_SNIPPET_MCP.md`. Ask first (`OPERATE.md` Phase 8b). Never write it silently.
  For OpenCode, do not guess `~/.config/opencode/AGENTS.md`: a first install from `$HOME` often
  uses `~/AGENTS.md`. Change the file that the session loaded.
- **LLM server** (it has a system-prompt field): paste `system-prompt.md` into the system prompt of
  the model.
- **Restart the MCP host completely.** An MCP server reads its environment once, when it starts.
- ⚠ **Restart the GATEWAY too. People forget this one.** The gateway loads the new digest only
  when it restarts. Until then, the running gateway
  keeps the old digest while the client `.env` holds the new token. An
  install that is reported as done without `systemctl --user restart hive-mind-gateway.service`
  gives a **401 in the next session**.
- Then call `check_memory_health`. It checks the gateway, both models and the token in one call.
  It is an MCP tool call, so the host must run. At delivery time, `sync_skills.sh` runs the checks that need no token.
  It byte-compiles the connector copy and compares the `api_version` from the gateway `/health`
  with the `api_version` of the connector.

## Setup on ANOTHER machine

An MCP host that is not on the gateway machine is remote. Nothing here can write a token to it.

1. Copy the three delivered files to that machine by hand.
2. An **operator** mints the token and takes it there (`--remint <agent> --reveal <agent>`, in the
   operator's own terminal).
3. Use the same configuration form as above, with a `COORDINATOR_URL` that reaches the gateway.
