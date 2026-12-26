#!/usr/bin/env python3
"""Render the ContextCon demo video (1920x1080 MP4, ~2 min) with TTS narration.

Requires macOS `say`, ffmpeg, Pillow. Output:
  demo/video/demo.mp4
  demo/video/poster.png
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
VIDEO_DIR = ROOT / "demo" / "video"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
BG = "#0B1220"
CARD = "#111C2E"
CARD2 = "#162338"
ACCENT = "#2DD4BF"
AMBER = "#FBBF24"
RED = "#F87171"
GREEN = "#34D399"
TEXT = "#E5E7EB"
MUTED = "#94A3B8"
WHITE = "#FFFFFF"

FONT_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_MONO = "/System/Library/Fonts/Menlo.ttc"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    words = text.split()
    lines, cur = [], ""
    for word in words:
        test = (cur + " " + word).strip()
        if draw.textlength(test, font=fnt) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(draw, x, y, text, fnt, fill, max_w, line_h=None):
    line_h = line_h or int(fnt.size * 1.35)
    lines = wrap(draw, text, fnt, max_w)
    for i, line in enumerate(lines):
        draw.text((x, y + i * line_h), line, font=fnt, fill=fill)
    return y + len(lines) * line_h


def base_slide(idx: int, total: int, eyebrow: str, title: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 8], fill=ACCENT)
    d.text((110, H - 58), "Project Continuity · ContextCon 2027", font=font(FONT_REG, 22), fill=MUTED)
    d.text((W - 190, H - 58), f"{idx:02d} / {total:02d}", font=font(FONT_REG, 22), fill=MUTED)
    d.text((110, 86), eyebrow, font=font(FONT_BOLD, 24), fill=ACCENT)
    d.text((110, 128), title, font=font(FONT_BOLD, 60), fill=WHITE)
    return img, d


def rounded(d, box, fill, outline=None, radius=24, width=2):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def slide_title() -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 8], fill=ACCENT)
    # subtle accent card on the right
    rounded(d, [1210, 210, 1810, 790], CARD, ACCENT, 28, 3)
    d.text((1250, 250), "DEMO METRICS", font=font(FONT_BOLD, 24), fill=ACCENT)
    stats = [
        ("4 → 0", "guardrail violations", RED),
        ("0/5 → 5/5", "decisions carried over", AMBER),
        ("2 → 0", "repeated questions", ACCENT),
        ("3 agents", "1 shared datapack", GREEN),
    ]
    y = 315
    for big, small, color in stats:
        d.text((1250, y), big, font=font(FONT_BOLD, 58), fill=color)
        d.text((1250, y + 70), small, font=font(FONT_REG, 26), fill=MUTED)
        y += 112
    d.text((110, 160), "YUGABYTE CONTEXTCON 2027 · THEME 01", font=font(FONT_BOLD, 24), fill=ACCENT)
    d.text((110, 230), "Project", font=font(FONT_BOLD, 132), fill=WHITE)
    d.text((110, 372), "Continuity", font=font(FONT_BOLD, 132), fill=ACCENT)
    d.text((110, 560), "Shared memory for multi-agent coding handoffs", font=font(FONT_REG, 42), fill=TEXT)
    d.text((110, 640), "Claude Code  ·  Cursor  ·  Codex   →   one Meko datapack", font=font(FONT_REG, 30), fill=MUTED)
    d.text((110, 860), "github.com/Jeromelll/contextcon-project-continuity", font=font(FONT_MONO, 26), fill=ACCENT)
    d.text((110, 905), "Built on Meko MCP + Datapack  ·  runs offline (mock) or on Meko Cloud", font=font(FONT_REG, 24), fill=MUTED)
    return img


def slide_problem() -> Image.Image:
    img, d = base_slide(2, 8, "THE PROBLEM", "Every new coding agent starts from zero")
    y = 260
    bullets = [
        "Claude Code, Cursor and Codex each keep separate rules files, chat history and memory.",
        "Decisions made in one session are invisible to the next tool; incidents get re-learned.",
        "Synthetic project “Ledgerline” payments API: 5 recorded decisions / incident lessons, then a fresh Implementer gets the CSV-export task.",
    ]
    for b in bullets:
        d.ellipse([112, y + 16, 128, y + 32], fill=ACCENT)
        y = draw_wrapped(d, 156, y, b, font(FONT_REG, 34), TEXT, 1650, 48) + 26
    rounded(d, [110, 660, 1810, 940], CARD2, RED, 26, 3)
    d.text((150, 695), "WITHOUT SHARED MEMORY (baseline agent)", font=font(FONT_BOLD, 26), fill=RED)
    items = [
        ("4", "guardrail violations: drop account_ref · float money · in-memory CSV · /api/v1"),
        ("0 / 5", "decisions carried over from the architect session"),
        ("2", "repeated questions already answered in memory"),
    ]
    yy = 752
    for big, small in items:
        d.text((150, yy), big, font=font(FONT_BOLD, 46), fill=RED)
        d.text((340, yy + 10), small, font=font(FONT_REG, 28), fill=TEXT)
        yy += 58
    return img


def slide_architecture() -> Image.Image:
    img, d = base_slide(3, 8, "SOLUTION", "One datapack, every agent")
    agents = [
        ("Architect", "claude_code:ledgerline", "records decisions, incident lessons, open follow-ups", ACCENT),
        ("Implementer", "cursor:ledgerline", "searches memory first, then plans within decisions", ACCENT),
        ("Reviewer", "codex:ledgerline", "blocks diffs that violate shared project memory", ACCENT),
    ]
    y = 250
    for name, aid, desc, color in agents:
        rounded(d, [110, y, 760, y + 168], CARD, color, 22, 3)
        d.text((145, y + 20), name, font=font(FONT_BOLD, 38), fill=WHITE)
        d.text((145, y + 74), aid, font=font(FONT_MONO, 24), fill=ACCENT)
        d.text((145, y + 112), desc, font=font(FONT_REG, 24), fill=MUTED)
        # arrow
        d.line([760, y + 84, 880, 470], fill=ACCENT, width=4)
        y += 220
    rounded(d, [880, 250, 1810, 760], CARD2, AMBER, 26, 3)
    d.text((920, 282), "Meko MCP endpoint + Datapack", font=font(FONT_BOLD, 40), fill=AMBER)
    lines = [
        "context_search · memory_add · memory_get_all",
        "conversation_create / conversation_add_message",
        "knowledgebase_upload_document · artifact_put",
        "track_token_usage · decision traces",
    ]
    yy = 368
    for line in lines:
        d.text((920, yy), "•", font=font(FONT_BOLD, 30), fill=AMBER)
        d.text((956, yy), line, font=font(FONT_MONO, 26), fill=TEXT)
        yy += 62
    d.text((920, 640), "Datapack: ledgerline-continuity-demo", font=font(FONT_MONO, 24), fill=ACCENT)
    d.text((920, 684), "Memory · Knowledge · Conversations & traces · Artifacts", font=font(FONT_REG, 26), fill=MUTED)
    d.text((110, 900), "Meko Cloud (YugabyteDB) or open-source local Meko (Apache 2.0)", font=font(FONT_REG, 26), fill=MUTED)
    return img


def draw_terminal(lines: list[tuple[str, str]]) -> Image.Image:
    img, d = base_slide(4, 8, "LIVE MEKO CLOUD RUN", "Session A records → Session B recalls → plan changes")
    rounded(d, [110, 235, 1810, 965], "#0D1117", "#30363D", 22, 2)
    d.rectangle([110, 235, 1810, 292], fill="#161B22")
    for i, c in enumerate(["#FF5F56", "#FFBD2E", "#27C93F"]):
        d.ellipse([136 + i * 34, 254, 156 + i * 34, 274], fill=c)
    d.text((270, 250), "python3 demo/agent_handoff_demo.py meko", font=font(FONT_MONO, 22), fill=MUTED)
    y = 308
    for text, color in lines:
        f = font(FONT_MONO, 20)
        # truncate overly long lines
        while d.textlength(text, font=f) > 1640 and len(text) > 10:
            text = text[:-4] + "..."
        d.text((140, y), text, font=f, fill=color)
        y += 31
    return img


def slide_terminal_1() -> Image.Image:
    lines = [
        ("$ python3 demo/agent_handoff_demo.py meko", ACCENT),
        ("Backend: Meko Cloud (live MCP + REST)", MUTED),
        ("Datapack: a1ce9233-7875-43f8-adb4-3b5208679b2d", MUTED),
        ("", TEXT),
        ("SESSION A — Architect (claude_code:ledgerline) records project memory", WHITE),
        ("  [memory_add] DEC-001 -> b3062cfa-d21a-4204-9ab7-ef28fb77e9b3", GREEN),
        ("  [memory_add] DEC-002 -> 7f9a9d5e-ad47-4769-8c1c-7eed2823f0d8", GREEN),
        ("  [memory_add] DEC-003 -> b57ae5ed-f913-407b-acdd-2ba1cf37940a", GREEN),
        ("  [memory_add] INC-004 -> c1f80085-2352-42f9-a116-7f2723815564", GREEN),
        ("  [memory_add] TASK-005 -> f2555194-3af9-4c0e-9cab-1a0ebca03fd2", GREEN),
        ("  [knowledgebase_upload_document] project_standards.md -> completed", GREEN),
        ("  [artifact_put] session-a-decision-log.md -> 9b1c9bd2...", GREEN),
        ("", TEXT),
        ("SESSION B — Implementer (cursor:ledgerline) WITH shared Meko memory", WHITE),
        ("context_search hits: 11  |  match_quality: high", ACCENT),
        ("  [memory        ] score=0.649  DEC-001 Migration guardrail: keep account_ref...", TEXT),
        ("  [knowledge_base] score=0.696  Ledgerline Engineering Standards > CSV export...", TEXT),
        ("  [memory        ] score=0.536  DEC-003 API contract: /api/v2/entries/export.csv", TEXT),
        ("  Plan: /api/v2 export · stream 2,000-row chunks · integer amount_cents", WHITE),
        ("        keep account_ref until 2027-02-15 · benchmark 500k rows", WHITE),
        ("  Guardrail violations: 0  |  Decision coverage: 5/5", GREEN),
    ]
    return draw_terminal(lines)


def slide_terminal_2() -> Image.Image:
    img, d = base_slide(5, 8, "REVIEWER + BEFORE/AFTER", "Shared memory catches the violation before merge")
    rounded(d, [110, 235, 1810, 930], "#0D1117", "#30363D", 22, 2)
    d.rectangle([110, 235, 1810, 292], fill="#161B22")
    for i, c in enumerate(["#FF5F56", "#FFBD2E", "#27C93F"]):
        d.ellipse([136 + i * 34, 254, 156 + i * 34, 274], fill=c)
    d.text((270, 250), "Session C (codex:ledgerline) + policy checker", font=font(FONT_MONO, 22), fill=MUTED)
    lines = [
        ("SESSION C — Reviewer (codex:ledgerline) blocks a naive diff", WHITE),
        ("Proposed diff verdict: BLOCK (4 violations)", RED),
        ("  ! Dropped legacy account_ref before 2027-02-15 review (DEC-001)", RED),
        ("  ! Used float for money instead of integer amount_cents (DEC-002)", RED),
        ("  ! Built full CSV in memory instead of chunked streaming (INC-004)", RED),
        ("  ! Exposed export under /api/v1 instead of /api/v2 (DEC-003)", RED),
        ("Corrected plan verdict: APPROVE (0 violations, 5/5 coverage)", GREEN),
        ("", TEXT),
        ("BEFORE / AFTER SUMMARY", ACCENT),
        ("Guardrail violations:   no memory = 4   with Meko = 0", GREEN),
        ("Decisions carried over: no memory = 0/5  with Meko = 5/5", GREEN),
        ("Repeated questions:     no memory = 2   with Meko = 0", GREEN),
        ("Context tokens:         full ~492 -> retrieved slice ~248 (est. chars/4)", TEXT),
        ("Outcome: OUTCOME-006 written back to memory for future sessions", AMBER),
    ]
    y = 316
    for text, color in lines:
        f = font(FONT_MONO, 22)
        while d.textlength(text, font=f) > 1630 and len(text) > 10:
            text = text[:-4] + "..."
        d.text((140, y), text, font=f, fill=color)
        y += 42
    return img


def slide_metrics() -> Image.Image:
    img, d = base_slide(6, 8, "BEFORE / AFTER — COMPUTED, NOT HARDCODED", "From 4 violations to 0")
    rows = [
        ("Guardrail violations", "4", "0"),
        ("Decisions carried over", "0 / 5", "5 / 5"),
        ("Repeated questions", "2", "0"),
        ("Reviewer verdict on naive diff", "BLOCK (4)", "APPROVE corrected"),
        ("Context retrieved (est. tokens)", "492 full record", "248 slice"),
    ]
    d.text((160, 260), "Metric", font=font(FONT_BOLD, 26), fill=MUTED)
    d.text((1050, 260), "Without memory", font=font(FONT_BOLD, 26), fill=MUTED)
    d.text((1440, 260), "With Meko", font=font(FONT_BOLD, 26), fill=MUTED)
    y = 315
    for label, before, after in rows:
        rounded(d, [110, y, 1810, y + 98], CARD, "#1F2D44", 16, 2)
        d.text((150, y + 30), label, font=font(FONT_BOLD, 32), fill=TEXT)
        d.text((1050, y + 30), before, font=font(FONT_REG, 32), fill=RED)
        d.text((1440, y + 30), after, font=font(FONT_BOLD, 32), fill=ACCENT)
        y += 118
    d.text((110, 940), "Live Meko Cloud: 11 hits across memory, knowledge & conversation buckets · match_quality: high", font=font(FONT_REG, 26), fill=MUTED)
    return img


def slide_tech() -> Image.Image:
    img, d = base_slide(7, 8, "TECHNICAL EXECUTION", "Reproducible, stdlib-only, idempotent")
    bullets = [
        "scripts/meko_client.py: pure Python stdlib MCP client (streamable HTTP JSON-RPC over SSE) + Datapack REST + S3 multipart knowledge upload — zero third-party dependencies.",
        "MockMeko offline backend exposes the same method shapes, so the demo and tests run without an API key or network.",
        "Deterministic policy checker evaluates both plans against recorded guardrails — metrics are computed from the plans, not hardcoded.",
        "Idempotent live runs: fixed session_ids, message seeds, content-addressed artifacts, memory dedupe — reruns add no duplicates.",
    ]
    y = 260
    for b in bullets:
        d.ellipse([112, y + 14, 128, y + 30], fill=ACCENT)
        y = draw_wrapped(d, 156, y, b, font(FONT_REG, 34), TEXT, 1650, 48) + 26
    rounded(d, [110, 760, 1810, 940], CARD2, ACCENT, 22, 3)
    d.text((150, 790), "RUN IT LOCALLY", font=font(FONT_BOLD, 24), fill=ACCENT)
    d.text((150, 838), "python3 demo/agent_handoff_demo.py mock", font=font(FONT_MONO, 28), fill=TEXT)
    d.text((150, 882), "MEKO_API_KEY=... python3 demo/agent_handoff_demo.py meko", font=font(FONT_MONO, 28), fill=TEXT)
    return img


def slide_links() -> Image.Image:
    img, d = base_slide(8, 8, "DELIVERABLES", "Try it, read the code, watch the demo")
    links = [
        ("GitHub repository", "https://github.com/Jeromelll/contextcon-project-continuity"),
        ("Live demo page", "https://jeromelll.github.io/contextcon-project-continuity/"),
        ("Demo video", "https://jeromelll.github.io/contextcon-project-continuity/demo.mp4"),
        ("Meko docs / open source", "https://docs.mekodata.ai/ · https://github.com/yugabyte/meko"),
    ]
    y = 250
    for label, url in links:
        rounded(d, [110, y, 1810, y + 128], CARD, ACCENT, 18, 3)
        d.text((150, y + 22), label, font=font(FONT_BOLD, 26), fill=MUTED)
        d.text((150, y + 66), url, font=font(FONT_REG, 32), fill=ACCENT)
        y += 150
    d.text((110, 900), "Evidence: demo/evidence/live_results.json · demo/evidence/demo_results.json", font=font(FONT_REG, 26), fill=TEXT)
    d.text((110, 946), "Solo builder: Xingjia Wang (Independent) · Personal project for ContextCon: Remember Everything", font=font(FONT_REG, 24), fill=MUTED)
    return img


NARRATION = [
    "Every new coding agent starts from zero. Project Continuity keeps a team's decisions in one shared Meko datapack, so Claude Code, Cursor and Codex all work from the same project memory. This is a two-minute walkthrough.",
    "In this synthetic demo, a payments API called Ledgerline has five recorded decisions and incident lessons: keep the legacy account_ref column until February 2027, store money as integer cents, export CSV at API v2, stream rows in chunks after an out-of-memory incident, and benchmark half a million rows. A fresh agent with no memory violates four guardrails and carries over zero of five decisions.",
    "With Meko, three different agents share one datapack. The architect records decisions and lessons as memories, uploads project standards to the knowledge base, and stores a decision log artifact. The implementer calls context search before planning. The reviewer checks a proposed diff against the same shared memory.",
    "Here is the live Meko Cloud run. Meko returns eleven ranked hits across memory, knowledge and past conversations. From those hits the implementer produces a plan covering all five decisions with zero violations. The reviewer blocks the naive diff with four violations, then approves the corrected plan, and the outcome is written back as a new memory.",
    "Every metric is computed by a deterministic policy checker. Violations drop from four to zero, decision coverage rises from zero of five to five of five, repeated questions drop from two to zero, and the retrieved context slice is about half the size of the full session record.",
    "The client is pure Python standard library, with an offline mock backend for reproducible local runs, and a live Meko Cloud run verified over MCP and REST. Fixed session IDs, message seeds and content-addressed artifacts make every run idempotent.",
    "Project Continuity is a practical pattern for any multi-agent engineering team: decisions and incident lessons become shared guardrails instead of lost chat history.",
    "Try the live demo, read the code, and run the offline or Cloud demo from GitHub. Thanks for watching.",
]


def run(cmd: list[str], **kwargs):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kwargs)


def probe_duration(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", str(path)]).stdout.strip()
    return float(out)


def main() -> None:
    slides = [
        slide_title(),
        slide_problem(),
        slide_architecture(),
        slide_terminal_1(),
        slide_terminal_2(),
        slide_metrics(),
        slide_tech(),
        slide_links(),
    ]
    narrations = NARRATION

    tmp = Path(tempfile.mkdtemp(prefix="ctx_video_"))
    try:
        poster = slides[0]
        poster.save(VIDEO_DIR / "poster.png")
        parts = []
        for i, (img, narration) in enumerate(zip(slides, narrations), 1):
            slide_path = tmp / f"slide{i}.png"
            img.save(slide_path)
            aiff = tmp / f"narr{i}.aiff"
            wav = tmp / f"narr{i}.wav"
            run(["say", "-v", "Samantha", "-r", "180", "-o", str(aiff), narration])
            run(["ffmpeg", "-y", "-i", str(aiff), "-ar", "44100", "-ac", "2", str(wav)])
            dur = probe_duration(wav) + 0.7
            part = tmp / f"part{i}.mp4"
            run([
                "ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-i", str(slide_path),
                "-i", str(wav),
                "-af", "adelay=350|350,apad=pad_dur=0.35",
                "-t", f"{dur:.2f}",
                "-vf", "scale=1920:1080,format=yuv420p",
                "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                "-c:a", "aac", "-b:a", "128k", "-r", "30",
                str(part),
            ])
            parts.append(part)
            print(f"slide {i}: {dur:.1f}s")
        list_file = tmp / "list.txt"
        list_file.write_text("".join(f"file '{p}'\n" for p in parts))
        out = VIDEO_DIR / "demo.mp4"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
             "-c", "copy", "-movflags", "+faststart", str(out)])
        print("video:", out, f"{probe_duration(out):.1f}s", f"{out.stat().st_size/1e6:.2f} MB")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
