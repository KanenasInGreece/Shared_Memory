# Shared Memory Framework

## 1. The problem

Coding agents already have good local memory. Markdown files, project notes and indexed
documentation work well, as long as the knowledge stays inside that project.

But when I opened the same agent in a different repository, it could not use one of its own
architectural insights from the previous project. The model had not forgotten it; its memory was
simply tied to the old workspace.

That problem led me to build Shared Memory. Instead of sharing conversations, it shares
Architectural Decision Records (ADRs) with their provenance, so important engineering knowledge
outlives any single project. As a result, that knowledge becomes available across other projects,
and across different agents and models.

It does not replace the local memory of an agent. It is organizational memory: the ADR shelf of
your engineering practice, with a lifecycle.

Two things make it more than a shared notebook.

The first is the **lifecycle**. Knowledge that crosses projects can also become wrong. The
memory must therefore manage what it holds: it retires old content when new content replaces
it, it refreshes its indexes, and it examines its conclusions again when the evidence changes.
Without this, after six months you have three statements that disagree, and you cannot ask
which one is true now.

The second is an honest division of work with the language model. The ADR records need no LLM.
Recording decisions, evidence, provenance and supersession is exact bookkeeping, and the system does
it the same way every time. The system uses a model only where the model **earns its keep**:

- to compress the facts of one section into an index card that costs a fraction of the tokens
  to read;
- to distil groups of tested decisions into the insight that they show for a project domain;
- to rebuild both when the lifecycle retires their sources.

If you turn the model off, you lose the synthesis. You never lose the record.

## 2. What you get

You get one memory that all the tools on your machine share. It keeps your ADRs and manages
their life:

- **Decisions kept the ADR way.** Each decision keeps its rationale, the alternatives that you
  rejected, your confidence, and the evidence that supports it. Any tool can query them in any
  session.
- **A lifecycle for knowledge.** When a record becomes wrong, you supersede it, and search no
  longer returns it. The system refreshes the indexes and examines the distilled insights
  against the new evidence. When you reverse a decision, the system retires the summaries and
  insights that include it.
- **Provenance for everything.** The memory tracks who decided, which AI helped, on what evidence,
  under what conditions, and whether the decision held. When you set up agent tokens, the server
  verifies the identity of each agent. The client cannot claim another name.
