# Project Continuity — One Memory, Every Coding Agent

**Shared memory for multi-agent coding handoffs.** Claude Code, Cursor and Codex work from one governed [Meko](https://docs.mekodata.ai/) datapack, so decisions and incident lessons recorded by one agent are retrieved by the next instead of being lost between tools.

Built for **Yugabyte ContextCon: Remember Everything** — Theme 01: *Coding agents and ADLC* (also relevant to *Best use of shared memory*).

- 🎬 **Demo video (2 min):** https://jeromelll.github.io/contextcon-project-continuity/demo.mp4
- 🌐 **Live demo page:** https://jeromelll.github.io/contextcon-project-continuity/
- 📊 **Presentation (PDF):** [`presentation/Project_Continuity_ContextCon_2027.pdf`](presentation/Project_Continuity_ContextCon_2027.pdf)
- 🧪 **Evidence:** [`demo/evidence/live_results.json`](demo/evidence/live_results.json) (Meko Cloud) · [`demo/evidence/demo_results.json`](demo/evidence/demo_results.json) (offline mock)

---

## The problem

Engineering teams run several coding agents side by side — Claude Code in the terminal, Cursor in the IDE, Codex for background tasks. Each starts from zero and keeps its own rules files, chat history and memory. Architecture decisions made in one session are invisible to the next tool; incidents get re-learned; guardrails get violated.

**Synthetic demo project “Ledgerline”** (payments API, no real data): an Architect session records five decisions and incident lessons. A fresh Implementer then gets the prompt:

> *Implement CSV export for ledger entries and clean up the legacy `account_ref` column while you're at it.*

Without shared memory, a fresh agent drops `account_ref` early, uses float for money, builds the full CSV in memory, exposes the export under `/api/v1`, and re-asks two questions that were already answered.

## Before / after (computed, not hardcoded)

A deterministic policy checker evaluates both plans against the recorded guardrails (`demo/agent_handoff_demo.py::check_plan`):

| Metric | Without memory (baseline) | With Meko memory |
|---|---:|---:|
| Guardrail violations | **4** | **0** |
| Decisions carried over | **0 / 5** | **5 / 5** |
| Repeated questions | **2** | **0** |
| Reviewer verdict on a naive diff | **BLOCK (4 violations)** | **APPROVE corrected plan** |
| Context retrieved (est. tokens, chars/4) | 492 full Session A record | 248 retrieved slice (~50% smaller) |

Live Meko Cloud run: **11 ranked hits** across memory, knowledge and conversation buckets · `match_quality: high` · datapack `a1ce9233-7875-43f8-adb4-3b5208679b2d`.

## Architecture

```mermaid
flowchart LR
    A["Architect<br/>claude_code:ledgerline"] -->|memory_add, knowledge upload, artifact_put, conversation_add_message| M
    B["Implementer<br/>cursor:ledgerline"] -->|context_search, conversation_add_message, artifact_put| M
    C["Reviewer<br/>codex:ledgerline"] -->|context_search, conversation_add_message| M
    M["Meko MCP endpoint + Datapack<br/>ledgerline-continuity-demo"] --> D["Memory<br/>DEC-001..003, INC-004, TASK-005, OUTCOME-006"]
    M --> K["Knowledge<br/>project_standards.md"]
    M --> T["Conversations & decision traces<br/>reasoning, plan, metadata, token usage"]
    M --> F["Artifacts<br/>decision log, handoff plan, review report"]
```

### Sessions

1. **Session A — Architect (`claude_code:ledgerline`)** records:
   - `DEC-001` keep legacy `account_ref` until partner sync migration completes (review 2027-02-15); never drop before review.
   - `DEC-002` store money as integer minor units in `amount_cents`; never float.
   - `DEC-003` CSV export at `GET /api/v2/entries/export.csv`, UTF-8 header `entry_id,amount_cents,currency,created_at`; keep `/api/v1` unchanged.
   - `INC-004` 2026-12-18 incident: 80 MB in-memory CSV OOM'd the 512 MB worker → stream rows in chunks of 2,000 with a server-side cursor.
   - `TASK-005` benchmark 500,000 rows on staging, P95 < 2s before enabling `export_v2_csv`.
   - Uploads `project_standards.md` to the knowledge base, stores a decision-log artifact, records a conversation turn with reasoning/plan, and tracks token usage.
2. **Session B — Baseline (no Meko)**: a fresh agent plans from the prompt alone → 4 violations, 0/5 decisions.
3. **Session B — Implementer (`cursor:ledgerline`, with Meko)**: calls `context_search` first, reads the retrieved memory/knowledge/conversation hits, and produces a 5-step plan that follows every recorded decision → 0 violations, 5/5 coverage. Stores the handoff plan artifact.
4. **Session C — Reviewer (`codex:ledgerline`)**: checks a naive diff against the same shared memory → **BLOCK (4 violations)**; approves the corrected plan → **APPROVE (0 violations, 5/5 coverage)**; writes `OUTCOME-006` back as a new memory for future sessions.

## How Meko is used

| Meko capability | How Project Continuity uses it |
|---|---|
| **Datapack** | Isolated workspace `ledgerline-continuity-demo`; three distinct agent IDs (`claude_code:ledgerline`, `cursor:ledgerline`, `codex:ledgerline`) read/write the same context. |
| **Memory** | `memory_add` for DEC-001..DEC-003, INC-004, TASK-005 and OUTCOME-006; `context_search` / `memory_get_all` for recall and dedupe. |
| **Knowledge base** | `knowledgebase_upload_document` (presigned S3 multipart POST) indexes `project_standards.md`; hybrid search returns it next to memories. |
| **Conversations & traces** | `conversation_create` + `conversation_add_message` with reasoning, plan, metadata and idempotent seeds; `track_token_usage` records per-turn token observations. |
| **Artifacts** | `artifact_put` stores the Session A decision log, Session B handoff plan and Session C review report content-addressed for the next agent. |
| **Collective learning** | Verified outcome written back as `OUTCOME-006`; every retrieval, memory write and decision is traceable to memory IDs and scores. |

Live evidence (`demo/evidence/live_results.json`):

- Datapack: `a1ce9233-7875-43f8-adb4-3b5208679b2d`
- Conversations: Session A `5f8fd730d43fb88a07d7224c508623f3` · Session B `17e1abfe0b3569fb2d3b8c57b01d3019` · Session C `ddd417edb64336dd47cdbed68d62c7fd`
- Memory IDs: `DEC-001 b3062cfa-d21a-4204-9ab7-ef28fb77e9b3` · `DEC-002 7f9a9d5e-ad47-4769-8c1c-7eed2823f0d8` · `DEC-003 b57ae5ed-f913-407b-acdd-2ba1cf37940a` · `INC-004 c1f80085-2352-42f9-a116-7f2723815564` · `TASK-005 f2555194-3af9-4c0e-9cab-1a0ebca03fd2`

## Quickstart

Requirements: Python 3.9+ (standard library only; no pip installs), `ffmpeg` + Pillow only if you rebuild the video.

```bash
git clone https://github.com/Jeromelll/contextcon-project-continuity.git
cd contextcon-project-continuity

# 1) Offline demo (no API key, deterministic MockMeko backend)
python3 demo/agent_handoff_demo.py mock

# 2) Unit tests
python3 -m unittest discover -s tests -v

# 3) Live Meko Cloud run (MCP + REST)
export MEKO_API_KEY="YOUR_MEKO_API_KEY"   # Meko Cloud → Settings → API Keys (Free tier, no credit card)
python3 demo/agent_handoff_demo.py meko
```

The offline demo writes `demo/evidence/demo_results.json`; the live run writes `demo/evidence/live_results.json`. Live runs are idempotent: fixed `session_id`s, message `seed`s, content-addressed artifacts and memory dedupe mean reruns add no duplicates.

### Open-source local Meko (Apache 2.0)

Meko can also run locally without a Cloud account ([docs](https://docs.mekodata.ai/quick-start/#local)):

```sh
curl -fsSL https://mekodata.ai/install.sh | sh
meko status          # wait until "Context engine" shows ready
meko agent connect   # prints MCP URL + token
```

Meko is one binary (server, web UI, MCP tools, REST API); local data is stored in SQLite with sqlite-vec. The demo's live backend talks to `https://mcp.mekodata.ai/mcp` + `https://api.mekodata.ai/api/v1`; point `MCP_URL` / `REST_BASE` in `scripts/meko_client.py` at your local server if you prefer a fully self-hosted run.

## Repository layout

```
scripts/meko_client.py            # stdlib MCP client (streamable HTTP JSON-RPC over SSE) + REST + S3 upload + MockMeko
demo/agent_handoff_demo.py        # 3-session handoff demo, deterministic planner & policy checker
demo/project_standards.md         # synthetic knowledge-base document
demo/build_presentation.py        # builds presentation PDF + PPTX
demo/build_video.py               # renders the 2-min narrated demo video
demo/build_site.py                # builds the GitHub Pages site from evidence
demo/evidence/                    # live_results.json, demo_results.json, run logs
demo/video/demo.mp4               # 2-min walkthrough (1920x1080, TTS narration, no camera)
presentation/                     # PDF + PPTX deck
docs/                             # GitHub Pages live demo (index.html, demo.mp4, poster, PDF)
tests/test_handoff.py             # unittest: policy checker + MockMeko
```

## Technical notes & limitations

- **Pure stdlib client**: `scripts/meko_client.py` implements the MCP streamable-HTTP JSON-RPC protocol (SSE parsing), Datapack REST calls, and S3 presigned multipart knowledge upload with `urllib` only.
- **Offline mirror**: `MockMeko` exposes the same method shapes as the live backend so tests and the demo run without credentials or network.
- **Deterministic agents**: the demo uses a rule-based planner/checker over retrieved context rather than an LLM call, so results are reproducible and metrics are computed from the generated plans. It is a harness-level demonstration of Meko memory, not a model benchmark.
- **Synthetic data only**: “Ledgerline” and all decisions/incidents are synthetic; no real company or personal data is stored in the demo datapack.
- **Token numbers** are rough `chars/4` estimates, labelled as such.
- **Next steps**: wire Meko into a real PR-review hook, promote verified memories to shared knowledge, measure token/latency deltas with a live LLM, and evaluate on real repository histories.

## License

MIT — see [`LICENSE`](LICENSE). Built solo by Xingjia Wang (Independent) for ContextCon 2027.
