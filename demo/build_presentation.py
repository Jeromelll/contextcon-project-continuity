#!/usr/bin/env python3
"""Build the ContextCon project presentation (PDF + PPTX).

Outputs:
  presentation/Project_Continuity_ContextCon_2027.pdf
  presentation/Project_Continuity_ContextCon_2027.pptx
"""

from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import landscape
from reportlab.pdfgen import canvas

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "presentation"
OUT.mkdir(parents=True, exist_ok=True)
PDF_PATH = OUT / "Project_Continuity_ContextCon_2027.pdf"
PPTX_PATH = OUT / "Project_Continuity_ContextCon_2027.pptx"

BG = "#0B1220"
CARD = "#111C2E"
CARD2 = "#162338"
ACCENT = "#2DD4BF"
AMBER = "#FBBF24"
RED = "#F87171"
TEXT = "#E5E7EB"
MUTED = "#94A3B8"
WHITE = "#FFFFFF"

SLIDES = [
    {
        "kind": "title",
        "eyebrow": "YUGABYTE CONTEXTCON 2027 · THEME 01: ONE MEMORY, EVERY CODING AGENT",
        "title": "Project Continuity",
        "subtitle": "Shared memory for multi-agent coding handoffs",
        "body": [
            "One Meko datapack · three coding agents · zero repeated mistakes",
            "Built on Meko MCP + Datapack (YugabyteDB) · runs offline (mock) or on Meko Cloud",
        ],
        "footer": "Solo builder: Xingjia Wang (Independent) · github.com/Jeromelll/contextcon-project-continuity",
    },
    {
        "kind": "bullets",
        "eyebrow": "THE PROBLEM",
        "title": "Every new coding agent starts from zero",
        "bullets": [
            "Teams run Claude Code, Cursor and Codex side by side — each with its own rules files, chat history and memory.",
            "Decisions made in one session are invisible to the next tool; incidents get re-learned; guardrails get violated.",
            "Demo scenario (synthetic project “Ledgerline” payments API): Architect records 5 decisions/incident lessons, then Implementer gets the prompt “Implement CSV export and clean up the legacy account_ref column”.",
        ],
        "callout": "Without shared memory: 4 guardrail violations · 0/5 decisions carried over · 2 repeated questions",
    },
    {
        "kind": "diagram",
        "eyebrow": "SOLUTION",
        "title": "One datapack, every agent",
        "agents": [
            ("Architect", "claude_code:ledgerline", "records decisions, incident lessons, open follow-ups"),
            ("Implementer", "cursor:ledgerline", "searches memory first, then plans within recorded decisions"),
            ("Reviewer", "codex:ledgerline", "blocks diffs that violate shared project memory"),
        ],
        "center_title": "Meko MCP endpoint + Datapack",
        "center_lines": [
            "context_search · memory_add · memory_get_all",
            "conversation_create / conversation_add_message",
            "knowledgebase_upload_document · artifact_put",
            "track_token_usage · decision traces",
        ],
        "footer": "Datapack holds Memory · Knowledge (project_standards.md) · Conversations & traces · Artifacts — Meko Cloud (YugabyteDB) or Apache-2.0 local Meko",
    },
    {
        "kind": "bullets",
        "eyebrow": "HOW MEKO IS USED",
        "title": "All parts of the context layer, not just a vector store",
        "bullets": [
            "Datapack: isolated workspace “ledgerline-continuity-demo”; 3 distinct agent IDs read and write the same context.",
            "Memory: DEC-001 keep account_ref until 2027-02-15 · DEC-002 integer amount_cents · DEC-003 /api/v2 export contract · INC-004 OOM postmortem (chunked streaming) · TASK-005 benchmark follow-up · OUTCOME-006 written back after the handoff.",
            "Knowledge: project_standards.md uploaded via presigned S3 POST and returned by hybrid search alongside memories.",
            "Conversations + traces: reasoning, plan, metadata and idempotent seeds per session; token usage tracked per agent turn.",
            "Artifacts: decision log, handoff plan and review report stored content-addressed for the next agent.",
        ],
        "callout": "Every retrieval, memory write and decision is traceable to memory IDs and scores.",
    },
    {
        "kind": "metrics",
        "eyebrow": "BEFORE / AFTER — COMPUTED BY DETERMINISTIC POLICY CHECKER",
        "title": "From 4 violations to 0 — and 5/5 decisions carried over",
        "rows": [
            ("Guardrail violations", "4", "0", "good"),
            ("Decisions carried over", "0 / 5", "5 / 5", "good"),
            ("Repeated questions", "2", "0", "good"),
            ("Reviewer verdict on naive diff", "BLOCK (4)", "APPROVE corrected", "good"),
            ("Context retrieved (est. tokens)", "492 full record", "248 slice", "neutral"),
        ],
        "footnote": "Live Meko Cloud run: datapack a1ce9233-7875-43f8-adb4-3b5208679b2d · 11 hits across memory, knowledge and conversation buckets · match_quality: high",
    },
    {
        "kind": "bullets",
        "eyebrow": "TECHNICAL EXECUTION",
        "title": "Reproducible, stdlib-only, idempotent",
        "bullets": [
            "scripts/meko_client.py: pure Python stdlib MCP client (streamable HTTP JSON-RPC over SSE) + Datapack REST + S3 multipart knowledge upload — no third-party dependencies.",
            "MockMeko offline backend exposes the same method shapes, so tests and the demo run without an API key or network.",
            "Deterministic policy checker evaluates plans against recorded guardrails; the before/after numbers are computed from the plans, not hardcoded.",
            "Idempotent live runs: fixed session_ids, message seeds, content-addressed artifacts, memory dedupe — reruns do not duplicate data.",
            "Quickstart: python3 demo/agent_handoff_demo.py mock   |   MEKO_API_KEY=... python3 demo/agent_handoff_demo.py meko",
        ],
    },
    {
        "kind": "bullets",
        "eyebrow": "IMPACT & INNOVATION",
        "title": "Team memory that belongs to the project, not the tool",
        "bullets": [
            "Any multi-agent engineering team can keep architecture decisions, incident lessons and open follow-ups in one governed datapack shared by Claude Code, Cursor, Codex and custom agents.",
            "Reviewer agent turns project memory into automated PR guardrails; the same pattern generalises to support handoffs, audit trails and token efficiency.",
            "Fresh take: handoff quality is measured with explicit before/after metrics (violations, decision coverage, repeated questions, reviewer verdict) rather than a qualitative demo.",
            "Next: PR hook integration, promotion of verified memories to shared knowledge, real-LLM token measurements, and evaluation on real repo histories.",
        ],
        "callout": "Collective memory in action: one agent's learning becomes every agent's guardrail.",
    },
    {
        "kind": "links",
        "eyebrow": "DELIVERABLES",
        "title": "Try it, read the code, watch the 2-minute demo",
        "links": [
            ("GitHub repository", "https://github.com/Jeromelll/contextcon-project-continuity"),
            ("Live demo page", "https://jeromelll.github.io/contextcon-project-continuity/"),
            ("Demo video (2 min)", "https://jeromelll.github.io/contextcon-project-continuity/demo.mp4"),
            ("Meko docs / open source", "https://docs.mekodata.ai/ · https://github.com/yugabyte/meko"),
        ],
        "body": [
            "Evidence: demo/evidence/live_results.json (Meko Cloud run) and demo/evidence/demo_results.json (offline mock run).",
            "Solo builder: Xingjia Wang (Independent) · Personal project for ContextCon: Remember Everything.",
        ],
    },
]


