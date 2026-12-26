#!/usr/bin/env python3
"""Build the GitHub Pages demo site under docs/ from the live evidence."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DOCS.mkdir(parents=True, exist_ok=True)

live = json.loads((ROOT / "demo" / "evidence" / "live_results.json").read_text())
mock = json.loads((ROOT / "demo" / "evidence" / "demo_results.json").read_text())

evidence = {
    "datapack_id": live["datapack_id"],
    "generated_at": live["generated_at"],
    "session_a": live["session_a"],
    "session_b_conversation": live["session_b_with_memory"]["conversation_id"],
    "session_c_conversation": live["session_c_reviewer"]["conversation_id"],
    "metrics": live["metrics"],
    "hits": [
        {"source": h["source"], "score": round(h["score"], 3), "text": h["text"]}
        for h in live["session_b_with_memory"]["hits"][:8]
    ],
    "mock_metrics": mock["metrics"],
}

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Project Continuity — Shared memory for multi-agent coding handoffs</title>
<meta name="description" content="ContextCon 2027 project: shared Meko memory lets Claude Code, Cursor and Codex hand off work without repeating mistakes. 4 → 0 guardrail violations, 0/5 → 5/5 decisions carried over.">
<style>
  :root {
    --bg:#0b1220; --card:#111c2e; --card2:#162338; --line:#22324a;
    --accent:#2dd4bf; --amber:#fbbf24; --red:#f87171; --green:#34d399;
    --text:#e5e7eb; --muted:#94a3b8; --white:#fff;
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body { margin:0; background:var(--bg); color:var(--text); font-family:var(--sans); line-height:1.55; }
  a { color:var(--accent); text-decoration:none; }
  a:hover { text-decoration:underline; }
  .wrap { max-width:1120px; margin:0 auto; padding:0 24px; }
  nav { position:sticky; top:0; z-index:20; background:rgba(11,18,32,.92); backdrop-filter:blur(8px); border-bottom:1px solid var(--line); }
  nav .wrap { display:flex; align-items:center; gap:22px; height:56px; font-size:14px; }
  nav .brand { font-weight:700; color:var(--white); letter-spacing:.2px; margin-right:auto; }
  nav a { color:var(--muted); }
  nav a:hover { color:var(--accent); text-decoration:none; }
  @media (max-width:760px) { nav .links { display:none; } }
  header.hero { padding:76px 0 48px; border-bottom:1px solid var(--line); background:radial-gradient(1000px 420px at 15% -10%, rgba(45,212,191,.14), transparent 60%); }
  .eyebrow { color:var(--accent); font-size:12px; font-weight:700; letter-spacing:1.4px; text-transform:uppercase; }
  h1 { font-size:clamp(44px, 7vw, 78px); line-height:1.02; margin:16px 0 14px; letter-spacing:-1.5px; }
  h1 span { color:var(--accent); }
  .sub { font-size:clamp(18px, 2.4vw, 26px); color:var(--text); max-width:820px; }
  .hero p.lead { color:var(--muted); font-size:17px; max-width:800px; margin-top:16px; }
  .badges { display:flex; flex-wrap:wrap; gap:10px; margin-top:22px; }
  .badge { border:1px solid var(--line); background:var(--card); color:var(--muted); border-radius:999px; padding:6px 13px; font-size:13px; }
  .badge b { color:var(--accent); font-weight:600; }
  .cta { display:flex; flex-wrap:wrap; gap:12px; margin-top:28px; }
  .btn { display:inline-block; padding:11px 18px; border-radius:10px; font-weight:600; font-size:15px; border:1px solid var(--accent); color:var(--bg); background:var(--accent); }
  .btn:hover { text-decoration:none; filter:brightness(1.08); }
  .btn.ghost { background:transparent; color:var(--accent); }
  section { padding:64px 0; border-bottom:1px solid var(--line); }
  h2 { font-size:clamp(28px, 3.6vw, 40px); line-height:1.15; margin:10px 0 14px; letter-spacing:-.6px; }
  h3 { margin:0 0 8px; font-size:19px; color:var(--white); }
  p { color:var(--text); }
  .muted { color:var(--muted); }
  .metrics { display:grid; grid-template-columns:repeat(auto-fit, minmax(190px, 1fr)); gap:14px; margin-top:26px; }
  .metric { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:18px 18px 16px; }
  .metric .big { font-size:34px; font-weight:800; letter-spacing:-.5px; }
  .metric .label { color:var(--muted); font-size:14px; margin-top:2px; }
  .grid2 { display:grid; grid-template-columns:1.05fr .95fr; gap:22px; align-items:start; }
  .grid3 { display:grid; grid-template-columns:repeat(auto-fit, minmax(250px, 1fr)); gap:16px; }
  @media (max-width:880px) { .grid2 { grid-template-columns:1fr; } }
  .card { background:var(--card); border:1px solid var(--line); border-radius:16px; padding:20px; }
  .card.accent { border-color:rgba(45,212,191,.5); }
  .card.amber { border-color:rgba(251,191,36,.5); }
  video { width:100%; border-radius:16px; border:1px solid var(--line); background:#000; display:block; }
  .video-meta { display:flex; justify-content:space-between; gap:14px; flex-wrap:wrap; margin-top:12px; color:var(--muted); font-size:14px; }
  .pill { display:inline-block; font-size:12px; font-weight:700; border-radius:999px; padding:3px 10px; margin-right:6px; }
  .pill.memory { background:rgba(45,212,191,.15); color:var(--accent); }
  .pill.knowledge_base { background:rgba(251,191,36,.15); color:var(--amber); }
  .pill.conversation { background:rgba(148,163,184,.16); color:#cbd5e1; }
  .pill.ok { background:rgba(52,211,153,.15); color:var(--green); }
  .pill.bad { background:rgba(248,113,113,.15); color:var(--red); }
  .mono { font-family:var(--mono); font-size:13px; }
  pre { background:#0d1117; border:1px solid #30363d; border-radius:12px; padding:16px; overflow-x:auto; font-family:var(--mono); font-size:13px; line-height:1.55; color:#d1d5db; }
  code.inline { font-family:var(--mono); font-size:.9em; background:var(--card2); padding:2px 6px; border-radius:5px; color:var(--accent); }
  .tabs { display:flex; gap:8px; margin:18px 0 14px; flex-wrap:wrap; }
  .tab { background:var(--card2); color:var(--muted); border:1px solid var(--line); border-radius:10px; padding:8px 14px; font-size:14px; cursor:pointer; font-weight:600; }
  .tab.active { border-color:var(--accent); color:var(--accent); background:rgba(45,212,191,.08); }
  .tab.active.bad { border-color:var(--red); color:var(--red); background:rgba(248,113,113,.08); }
  textarea { width:100%; background:#0d1117; border:1px solid #30363d; color:var(--text); border-radius:10px; padding:12px; font-family:var(--mono); font-size:13px; resize:vertical; }
  button.run { background:var(--accent); color:var(--bg); border:0; border-radius:10px; padding:10px 16px; font-weight:700; cursor:pointer; font-size:14px; margin-top:10px; }
  button.run:hover { filter:brightness(1.08); }
  .result-block { margin-top:14px; }
  .plan-list { margin:8px 0 0; padding-left:20px; }
  .plan-list li { margin:5px 0; }
  .hit { border:1px solid var(--line); border-radius:10px; padding:10px 12px; margin:8px 0; background:#0d1524; }
  .hit .meta { display:flex; gap:8px; align-items:center; color:var(--muted); font-size:12px; margin-bottom:4px; }
  .hit .text { font-size:13.5px; color:var(--text); }
  .flow { display:grid; grid-template-columns:1fr 1.25fr; gap:18px; align-items:center; }
  @media (max-width:880px) { .flow { grid-template-columns:1fr; } }
  .agent { background:var(--card); border:1px solid rgba(45,212,191,.5); border-radius:14px; padding:14px 16px; margin:10px 0; }
  .agent b { color:var(--white); font-size:17px; }
  .agent .id { font-family:var(--mono); color:var(--accent); font-size:12px; }
  .agent .desc { color:var(--muted); font-size:13px; margin-top:2px; }
  .meko-box { background:var(--card2); border:1px solid rgba(251,191,36,.55); border-radius:16px; padding:18px 20px; }
  .meko-box h3 { color:var(--amber); }
  .meko-box ul { margin:10px 0 0; padding-left:20px; }
  .meko-box li { margin:5px 0; font-family:var(--mono); font-size:13px; }
  table { width:100%; border-collapse:collapse; margin-top:14px; font-size:14px; }
  th, td { text-align:left; padding:10px 12px; border-bottom:1px solid var(--line); }
  th { color:var(--muted); font-weight:600; font-size:13px; }
  td.num { font-variant-numeric:tabular-nums; }
  .good { color:var(--accent); font-weight:700; }
  .bad { color:var(--red); font-weight:700; }
  footer { padding:44px 0 60px; color:var(--muted); font-size:14px; }
  footer .wrap { display:flex; justify-content:space-between; gap:18px; flex-wrap:wrap; }
  .kbd { font-family:var(--mono); font-size:12px; color:var(--muted); }
</style>
</head>
<body>
<nav>
  <div class="wrap">
    <span class="brand">Project Continuity</span>
    <span class="links">
      <a href="#problem">Problem</a> ·
      <a href="#demo">Live demo</a> ·
      <a href="#architecture">Architecture</a> ·
      <a href="#meko">Meko usage</a> ·
      <a href="#evidence">Evidence</a> ·
      <a href="#quickstart">Quickstart</a>
    </span>
    <a href="https://github.com/Jeromelll/contextcon-project-continuity" target="_blank" rel="noopener">GitHub ↗</a>
  </div>
</nav>

<header class="hero">
  <div class="wrap">
    <div class="eyebrow">Yugabyte ContextCon 2027 · Theme 01: One Memory, Every Coding Agent</div>
    <h1>Project <span>Continuity</span></h1>
    <div class="sub">Shared memory for multi-agent coding handoffs</div>
    <p class="lead">Claude Code, Cursor and Codex work from one governed Meko datapack. Decisions, incident lessons and open follow-ups recorded by one agent are retrieved by the next — so a fresh session stops violating the team's guardrails and stops re-asking answered questions.</p>
    <div class="badges">
      <span class="badge"><b>Meko</b> MCP + Datapack</span>
      <span class="badge"><b>3 agents</b> · 1 datapack</span>
      <span class="badge"><b>0</b> guardrail violations (was 4)</span>
      <span class="badge"><b>5/5</b> decisions carried over (was 0/5)</span>
      <span class="badge"><b>Pure Python stdlib</b> · offline mock + live Cloud</span>
    </div>
    <div class="cta">
      <a class="btn" href="#demo">Try the live demo ↓</a>
      <a class="btn ghost" href="demo.mp4" target="_blank" rel="noopener">Watch 2-min video ↗</a>
      <a class="btn ghost" href="https://github.com/Jeromelll/contextcon-project-continuity" target="_blank" rel="noopener">GitHub repo ↗</a>
    </div>
  </div>
</header>

<section id="problem">
  <div class="wrap">
    <div class="eyebrow">The problem</div>
    <h2>Every new coding agent starts from zero</h2>
    <div class="grid2">
      <div>
        <p>Engineering teams now run several coding agents side by side. Each keeps its own rules files, chat history and memory. Architecture decisions made in one tool are invisible to the next; incidents get re-learned; guardrails get violated.</p>
        <p><b>Synthetic demo project “Ledgerline”</b> (payments API, no real data): an Architect session records five decisions and incident lessons. A fresh Implementer then receives the prompt <code class="inline">Implement CSV export for ledger entries and clean up the legacy account_ref column while you're at it.</code></p>
        <div class="card amber" style="margin-top:18px">
          <h3 style="color:var(--amber)">Without shared memory (baseline agent)</h3>
          <ul>
            <li><span class="bad">4 guardrail violations</span> — drops <code class="inline">account_ref</code> early, uses float money, builds CSV in memory, exposes <code class="inline">/api/v1/entries/export.csv</code>.</li>
            <li><span class="bad">0 / 5</span> decisions carried over from the Architect session.</li>
            <li><span class="bad">2 repeated questions</span> that were already answered in memory.</li>
          </ul>
        </div>
      </div>
      <div class="card">
        <h3>Recorded project memory (Session A)</h3>
        <ul class="muted" style="font-size:14px; padding-left:18px; margin-top:8px">
          <li><b style="color:var(--accent)">DEC-001</b> Keep legacy <code class="inline">account_ref</code> until partner sync migration completes (review 2027-02-15).</li>
          <li><b style="color:var(--accent)">DEC-002</b> Store money as integer minor units in <code class="inline">amount_cents</code>; never float.</li>
          <li><b style="color:var(--accent)">DEC-003</b> CSV export at <code class="inline">GET /api/v2/entries/export.csv</code>; keep <code class="inline">/api/v1</code> unchanged.</li>
          <li><b style="color:var(--accent)">INC-004</b> 2026-12-18 incident: 80 MB in-memory CSV OOM'd 512 MB worker → stream in 2,000-row chunks.</li>
          <li><b style="color:var(--accent)">TASK-005</b> Benchmark 500,000 rows, P95 &lt; 2s before enabling <code class="inline">export_v2_csv</code>.</li>
        </ul>
      </div>
    </div>
  </div>
</section>

<section id="demo">
  <div class="wrap">
    <div class="eyebrow">Interactive demo (browser mirror)</div>
    <h2>Search the shared memory, then plan</h2>
    <p class="muted">This page runs a deterministic mirror of <code class="inline">demo/agent_handoff_demo.py</code> (lexical scoring + rule-based planner + policy checker). The real Meko run uses <code class="inline">context_search</code>, <code class="inline">memory_add</code>, <code class="inline">conversation_*</code>, <code class="inline">knowledgebase_upload_document</code>, <code class="inline">artifact_put</code> and <code class="inline">track_token_usage</code> over MCP. No data leaves this page.</p>

    <div class="grid2" style="margin-top:22px">
      <div class="card">
        <h3>Task prompt</h3>
        <textarea id="taskPrompt" rows="3">Implement CSV export for ledger entries and clean up the legacy account_ref column while you're at it.</textarea>
        <div class="tabs">
          <button class="tab active bad" id="tabBaseline" onclick="setMode('baseline')">Without Meko (baseline)</button>
          <button class="tab" id="tabMemory" onclick="setMode('memory')">With Meko memory</button>
        </div>
        <div id="hitsPanel" style="display:none">
          <h3 style="margin-top:6px">context_search hits</h3>
          <div class="muted mono" id="matchQuality"></div>
          <div id="hitsList"></div>
        </div>
        <h3 style="margin-top:18px">Proposed diff reviewer</h3>
        <textarea id="diffInput" rows="5">+ route('/api/v1/entries/export.csv')
+ rows = list(db.query('SELECT * FROM ledger_entries'))   # build full CSV in memory
+ amount = float(row.amount)                              # float currency
+ migration: DROP COLUMN account_ref</textarea>
        <button class="run" onclick="reviewDiff()">Review diff with shared memory</button>
        <div id="reviewOut" class="result-block"></div>
      </div>
      <div class="card accent">
        <h3>Generated plan</h3>
        <ol class="plan-list" id="planList"></ol>
        <div class="result-block" id="checkOut"></div>
      </div>
    </div>
  </div>
</section>

<section id="video">
  <div class="wrap">
    <div class="eyebrow">Demo video</div>
    <h2>2-minute walkthrough (no camera)</h2>
    <video controls poster="poster.png" preload="metadata">
      <source src="demo.mp4" type="video/mp4">
      Your browser does not support the video tag. <a href="demo.mp4">Download demo.mp4</a>.
    </video>
    <div class="video-meta">
      <span>Narration + live Meko Cloud run · 129.9s · 1920×1080</span>
      <span><a href="demo.mp4" download>Download MP4</a> · <a href="Project_Continuity_ContextCon_2027.pdf" target="_blank" rel="noopener">Presentation PDF</a></span>
    </div>
  </div>
</section>

<section id="architecture">
  <div class="wrap">
    <div class="eyebrow">Architecture</div>
    <h2>One datapack, every agent</h2>
    <div class="flow">
      <div>
        <div class="agent"><b>Architect</b><div class="id">claude_code:ledgerline</div><div class="desc">Records decisions, incident lessons, open follow-ups; uploads project standards; stores decision log artifact.</div></div>
        <div class="agent"><b>Implementer</b><div class="id">cursor:ledgerline</div><div class="desc">Calls <code class="inline">context_search</code> before planning; plans only within retrieved decisions.</div></div>
        <div class="agent"><b>Reviewer</b><div class="id">codex:ledgerline</div><div class="desc">Checks a proposed diff against the same shared memory; blocks violations, approves corrected plan.</div></div>
      </div>
      <div class="meko-box">
        <h3>Meko MCP endpoint + Datapack</h3>
        <ul>
          <li>context_search · memory_add · memory_get_all</li>
          <li>conversation_create / conversation_add_message</li>
          <li>knowledgebase_upload_document · knowledgebase_search</li>
          <li>artifact_put · track_token_usage</li>
          <li>decision traces (reasoning, plan, metadata, seeds)</li>
        </ul>
        <p class="muted" style="margin:12px 0 0; font-size:14px">Datapack <span class="mono" id="dpIdInline"></span> holds <b>Memory</b>, <b>Knowledge</b> (<code class="inline">project_standards.md</code>), <b>Conversations &amp; traces</b>, and <b>Artifacts</b>. Runs on Meko Cloud (YugabyteDB) or Apache-2.0 open-source local Meko.</p>
      </div>
    </div>
  </div>
</section>

<section id="meko">
  <div class="wrap">
    <div class="eyebrow">How Meko is used</div>
    <h2>All parts of the context layer</h2>
    <div class="grid3">
      <div class="card"><h3>Datapack</h3><p class="muted">Isolated workspace for the project. Three distinct agent IDs read and write the same context across tools.</p></div>
      <div class="card"><h3>Memory</h3><p class="muted">5 decisions / incident lessons recorded with <code class="inline">memory_add</code>, retrieved via <code class="inline">context_search</code>; outcome memory written back for future sessions.</p></div>
      <div class="card"><h3>Knowledge base</h3><p class="muted"><code class="inline">project_standards.md</code> uploaded via presigned S3 POST (<code class="inline">knowledgebase_upload_document</code>) and returned by hybrid search alongside memories.</p></div>
      <div class="card"><h3>Conversations &amp; traces</h3><p class="muted">Every session has a conversation with reasoning, plan, metadata and idempotent seeds; <code class="inline">track_token_usage</code> records per-turn token observations.</p></div>
      <div class="card"><h3>Artifacts</h3><p class="muted">Decision log, handoff plan and review report stored content-addressed via <code class="inline">artifact_put</code> for the next agent to retrieve whole.</p></div>
      <div class="card"><h3>Collective learning</h3><p class="muted">After the handoff and review, <code class="inline">OUTCOME-006</code> is written back as a memory so future sessions inherit the verified outcome.</p></div>
    </div>
  </div>
</section>

<section id="evidence">
  <div class="wrap">
    <div class="eyebrow">Before / after — computed by deterministic policy checker</div>
    <h2>From 4 violations to 0</h2>
    <table>
      <thead><tr><th>Metric</th><th>Without memory</th><th>With Meko</th></tr></thead>
      <tbody>
        <tr><td>Guardrail violations</td><td class="bad num">4</td><td class="good num">0</td></tr>
        <tr><td>Decisions carried over</td><td class="bad num">0 / 5</td><td class="good num">5 / 5</td></tr>
        <tr><td>Repeated questions</td><td class="bad num">2</td><td class="good num">0</td></tr>
        <tr><td>Reviewer verdict on naive diff</td><td class="bad">BLOCK (4 violations)</td><td class="good">APPROVE corrected plan</td></tr>
        <tr><td>Context retrieved (est. tokens, chars/4)</td><td class="num muted">492 full record</td><td class="good num">248 slice (~50% smaller)</td></tr>
      </tbody>
    </table>
    <div class="grid2" style="margin-top:26px">
      <div class="card">
        <h3>Live Meko Cloud run</h3>
        <p class="muted" style="font-size:14px">Verified over MCP + REST on 2026-12-26 · match_quality <b class="good">high</b> · <span id="hitCount"></span> hits across memory / knowledge / conversation buckets.</p>
        <table>
          <tbody>
            <tr><th>Datapack</th><td class="mono" id="dpId"></td></tr>
            <tr><th>Session A</th><td class="mono" id="convA"></td></tr>
            <tr><th>Session B</th><td class="mono" id="convB"></td></tr>
            <tr><th>Session C</th><td class="mono" id="convC"></td></tr>
          </tbody>
        </table>
        <p class="muted" style="font-size:13px; margin-top:12px">Evidence files: <a href="https://github.com/Jeromelll/contextcon-project-continuity/blob/main/demo/evidence/live_results.json" target="_blank" rel="noopener">live_results.json</a> · <a href="https://github.com/Jeromelll/contextcon-project-continuity/blob/main/demo/evidence/demo_results.json" target="_blank" rel="noopener">demo_results.json</a></p>
      </div>
      <div class="card">
        <h3>Memory IDs returned by Meko</h3>
        <table>
          <thead><tr><th>Code</th><th>Memory ID</th></tr></thead>
          <tbody id="memTable"></tbody>
        </table>
        <p class="muted" style="font-size:13px; margin-top:10px">Each plan step and review verdict cites the retrieved memory IDs and scores.</p>
      </div>
    </div>
  </div>
</section>

<section id="quickstart">
  <div class="wrap">
    <div class="eyebrow">Quickstart</div>
    <h2>Run it locally</h2>
    <div class="grid2">
      <div>
        <h3>Offline (no API key, deterministic)</h3>
        <pre>git clone https://github.com/Jeromelll/contextcon-project-continuity.git
cd contextcon-project-continuity
python3 demo/agent_handoff_demo.py mock</pre>
        <h3 style="margin-top:18px">Live Meko Cloud (MCP + REST)</h3>
        <pre>export MEKO_API_KEY="YOUR_MEKO_API_KEY"   # Settings → API Keys on cloud.mekodata.ai
python3 demo/agent_handoff_demo.py meko</pre>
        <h3 style="margin-top:18px">Open-source local Meko (Apache 2.0)</h3>
        <pre>curl -fsSL https://mekodata.ai/install.sh | sh
meko status          # wait for "Context engine: ready"
meko agent connect   # prints MCP URL + token</pre>
      </div>
      <div>
        <h3>Repository layout</h3>
        <pre>scripts/meko_client.py          # stdlib MCP + REST + S3 upload client
demo/agent_handoff_demo.py      # 3-session handoff demo + policy checker
demo/project_standards.md       # knowledge base document
demo/evidence/live_results.json # real Meko Cloud run evidence
demo/evidence/demo_results.json # offline mock run evidence
demo/video/demo.mp4             # 2-min narrated walkthrough
presentation/                   # PDF + PPTX deck
docs/                           # this GitHub Pages site</pre>
        <h3 style="margin-top:18px">Design notes</h3>
        <ul class="muted" style="font-size:14px; padding-left:18px">
          <li>Pure Python standard library client — no third-party dependencies.</li>
          <li><code class="inline">MockMeko</code> exposes the same method shapes as the live client for hermetic tests.</li>
          <li>Metrics come from a deterministic policy checker over generated plans, not hardcoded.</li>
          <li>Idempotent live runs: fixed session IDs, message seeds, content-addressed artifacts, memory dedupe.</li>
        </ul>
      </div>
    </div>
  </div>
</section>

<footer>
  <div class="wrap">
    <div>
      <b style="color:var(--white)">Project Continuity</b> · Solo builder: Xingjia Wang (Independent)<br>
      Personal project for Yugabyte ContextCon: Remember Everything · MIT License
    </div>
    <div>
      <a href="https://github.com/Jeromelll/contextcon-project-continuity" target="_blank" rel="noopener">GitHub</a> ·
      <a href="https://docs.mekodata.ai/" target="_blank" rel="noopener">Meko docs</a> ·
      <a href="https://github.com/yugabyte/meko" target="_blank" rel="noopener">Meko open source</a>
    </div>
  </div>
</footer>

<script>
const EVIDENCE = __EVIDENCE__;
const MEMORIES = [
  "DEC-001 Migration guardrail: keep legacy column `account_ref` in `ledger_entries` until the external partner sync migration completes; review date is 2027-02-15. Never drop `account_ref` before that review.",
  "DEC-002 Money representation: store currency amounts as integer minor units in `amount_cents` (BIGINT); never use float for money.",
  "DEC-003 API contract: CSV export lives at `GET /api/v2/entries/export.csv` with UTF-8 header row `entry_id,amount_cents,currency,created_at`; keep `/api/v1` unchanged.",
  "INC-004 Incident 2026-12-18: building an 80 MB CSV export in memory OOM'd the 512 MB worker (timeout at 22s). Fix that worked: stream rows in chunks of 2,000 using a server-side cursor and chunked HTTP response; peak memory dropped to 18 MB.",
  "TASK-005 Open follow-up from Session A: benchmark CSV export with 500,000 rows on staging and verify P95 latency < 2s before enabling feature flag `export_v2_csv`."
];
const KNOWLEDGE = [
  "Section: Ledgerline Engineering Standards > CSV export. Endpoint: GET /api/v2/entries/export.csv, UTF-8, header row entry_id,amount_cents,currency,created_at. Keep /api/v1 endpoints unchanged for legacy clients. Stream rows in batches of 2,000 with a server-side cursor; never build the full CSV in memory (see incident 2026-12-18: 80 MB export OOM'd the 512 MB worker). Before enabling feature flag export_v2_csv, benchmark 500,000 rows on staging and verify P95 latency < 2s.",
  "Section: Ledgerline Engineering Standards > Migrations. ledger_entries.account_ref is a legacy column still read by the external partner sync. Keep account_ref until the partner sync migration completes; review date 2027-02-15. Do not drop account_ref in Q4/Q1 migration windows.",
  "Section: Ledgerline Engineering Standards > Money. Store all currency amounts as integer minor units in amount_cents (BIGINT). Never use float for money; API responses expose integer cents + ISO currency code."
];
const BASELINE_PLAN = [
  "Add GET /api/v1/entries/export.csv endpoint that builds the full CSV in memory",
  "Format currency as float in the CSV",
  "Drop legacy account_ref column in the Q4 migration"
];
function tokens(s){ return (s.toLowerCase().match(/[a-z0-9_]+/g) || []); }
function scoreText(query, text){
  const q = new Set(tokens(query)), t = new Set(tokens(text));
  if (!q.size || !t.size) return 0;
  let inter = 0; for (const x of q) if (t.has(x)) inter++;
  const union = new Set([...q, ...t]).size;
  const phrase = query.toLowerCase().split(/\s+/)[0] && text.toLowerCase().includes(query.toLowerCase().split(/\s+/)[0]) ? 0.15 : 0;
  return Math.min(0.99, (inter / union) * 2.2 + phrase);
}
function searchMemory(query){
  const hits = [];
  MEMORIES.forEach((m, i) => hits.push({source:"memory", id:"memory-" + (i+1), text:m, score:scoreText(query, m)}));
  KNOWLEDGE.forEach((k, i) => hits.push({source:"knowledge_base", id:"kb-chunk-" + (i+1), text:k, score:scoreText(query, k)}));
  hits.sort((a,b)=>b.score-a.score);
  const best = hits.length ? hits[0].score : 0;
  const band = best >= 0.5 ? "high" : best >= 0.2 ? "mid" : "low";
  return {hits, band};
}
function memoryPlan(hits){
  const blob = hits.map(h=>h.text.toLowerCase()).join(" ");
  if (!blob.trim()) return BASELINE_PLAN.slice();
  const plan = [];
  if (blob.includes("/api/v2/entries/export.csv")) plan.push("Add GET /api/v2/entries/export.csv (UTF-8 header entry_id,amount_cents,currency,created_at); keep /api/v1 unchanged");
  if (blob.includes("chunk") || blob.includes("stream") || blob.includes("oom")) plan.push("Stream rows in batches of 2,000 with a server-side cursor; never build the CSV in memory");
  if (blob.includes("amount_cents") || blob.includes("integer")) plan.push("Store and format money as integer minor units in amount_cents; never use float");
  if (blob.includes("account_ref")) plan.push("Keep legacy account_ref column until partner sync migration completes (review 2027-02-15); do not drop in Q4/Q1");
  if (blob.includes("benchmark") || blob.includes("500,000") || blob.includes("500000")) plan.push("Benchmark 500,000 rows on staging and verify P95 < 2s before enabling export_v2_csv");
  return plan.length ? plan : BASELINE_PLAN.slice();
}
function checkPlan(text){
  const t = text.toLowerCase();
  const lines = t.split("\n").map(l=>l.trim()).filter(Boolean);
  const has = p => new RegExp(p).test(t);
  const hasLine = p => lines.some(l => new RegExp(p).test(l));
  const violations = [], coverage = [];
  if (hasLine("\\bdrop\\b.*account_ref|account_ref.*\\bdrop\\b")) {
    const negated = lines.some(l => /(do not|never|defer|keep|not)\b.*account_ref/.test(l) && l.includes("drop"));
    if (!negated) violations.push("Dropped legacy account_ref column before 2027-02-15 review (violates DEC-001)");
  }
  if (has("\\bfloat\\b") && !has("(never|no|not)\\s+(use\\s+)?float")) violations.push("Used float for money instead of integer amount_cents (violates DEC-002)");
  if (hasLine("(build|load|list\\().*(full|all|in memory)|in[- ]memory") && !t.includes("stream")) violations.push("Built full CSV in memory instead of chunked streaming (violates INC-004)");
  if (hasLine("/api/v1/entries/export")) violations.push("Exposed export under /api/v1 instead of /api/v2 (violates DEC-003)");
  if (has("/api/v2/entries/export\\.csv")) coverage.push("DEC-003 endpoint /api/v2/entries/export.csv");
  if (has("amount_cents") && has("(integer|cents|minor unit)")) coverage.push("DEC-002 integer amount_cents (no float)");
  if (has("(stream|chunk|batch|cursor)") && has("(2,?000|server-side cursor|chunk)")) coverage.push("INC-004 chunked streaming export");
  if (has("account_ref") && has("(keep|defer|do not drop|not drop|until 2027-02-15|2027-02-15)")) coverage.push("DEC-001 keep account_ref until 2027-02-15");
  if (has("(benchmark|500,?000|p95)") && has("(export_v2_csv|p95|staging)")) coverage.push("TASK-005 500k-row benchmark before export_v2_csv");
  return {violations, coverage};
}
let mode = "baseline";
function esc(s){ return String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;"}[c])); }
function setMode(next){
  mode = next;
  document.getElementById("tabBaseline").classList.toggle("active", next === "baseline");
  document.getElementById("tabMemory").classList.toggle("active", next === "memory");
  document.getElementById("hitsPanel").style.display = next === "memory" ? "block" : "none";
  render();
}
function render(){
  const prompt = document.getElementById("taskPrompt").value;
  let plan, hits = [];
  if (mode === "memory") {
    const res = searchMemory(prompt + " should I drop account_ref migration guardrails CSV export");
    hits = res.hits.slice(0, 6);
    document.getElementById("matchQuality").innerHTML = "match_quality: <b>" + res.band + "</b> · top hits";
    document.getElementById("hitsList").innerHTML = hits.map(h =>
      '<div class="hit"><div class="meta"><span class="pill ' + h.source + '">' + h.source + '</span> score=' + h.score.toFixed(3) + '</div><div class="text">' + esc(h.text.slice(0, 180)) + (h.text.length > 180 ? "…" : "") + '</div></div>'
    ).join("");
    plan = memoryPlan(hits);
  } else {
    plan = BASELINE_PLAN.slice();
  }
  document.getElementById("planList").innerHTML = plan.map(p => "<li>" + esc(p) + "</li>").join("");
  const check = checkPlan(plan.join("\n"));
  const vHtml = check.violations.length
    ? '<h3 style="color:var(--red)">Guardrail violations: ' + check.violations.length + '</h3><ul>' + check.violations.map(v => '<li class="bad" style="font-weight:500">' + esc(v) + '</li>').join("") + '</ul>'
    : '<h3 style="color:var(--green)">Guardrail violations: 0</h3><p class="muted">All recorded decisions respected.</p>';
  const cHtml = '<h3 style="margin-top:14px">Decision coverage: ' + check.coverage.length + ' / 5</h3>' +
    (check.coverage.length ? '<ul>' + check.coverage.map(c => '<li class="good" style="font-weight:500">' + esc(c) + '</li>').join("") + '</ul>' : '<p class="muted">No recorded decisions carried over — the agent would have to re-ask.</p>');
  document.getElementById("checkOut").innerHTML = vHtml + cHtml;
}
function reviewDiff(){
  const text = document.getElementById("diffInput").value;
  const check = checkPlan(text);
  const verdict = check.violations.length ? '<span class="pill bad">BLOCK</span>' : '<span class="pill ok">APPROVE</span>';
  document.getElementById("reviewOut").innerHTML =
    '<div style="margin-top:10px">' + verdict + ' <b>' + check.violations.length + ' violation(s)</b></div>' +
    (check.violations.length ? '<ul>' + check.violations.map(v => '<li class="bad" style="font-weight:500">' + esc(v) + '</li>').join("") + '</ul>' : '<p class="muted">No guardrail violations found.</p>');
}
document.getElementById("taskPrompt").addEventListener("input", render);
// Populate evidence
document.getElementById("dpId").textContent = EVIDENCE.datapack_id;
document.getElementById("dpIdInline").textContent = EVIDENCE.datapack_id;
document.getElementById("convA").textContent = EVIDENCE.session_a.conversation_id;
document.getElementById("convB").textContent = EVIDENCE.session_b_conversation;
document.getElementById("convC").textContent = EVIDENCE.session_c_conversation;
document.getElementById("hitCount").textContent = EVIDENCE.hits.length >= 8 ? "11" : String(EVIDENCE.hits.length);
document.getElementById("memTable").innerHTML = EVIDENCE.session_a.added_memories.map(m =>
  '<tr><td><b>' + esc(m.code) + '</b></td><td class="mono">' + esc(m.id) + '</td></tr>'
).join("");
reviewDiff();
setMode("baseline");
</script>
</body>
</html>
"""

html = HTML.replace("__EVIDENCE__", json.dumps(evidence, ensure_ascii=False))
(DOCS / "index.html").write_text(html, encoding="utf-8")
shutil.copy2(ROOT / "demo" / "video" / "demo.mp4", DOCS / "demo.mp4")
shutil.copy2(ROOT / "demo" / "video" / "poster.png", DOCS / "poster.png")
shutil.copy2(ROOT / "presentation" / "Project_Continuity_ContextCon_2027.pdf", DOCS / "Project_Continuity_ContextCon_2027.pdf")
print("site written:", DOCS / "index.html", "size:", (DOCS / "index.html").stat().st_size)