- **Two front doors, one memory.** Coding agents use a portable skill: a small folder of files
  and a token, which you can install in any agent on any machine. MCP hosts (LM Studio, or a
  coding agent that speaks MCP) use a connector. Both are full clients of the same gateway, with
  the same records, the same provenance and the same token model
  ([§21](#21-the-mcp-install-any-mcp-host-one-connector)). The framework supports both, and it
  can run on a remote machine. One gateway host then holds the databases, the models and the
  dreaming (the background work that turns records into knowledge). Every session of every
  tool can reach the state, vocabulary, reasoning and test results of your projects, through a
  tunnel from anywhere.

### One agent's answer

The list above is what we claim. Here is the view from the other side: we connected a Codex test
session to a live deployment and asked what it gained that our detailed repository, README and
changelog could not give it:

> Not raw technical capability — the repository could eventually disclose much of it. What I
> gained was the decision-bearing, cross-cutting history that would be expensive or impossible
> to reconstruct reliably from repository artifacts alone. […] The exact rationale and rejected
> alternatives behind the current token model: a README can state the rule; the record explains
> what failure it was preventing. […] Negative knowledge: things already tested or rejected —
> I could stop proposing "add restore proof" as if it were missing.
>
> Repository: *"What does the system currently contain?"*
> Shared Memory: *"Why is it this way, what was tried, what held up, what changed, and which
> prior context applies now?"*
>
> That is what let me become aligned in a few searches rather than merely well-read after hours
> of archaeology.

![The Codex session's answer, verbatim](assets/codex-session-answer.png)

This document explains the concepts and tells you how to run the system. The mechanism, which is the
code, is documented where it lives, and [§24](#24-where-the-mechanism-lives) tells you where to find
it. Everything
between here and there is for you, the person who decides whether to use it, and how.

## 3. Quick Start

The rest of this README explains *why* each part exists. This chapter gives the *order of
work* for a first setup. Each step points to the chapter that has the detail, so nothing is
repeated.

**Is this for you?** If one chat window with one assistant holds everything that you need, you
do not need this. If you have more than one project, or you use more than one AI tool, you
probably want a structured way to share facts, decisions, insights and retrospectives, so that
*any* of your tools can use them the next time you ask, in any project. Which alternatives did
we consider? Which facts overturned this decision? A file also becomes old: is everything in it
still true, and what is it related to? This framework removes superseded facts from the search
results. What you get is what still holds, and you can see whether it has passed the test of use
and time.

If this sounds useful, the setup below takes less than an hour. Your agent does most of the work
while you do something else. Afterwards you can back up the memory, move it to another machine,
or share it on a network. For example, the framework can run on a Linux server or your main
workstation, and you can reach it through your VPN from a laptop while you travel. Or you can
run all of it on your laptop, if the laptop meets the minimum specifications.

**What you set up:** one memory that all the AI tools on your machine share. CLI agents use the
skill. MCP hosts (LM Studio, and coding agents that speak MCP) use the connector. The two are
clients with equal standing. Both talk only to one gateway on `127.0.0.1:8888`. The gateway owns
Postgres (the facts and their vectors) and Neo4j (the graph). It also runs the REM/NREM sleep
cycle, which turns saved facts into shared knowledge.

> **The fast path: give the work to an agent.** Open your coding agent (Claude Code, Codex CLI,
> Antigravity CLI, Grok, opencode …) at the root of the repository and say: *"Read `OPERATE.md`
> and set up the framework."* Phase 0 of [`OPERATE.md`](OPERATE.md) asks you for the choices
> that the setup needs: the data folders, the model files, and either the address and port of a
> local reasoning LLM or the URL of your online provider. You decide which agents get tokens.
> The agent then does steps 1–10 below for you: it writes `.env` from the template, creates the
> tokens and runs the postflight check.
>
> There is one exception, and the agent tells you about it. If any of your agents is REMOTE, you
> must run the `--reveal` command that prints its token. Run it yourself in your own terminal,
> never through the setup agent.
>
> `OPERATE.md` also holds the procedures for daily operation, so you can ask your agent to "stop
> the framework" or "upgrade the framework".

**The manual path: the numbered steps below.** These are the steps that the agent runs for you.
Each one is complete, and you can safely run it again.

### Two surfaces: usage vs. operations

The framework has two separate surfaces, and each has its own lifecycle. The most common setup
mistake is to confuse them.

| | **Usage** (skill / client) | **Operations** (gateway / daemons) |
|---|---|---|
| What it is | `memory_bridge.py` + `SKILL.md` | gateway, coordinator, REM/NREM daemons, `migrations/` |
| Runs on | **every** agent, every host (incl. remote laptops) | the **one** gateway host |
| Talks to DB/GPU? | No — HTTP to `:8888` only | Yes — owns Postgres, Neo4j, GPU |
| Distributed by | `sync_skills.sh` (thin client only) | this repo, via `git` |
| Upgraded by | re-sync the skill | `scripts/update_framework.sh` — one command, with a backup and a proof |

**When you install the skill, you do not install the framework.** The skill is a small HTTP
client. The daemons never run from a skill folder. Changes to the daemons and to the **schema**
arrive through `git` on the gateway host, never through a skill download. The runbook for
operations is [`shared-memory/Documentation/server-setup.md`](shared-memory/Documentation/server-setup.md).

In the steps below, steps 1–4 and 6–8 are operations (gateway host). Steps 5 and 10 are usage
(any agent). Step 9, the postflight check, also runs on the gateway host, with any token that can
write.

**Version contract:** you can update the client and the gateway at different times. To keep
them compatible, the two exchange an `api_version` in `GET /health`. To check it, run
`memory_bridge.py doctor`. If the versions do not match, it tells you which side to upgrade.

### Resources & prerequisites

We measured the tables in this chapter on machines that we ran. Rows marked untested, and the
list under *To be tested*, are not measurements. The numbers are the minimum for the
**deployment alone**: databases, gateway, daemons and encoders, with some headroom. They do not
include the agents that *use* the memory, or a desktop on the same machine. Budget for those
separately. The two front doors, the CLI skill and the MCP connector
([§21](#21-the-mcp-install-any-mcp-host-one-connector)), are both small HTTP clients. A client
costs the host nothing more than a Python process.

#### Minimums, by setup

| Setup | Where the parts run | Least we ran it on, with the shipped defaults |
|---|---|---|
| **CPU only** | Both encoders on the CPU. Reasoning LLM online, or none | 6–8 threads · **16 GB RAM** (the reranker settles at ~8 GiB RSS and the embedder at ~5–6 GiB with the full 8192-token window; ~16–17 GB with the databases and gateway) · 30 GB disk |
| **Small GPU (~4 GB)** | Embedder on the card (**~0.7 GB VRAM**), reranker on the CPU, LLM online. This split is a tested, working install (d9400). Both encoders on a 4 GB card with the full 8192 window did not hold | 6 cores · **16 GB RAM, which is tight**: 13.5–13.9 GB in use on a 15 GB machine, with swap in use · ≥2 GB VRAM · 30 GB disk |
| **External LLM** | Either encoder layout above. Reasoning LLM at an online provider (`LLM_BACKENDS_JSON`, one entry) | Adds nothing to the host. One night of dreaming used about 18,000 tokens, which cost less than a cent. If you configure no LLM, nothing fails: saves, search and the graph still work, and summaries and insights wait until a backend appears |
| **All external** *(partly tested)* | Embedder on another host in the local network, LLM online, **reranker still local on the CPU** | 6 vCPU · **14 GB RAM** · no GPU · 30 GB disk. It holds with about 2 GB of headroom. We served only the embedder remotely: the host that we used (LM Studio) has no rerank endpoint, so a fully external pair of encoders is **untested** |

**All four setups need at least about 8 GB of RAM.** At startup, Neo4j compares its configured
memory with the physical RAM. With the shipped 2 GB heap and 2 GB page cache it refuses to start
below about 4 GB, and the working set of the CPU setup is about 6 GB. We measured this: a virtual
machine restarted with 8 GB passed the full install check with the default settings. Memory use
peaked at 5.0 GB while saves ran, and the smaller caches slowed search from about 7 seconds to about
12 seconds.

8 GB does *not* give you search under heavy load. In one overnight run we loaded data in bulk,
ran the full dreaming cycle up to an insight, and then sent many queries. The cache of the
reranker grew larger than the machine could hold. The kernel stopped the reranker, Docker started
it again, and every search still returned results in vector order. Those results were not
reranked, and the Tier-3 summaries dropped out of them. That is the real cost of this mode. If
you search a lot, give the machine 16 GB, or use a GPU for the encoders, or limit the text that
the reranker reads (`RERANK_MAX_DOC_CHARS`,
[§17](#17-inference-the-encoders-and-the-reasoning-llm)).

**Main workstation configuration 3: a local reasoning model (tested).** We ran everything,
including a local reasoning LLM beside the encoders, with **16 GB RAM and one 12 GB card**. We do
not use this layout now. A model that runs fully on the card uses about a fifth of a gigabyte of
host memory. The model and its context set the VRAM use: our 14B model at Q4 with a 64K context
used 11.2 GB by itself. On one 12 GB card, reduce the context or run a 7–8B model, and put the
encoders beside it. With two cards the split is clear: the model takes the large card and the
encoders take the small one.

Every backend that you declare can receive the content of your records. To keep that content on
your machine, declare only local backends.

*Example minimum: 8+ threads · 16 GB RAM · 8–12 GB VRAM · 40 GB disk.* 32 GB of RAM is more
comfortable if the machine also runs agents and a desktop.

#### Serving the encoders with vLLM instead of llama.cpp

By default, `llama-server` serves both encoders. We measured the CPU-only row and the encoder
times on d9400 with it. vLLM serves the same two models on any accelerator that it supports. The
framework needs only one small extra part for this: a path shim for the reranker. You need it
for any card if you serve the reranker with vLLM.

**The embedder needs nothing.** vLLM already serves `/v1/embeddings`, which is the path that the
gateway expects. Point `EMBEDDER_URL` at it.

**The reranker needs a path translation.** The gateway sends requests to `/v1/reranking`, but
vLLM serves `/v1/rerank`. Everything else already matches: vLLM accepts a request without
`model`, `results[].index` is the position that you sent, the coordinator reads
`relevance_score`, and vLLM obeys `top_n`. So `shared-memory/scripts/rerank_shim.py` changes the
path and nothing else. It refuses any path that it cannot map. It has four settings
(`SHIM_VLLM_URL`, `SHIM_HOST`, `SHIM_PORT`, `SHIM_TIMEOUT_S`). Run it, point `RERANKER_URL` at
it, and restart the gateway.

The shim listens on the loopback address on purpose. No encoder in this stack asks for a
password, so binding to all interfaces would expose an open reranking service on every network of
the host.

Two rules apply on any hardware. **One vLLM process serves one model**, so a pair of encoders
needs two processes. vLLM also needs **Hugging Face weights, not GGUF**: `BAAI/bge-m3` (4.3 GB)
and `BAAI/bge-reranker-v2-m3` (2.2 GB). These are the default models in another format and
precision. Start both with `--runner pooling`, because they are encoders and do not generate
text. Also set `--max-model-len 8192`, equal to `EMBED_MAX_CONTEXT_TOKENS`. Without it, vLLM
uses a context window that is too small, and postflight check A9 fails.

⚠ **If you move the *embedder* to another engine, you mix two sets of vectors.** The vectors
depend on the weights, their precision, the engine *and* the device. Change any one, and each
vector moves by about one thousandth in cosine similarity. We compared the same `bge-m3` weights
with a CPU F16 reference. vLLM FP16 scored 0.99995 on the longest inputs. The Vulkan path of
llama.cpp scored 0.9990 with F16 weights and 0.9986 with the Q8 GGUF. So the change of engine
does not move you away from the correct values: the llama.cpp set is further from them.

The practical effect is that records written after the change are slightly apart from older
records. The cosine similarity between old and new vectors was 0.9984 on the longest inputs. In
760 pairs over real records, five positions changed and the top 5 did not change. Only a full
re-embed of all records removes this difference, and on the new engine it also makes the vectors
more accurate. Moving **only the reranker** has no such cost, because the reranker stores
nothing.

#### A measured example of that — Intel Arc B580

This is Main workstation configuration 2, and we read the numbers from it. The two models and
the data sent to them are the same. Only the serving engine differs.

| | `llama-server` (Q8 GGUF, Vulkan) | vLLM (FP16, Level Zero) |
|---|---|---|
| rerank, 22 documents / 100,941 chars | 9.43 s | **0.47 s** |
| rerank, the largest payload the gateway can send (22 × 24,576 chars) | not measured | **2.5 s** |
| embed, 24,576 chars | 1.40 s | **0.08 s** |
| a search end to end, through the delivered client | 8.53 s | **0.68 s** median |
| four searches at once | — | 1.35 s median |
| VRAM, both encoders | 1.3 GB | 5.2 GB of 11.9 |
| host RAM per encoder process | 6.6–7.8 GiB while running; 7.82 and 7.96 GiB RSS at stop, against the 8 GiB cache ceiling | flat: +35 MiB across 105 full-size reranks |

The last row is the prompt cache of `llama-server`. It is in host RAM (`--cache-ram`, 8192 MiB
by default), and it helps encoders very little, because almost every request has different
input. The two processes held about 14 GiB of it together. The memory use of vLLM is fixed and
does not change under load. A test of 319 seconds, with 105 reranks of maximum size
(56.8 million characters), 288 embeds and 24 real searches, left VRAM the same to the megabyte.
There were no errors and no GPU resets in the kernel.

**The parts that are specific to Intel.** This is not the default image. The file to copy is
[`shared-memory/ops/intel-arc-b580.yaml`](shared-memory/ops/intel-arc-b580.yaml). It has two
`intel/vllm:0.21.0-xpu` services and `rerank_shim.py` as a third service. An agent that finds an
Arc B580 (`8086:e20b`) may use this file. The default stack stays llama.cpp. The image
`intel/vllm:0.21.0-xpu` uses 28.8 GB on disk. It contains vLLM 0.21.1 and torch 2.11 with native
XPU support, and no IPEX.

- Pass `--device /dev/dri` **and** `-v /dev/dri/by-path:/dev/dri/by-path`. You need the second one,
  because `--device` does not pass that folder. Without it, oneCCL cannot find the GPU and the
  engine does not start. Add `-e CCL_ZE_IPC_EXCHANGE=sockets` as well.
- For a pooling model, `--gpu-memory-utilization` is a **ceiling, not a reservation**. There is no
  KV cache to fill, so 0.3 and 0.6 used the same 2.05–2.45 GiB.
- vLLM **still checks this value at start**. It refuses to start an engine unless the total memory
  of the card multiplied by this value is free at that moment. On the B580 (11.93 GiB) that is
  7.16 GiB at 0.6 and 3.58 GiB at 0.3. So both encoders ship at 0.3. If another program shares
  the card, set it low.
- At 0.3, the rerank of maximum size took a median of 3.17–3.19 s, against 3.21 s at 0.6 in the
  same session (the 2.5 s in the table above comes from an earlier run). VRAM stayed the same
  across 40 reranks, and nothing moved to host memory. The reranker also restarted while a
  speech-to-text model of 3.6 GB was on the card: 6.3 GiB was free, which is enough for 0.3 and
  not enough for the 7.16 GiB that 0.6 needs.
- **Two Intel GPUs in one host.** Without a mask, each engine also held 191 MiB of device memory
  and 1.8–2.1 GiB of GTT (host memory that the GPU uses) on the other card. Keep the whole
  `/dev/dri` and `by-path` mounts. Set `ZE_ENABLE_PCI_ID_DEVICE_ORDER=1`, and set
  `ZE_AFFINITY_MASK` to the index of the B580 among the Intel
  GPUs in PCI bus order, counted from 0. Then
  create both services again. After that, the other card was empty. When we passed only the
  `/dev/dri` nodes of the B580, oneCCL failed (`ze_fd_manager fill_device_fds`). A host with one
  card sets neither variable.

⚠ **The result is for one card, not for every card from the same maker.** We measured it on the Arc B580 (12 GB),
which serves both encoders on the Main workstation. It is not a general answer for Arc cards, and
it does nothing for an AMD card or a host without a GPU.

⚠ **`nvtop` counts only the GPU work that it may see.** It reads `/proc/<pid>/fdinfo` of each
process that uses the GPU. The processes of a container run as root by default. So when your user
runs `nvtop`, it reports 0% for the vLLM encoders while the card is at full load (power use goes from
35 W at rest to about 200 W under load). The same load reads 99% when root runs `nvtop`.

The gateway reads this figure through `gpu_load.py` for its status reports. So it cannot see an
inference server in a container that runs as root. To fix this:

1. Give `nvtop` the Linux capabilities that it needs:
   `setcap cap_dac_read_search,cap_sys_ptrace,cap_perfmon+ep "$(command -v nvtop)"`.
   You need all three. The README of `nvtop` names only `cap_perfmon`, which is not enough,
   because reading `/proc/<pid>/fd` of another user needs `cap_dac_read_search`.
2. Run the command again after every package update.
3. Run `nvtop -s` under load to check the result.

The gateway has its own limits here. A unit with `NoNewPrivileges=yes` makes the kernel ignore file capabilities on every program that it starts. A `systemd --user` unit cannot grant these capabilities itself (`AmbientCapabilities=` fails with `218/CAPABILITIES`). So with a hardened
user unit, the gateway gets the reading only if the containers run as the same user as the
gateway (`--user`, plus the `render` and `video` groups). That is the cleaner fix in any case.

#### The machines behind the numbers

Here, a *server* is the gateway host. A *client* is any place where the skill or the MCP
connector runs: the same machine, or any machine that can reach `:8888`. We tested a tunnel from
a laptop on the road. OpenClaw runs the skill as a client, and we used it against a live gateway.

We ran every configuration below. Your machine probably falls between two of them: compare the
speed across the row first, and then between rows. If your card can hold both encoders, put both
on the GPU. We also ran layouts with one encoder on the GPU and with none, and they work.

- **Main workstation configuration 1.** Fedora 44, AMD Ryzen 9 5900X (12 cores), 64 GB RAM. An
  Intel Arc B580 with 12 GB serves both encoders with llama.cpp (Vulkan). The reasoning LLM is
  online. With the full 8192 window, the reranker scored 20 documents of 6K characters in 4.7 s.
  We also measured the memory use of encoders on the CPU on this machine, on a corpus of
  1,300 records, with the CLI agents on the same machine as clients.
- **Main workstation configuration 2.** The same machine and the same B580. Two
  `intel/vllm:0.21.0-xpu` containers serve the encoders, one model each, with `rerank_shim.py` in
  front of the reranker. The reasoning LLM is online. This is the pair that serves on that machine
  now. The llama.cpp column in the table above comes from configuration 1. A rerank of a real set
  of 22 candidates took **0.47 s against 9.43 s**. A full search through the delivered client took
  a median of **0.68 s against 8.53 s**, and 1.35 s with four searches at the same time.

  **The RAM difference matters more.** `llama-server` held about **8 GiB for each encoder
  process** in a prompt cache that neither an embedder nor a cross-encoder can ever use. That was
  about **16 GB for the pair, and it still grew after two days**. We stopped the two processes and
  measured the memory: available memory rose by **8.06 GiB** and **12.29 GiB** (the processes held
  7.96 and 7.82 GiB of RSS), while a third `llama-server` on the other card did not change. The
  vLLM pair holds a fixed amount instead: **+35 MiB across 105 reranks of maximum size**, and no
  change in VRAM during the test of 319 seconds. VRAM went from 1.3 to 5.2 GB of 11.9.
- **d9400: embedder on the GPU, reranker on the CPU.** This is the small-card example. Intel
  i5-9400F (6 cores), 15 GB RAM and 16 GB swap, AMD Radeon RX 580 with 4 GB. The embedder is on
  the card (about 672 MB of VRAM; embeds of 500, 3,000 and 6,000 characters took 0.06, 0.19 and
  0.38 s). The reranker is on the CPU (about 106 s for 20 documents of 5.8K characters; its RSS
  grows once from 3.9 to 7.9 GiB and stays there). The reasoning LLM is online. In one night of
  tests, 21 saves took about 0.3 s each, REM and NREM ran to completion, and there were no
  out-of-memory errors and no restarts. The settings are the four replica lines in
  [§17](#17-inference-the-encoders-and-the-reasoning-llm).
- **glxvm: production gateway.** Ubuntu 26.04, 6 virtual CPUs on a Xeon E3-1230 v3, 20 GB RAM,
  AMD Radeon RX 580 with 8 GB. Both encoders run on that card (llama.cpp, Vulkan,
  `--flash-attn on`), with memory left for the databases and the gateway. The reasoning LLM is
  online. Postgres and Neo4j run on the same host
  ([§17](#17-inference-the-encoders-and-the-reasoning-llm)).
- **Tested: CPU only, with a remote embedder.** 6 virtual CPUs of a Xeon E3-1230 v3, 14 GB RAM,
  no swap, no GPU, 30 GB disk, Ubuntu Server 26.04. The reranker runs on the CPU. An LM Studio
  machine on the local network serves the embedder (BGE-M3 Q8; cosine similarity 0.9995–0.9997
  against the local encoder for the same text; about 5 times faster on inputs of 6K characters).
  It held through a full set of searches with 2.0–2.2 GB of memory free. With 11 GB, the same
  virtual machine restarted its reranker twice and lost the local embedder to the out-of-memory
  killer once, which is why that row says 14. A search took about 1.3 s in vector order without
  a rerank, and 79–81 s when the reranker scored the full default set.
- **Tested: a virtual machine without a GPU, with encoders and LLM on one machine on the local network.** The same
  virtual machine, with that network machine also serving a small quantized Gemma (about 2B, about 7K
  context) as the reasoning model. Postflight passed, including a live completion on a thinking
  model, and REM returned a faithful summary.
- **Below the minimum: a budget laptop from 2018 (tested).** Two AMD cores, 3.2 GB of usable RAM,
  integrated graphics. We do not support this setup. This is a measured record of what fails, and
  in what order. The stack did not start as shipped, because of the RAM check of Neo4j. With the
  values for small hosts in `.env.example`, all the storage fits in about a gigabyte. The CPU
  encoders were the limit: a record of 3 KB took longer than the save timeout. The health
  endpoint of the gateway said so, and estimated that the embedder ran at a fortieth of the
  expected speed. The same Vulkan encoder image then loaded BGE-M3 on the 2015 Radeon
  integrated GPU, and the save that failed succeeded in eleven seconds. Note that the memory of an
  integrated GPU is system RAM, and it stays reserved. Every refusal was clear, and every drop in performance showed in the telemetry.

**Speed, so that you can place your own machine.** The rows are the setups above. A rerank of
20 documents of 5.8K characters on a 6-core CPU takes about 106 s (d9400). The same kind of set,
with 6K characters, takes 4.7 s on the 12 GB card with llama.cpp. We measured the full window
(22 × 24,576 characters) on vLLM at 2.5 s. We did not measure it on llama.cpp.

| Config | Embedder | Reranker | Measured |
|---|---|---|---|
| Main workstation configuration 2 | B580, vLLM | B580, vLLM | rerank 0.47 s (22 docs, 100,941 chars); search 0.68 s median |
| Main workstation configuration 1 | B580, llama.cpp | B580, llama.cpp | rerank 4.7 s (20 × 6K chars); search 8.53 s |
| glxvm | RX 580 8 GB, flash attention on | same card | both encoders on the card; 20 GB RAM; online LLM |
| d9400 | RX 580 4 GB | CPU, 6 cores | embed 0.06 / 0.19 / 0.38 s at 500 / 3,000 / 6,000 chars; rerank ~106 s for 20 × 5.8K |
| 12-core desktop, both encoders on CPU | CPU | CPU | search 28–33 s |
| 14 GB VM | remote embedder | CPU | search ~1.3 s unranked; 79–81 s with the reranker on the full default payload |

The large gain comes when you move the reranker from the CPU (d9400, about 106 s) to a 12 GB
card (configuration 1 at 4.7 s, or configuration 2 at 0.47 s). If your card holds only the
embedder, as a 4 GB card does, you already gain a lot: a save does not wait for an embed on the
CPU, and embeds on d9400 take 0.06–0.38 s.

#### To be tested

- **WSL install**: to be tested.
- **Podman install**: to be tested. It will need a different `.yaml` file. See
  [§14](#14-os-prerequisites) for the `podman-docker` shim and why the design does not depend on
  the container daemon. We have not run an install from start to end.
- **macOS**: unified memory changes the split between RAM and VRAM completely. We have no run on
  record.

**Disk use (measured):**

- container images: 1.8–3 GB (pgvector 0.6 GB, Neo4j 1.0 GB, llama.cpp 0.2 GB for CPU or 1.2 GB
  for Vulkan);
- encoder models: 1.2 GB;
- databases: 0.8 GB at 1,300 records, and they grow with the corpus;
- your reasoning model, if it is local: 8.4 GB for the 14B example;
- the operating system. A Linux server without a desktop installs in about 3 GB and uses less than
  half a gigabyte of RAM at rest. A desktop system beside the deployment costs gigabytes of disk
  and RAM, so budget it separately.

**Software you need:**

- Docker and Docker Compose v2, installed with [Docker's
  instructions](https://docs.docker.com/engine/install/);
- [`uv`](https://docs.astral.sh/uv/), installed with
  [Astral's instructions](https://docs.astral.sh/uv/getting-started/installation/). We
  recommend it, and every command here uses it. You can use Python 3.11 or later with `pip`
  instead;
- a server for your reasoning LLM on `:5000` (LM Studio, `llama-server` or any OpenAI-compatible
  endpoint), or an online provider. The embedder and the reranker run as Docker containers from
  the compose file;
- at least one client: a CLI agent through the skill (Claude Code, Antigravity CLI, Grok,
  Codex CLI, OpenClaw), or an MCP host through the connector (LM Studio, opencode;
  [§21](#21-the-mcp-install-any-mcp-host-one-connector)), or both.

**Runtime components: the versions that ship.** The compose file names exact image tags, never
floating ones (except llama.cpp, see the table), and these versions are requirements:

| Component | Shipped pin | Floor, and why |
|---|---|---|
| PostgreSQL | **17.12** via `pgvector/pgvector:0.8.7-pg17` | 17.x; the tag was rebuilt 2026-11-12, and a host that pulled it earlier keeps its earlier 17.x (17.11) until it pulls again and recreates the container; 17.11 and later carry the 2026-08-13 security release (`pg_dump` CVE-2026-19385, `psql \unrestrict` CVE-2026-18408 — paths the backup and restore scripts exercise) |
| pgvector | **0.8.7** (same image) | **≥ 0.8** — `hnsw.iterative_scan` is what keeps a selective `--project`/`--domain` filter from returning nothing at scale ([§16](#16-databases-initialise-verify-upgrade)); ≥ 0.8.4 for the HNSW-vacuum corruption fixes; 0.8.7 fixes the IVFFlat index-build overflow (CVE-2026-103484). The gateway reads the installed version at startup and reports it on authenticated `/health` |
| Neo4j | **5.26.35** Community, `neo4j:5.26.35-community` | the 5.26 **LTS** line (supported to 2028-06); APOC and Graph Data Science load at container start |
| llama.cpp server images | `ghcr.io/ggml-org/llama.cpp:server` / `:server-vulkan` | still floating — pinned after an encoder-host test |

We change a pin only on purpose, and the `CHANGELOG` records each change and its reason. When a
security fix covers a path that the framework uses, we take it at the next release, whatever the
release cycle. [`SECURITY.md`](SECURITY.md) and [`THIRD_PARTY.md`](THIRD_PARTY.md) give the
policy, the licence position for each component and the current check.

Install Docker and `uv` with the instructions of their makers, not with the packages of your
Linux distribution. You then get one baseline that behaves the same on Debian, Ubuntu and Fedora,
and the steps here assume it. A distribution package may work (the Main workstation runs Fedora's
`moby-engine`), but its version and layout differ. If you want to move an existing machine from a
distribution package to the repository of the maker, do that before you install the framework.

⚠ The `uv` installer puts `uv` in `$HOME/.local/bin`. That folder is on *your* PATH, but maybe not
on the PATH of a service or an agent process. That is why an agent can fail to run the skill on a
machine where you can run it.

**Reasoning LLM (your choice: local on `:5000`, or an online provider).** Any OpenAI-compatible
endpoint works. We tested REM enrichment and NREM consolidation from start to end with:

- **google/gemma-4-12b** (load it text-only, and set `DREAM_TEMPERATURE=0.6`, because Gemma gets
  worse at lower temperatures);
- **Qwen3-14B** at Q4, locally;
- **DeepSeek** (`deepseek-chat`) as an online provider through `LLM_BACKENDS_JSON`. A full
  dreaming run there used 30 requests and about 106,000 tokens, took under two minutes and had no
  failures.

On an 8 GB card, a 7–8B model is the practical choice. The model affects the quality of the
graph. See
[*GraphRAG's Hidden Cost*](https://www.linkedin.com/pulse/graphrags-hidden-cost-youre-always-paying-question-when-motsenigos-w81pc/).

**Optional: [`nvtop`](https://github.com/Syllo/nvtop).** If you install it, `/health` reports
whether your GPU is busy. This is information for you; the dreaming daemons do not wait on it.
`nvtop` sees only GPU work from processes that it may read. An inference server in a container
(root by default) shows as idle unless `nvtop` has
`cap_dac_read_search,cap_sys_ptrace,cap_perfmon`, or the container runs as your user.

### Steps

Five helper scripts in `shared-memory/scripts/` take a new gateway host from a clone to a
running system: `install_framework.sh`, `preflight.sh`, `init_db.sh`, `bootstrap_tokens.sh` and
`postflight.sh`. You can safely run each one again.

1. **Get the code, set the database passwords and paths, and raise the OS limits.** Clone the
   repository. Run `bash shared-memory/scripts/install_framework.sh`
   ([§15](#15-the-stack-docker-compose)). It asks for paths and passwords and writes
   `shared-memory/.env`. Raise the inotify limits. On Fedora or RHEL, keep the SELinux `:z`
   mounts ([§14](#14-os-prerequisites)).

2. **Check the prerequisites.** `bash shared-memory/scripts/preflight.sh` checks Docker,
   `docker compose` v2, `uv` and a filled `.env`. It warns you if RAM or disk space is low.

3. **Start the stack (databases and inference).** Put your BGE-M3 and reranker GGUF files in the
   folder that the compose file mounts ([§15](#15-the-stack-docker-compose)). Then run
   `docker compose -f shared-memory/ops/postgres_neo4j_limits.yaml --env-file shared-memory/.env up -d`.
   This starts Postgres, Neo4j, the embedder (`:8070`) and the reranker (`:8071`).
   `docker compose … ps` must show the two inference services as `healthy` and both databases as
   `Up`. The databases have no health check; step 4 proves that they work.

4. **Initialise both databases with one command.** `bash shared-memory/scripts/init_db.sh`
   applies the Postgres schema and the Neo4j constraints. It runs the database clients inside the
   containers. You can safely run it again. For the manual commands and the upgrade path, see
   [§16](#16-databases-initialise-verify-upgrade).

   > **Keep one embedding model.** Every vector in the system must come from the same model,
   > through the same gateway (`:8888`). This applies to vectors that any agent saves and to
   > vectors that the daemons create again. A distance between vectors from two different models
   > has no meaning. The default schema uses BGE-M3 with 1024 dimensions. The number of dimensions
   does not matter; consistency does.

5. **Install the skill in your agent.** The skill is a small client. Copy every file that
   `shared-memory-skill/shared-memory/MANIFEST.txt` lists into the skills folder of the agent.
   That file is the authority on what ships. Now it lists `MANIFEST.txt`, `SKILL.md`,
   `USAGE.md`, `CONSTITUTION_SNIPPET.md`, `.env.example`, `scripts/memory_bridge.py`,
   `scripts/update_skill.sh` and `Documentation/schema.md`. See
   [§19](#19-tokens-and-agents), and for remote clients [§20](#20-remote-clients). A shortcut is
   to tell your agent: *"clone this repo and install the shared-memory skill per README §19."*

6. **Create the agent tokens.** `bash shared-memory/scripts/bootstrap_tokens.sh` creates one
   token for each agent. It adds `AGENT_TOKENS` (as digests) to the gateway `.env`. It writes the
   token of each LOCAL agent directly into the skill `.env` from step 5, with mode 600. It prints
   no token for you to save.

   A REMOTE agent needs `--reveal <name>` in this same command, because a later run replaces all
   tokens. **Run `--reveal` yourself, in your own terminal, never through an agent. A token that
   goes into the transcript of an agent stays there for good**
   ([§19](#19-tokens-and-agents)). Give each agent its own token. Do not share tokens.

   The command can report two problems instead of success. `OPERATE.md` Phase 6 and Phase 8 give
   the full detail.

   - **`REFUSED`**: the skill folder of the named agent does not exist on this machine yet. You
     do not need to fix anything now. Phase 8 creates the token after it installs that agent's
     package. You can also create the folder yourself and run the command again with
     `--add <name> --install-path <dir>`.
   - **`UNDELIVERABLE`**: the command created a token for a remote agent, found no local skill
     install, and you did not give `--reveal`. To recover, run
     `bash shared-memory/scripts/bootstrap_tokens.sh --remint <name> --reveal <name>` in **one**
     command, yourself, in your own terminal, never through an agent. `--reveal` prints a live
     token.

7. **Start the reasoning LLM** on port `:5000`, with LM Studio or another OpenAI-compatible
   server. Declare it in `LLM_BACKENDS_JSON`; the installer in step 1 offers
   `ops/install_llm_backends.sh` for this. The system sends no work to a backend that you did not
   declare ([§17](#17-inference-the-encoders-and-the-reasoning-llm)).

8. **Start the gateway.**
   `uv run --no-project --with-requirements requirements-gateway.lock python shared-memory/scripts/hive_mind_proxy.py 8888`
   This also starts the REM and NREM daemons ([§18](#18-the-gateway)). Before you save anything,
   check that `curl http://localhost:8888/health` reports `"status":"ok"`. After step 6, a reply
   to a request without a token contains only `status`, `version` and `api_version`. The full
   report needs a token, and the postflight check in step 9 uses one.

   To keep the gateway running after you log out or restart the machine, install it as a service
   with `bash shared-memory/ops/install_service.sh`. The `systemd --user` unit in
   [`shared-memory/ops/`](shared-memory/ops/) contains a placeholder, `ExecStart=/usr/bin/uv`. If
   you start the unit as shipped, it fails again and again with `203/EXEC`. The script puts the
   path of `uv` on your host into the unit.

9. **Check the install.** On the gateway host, set `AGENT_TOKEN` from the skill `.env` of an
   agent that can write. Use the `AGENT_ENV` and `sed` commands at the top of `postflight.md`, and
   never paste the token. Then run `bash shared-memory/scripts/postflight.sh`.

   The script exits with 0 when checks **A1–A5 and A9** pass. It checks the health reply, the
   schema, a test save that it follows into both databases, search, and the capacity of the
   encoders. It also records the save and search times of your hardware for later comparison. A8
   reports the result of the last request that the daemons sent to the reasoning LLM. A8 can warn,
   but it does not fail the run.

   [`shared-memory/Documentation/postflight.md`](shared-memory/Documentation/postflight.md)
   describes each check. Run the script again after every upgrade.

10. **Use it.** Start the skill with `/shared-memory` (Claude Code, Grok), `$shared-memory`
    (Codex) or `/activate shared-memory` (Antigravity). Tell the agent to **recall context before
    a task and store decisions after it**. As a quick test, run
    `memory_bridge.py search "test" 3`.

> **Daily operation: make backups.** Schedule `ops/backup.sh` with cron or with the shipped
> `systemd --user` timer. It pauses writes and saves **both** databases. To rebuild a host, start
> empty databases and then run `ops/restore.sh`. See [§22](#22-backups-and-restore).

### Troubleshooting — problems you might run into

The shipped defaults do not cause any of the failures below on their own. A person or an agent
met each one on a real install. Each one now has a guard: a preflight line, a refusal that states
the remedy, or a documented step. The table helps you to understand what a guard tells you.

**An agent that follows [`OPERATE.md`](OPERATE.md) handles every install-time entry here by
itself.** It did so on each install that these rows came from. The Docker source, `uv` on the
agent's PATH, the ownership of the Neo4j folders and the shape of the password, the settings for
small hosts, the restart after you create tokens, the roles, the project registration and the
migration record are all steps that it runs or checks. Two rows are for you: the network that the
Neo4j plugins need at first start, and the reranker setting, which you tune after the install is
proven.

| Symptom | What is going on | What to do |
|---|---|---|
| **`preflight.sh` fails with "docker not found"** (Fedora, RHEL) | These distributions ship podman, and the helper scripts call the `docker` command. | Install Docker Engine and Compose v2 with Docker's instructions (§14); preflight names the packages. We expect the `podman-docker` shim to work, but we have not run it from start to end. |
| **The skill works for you but not for the agent.** It answers from memory or saves nothing, with no error | The upstream installer puts `uv` in `$HOME/.local/bin`. That folder is on the PATH only when your shell profile loads. An agent that starts a shell without a profile cannot see `uv`. This is normal for a correct install. | Link `uv` into the system PATH (`sudo ln -s "$(command -v uv)" /usr/local/bin/uv`), or set PATH in the configuration of that agent. Preflight warns you about this. |
| **Neo4j restarts again and again: "/import is not accessible"** | The container runs as user 7474. That user cannot write to its mounted folders, or on a recent Fedora cannot even pass through a home directory with mode `0700` to reach them. | `install_framework.sh` sets the owner of `import` and `plugins` (the image fixes `data` and `logs` itself), and preflight checks them. To do it by hand: `sudo chown -R 7474:7474 $NEO4J_HOST_DIR/{data,logs,import,plugins}` (§14). |
| **Neo4j restarts again and again: "neo4j/… is invalid"** | The password contains `/` (base64 output does). `NEO4J_AUTH=neo4j/<password>` cannot carry it. | Create a hex password (`openssl rand -hex 20`), update `.env` and create the container again. The installer refuses a Neo4j password that contains `/`, and any typed password of 8 characters or fewer. An **empty** answer depends on your case. On a **first install**, the script creates a strong hex password, never shows or logs it, and writes it to `shared-memory/.env` with mode 600. On an **overwrite** of an existing `.env`, it asks again, because Postgres and Neo4j already use the old password and a new one would lock you out of both. |
| **Neo4j: "Invalid memory configuration — exceeds physical memory"** | The RAM of the host is below the shipped maximum heap plus page cache (2G + 2G). The figure of about 8 GB in the table above is the minimum for the whole stack, not this check. | Set the values for small hosts (`NEO4J_HEAP_INITIAL/MAX`, `NEO4J_PAGECACHE`) from `.env.example`. The RAM check of preflight tells you which level your host is on. |
| **Neo4j does not start the first time, and there is no network** | `NEO4J_PLUGINS` downloads APOC and Graph Data Science when the container starts. The first start needs the internet, and each restart downloads again. | Give the host a route out for the first start, or put the plugin jar files in `plugins/` first. |
| **401 Unauthorized** | `AGENT_TOKEN` is not in the skill `.env` of the agent, or you created it after the gateway started. The gateway reads the list of tokens at startup. A third case is a **new token for the same agent**: it replaces the registered one, so a client that still holds the old token fails on **every** request, reads included, until it reads the file again. | `doctor` tells you which side is wrong. Restart the gateway after you create tokens (`bootstrap_tokens.sh` says so). A client reads its token once at startup. After you create a new token, make it read again: start the memory **MCP server** again (restart the host, or turn that one server off and on where the host supports it, §19, §21), or restart a CLI agent that stays running. A CLI command that runs once reads the token at its next run. |
| **"Gateway refused this request (HTTP 403): Read-only token…"** on save | The token is valid, but it has the role `read`. The gateway refuses the write and says why. | Use an identity that can write for that agent, or accept that this agent only searches. Older clients reported this as "coordinator unreachable". Upgrade the skill if you see that. |
| **The first save is refused: `project_unknown`** | A new corpus has no registered projects. The gateway never registers a project only because a save names it. | Answer the refusal: confirm the spelling and send the save again with `new_project` (the skill asks you first, see `SKILL.md`). Expect this on every new install. It protects you from a typing error that becomes a project. |
| **503 on save or search** | The embedder or the reranker is down or `unhealthy`, often because of a wrong model path. | Run `docker compose ps`, then `curl :8888/health` (§15, §17). A save stops instead of storing a record without a vector. |
| **Search answers, but slowly, or without a rank** | On a 6-core CPU reranker, 20 documents of about 5.8K characters took about 106 s. Under load, the gateway returns results in vector order and sets the scores to `null`. It does not invent scores. | Use `RERANK_MAX_DOC_CHARS` to limit the text. `/health` shows the estimated capacity that the client uses to decide how long to wait (§3 Resources, §17). |
| **An upgrade runs `apply.py` and the migration record is empty** | An install older than v0.9.44 created the schema without a record of its migrations. | Run `apply.py --adopt` once. `init_db.sh` now adopts when it creates the database, so a new install never sees this. |
| **Database failures with no error message (Fedora)** | The inotify limits are too low, or a mount has no `:z` label under SELinux. | §14, §15. |
| *Bonus:* **the agent "does not know" earlier facts** | Nobody started the skill. | Start it, and ask the agent to search shared memory first. |

> **Maintainers:** this chapter is the one source for setup. If a change affects setup, update the
> Quick Start in the same change.

---

# Part I — The concepts

## 4. The records: facts, decisions, retrospectives

There are three kinds of record. Each has its own job.

**A fact** is something that you observed, measured, researched or discussed. A fact names its
source: a file, a test, a URL, or the conversation itself. The source sets the *weight of the
evidence*. A claim that a test supports reads as tested, and a claim from a chat reads as
discussion. Later synthesis then knows how much each claim can carry. The first line of a fact is
its title: one line that says *why this matters*, for a reader who finds it without context.

The first time you name a new entity (here `ProxyQueue`), the gateway asks you to confirm it.
After you confirm, you send the save again with `new_entities`.

```bash
memory_bridge.py save \
  "Two concurrent writers deadlock the proxy under load; reproduced in test_proxy_race.py." \
  '{"source":"claude","entities":["ProxyQueue"],"source_ref":"tests/test_proxy_race.py"}'
```

**A decision** matches the [Architecture Decision Record](https://adr.github.io/), the record that
this framework exists to keep and to make searchable in every tool. It holds the reasons and the
alternatives, and it rests on the facts that support it. The title states what you decided. The
rationale holds two things that nothing else can hold: the *conditions* under which the decision
stays right, and the *rejections*, which are what you did not choose and why. You store each
alternative separately, with its reason. The confidence is a vote at the time of the decision: an
honest bet that the reasoning will survive contact with reality.

```bash
memory_bridge.py save_decision \
  --title "Writes go through a single queue" \
  --decided-by "Xenofon" \
  --rationale "Concurrent writers deadlock (tested). A queue serialises them. Rejected a global lock: it blocks readers too. Conditions: holds while writes stay on one host." \
  --alternatives "a global lock (blocks readers as well as writers)" \
  --confidence high \
  --grounded-in "42:based_on"
```

**A retrospective** comes when the evidence is in. The decision made a bet with confidence. The
retrospective asks the questions that settle it: was this a good idea? Does the state of the
system, the live data, support it? A retrospective always rests on evidence: it must name the
facts that did the measuring, because a verdict that measured nothing has nothing to report. Its
rating is the state of the result, not a school grade: *validated*, *mixed*, *refined*, *pending*
or *reversed*, which means that reality overruled the decision. A reversal has structural effects: the system retires the decision and
re-examines every synthesis that stated its principle.

```bash
memory_bridge.py save_retrospective --pg-id 43 --rating validated \
  --notes "30 days multi-agent load, zero deadlocks. The queue held." \
  --grounded-in "88" --source-ref "tests/test_load_30d.py"
```

## 5. The space: axes chosen by people

Part of *why* something matters is *where* it belongs. So every record gets a place on named axes
when you capture it, and people set the axes. The system does not extract them from the text. We
chose this on purpose: labels that people define anchor the space where insights
are captured, never guesses from generated text. A model may summarise, but it does not decide what a record is
about or where it lives.

- The **project** says which body of work a record belongs to. The gateway checks it against a
  registry, so a typing error cannot create a new project without your approval.
- The **domain** is a named section of that project (architecture, operations, or any section that
  the project has registered). The same word in two projects means two different sections.
- **Entities** are the concepts that a fact is about. The person who does the work names them, and
  the record shows who chose each name. This is the only way that a concept enters the knowledge
  graph.

The axes organise the memory: the system builds summaries for each section of a project. They
also help you to recall records. When you name a place or a time, it is a filter, not text in the
query.

```bash
memory_bridge.py search "installation blockers" 5 --project shared-memory-monitor --since 2026-08-01
```

## 6. Proof: grounding and retrospectives

Here, you do not declare that something is important. The records prove it.

A fact proves its importance by what rests on it. **Grounding** is the graph of citations in your
own work. When a decision cites a fact as its basis, the fact matters, and you can show it. The
link records the role of the evidence: the basis that the decision builds on, an option that you
considered or rejected, a constraint that you accepted, or a weaker influence. A fact that no
decision rests on can still be true. A fact that three decisions rest on carries weight, and the
graph shows it.

A retrospective proves a decision, or proves it wrong. The decision recorded a rationale and a
confidence vote. The retrospective comes back with evidence and answers the bet. That completes
the why-to loop. Run this query before you touch anything that has a history:

```bash
memory_bridge.py query why-to-check --title "queue"
# → the decision, its rating, the verdict's notes — or an empty list if no retrospective exists yet
```

## 7. Fresh over stale: supersession

Knowledge goes out of date, and a memory that cannot retire its own outdated content becomes a risk. The
rule is **supersession: fresh content replaces outdated content.** The system deletes nothing. A
corrected fact names its successor. The system keeps the old record, marks it and hides it from
search. The history stays, and the authority goes.

```bash
memory_bridge.py save "The deadlock was driver-version-specific; fixed upstream in 2.4." \
  '{"source":"claude","entities":["ProxyQueue"]}' --supersedes 42
```

The system does not hide the effects of a change:

- A summary or insight that used a superseded source tells you this when you read it. You decide
  then whether the correction matters for your question.
- The system rebuilds the indexes when their facts change.
- The system reviews insights against new evidence. A reversed decision retires every insight that
  stated it, and the new synthesis goes on without the claim that was overturned.

Nobody edits an old record to make it correct. Successors and retrospectives answer it, and the
answer is what spreads.

## 8. Dreaming: how records become knowledge

Records collect while you work. In the background, two passes turn the pile into something with
structure. They are named after the two phases of sleep that they imitate.

**REM, the enrichment pass,** reads each new fact and retrospective and writes a shorter summary
of it, which later passes build on. It keeps the summary only when it is shorter than the record.
It writes no edges and no labels. The person who saves a record sets the entities, the
relationships between entities that show what the record is about, and its project and domain.
This happens once, at the moment of the save. Nothing adds to them or suggests them again later.

**NREM, the consolidation pass,** builds two kinds of synthesis.

**Thematic summaries: the index.** For each domain of a project, the facts become one index
card. Each fact appears as its shorter summary if it has one, or as its whole text if it does
not. Every line names its source record and says which of the two it shows. We borrow the card
from the Zettelkasten tradition on purpose. There, the card *is the index into the whole system
of knowledge*: it saves space and tokens, and it gives you a way in. An agent that finds the card
spends a few hundred tokens to learn what a whole section knows, not thousands to read every
fact. Then it follows the keys to the two facts that are worth reading in full. The system builds the card from the records by fixed rules, without a language
model, so nothing is invented on the way. It rebuilds the card in place as
the section grows or its facts retire.

**Insight summaries: the causal chain.** Where decisions and their retrospectives group
together, the framework distils the chain. It shows the title of each decision word for word with
one line of its rationale, and each verdict with a link to the decision that it judged. One last
paragraph names the principle that the chain shows, and its limits. The system builds the
structure, so the identity of each record survives. The language model only compresses the
reasoning and states the principle. An insight is the strongest claim of the framework: *these
decisions, tested by these results, show this principle*. It is also the claim that the system
retires when a reversal arrives.

You can watch the dreaming. `memory_bridge.py status` reports what waits, what was folded, what
failed and why. A failure never looks like idleness.

## 9. Retrieval: the reranker seeds, the graph grows

Search works in two steps. First, the vector space proposes candidates, and the reranker scores
them against your real question. Every tier uses one scale, so a distilled summary ranks above a
raw fact only when it earns that place. If the reranker is not available, the results say so.
They do not present vector order as if it were ranked order.

Then each result that remains becomes a **seed**. The graph grows the answer outward from it: the
concepts that the record names, the people and tools behind it, the records that it rests on and
the summaries that it became part of. The first step finds the door. The graph is the house.

Filters on the axes make the first step sharper before it starts. When you name a project, a
section or a time, only records that *belong* there compete. Records that only mention the name
do not. A filtered search that matches nothing says so. It does not fall back to noise.

Each summary or insight built from superseded sources carries a flag that shows
it is out of date. So the first
thing that you learn about an answer is whether things changed after it was written.

## 10. Provenance: who, what, why, under what conditions

Every record carries its history, and the history starts with identity. Each agent has its own
token. The gateway writes the identity that the token proves on every record. When you set up
tokens, a client cannot claim to be another agent, so `source: claude` is verified, not only claimed.
Tokens prove which agent wrote a record. Where the connection allows it, the operating system also
proves which *person* is behind the agent. The next step is proof-of-possession keys, where the person uses cryptography to authorise the agent. We have designed it, and we have not built it
yet.

From there, the history continues. A decision knows its person, its AI assistant, its
project, its evidence with the role of each piece, its conditions and its dated results. A fact
knows its origin and its weight. A summary knows exactly which records it was built from. One
command shows the whole story of any record:

```bash
memory_bridge.py lineage decision:43
# → saved → enriched → folded into insight 217, and every record it rests on or that rests on it, by ref
memory_bridge.py search --ref decision:43
# → that record whole, with its alternatives
```

## 11. Three diagnostic tests

*AI Memory & Cognition: The Architect's Playbook* by Vishakha Gupta (ApertureData, 2026)
asks three questions that any serious AI memory must answer. We keep them here with honest
answers, and we update the answers as the framework changes.

**The Retrieval Test:** *can the agent explain why it retrieved a specific memory?*

> A result explains itself: what kind of record it is, how relevant it is, which concepts of the
> query it matched and what is around it in the graph. All tiers compete on one scale, and the
> results label what was not ranked. Filters make the reason sharper: a filtered search returns
> only records that belong to the named place, never records that only mention it. When you set
> up tokens, the server verifies the identity of the agent that saved each result.
>
> *Open edges:* relevance is scored for a whole record, not for a part of it. The request audit
> log is off unless you turn it on, and it cannot yet be proven that nobody changed it.

**The Consolidation Test:** *does new knowledge update one coherent whole, or does it pile up
versions?*

> One truth that changes over time, kept by supersession. The system rebuilds the index card of
> each section as facts arrive or retire, and it keeps earlier states as history, not as truth.
> A correction spreads by promotion: search returns the successor, the superseded record leaves
> search, and everything that was built from it carries a flag when you read it. The system
> examines insights again when their evidence changes, and a reversed decision retires every
> insight that stated it.
>
> *Open edges:* nothing yet measures the quality of consolidation: whether a summary is a sharp
> abstraction or a blur that loses detail. A flagged summary is renewed at the next fold, not at the moment of
> supersession, so for a while it serves with a warning and not with a correction.

**The Lineage Test:** *can you follow a decision back to its original sources?*

> Yes, from end to end, in both directions. Backward: the person, the AI assistant, the project
> and the evidence, with the role of each grounding link and whether an operator set it or the
> system chose a default. Forward: the dated results, and the facts that measured each one. Facts
> carry their sources, and the source sets the weight, so you can see how strong a chain is, not
> only that it exists. Summaries and insights list exactly the records that they were built from,
> and one command follows the history of a record from save to fold.
>
> *Open edges:* a source citation is free text, so a page number is only a convention. The reverse index from a fact to every decision that it later influenced is only as complete as the
> grounding that people recorded.

## 12. The lifecycle

You save a fact, you ground a decision in it, and when there is a result, a
retrospective rates the decision. An idle cycle folds the section into a summary and, when the chain is strong enough,
into an insight. A later decision can supersede the earlier one, and you can still follow the history of
the old record. [`USAGE.md`](shared-memory/USAGE.md) gives the commands and fields. The
examples in [`SKILL.md`](shared-memory/SKILL.md#find) show how to find and save records.

## 13. What to save

The main rule is: **save what git cannot tell you.** Git already keeps the code and its history.
What you lose without a deliberate save is the reasoning around them.

| Save — signal | Skip — noise |
|---|---|
| Why a decision was made, and what was rejected | The code that resulted (git has it) |
| What was known and unknown at decision time | Raw web-search results |
| Who participated, with which AI | Debug output, stack traces |
| Milestones and the context that made them matter | Routine test results |
| Retrospectives — was it right, on what evidence | Health checks, status chatter |
| Abandoned approaches and why they were dropped | Intermediate build artifacts |

Each save should answer at least one of these: **Who? Why? What was rejected? Was it right?** A
memory full of logs becomes summaries of logs. A memory of decisions becomes judgment.

---

# Part II — Operations

## 14. OS prerequisites

A workstation that runs two databases, two inference containers and several agent runtimes needs
more file system watchers than a desktop has by default. On Fedora or RHEL:

```bash
echo "fs.inotify.max_user_instances=1024" | sudo tee /etc/sysctl.d/90-inotify.conf
echo "fs.inotify.max_user_watches=524288" | sudo tee -a /etc/sysctl.d/90-inotify.conf
sudo sysctl -p /etc/sysctl.d/90-inotify.conf
```

Keep the `:z` endings on the compose volume mounts, because SELinux needs them.

Fedora ships **podman**, not Docker, and the helper scripts call the `docker` command. Install
Docker Engine and Compose v2 with [Docker's instructions](https://docs.docker.com/engine/install/).
That is what this project
recommends. Fedora's own packages also work, and the Main workstation runs them
(`sudo dnf install moby-engine docker-compose` gives the `docker compose` v2 command; enable the
Docker service with
`sudo systemctl enable --now docker`, and add your user to the `docker` group).

**We support podman in principle, but it needs more testing.** With the `podman-docker` shim, the
`docker` command runs podman, and the helper scripts should work. The design does not depend on
the Docker daemon. We have not run a complete install on podman, so we expect it to work, but we
have not proven it.

The tools cannot skip one ownership step. The Neo4j container runs as user 7474 and needs
**write** access to its mounted folders. Its start script fixes `data/` and `logs/`, but not
`import/` and `plugins/`. New folders that your user owns make the container restart again and
again with "/import is not accessible". `install_framework.sh` sets the owner for you, and
`preflight.sh` checks it. To do it by hand:
`sudo chown -R 7474:7474 $NEO4J_HOST_DIR/{data,logs,import,plugins}`.

## 15. The stack: Docker Compose

`shared-memory/ops/postgres_neo4j_limits.yaml` defines six services, and four of them run by
default:

- **postgres** (pgvector, pinned `0.8.7-pg17`);
- **neo4j** (pinned `5.26.35-community`, with APOC and the required GDS plugin);
- **retriever-api**, the BGE-M3 embedder on `:8070` (llama.cpp);
- **reranker-api**, the BGE-Reranker-v2-m3 reranker on `:8071` (llama.cpp).

The other two services are the GPU versions of the embedder and the reranker. The file uses
`${VAR}` values: host paths and passwords come from `shared-memory/.env`. Write that file with
`bash shared-memory/scripts/install_framework.sh`, or copy `.env.example` by hand.

```bash
docker compose -f shared-memory/ops/postgres_neo4j_limits.yaml --env-file shared-memory/.env up -d
docker compose -f shared-memory/ops/postgres_neo4j_limits.yaml --env-file shared-memory/.env ps   # inference healthy, stores Up
```

When a later release moves an image pin, `bash shared-memory/scripts/reconcile_stack.sh` shows how
the running containers differ from the compose file and, if you confirm, updates them to match. See
[§16](#16-databases-initialise-verify-upgrade).

Put your GGUF files where the compose file expects them, or change the mounts and the `-m` paths.
Both models are on Hugging Face, in `gpustack/bge-m3-GGUF` and `gpustack/bge-reranker-v2-m3-GGUF`.
The compose file expects them under `LLM_MODELS_DIR` as `<repository>/<file name>`.
`shared-memory/.env.example` shows the default paths (`EMBED_MODEL_SUBPATH`, `RERANK_MODEL_SUBPATH`).
`preflight.sh` checks that both files exist before a container starts.

The inference services have health checks. An embedder or reranker that is `unhealthy` (almost
always because of a wrong model path) makes saves and searches return 503. Check `ps` before you
debug anything else.

## 16. Databases: initialise, verify, upgrade

```bash
bash shared-memory/scripts/init_db.sh        # both stores, run inside the containers, idempotent
```

Behind this command: `schema_init.sql` takes an empty Postgres to the full schema (the migration
chain generates this file; never edit it by hand), and `neo4j_init.cypher` creates the
uniqueness constraints. One command upgrades an existing install. It takes a backup first,
updates both databases, restarts the gateway and proves the result:

```bash
export AGENT_TOKEN=$(python3 shared-memory/scripts/read_env_key.py ~/.claude/skills/shared-memory/.env AGENT_TOKEN)  # or any write-capable agent's skill .env
bash shared-memory/scripts/update_framework.sh          # --dry-run prints every step, runs nothing
```

*(If you do not export `AGENT_TOKEN`, postflight fails check A1 and skips A5 and A8. The script then
exits with 1, although the update itself worked. This is documented behaviour, but the
one command alone does not tell you that it will happen.)*

`apply.py` is the Postgres half of the upgrade, and you should know it, because the database keeps
its own record. `schema_migrations` is a table *inside* the database. It travels with a
`pg_dump`, so a restored copy states its own level. This also exposes the awkward case: a dump
from a newer install than the one that restores it. Migrations only go forward, so `apply.py`
refuses such a dump (exit code 3) and does not report success for a file that it does not know.
The fix is always to move your checkout forward. A schema does not go back.

The same script finishes a restore. It is the same procedure from the other side: data arrives at
running code, not code at existing data.

```bash
bash shared-memory/scripts/update_framework.sh --from-restore
```

### Update and uninstall — tested procedures, not promises

You are not stuck with the version that you installed, and you are not stuck with the
installation. The framework ships scripts for both directions and runs them on its own test
hosts at every release. The released move to PostgreSQL 17.11, pgvector 0.8.6 and Neo4j 5.26.30
ended with postflight passing on the test hosts and the Main workstation
([§23](#23-testing)). Later we moved to Neo4j `5.26.35-community` with pgvector `0.8.7-pg17`,
and on 2026-12-22 postflight checks A1–A5 and A9 passed on all three of our hosts.

- **Update** (`update_framework.sh`) does these steps:
  1. It takes a backup first. The backup pauses writes when an admin token is set, and runs without
     pausing writes otherwise; the script tells you which.
  2. It gets the released code, applies the Postgres migrations and checks the Neo4j constraints
     again.
  3. It restarts the gateway and waits for the **new version**.
  4. It updates every installed skill.
  5. It ends with postflight. An update that has not passed postflight reports itself as
     *unverified* (exit code 1), not as done.

  `--dry-run` prints every step and runs nothing. An agent ran it from these instructions on a new
  virtual machine and on a physical host. Later versions fixed the faults that appeared. By design,
  the update does not move the containers. When a release moves an image pin,
  `reconcile_stack.sh` shows the difference and, if you say so, downloads the pinned images,
  creates the containers again and updates the pgvector extension. Then restart the gateway and
  remove the old images, as `OPERATE.md` describes.
- **Uninstall** (`uninstall_framework.sh --level service|data|all`) works in levels. You must give
  `--level`, because for an operation that you cannot undo, you have to say what you mean.
  - `service` stops the gateway and removes the skill folders of the agents. It does not touch
    data, and you can reverse it.
  - `data` also removes the containers, volumes, data folders and `.env`.
  - `all` also removes the model weights.

  **The two levels that you cannot undo refuse to start unless a backup exists or you pass
  `--no-backup`** (for a host that you intend to throw away). `--dry-run` also shows this refusal. No
  level removes `~/.shared-memory` (the backups, the credential audit record and the capacity
  history belong to the host, not to the install) or the checkout. The script prints the command
  that removes the checkout, and you run it yourself.

Some upgrades also need a maintenance script that you run once, by hand, from
`shared-memory/scripts/`: `backfill_project_of.py`, `backfill_promote_grounded.py`,
`normalize_projects.py`, `reconcile_project_edges.py` and `sync_project_registry.py`.

These scripts can wait without a limit:

- `backfill_project_of.py`, `backfill_promote_grounded.py` and `reconcile_project_edges.py` ask
  the gateway for its version and wait for the answer without a limit.
- All of the scripts except `backfill_promote_grounded.py` wait for a Postgres connection without
  a limit. So if Postgres or the gateway accepts the connection and never answers, the script
  waits until you stop it.
- To set a timeout on a Postgres connection, put `PGCONNECT_TIMEOUT=<seconds>` before the command.
  Over ssh, write it inside the remote command. Ctrl-C does not interrupt a Postgres connection
  attempt, so kill the process (over ssh, on the remote host).
- `backfill_promote_grounded.py` connects through asyncpg, which stops after 60 seconds. Press
  Ctrl-C twice to stop its wait for the gateway.

`backfill_domain_of.py` keeps its limits (5 seconds for the Postgres connection and 10 for the
gateway check), because `update_framework.sh --domain-backfill` runs it without a person.

Running the files again cannot prove two things, so two checkers prove them: that a new install
matches a live one, and that the graph constraints are in force.

```bash
uv run --with psycopg2-binary python shared-memory/migrations/verify_schema_init.py
uv run --with neo4j python shared-memory/migrations/verify_neo4j_init.py          # --apply creates what is missing
```

[`shared-memory/Documentation/schema.md`](shared-memory/Documentation/schema.md) documents the
full schema: every table, label and relationship. The entity sub-label names in
`shared-memory/ontology.yaml` widen the list that the schema check accepts. No part of the system
puts a sub-label on a node by itself, so an edit to that file changes what the compliance
telemetry accepts, not what gets written.

### Filtered search at scale — measured

We measured a `--project` or `--domain` filter on `POST /memory/search` on a copy that we could
throw away, and we watched it as the corpus grew.

- A filter that most rows match took a 519 ms sequential scan at 74,200 rows. With an expression
  index, it took 16 ms.
- A filter that few rows match (1.8%) took 128 ms at 74,200 rows. At 296,800 rows, with HNSW
  alone, it returned **0 matching rows**. It was the same filter on the same data: not slow, but
  silently wrong. HNSW gives its candidates before the filter narrows them.

Migration `036_axis_filter_indexes.sql` adds a B-tree expression index on
`(metadata->>'project')`, the column that the filter compares, and a GIN index on the domains
array (added for the same reason, not measured). When the installed pgvector is 0.8 or later, the
gateway sets `hnsw.iterative_scan = relaxed_order` on each pooled connection. With it, the filter
above returned 22 rows in 217 ms at 296,800 rows. Authenticated `/health` reports the installed
pgvector version and whether iterative scan is on. The compose image is pinned to
`pgvector/pgvector:0.8.7-pg17` for that minimum version. We have not measured the times on a
CPU-only host. The numbers above come from the 12-core Main workstation (Postgres does not use a
GPU).

## 17. Inference: the encoders and the reasoning LLM

Two small encoders serve saves and searches: BGE-M3 makes the vectors (embed), and
BGE-Reranker-v2-m3 ranks the results. They start with the compose stack. Put them on the GPU if
the card can hold them.

- Both encoders on one card: tested at 12 GB (Main workstation configurations 1 and 2) and at
  8 GB with flash attention on (glxvm).
- A card that cannot hold both is still a working install. d9400 keeps the embedder on a 4 GB
  RX 580 and the reranker on the CPU. It ran a night of saves and a full dream cycle.
- CPU only, and a remote embedder with the reranker on the CPU, were also tested.

The shipped default is the CPU. It works, and it takes longer. The Vulkan pair is in the same
compose file and stays off until you set the lines below.

Both encoders on the GPU (12 GB, or 8 GB with `--flash-attn on`):

```
GPU_ENCODER_REPLICAS=1
CPU_ENCODER_REPLICAS=0
```

Embedder on the GPU, reranker on the CPU (the tested 4 GB layout, d9400). Set all four lines, so
that a later change to the pair lines cannot move the reranker to the card:

```
EMBEDDER_GPU_REPLICAS=1
EMBEDDER_CPU_REPLICAS=0
RERANKER_GPU_REPLICAS=0
RERANKER_CPU_REPLICAS=1
```

On a host with less than about 8 GB of RAM, Neo4j does not start with the shipped heap and page
cache. Neo4j started with these settings for small hosts:

```
NEO4J_HEAP_INITIAL=256M
NEO4J_HEAP_MAX=512M
NEO4J_PAGECACHE=256M
```

`RERANK_MAX_DOC_CHARS` defaults to the embedding window (24570). It controls the speed of a CPU
reranker. When we limited a set of 20 candidates to 2000 characters, the time fell from 64 s to
30 s, and about half of the gain of reranking over plain vector order remained. The gateway sets
no time limit on a call to an encoder. The caller sends its own limit, and `/health` shows how
long the oldest call of each encoder has waited, without changing the health state.
`LLAMA_CPU_THREADS` applies to each encoder container. `shared-memory/.env.example` has the full
list.

On hardware that vLLM supports, you can also serve the encoders with **vLLM** instead of
`llama-server`. The embedder needs nothing more. **The reranker needs
`shared-memory/scripts/rerank_shim.py`** in front of vLLM, because vLLM answers on `/v1/rerank`
and the gateway sends to `/v1/reranking`. The shim changes that path and nothing else. See
*Serving the encoders with vLLM instead of llama.cpp* in
[§3](#resources--prerequisites) for the details and for Main workstation configuration 2.

**Flash attention saves memory on a GPU encoder.** With it off, an Arc B580 used a compute buffer
of about 1.9 GB; with it on, about 0.2 GB. A Radeon RX 580 grew from about 1.2 GB to about 2.9 GB
during one rerank with it off, and stayed near 1.3 GB with it on. The GPU services in
[`shared-memory/ops/postgres_neo4j_limits.yaml`](shared-memory/ops/postgres_neo4j_limits.yaml)
pass `--flash-attn on`. If that server exits with a status other than 0, SIGINT or SIGTERM,
[`encoder_gpu_or_cpu.sh`](shared-memory/ops/encoder_gpu_or_cpu.sh) restarts it on the CPU in the
same container, without the flag. On the CPU the flag uses more memory, so the CPU services in that
file do not set it. glxvm (20 GB RAM, online LLM) runs both encoders this way on an 8 GB RX 580.

On a CPU, `RERANK_MAX_DOC_CHARS` limits what the reranker scores. That has a cost: with a limit
of 2,000 characters, about half of the improvement from reranking remained in our measurements.

You can run the encoders in any way: Docker, plain `llama-server` or another machine.
`EMBEDDER_URL` and `RERANKER_URL` tell the gateway where to look. The only rule is that an
embedder answers at the address of the embedder.

We tested an embedder on another machine. An LM Studio host on the local network, with the same
BGE-M3, returned vectors within cosine 0.9995–0.9997 of the local encoder for the same text. It
answered about 5 times faster on inputs of 6K characters than a local CPU container with 6 virtual
CPUs. It has two limits:

- the host has no rerank endpoint, so the reranker stayed local;
- with 8 GB, it unloads from memory whichever model it is not currently using. So it can serve the
  embedder **or** a
  reasoning LLM, never both while the dreaming calls them in turn.

```bash
llama-server -m bge-m3-Q8_0.gguf --port 8070 --embedding -c 8192 -b 8192 -ub 8192
llama-server -m bge-reranker-v2-m3-Q8_0.gguf --port 8071 --rerank -c 8192 -b 8192 -ub 8192
```

Keep the two as separate processes. The embedder is on the main write path: the system refuses a
save rather than store it without a vector. The reranker can fail safely, and search then returns
results in vector order.

### The capacity instrument — what the gateway knows about your hardware

The gateway makes a capacity record for its host. It makes one at the first healthy start, when a
restart finds changed hardware or encoder settings, and when the measured speed of the encoders
drifts. Each record states where it comes from: a fingerprint of the hardware, the encoder
settings, the probe readings and the event that caused it. The record is in a small local log,
authenticated `/health` shows it, and postflight turns it into a plain verdict.

The record gives three numbers:

- the estimated worst time of the rerank step;
- the queue length that keeps the wait acceptable (`CAPACITY_TOLERABLE_WAIT_S`, default 30 s, a
  default that we measured and a person checked);
- a proposed memory limit for the reranker, computed for each host and never applied for you.

The client reads the same record. `memory_bridge.py` sets how long it waits for a search from the
estimate of the gateway. So on a slow CPU host, a search answers late instead of being dropped by
its own time limit. Two test hosts showed that failure before we fixed it.

We divide the work on purpose. **The probe measures what the machine can do. The policy says how
much delay you accept. The queue limit keeps the system inside that range. The memory limit protects
the host when reality differs from the estimate.** The first is a measurement. The
second is your choice. The third is arithmetic (Little's law: the number of requests in the system
must not exceed *acceptable wait ÷ service time*, if each one is to finish in time). The fourth is
a safety measure that you choose to apply. The reranker is the only part that it may sacrifice,
because only the reranker has a safe fallback.

### What a small GPU buys the encoders — measured

The GPU pays for itself at the encoders. Both models are 0.6 GiB Q8_0 files.

- On a 12-core CPU, a search with both encoders took 28–33 s.
- Configuration 1 has both encoders on a 12 GB card under llama.cpp. A search took 8.53 s, and a
  rerank of 20 documents of 6K characters took 4.7 s.
- d9400 is the next step down. The embedder stays on the 4 GB card (672 MB, constant; embeds of
  500, 3,000 and 6,000 characters took 0.06, 0.19 and 0.38 s). The reranker stays on six CPU cores
  (about 106 s for 20 documents of 5.8K characters). This split completed a night of saves and a
  full dream cycle.

Both encoders on that 4 GB card with the full 8192 window did **not** work. The batch buffers
overflowed, the reranker moved to host memory with 7.9 GB, and consolidation failed at the step
that makes vectors, while search still answered. A CPU and a GPU give the same vectors for the same
text to cosine 0.9996, so moving the embedder to the card does not shift the stored vector space.

Sharing a card has one cost. When called alone, each service is very steady (the delay of the
reranker varied by about 1 ms). When both are called at once, the average delay rises a little
(reranker 1.2 times, embedder 1.8 times), but the delay is no longer steady: the reranker's p95
delay roughly doubles. Nothing fails, and everything stays far faster than on a
CPU. If you need steady delays under constant parallel load, give each encoder its own small card
instead of adding VRAM to one.

The **reasoning LLM** on `:5000` is yours to run, with LM Studio or another OpenAI-compatible
server. You declare it, and any others, in `LLM_BACKENDS_JSON`. The declared backends form a pool
that can be local or remote, and can include a cloud API. Keys come from the environment or a file
and never go into `LLM_BACKENDS_JSON`. Clients see no difference: the gateway does the routing.

### Mixing models — and who decides what runs where

A pool is simple only while all its members are the same. A second GPU with a smaller card, a
model with a large context on another machine, or a paid cloud API for jobs that your cards cannot
hold: each is useful, and each breaks the idea that any backend can take any job. You describe each
backend in `LLM_BACKENDS_JSON`:

- **`url`** (required): the base address of the backend. The key is `url`. The name `base_url`
  from the OpenAI SDK is ignored, and the entry is then excluded (and the dreaming looks down).
- **`n_ctx`** (required): the context size of the model. The gateway does not send a job that
  cannot fit to this backend.
- **`max_output_tokens`** (required): the largest reply that the gateway asks for.
- **`priority`** (optional, default 1): a lower number is tried first.
- **`token_env`** (optional): the **name** of the variable that holds the key, never the key.
- **`model`** (optional): the model name that the gateway writes into each request. A cloud service
  needs its real name.
- **`max_inflight`** (optional): the largest number of requests at once, for a paid or fragile
  backend.

`shared-memory/ops/README.md` lists every field.

**A declared backend is a trusted backend.** Every backend that you declare can receive the content
of your records, and serves both the REM and NREM daemons. A choice stands behind this: an external
LLM gives up **privacy**, because record content leaves your machine, in exchange for **less VRAM
and a larger context** than your cards give. There is no answer that is right for everyone, only
yours. If you do not want content to leave, do not declare that backend. The gateway ignores the
old keys `roles` and `private_ok`, and warns you.

Three things are true in every configuration:

- **One place decides.** The gateway alone decides which model serves each job. Nothing that a
  client sends can move work to a paid or external model. The gateway tries backends in this order:
  lowest `priority`, then smallest context that fits, then a local one before a remote one, then
  the one with the fewest requests.
- **The gateway counts.** Each request counts against its model only while it runs, and is released
  as soon as it finishes or fails. So
  the figure for how busy a model is stays true, and many daemons that arrive together cannot
  flood a limited external model.
- **It refuses loudly.** If no backend can take a job, for example because none is declared or the
  job is too large for every backend, the gateway returns a structured error instead of falling back
  silently to a backend that cannot fit it. The record waits, and a gap in the configuration is
  never treated as a fault in your data.

If all declared backends are external, the dreaming runs, and costs money, externally.

Authenticated `/health` counts tokens and request time for each backend, with the time of the
last event. It can carry your own price per million tokens, which a dashboard can multiply; the
gateway never reads prices for its own decisions. **These counters reset at each gateway
restart.** They are for one run only, so a dashboard must compute differences with restarts in
mind (the time stamps make that possible) and must not read a drop as negative use. At shutdown the
gateway also writes one line for each backend, with token totals that you can add up, so the log
keeps the history even though the live counters do not.

### No local LLM at all — tested, not asserted

We ran the small-memory setup that this chapter describes: both local models stopped, one paid
provider as the whole pool, for one night. The dreaming ran, enrichment went to the provider and
succeeded, and folds formed. The whole night, with probes and debugging, used **18,000 tokens,
less than a cent**. A second provider on a second host confirmed it: one complete dreaming run of
30 requests and about 106,000 tokens took under two minutes with no failures, and a night of
saves, enrichment and consolidation reached an insight on it. Enrichment of a typical record uses
about one token for each character, and each call takes a few seconds. A background daemon does
not notice that, and your wallet hardly does.

The security stays in place while this happens. The provider key is in a file with mode 600
outside the repository, and you name the file by its path (`*_API_KEY_FILE`). The gateway's own
token check stands between the network and the key: a request without a token gets 401, and the
anonymous `/health` reply stays three harmless fields. The telemetry reports only whether a
backend has a key (`has_credential`), never the key.

What if there is no LLM anywhere? The system does not stop. Saves, semantic search, the graph,
facts, decisions and retrospectives all work with the encoders alone. The dreaming waits: records
stay safely in the queue, and no thematic summaries or insights form until a backend appears. Then
the system catches up. A missing model is a pause, never a loss.

> **Never call `:8070` or `:8071` directly.** The gateway on `:8888` enforces one shared vector
> space. Never point `EMBEDDER_URL` at the reranker: asked to embed, it answers HTTP 200 with a
> vector of the right shape and no meaning. The silent failures are the ones to remember.

## 18. The gateway

There is one address for all agents and one shared vector space. Every tool points at
`http://localhost:8888`. The gateway sends embeddings to the embedder, reranking to the reranker
and other requests to the pool of reasoning models. Behind the same port, it runs the coordinator
(all database work, locks for each entity, and the outbox that keeps the two databases atomic) and
watches both dreaming daemons with watchdogs.

```bash
uv run --no-project --with-requirements requirements-gateway.lock python shared-memory/scripts/hive_mind_proxy.py 8888
curl -H "Authorization: Bearer $AGENT_TOKEN" http://localhost:8888/health
# {"status":"ok","embedder":"ok","reranker":"ok","llm":"ok","daemon":"running","rem_daemon":"running","auth_required":true}
# without a token, an auth-configured gateway answers only {"status","version","api_version"}
```

Run the gateway under a supervisor, because a gateway that you start from a terminal stops when
you log out. The `systemd --user` unit in [`shared-memory/ops/`](shared-memory/ops/) together with
`loginctl enable-linger` keeps the gateway running after logout and after a machine reboot. Control
it with
`systemctl --user restart hive-mind-gateway.service`.

By default, the gateway listens only on your own machine. `PROXY_BIND=0.0.0.0` opens it wider.
Do that only over an encrypted network such as Tailscale or WireGuard, because bearer tokens
travel as plain text over HTTP. See [SECURITY.md](SECURITY.md).

You can watch the whole layout of this chapter live: the agents on top, the gateway and the two
dreaming daemons in the middle, and the two databases and the model pool below. The companion
dashboard ([shared-memory-monitor](https://github.com/KanenasInGreece/Shared_Memory_Monitor)) draws
the gateway's own telemetry as the running system, with the activity on each link since the last
check and a time slider for the history. It connects with a read-only token, like any other agent
([§19](#19-tokens-and-agents)). It has no access to the databases and no privileged access.

![The live architecture, as the companion dashboard renders it](assets/monitor-live-architecture.png)

## 19. Tokens and agents

Identity is the basis of provenance, so you set it up once and the system always checks it:

```bash
bash shared-memory/scripts/bootstrap_tokens.sh
```

This command creates one token for each agent. It writes the list of tokens (`AGENT_TOKENS`, as
digests) into the gateway `.env`, and writes the token of each LOCAL agent directly into that
agent's skill `.env` (mode 600). It prints no token for you to save. A REMOTE agent needs
`--reveal <name>` in this same command, because a later run replaces all tokens.

- Give each agent its own token. Do not share tokens. The gateway writes the `source` of every
  record from the token, and that is the only thing that tells one origin from another.
- A role can limit a token. `AGENT_ROLES=monitor:read` limits the companion dashboard to reading.
  A `backup:admin` token can use only `/admin/*`: to quiesce writes and daemons, and to read the
  count of waiting outbox items at `GET /admin/outbox`.
- The dreaming daemons authenticate in the same way. Enrichment never claims that the daemon owns
  the facts that it enriches.

To install a client, copy the skill package (every file that `MANIFEST.txt` lists) into the skills
folder of the agent:

| Agent | Skill directory | Invocation |
|---|---|---|
| Claude Code | `~/.claude/skills/shared-memory/` | `/shared-memory` |
| Grok | `~/.grok/skills/shared-memory/` | `/shared-memory` |
| Codex CLI | `~/.codex/skills/shared-memory/` | `$shared-memory` |
| Antigravity CLI | `~/.gemini/skills/shared-memory/` | `/activate shared-memory` |
| LM Studio / MCP hosts | `mcp/mcp.json` → `mcp/vector-skill.py` | MCP tools |
| opencode | **skill:** reads `~/.claude/skills/shared-memory/` (Claude Code's directory, by opencode's design) · **MCP:** connector in `opencode.jsonc` ([§21](#21-the-mcp-install-any-mcp-host-one-connector)) | `/shared-memory` via the skill · MCP tools |
| OpenClaw | the CLI skill, the same package as the other agents | exercised as a client against a live gateway |

**opencode, tested three ways.**

1. **As a skill client.** opencode reads the skill folder of Claude Code by design. We tested this on
   a host where opencode is the only agent, and that condition matters. On a host that also runs
   Claude Code, the same behaviour makes opencode present **the token of Claude Code** and write
   records as `claude`. We measured this. To contain it, do all three:
   - set `OPENCODE_DISABLE_CLAUDE_CODE=1` in the environment of opencode;
   - deny skills in its configuration (`"skill": {"*": "deny"}`);
   - deny reads of `~/.claude/**`, the home of every other agent and `~/.shared-memory/**` in its
     permissions.

   Then give it its own identity through the *MCP* connector.
2. **Through the MCP connector.** We tested it on the Main workstation and the test host, with
   read-only and write roles.
3. **As an installer.** It set up the framework on the bare-metal test host from `OPERATE.md`, ran
   the documented upgrade there later, and checked the fixes by looking at the state, not by
   trusting the output.

Put the `AGENT_TOKEN` of the agent in the skill `.env`, and then check it from any shell:

```bash
uv run --with httpx python ~/.claude/skills/shared-memory/scripts/memory_bridge.py doctor
```

[`shared-memory/SKILL.md`](shared-memory/SKILL.md) holds what an agent follows: the commands, the
refusal codes and worked examples. [`USAGE.md`](shared-memory/USAGE.md) describes each reply field. Keep installed skills up to date with
`update_skill.sh`. It gets new copies and never overwrites your `.env`: it adds new keys and keeps
the ones that you have.

## 20. Remote clients

The client is small enough to run anywhere that has Python and a route to the gateway.

1. Register a token under a name that states the tool and the machine (`laptop-agy`).
2. Open a tunnel to the gateway port.
3. Install the skill.
4. Point its `.env` at the tunnel:

```bash
ssh -N -L 8888:localhost:8888 user@gateway-host          # keep running; or a ~/.ssh/config entry
printf 'AGENT_TOKEN=tok_...\nCOORDINATOR_URL=http://localhost:8888\n' > ~/.gemini/skills/shared-memory/.env
```

Docker, the databases, the models and `nvtop` stay on the host. The remote machine needs none of
them. The token is the identity: the graph knows which machine added which fact.

## 21. The MCP install: any MCP host, one connector

MCP is the second front door to the same gateway. Any MCP host can use the memory this way. You
can deploy the connector to any client machine, as with the CLI skill: install a copy where the
MCP host runs, and give it a token and a route to the gateway. We have tested LM Studio, a coding
agent (opencode, with a read-only role) and GitHub Copilot in VS Code (read-only, with both of its
configuration files) from start to end. They are examples, not limits.

The connector is in the [`mcp/`](mcp/) folder: the server, the system prompt and the configuration
template, with its own [`mcp/README.md`](mcp/README.md) that says what it offers, how to deploy it
and how it authenticates. A separate page walks through Copilot:
[`Documentation/vscode-copilot-mcp.md`](shared-memory/Documentation/vscode-copilot-mcp.md). It
covers the two configuration files with different keys, where the token goes in each one, and the
one trap that cost us the first run.

Coding agents that speak MCP (opencode is the one that runs here) use the same connector without
any `mcp.json`:

1. Register it as a local MCP server in the configuration of the agent.
2. Keep the token out of that configuration: set `VECTOR_SKILL_ENV` to a `.env` for this client
   only, which holds nothing but the `AGENT_TOKEN` of this agent.
3. Create that token without replacing existing tokens: `bootstrap_tokens.sh --add <name> --mcp
   --install-path <dir>/.env` (add `--role read` if the agent should only search). The file gets
   mode 600, and nobody sees the value.

This is the shape in OpenCode 1.18.x `opencode.jsonc`. Put the keys **directly** under `mcp`, not
under `mcp.servers`. `command` is one array. The key for environment variables is `environment`,
not `env`. Do not copy the `command`, `args` and `env` block from `mcp/mcp.json`, which is for
Cursor and Claude: OpenCode 1.18 drops it as "no MCP servers configured".

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "shared-memory": {
      "type": "local",
      "command": [
        "/usr/local/bin/uv",
        "run",
        "--no-project",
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

Give `uv` as a full path (find it with `command -v uv`). Point at the **separate copy** of the
connector, never at the `mcp/` folder of your checkout. A search can take tens of seconds, and the
default MCP time limit of OpenCode is 5 s. After you save the file, `opencode mcp list` must show
`shared-memory connected`.

Give the agent the search-first rules from
[`mcp/CONSTITUTION_SNIPPET_MCP.md`](mcp/CONSTITUTION_SNIPPET_MCP.md) in the instruction file that
it reads. That file is the MCP version of the constitution snippet of the CLI skill
(`mcp/system-prompt.md` carries the same rules for an LLM server that takes a system prompt). The
tool names that it teaches (`hybrid_search_and_rerank`, `graph_query`) are exactly the ones that
the server offers.

- `graph_query` (and the CLI `graph` and named `query` commands that send to `/memory/graph`) needs
  a `full` or `admin` token. A `read` token gets 403.
- `hybrid_search_and_rerank`, lineage and telemetry work with a `read` token.
- At save, `visibility` is `global`, `scope` or `private` (default `global`). With
  `visibility=scope`, you must give a `scope` that is not empty.

Register `mcp/vector-skill.py` in `mcp.json` with the coordinator address and the `lm_studio`
token in the `env` block. The token is not optional: without it, every call gets 401. Restart LM
Studio completely after any change of the token, because MCP servers read their environment once,
at start.

```json
"rag-orchestrator": {
  "command": "uv",
  "args": ["run", "--no-project", "/path/to/shared_mem/mcp/vector-skill.py"],
  "env": { "COORDINATOR_URL": "http://localhost:8888", "AGENT_TOKEN": "YOUR_LM_STUDIO_TOKEN" }
}
```

Do **not** register a direct database MCP server beside it, for either database. A raw Bolt or SQL
connection goes around the read permissions, the locks, the atomic writes and the duplicate check.
It can read every private record and write rows that search cannot see. `rag-orchestrator`
already covers search and writes through the authorized path. A database MCP server adds no new
capability, only an unguarded route to the same data. You can add web search as a second MCP server
(a Tavily
example ships in `mcp/mcp.json`).

## 22. Backups and restore

You must back up both databases. Postgres is the source of truth, but the graph holds state that
you cannot rebuild from it. One script captures both as one consistent set:

1. It pauses writes on the gateway. Writers get a polite refusal, the daemons pause, and the outbox
   drains. Reads continue, and the system resumes by itself whatever way the script ends.
2. It dumps Postgres and exports the graph.
3. It writes a manifest. The manifest marks a set as complete.

```bash
bash shared-memory/ops/backup.sh              # full quiesced backup
bash shared-memory/ops/backup.sh --verify     # integrity-check the latest set
bash shared-memory/ops/restore.sh             # ground-up restore (bring stores up empty first)
```

Run it on a schedule with cron or the shipped `systemd --user` timer. The admin token that it needs
can use only `/admin/*`: it can read the count of waiting outbox items at `GET /admin/outbox`, but
never memory records. The policy is yours: schedule, how long to keep sets, where to put them and
encryption. Set the retention and the destination in `.env`.

## 23. Testing

All tests use mocks, so they need no live database or gateway. Run them from the project root:

```bash
uv run --with pytest --with pytest-asyncio --with fastmcp \
       --with psycopg2-binary --with httpx --with neo4j \
       --with asyncpg --with aiohttp --with json-repair \
       pytest tests/ -v
```

Before a pull request, run that command with `--with numpy` added.

Every `uv run --with` in this README resolves unpinned dependencies fresh, which is fine when you
try things out. To get the exact versions that we develop and test against,
`requirements.lock` pins the whole runtime tree (with hashes, checked for known CVEs when we made
it): `uv venv && uv pip sync requirements.lock`. The minimum versions are in `requirements.txt`,
and the development extras in `requirements-dev.txt`.

**Live verification: `postflight.sh` proves on a running install what the mocked tests cannot**
([§3](#3-quick-start), step 9): that the gateway answers in the right shape, that the client and
gateway agree on the contract, that a new install has the same schema as the live database, and that
writing and reading work. It also measures a speed baseline. It also reports the result of the last
request
to the reasoning LLM; that check can warn but never fails the run. We run it on the Main
workstation and our other hosts at every release. After the v0.9.55–0.9.57 releases, which moved
the database images to PostgreSQL 17.11, pgvector 0.8.6 and Neo4j 5.26.30 and added the
axis-filter indexes, it passed on the three hosts of that time (2026-08-25), in re-baseline mode
on the two test hosts whose data already held live summaries. You export the token that it needs
in your own shell. It never goes through an agent.

---

# Part III — Under the hood

## 24. Where the mechanism lives

Engineers, read the code. Each topic below is documented where it is built:

- the outbox that keeps the two databases atomic, the save that you can safely repeat, the limits
  and checks of the dreaming cycle, and the exact telemetry contract: the scripts under
  `shared-memory/scripts/` (with `rerank_shim.py`, the optional path translator for a vLLM
  reranker);
- the schema: [`Documentation/schema.md`](shared-memory/Documentation/schema.md);
- the operations runbook: [`Documentation/server-setup.md`](shared-memory/Documentation/server-setup.md);
- the migrations and their checkers: `shared-memory/migrations/`;
- the client contract: [`SKILL.md`](shared-memory/SKILL.md);
- the rules that must always hold: `tests/`.

The [CHANGELOG](CHANGELOG.md) and the release history record how the system got here.

## 25. Honest state

- **External content stays as the agent saved it.** The gateway has no way to fetch content
  itself. The synthesis passes treat content as data. Before a model sees it, the insight builder
  disarms lines that look like protocol commands. The graph refuses labels and relationships
  outside its known set, and the entity check stops a record from creating vocabulary by itself.
  Search returns raw facts word for word, because Tier 1 is the record.
- **Consolidation is reproducible and keeps the content.** Thematic folds are deterministic: the
  same inputs give the same bytes, so the structure is faithful by design. An audit before v1.0.0
  took a sample of the live database. It checked that **insights** follow a frame that the machine
  owns (the code inserts the exact titles and Postgres IDs, so the model writes only one-sentence
  summaries and a closing principle), and that **thematic summaries** join the records that they
  were built from. In an insight, the code inserts the titles and IDs, and the model writes the
  one-sentence summary and the closing principle.
- **A save must pass the entity check.** A save that names an entity outside the registry is
  refused, with the exact steps to create it. Only an operator can create an entity. A new concept enters
  the graph only when a person says so, and a typing error never becomes a concept.
- **Authentication uses a bearer token and a person identity that the kernel proves.** An agent
  shows a token that the gateway knows by its digest. On the local socket, the gateway also reads
  the connecting person from the kernel (`SO_PEERCRED`) and writes it itself; the client cannot
  claim it. You can require it for writes. The gateway records each use of a credential in
  `~/.shared-memory/logs/credential-audit.jsonl` as it happens. When you enable
  `shared-memory-backup.timer`, a full backup of both databases runs each day at 03:30 local time.
- **Search finds a record from its own text.** We asked for records with a piece of their own
  text, on the live corpus. The record was in the first ten results 93% of the time from its first
  lines and 85% from its middle, and at rank one a little over half of the time. When search
  missed, the winner was a neighbour on the same subject in the same project, not a stranger.
  Every result of a project, domain or date filter matched the filter, no superseded record came
  back for its own text, and every result had a qualified reference. These were 1,200 results from
  120 queries, all through the reranker, half a second each.

## 26. Direction

Next: proof-of-possession authentication over the network. The history is in the
[CHANGELOG](CHANGELOG.md), not here.

## 27. References

- Vishakha Gupta, *AI Memory & Cognition: The Architect's Playbook* (ApertureData, 2026) — the three tests.
- The [ADR](https://adr.github.io/) tradition — the record this framework promotes and preserves.
- The Zettelkasten tradition — the index card as compression plus a way in.
- [*GraphRAG's Hidden Cost*](https://www.linkedin.com/pulse/graphrags-hidden-cost-youre-always-paying-question-when-motsenigos-w81pc/) — on model choice and graph quality.

## Connect

If this framework is useful to you, or you are building something in the same space — local AI memory, multi-agent architectures, or knowledge graph systems — I would be glad to connect.

I write about these projects and the ideas behind them on LinkedIn and X. Follow for articles, updates, and the reasoning behind architectural decisions that do not fit in a README.

- **LinkedIn:** [linkedin.com/in/xsmotsenigos](https://www.linkedin.com/in/xsmotsenigos/)
- **X:** [x.com/xsmotsenigos](https://x.com/xsmotsenigos/)

---

Copyright 2026 Xenofon S. Motsenigos. Licensed under the [Apache License, Version 2.0](LICENSE).
If you reuse or build on this work, attribution to the original author is appreciated.