# --------------------------------------------------------------------------- #
# PDF (ReportLab)
# --------------------------------------------------------------------------- #
def draw_pdf() -> None:
    page_w, page_h = 960, 540  # 13.333 x 7.5 in at 72dpi
    c = canvas.Canvas(str(PDF_PATH), pagesize=(page_w, page_h))

    def rounded(x, y, w, h, fill, radius=14, stroke=None):
        c.setFillColor(HexColor(fill))
        if stroke:
            c.setStrokeColor(HexColor(stroke))
            c.roundRect(x, y, w, h, radius, stroke=1, fill=1)
        else:
            c.roundRect(x, y, w, h, radius, stroke=0, fill=1)

    def text(x, y, s, size=14, color=TEXT, font="Helvetica", max_width=None):
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        if max_width:
            # simple greedy wrap by words
            words = s.split(" ")
            lines, cur = [], ""
            for word in words:
                test = (cur + " " + word).strip()
                if c.stringWidth(test, font, size) <= max_width:
                    cur = test
                else:
                    if cur:
                        lines.append(cur)
                    cur = word
            if cur:
                lines.append(cur)
            for i, line in enumerate(lines):
                c.drawString(x, y - i * (size * 1.35), line)
            return len(lines) * size * 1.35
        c.drawString(x, y, s)
        return size * 1.35

    for idx, slide in enumerate(SLIDES, 1):
        c.setFillColor(HexColor(BG))
        c.rect(0, 0, page_w, page_h, fill=1, stroke=0)
        # top accent bar
        c.setFillColor(HexColor(ACCENT))
        c.rect(0, page_h - 5, page_w, 5, fill=1, stroke=0)
        # page number
        text(page_w - 60, 22, f"{idx:02d} / {len(SLIDES):02d}", 10, MUTED)
        text(48, 26, "Project Continuity · ContextCon 2027", 10, MUTED)

        kind = slide["kind"]
        if kind == "title":
            text(64, 432, slide["eyebrow"], 11, ACCENT, "Helvetica-Bold")
            text(64, 350, slide["title"], 58, WHITE, "Helvetica-Bold")
            text(64, 305, slide["subtitle"], 26, ACCENT, "Helvetica")
            y = 240
            for line in slide["body"]:
                text(64, y, line, 15, TEXT, max_width=820)
                y -= 38
            text(64, 72, slide["footer"], 11, MUTED, max_width=830)
        elif kind == "bullets":
            text(56, 476, slide["eyebrow"], 11, ACCENT, "Helvetica-Bold")
            text(56, 430, slide["title"], 34, WHITE, "Helvetica-Bold")
            y = 372
            for b in slide["bullets"]:
                c.setFillColor(HexColor(ACCENT))
                c.circle(70, y + 5, 3.2, fill=1, stroke=0)
                used = text(88, y, b, 14.5, TEXT, max_width=812)
                y -= max(used, 24) + 16
            if slide.get("callout"):
                rounded(56, 46, 848, 48, CARD2, 10, ACCENT)
                text(74, 66, slide["callout"], 14, AMBER, "Helvetica-Bold", max_width=812)
        elif kind == "diagram":
            text(56, 476, slide["eyebrow"], 11, ACCENT, "Helvetica-Bold")
            text(56, 430, slide["title"], 34, WHITE, "Helvetica-Bold")
            # agents column left
            y = 354
            for name, agent_id, desc in slide["agents"]:
                rounded(56, y - 60, 330, 78, CARD, 12, ACCENT)
                text(72, y - 6, name, 17, WHITE, "Helvetica-Bold")
                text(72, y - 26, agent_id, 10.5, ACCENT, "Courier")
                text(72, y - 46, desc, 11, MUTED, max_width=300)
                y -= 96
            # center box
            rounded(420, 190, 484, 210, CARD2, 14, AMBER)
            text(440, 370, slide["center_title"], 20, AMBER, "Helvetica-Bold")
            yy = 334
            for line in slide["center_lines"]:
                text(440, yy, "• " + line, 12.5, TEXT, "Helvetica")
                yy -= 26
            # arrows
            c.setStrokeColor(HexColor(ACCENT))
            c.setLineWidth(2)
            for yy_arrow in (330, 240, 150):
                c.line(386, yy_arrow, 420, 260)
            text(56, 60, slide["footer"], 10.5, MUTED, max_width=848)
        elif kind == "metrics":
            text(56, 476, slide["eyebrow"], 11, ACCENT, "Helvetica-Bold")
            text(56, 430, slide["title"], 32, WHITE, "Helvetica-Bold")
            # table header
            y = 372
            text(80, y, "Metric", 12, MUTED, "Helvetica-Bold")
            text(470, y, "Without memory", 12, MUTED, "Helvetica-Bold")
            text(690, y, "With Meko", 12, MUTED, "Helvetica-Bold")
            y -= 14
            for label, before, after, kind_row in slide["rows"]:
                rounded(64, y - 30, 832, 42, CARD, 8)
                text(80, y - 4, label, 13.5, TEXT, "Helvetica-Bold")
                text(470, y - 4, before, 13.5, RED if kind_row == "good" else MUTED)
                text(690, y - 4, after, 13.5, ACCENT if kind_row == "good" else ACCENT, "Helvetica-Bold")
                y -= 50
            text(64, 74, slide["footnote"], 11, MUTED, max_width=830)
        elif kind == "links":
            text(56, 476, slide["eyebrow"], 11, ACCENT, "Helvetica-Bold")
            text(56, 430, slide["title"], 34, WHITE, "Helvetica-Bold")
            y = 382
            for label, url in slide["links"]:
                rounded(56, y - 24, 848, 54, CARD, 10, ACCENT)
                text(76, y + 2, label, 12, MUTED, "Helvetica-Bold")
                text(76, y - 17, url, 13, ACCENT, "Helvetica")
                y -= 66
            yy = 128
            for line in slide["body"]:
                text(64, yy, line, 12, TEXT, max_width=830)
                yy -= 24
        c.showPage()
    c.save()


# --------------------------------------------------------------------------- #
# PPTX (python-pptx)
# --------------------------------------------------------------------------- #
def rgb(hexstr):
    h = hexstr.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def add_box(slide, x, y, w, h, fill, line=None, radius=True):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(1.25)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def add_text(slide, x, y, w, h, text, size=14, color=TEXT, bold=False, font="Arial", align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = font
    run.font.color.rgb = rgb(color)
    return box


def draw_pptx() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    for idx, data in enumerate(SLIDES, 1):
        slide = prs.slides.add_slide(blank)
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(BG)
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.06))
        bar.fill.solid(); bar.fill.fore_color.rgb = rgb(ACCENT); bar.line.fill.background()

        add_text(slide, 0.7, 7.05, 6, 0.3, "Project Continuity · ContextCon 2027", 10, MUTED)
        add_text(slide, 12.0, 7.05, 0.8, 0.3, f"{idx:02d} / {len(SLIDES):02d}", 10, MUTED, align=PP_ALIGN.RIGHT)

        kind = data["kind"]
        if kind == "title":
            add_text(slide, 0.9, 4.1, 11.8, 0.4, data["eyebrow"], 11, ACCENT, True)
            add_text(slide, 0.9, 2.6, 11.8, 1.2, data["title"], 58, WHITE, True)
            add_text(slide, 0.9, 3.9, 11.8, 0.6, data["subtitle"], 26, ACCENT)
            yy = 4.8
            for line in data["body"]:
                add_text(slide, 0.9, yy, 11.6, 0.5, line, 15, TEXT)
                yy += 0.5
            add_text(slide, 0.9, 6.5, 11.6, 0.4, data["footer"], 11, MUTED)
        elif kind == "bullets":
            add_text(slide, 0.8, 0.55, 11.8, 0.4, data["eyebrow"], 11, ACCENT, True)
            add_text(slide, 0.8, 0.95, 11.8, 0.8, data["title"], 34, WHITE, True)
            yy = 2.0
            for b in data["bullets"]:
                add_text(slide, 1.0, yy, 11.5, 0.8, "•  " + b, 14.5, TEXT)
                yy += 0.95 if len(b) > 130 else 0.72
            if data.get("callout"):
                add_box(slide, 0.8, 6.15, 11.8, 0.62, CARD2, ACCENT)
                add_text(slide, 1.0, 6.3, 11.4, 0.4, data["callout"], 14, AMBER, True)
        elif kind == "diagram":
            add_text(slide, 0.8, 0.55, 11.8, 0.4, data["eyebrow"], 11, ACCENT, True)
            add_text(slide, 0.8, 0.95, 11.8, 0.8, data["title"], 34, WHITE, True)
            yy = 2.05
            for name, agent_id, desc in data["agents"]:
                add_box(slide, 0.8, yy, 4.6, 1.1, CARD, ACCENT)
                add_text(slide, 1.0, yy + 0.1, 4.2, 0.35, name, 17, WHITE, True)
                add_text(slide, 1.0, yy + 0.45, 4.2, 0.25, agent_id, 10.5, ACCENT, font="Courier New")
                add_text(slide, 1.0, yy + 0.72, 4.2, 0.3, desc, 10.5, MUTED)
                yy += 1.45
            add_box(slide, 6.0, 2.25, 6.6, 3.4, CARD2, AMBER)
            add_text(slide, 6.25, 2.45, 6.1, 0.5, data["center_title"], 20, AMBER, True)
            y2 = 3.1
            for line in data["center_lines"]:
                add_text(slide, 6.25, y2, 6.1, 0.4, "•  " + line, 12.5, TEXT)
                y2 += 0.52
            add_text(slide, 0.8, 6.75, 11.8, 0.5, data["footer"], 10.5, MUTED)
        elif kind == "metrics":
            add_text(slide, 0.8, 0.55, 11.8, 0.4, data["eyebrow"], 11, ACCENT, True)
            add_text(slide, 0.8, 0.95, 11.8, 0.8, data["title"], 32, WHITE, True)
            add_text(slide, 1.1, 2.0, 4.5, 0.3, "Metric", 12, MUTED, True)
            add_text(slide, 6.4, 2.0, 2.5, 0.3, "Without memory", 12, MUTED, True)
            add_text(slide, 9.4, 2.0, 2.8, 0.3, "With Meko", 12, MUTED, True)
            yy = 2.45
            for label, before, after, kind_row in data["rows"]:
                add_box(slide, 0.9, yy, 11.55, 0.62, CARD)
                add_text(slide, 1.1, yy + 0.15, 4.8, 0.35, label, 13.5, TEXT, True)
                add_text(slide, 6.4, yy + 0.15, 2.5, 0.35, before, 13.5, RED if kind_row == "good" else MUTED)
                add_text(slide, 9.4, yy + 0.15, 2.8, 0.35, after, 13.5, ACCENT, True)
                yy += 0.78
            add_text(slide, 0.9, 6.55, 11.6, 0.5, data["footnote"], 11, MUTED)
        elif kind == "links":
            add_text(slide, 0.8, 0.55, 11.8, 0.4, data["eyebrow"], 11, ACCENT, True)
            add_text(slide, 0.8, 0.95, 11.8, 0.8, data["title"], 34, WHITE, True)
            yy = 2.05
            for label, url in data["links"]:
                add_box(slide, 0.8, yy, 11.8, 0.85, CARD, ACCENT)
                add_text(slide, 1.05, yy + 0.12, 11.3, 0.3, label, 12.5, MUTED, True)
                add_text(slide, 1.05, yy + 0.42, 11.3, 0.35, url, 13.5, ACCENT)
                yy += 1.05
            yy2 = 6.35
            for line in data["body"]:
                add_text(slide, 0.9, yy2, 11.6, 0.35, line, 12, TEXT)
                yy2 += 0.35
    prs.save(str(PPTX_PATH))


if __name__ == "__main__":
    draw_pdf()
    draw_pptx()
    print("PDF:", PDF_PATH)
    print("PPTX:", PPTX_PATH)
