"""Build both a polished PowerPoint (.pptx) and interactive HTML slide deck
for TrialMatch Clinical using the real screenshots captured by record_demo.py.
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
SHOTS_DIR = ROOT / "docs" / "demo" / "screenshots"
OUT_PPTX = ROOT / "docs" / "TrialMatch_Clinical_Presentation.pptx"
OUT_HTML = ROOT / "docs" / "TrialMatch_Clinical_Presentation.html"

# Clinical palette matching the live UI
BLUE = RGBColor(0x00, 0x88, 0xCA)
BLUE_DARK = RGBColor(0x00, 0x6B, 0xA1)
BG_LIGHT = RGBColor(0xF5, 0xF8, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
TEXT_DARK = RGBColor(0x1E, 0x29, 0x3B)
TEXT_MUTED = RGBColor(0x5C, 0x6B, 0x73)
BORDER = RGBColor(0xE2, 0xE8, 0xF0)
AMBER = RGBColor(0xD9, 0x77, 0x06)
GREEN = RGBColor(0x16, 0xA3, 0x4A)

SLIDES: List[Dict[str, object]] = [
    {
        "kind": "title",
        "title": "TrialMatch Clinical",
        "subtitle": "Hybrid Neuro-Symbolic Clinical Trial Patient Shortlisting Engine",
        "meta": "Clean-Room Open-Source Portfolio Edition  |  Neo4j + Milvus RAG + Dual-Mode LLM  |  Zero Real PHI",
    },
    {
        "kind": "bullets",
        "tag": "THE PROBLEM",
        "title": "Why Clinical Trial Patient Screening Breaks Down",
        "bullets": [
            ("Unstructured Criteria Complexity", "Real protocols (e.g., NCT07158489) contain 50+ nested inclusion/exclusion clauses spanning staging, genetics, imaging, and temporal constraints."),
            ("Structured EHR Gaps", "SQL/Cypher queries return false zero-patient results whenever a lab, imaging finding, or ECOG score exists only inside clinical notes or PDFs."),
            ("Silent Data Conflicts", "Structured problem lists often lag behind recent discharge summaries or radiology reports — risking unsafe enrollments without reconciliation."),
            ("Privacy & Deployment Lock-In", "Healthcare institutions require strict sovereign/zero-egress options alongside cloud LLM flexibility."),
        ],
    },
    {
        "kind": "bullets",
        "tag": "ARCHITECTURE",
        "title": "5-Stage Hybrid Neuro-Symbolic Pipeline",
        "bullets": [
            ("Stage 1 · Protocol Ingestion", "Live ClinicalTrials.gov API v2 fetcher with local fallback cache for reproducible testing and offline demos."),
            ("Stage 2 · LLM Criteria Parser", "Extracts verbatim protocol text into strict Pydantic intermediate JSON with validation error-feedback retries."),
            ("Stage 3 · Deterministic Rule Classifier", "Zero-LLM schema router tagging BASE_PRESCREEN, STRUCTURED, and UNSTRUCTURED against a declarative Neo4j Schema Registry."),
            ("Stage 4 · Option-B Hybrid Execution", "Combined Cypher first; automatic fallback to Base Pre-Screening + Atomic Cypher + patient-scoped Milvus RAG escalation on error or 0 hits."),
            ("Stage 5 · Cross-Source Reconciliation", "Resolves every criterion to MATCH, NO_MATCH, INSUFFICIENT_DATA, or CONFLICT with full clinician-auditable evidence."),
        ],
    },
    {
        "kind": "image",
        "tag": "STAGE 1 · LANDING",
        "title": "Clinical Trials Directory & Complex Benchmark",
        "image": "01_trials_directory.png",
        "points": [
            "Showcases real recruiting Phase 2 study NCT07158489 (56 parsed statements, Swiss Cancer Institute) at the top alongside T2DM, NSCLC, and COVID-19 benchmarks.",
            "Clean role-based header with instant Doctor / Admin workspace switching and custom NCT ID loading from ClinicalTrials.gov.",
        ],
    },
    {
        "kind": "image",
        "tag": "LIVE STREAMING",
        "title": "Real-Time SSE Statement Breakdown Overlay",
        "image": "02_streaming_interpret_overlay.png",
        "points": [
            "Live Server-Sent Events (GET /api/trials/{nct_id}/interpret/stream) stream each parsed statement as it is extracted and classified.",
            "Role-aware labels keep Doctor View free of technical jargon while giving Engineers real-time routing visibility.",
        ],
    },
    {
        "kind": "image",
        "tag": "DOCTOR VIEW · INTERPRETATION",
        "title": "3-Layer Transparency & Editable Clinical Rules",
        "image": "03_doctor_trial_interpretation.png",
        "points": [
            "Every statement displays: (1) Verbatim ClinicalTrials.gov quote, (2) Plain-language interpretation, and (3) Structured editable rule.",
            "Clinicians can refine thresholds, ICD-10/CPT/GPI/LOINC codes, timeframes, and manual source mappings with one-click Reset.",
        ],
    },
    {
        "kind": "image",
        "tag": "DOCTOR VIEW · COHORT",
        "title": "NSCLC Cohort Screening & % Criteria Met",
        "image": "05_doctor_nsclc_cohort.png",
        "points": [
            "Pre-screened shortlist evaluated against live Dockerized Neo4j 5.18 and Milvus Standalone 2.4.15.",
            "PT-2003 (Isabella Rossi) is accurately flagged EXCLUDED after brain metastases were identified in her MRI radiology report.",
        ],
    },
    {
        "kind": "image",
        "tag": "DOCTOR VIEW · AUDITABILITY",
        "title": "Criterion-to-Source Auto-Scroll & Inline PDF Viewer",
        "image": "07_inline_pdf_viewer.png",
        "points": [
            "Clicking any criterion smoothly scrolls directly to the exact highlighted source statement with a visual focus ring.",
            "Native HTML5 <canvas> PDF renderer (pdfjs-dist) via JSON base64 endpoint opens synthetic clinical PDFs inline with zero download manager hijack.",
        ],
    },
    {
        "kind": "image",
        "tag": "ENRICHED EHR PROFILE",
        "title": "FHIR-Aligned Patient Medical Record Summary",
        "image": "08_doctor_enriched_ehr_profile.png",
        "points": [
            "24 synthetic patients enriched across Demographics/MRN, Allergies (NKDA/severity), Vitals & ECG, Labs (reference ranges + flags), Medications (route/frequency), Social/Family History, and CVX Immunizations.",
            "All 29 clinical PDFs and 73 Neo4j nodes / 225 relationships are deterministically seeded and reproducible.",
        ],
    },
    {
        "kind": "image",
        "tag": "CONFLICT DETECTION",
        "title": "Cross-Source Discrepancy Highlighting (NCT05123456)",
        "image": "10_doctor_conflict_callout.png",
        "points": [
            "PT-1005 (Hannah Brooks): Neo4j structured lab reports HbA1c 8.2%, while a newer clinical lab report documents HbA1c 11.4%.",
            "High-visibility amber CONFLICT callout surfaces exact discrepancies so physicians adjudicate before enrollment.",
        ],
    },
    {
        "kind": "image",
        "tag": "ADMIN VIEW · PIPELINE",
        "title": "Pipeline Transparency Bar & Option-B Fallback",
        "image": "11_admin_pipeline_overview.png",
        "points": [
            "Tracks Combined Cypher vs. Fallback Pre-Screen execution paths, counts of BASE_PRESCREEN / STRUCTURED / UNSTRUCTURED / ESCALATED criteria, and shortlisted cohort.",
            "Zero-result or error conditions automatically escalate individual criteria to patient-scoped Milvus RAG instead of dropping valid patients.",
        ],
    },
    {
        "kind": "image",
        "tag": "ADMIN VIEW · DEBUGGING",
        "title": "JSON, Schema Router, Cypher & NLP Inspector",
        "image": "12_admin_criteria_routing.png",
        "points": [
            "Inspect exact intermediate JSON, deterministic Neo4j Schema Registry rationale, compiled parameterized Cypher, and programmatic JSON->NLP fallback text.",
            "Supports live per-statement overrides and immediate effective JSON diffing.",
        ],
    },
    {
        "kind": "image",
        "tag": "ADMIN VIEW · INFRA & SOVEREIGNTY",
        "title": "Docker Infrastructure & Sovereign Zero-Egress Guard",
        "image": "14_admin_deployment_stack.png",
        "points": [
            "Turnkey docker-compose.yml runs Neo4j 5.18 (APOC) and Milvus Standalone 2.4.15 (embedded etcd + local storage, HNSW COSINE + patient_id scalar index).",
            "DEPLOYMENT_MODE=sovereign enforces a hard runtime guard blocking outbound cloud calls (AWS Bedrock / Cohere) so zero PHI leaves local infrastructure.",
        ],
    },
    {
        "kind": "image",
        "tag": "ADMIN VIEW · EVALS",
        "title": "Evaluation Metrics, Audit Logs & Next Steps",
        "image": "15_admin_evals_logs.png",
        "points": [
            "Unit test suite: 15/15 passing (classifier, Cypher builder, NLP serializer, sovereign guard, Option-B fallback, patient-scoped RAG isolation, conflict detection).",
            "Docker end-to-end integration test: PASSING against live Neo4j + Milvus.",
        ],
    },
]


def _clean_card(slide, x, y, w, h, fill=WHITE, border=BORDER, radius: float = 0.025):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    card.adjustments[0] = radius
    card.fill.solid()
    card.fill.fore_color.rgb = fill
    card.line.color.rgb = border
    card.line.width = Pt(1)
    card.shadow.inherit = False
    return card


def _add_header_bar(slide, tag: str, title: str, slide_num: int, total: int) -> None:
    # Subtle top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()

    # Tag
    tb_tag = slide.shapes.add_textbox(Inches(0.65), Inches(0.35), Inches(8), Inches(0.3))
    tf_tag = tb_tag.text_frame
    tf_tag.word_wrap = True
    p = tf_tag.paragraphs[0]
    p.text = tag
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = BLUE_DARK

    # Title
    tb_title = slide.shapes.add_textbox(Inches(0.65), Inches(0.62), Inches(11.5), Inches(0.6))
    tf_title = tb_title.text_frame
    tf_title.word_wrap = True
    pt = tf_title.paragraphs[0]
    pt.text = title
    pt.font.size = Pt(24)
    pt.font.bold = True
    pt.font.color.rgb = TEXT_DARK

    # Slide number footer
    tb_foot = slide.shapes.add_textbox(Inches(0.65), Inches(7.05), Inches(12.0), Inches(0.3))
    p_f = tb_foot.text_frame.paragraphs[0]
    p_f.text = f"TrialMatch Clinical  ·  Clean-Room Open-Source Demo    |    {slide_num} / {total}"
    p_f.font.size = Pt(9.5)
    p_f.font.color.rgb = TEXT_MUTED
    p_f.alignment = PP_ALIGN.RIGHT


def build_pptx() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total = len(SLIDES)

    for idx, s in enumerate(SLIDES, start=1):
        slide = prs.slides.add_slide(blank)
        bg = slide.background
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_LIGHT if s["kind"] != "title" else WHITE

        if s["kind"] == "title":
            # Left clinical blue accent column
            accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.35), Inches(7.5))
            accent.fill.solid()
            accent.fill.fore_color.rgb = BLUE
            accent.line.fill.background()

            # Pill badge
            pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.1), Inches(1.8), Inches(3.2), Inches(0.42))
            pill.fill.solid()
            pill.fill.fore_color.rgb = RGBColor(0xE0, 0xF2, 0xFE)
            pill.line.color.rgb = RGBColor(0xBA, 0xE6, 0xFD)
            tfp = pill.text_frame
            pp = tfp.paragraphs[0]
            pp.text = "OPEN-SOURCE DEMO  ·  v1.2.0"
            pp.font.size = Pt(11)
            pp.font.bold = True
            pp.font.color.rgb = BLUE_DARK
            pp.alignment = PP_ALIGN.CENTER

            tb = slide.shapes.add_textbox(Inches(1.1), Inches(2.45), Inches(10.8), Inches(1.2))
            p = tb.text_frame.paragraphs[0]
            p.text = str(s["title"])
            p.font.size = Pt(48)
            p.font.bold = True
            p.font.color.rgb = TEXT_DARK

            tb2 = slide.shapes.add_textbox(Inches(1.1), Inches(3.55), Inches(10.4), Inches(0.9))
            tf2 = tb2.text_frame
            tf2.word_wrap = True
            p2 = tf2.paragraphs[0]
            p2.text = str(s["subtitle"])
            p2.font.size = Pt(22)
            p2.font.color.rgb = BLUE_DARK

            tb3 = slide.shapes.add_textbox(Inches(1.1), Inches(4.55), Inches(10.4), Inches(0.5))
            p3 = tb3.text_frame.paragraphs[0]
            p3.text = str(s["meta"])
            p3.font.size = Pt(12.5)
            p3.font.color.rgb = TEXT_MUTED

            # Bottom quick stats strip
            stats = [
                ("56", "Real ClinicalTrials.gov\nCriteria (NCT07158489)"),
                ("24", "Enriched Synthetic\nFHIR Patient Profiles"),
                ("29", "Text-Based Clinical\nPDF Reports"),
                ("15 + 1", "Unit & Docker E2E\nTests Passing"),
            ]
            for i, (num, label) in enumerate(stats):
                x = Inches(1.1 + i * 2.8)
                card = _clean_card(slide, x, Inches(5.35), Inches(2.55), Inches(1.2), fill=BG_LIGHT, border=BORDER, radius=0.06)
                tf = card.text_frame
                tf.word_wrap = True
                pn = tf.paragraphs[0]
                pn.text = num
                pn.font.size = Pt(24)
                pn.font.bold = True
                pn.font.color.rgb = BLUE
                pl = tf.add_paragraph()
                pl.text = label
                pl.font.size = Pt(10.5)
                pl.font.color.rgb = TEXT_MUTED

        elif s["kind"] == "bullets":
            _add_header_bar(slide, str(s["tag"]), str(s["title"]), idx, total)
            bullets: List[Tuple[str, str]] = s["bullets"]  # type: ignore[assignment]
            y = 1.55
            for head, body in bullets:
                card = _clean_card(slide, Inches(0.65), Inches(y), Inches(12.0), Inches(0.95), fill=WHITE, border=BORDER, radius=0.04)
                tf = card.text_frame
                tf.word_wrap = True
                tf.margin_left = Inches(0.25)
                tf.margin_top = Inches(0.14)
                p_h = tf.paragraphs[0]
                p_h.text = head
                p_h.font.size = Pt(14.5)
                p_h.font.bold = True
                p_h.font.color.rgb = BLUE_DARK
                p_b = tf.add_paragraph()
                p_b.text = body
                p_b.font.size = Pt(12)
                p_b.font.color.rgb = TEXT_DARK
                y += 1.08

        elif s["kind"] == "image":
            _add_header_bar(slide, str(s["tag"]), str(s["title"]), idx, total)
            img_path = SHOTS_DIR / str(s["image"])
            box_x, box_y, box_w, box_h = 0.65, 1.38, 8.95, 5.20
            _clean_card(slide, Inches(box_x), Inches(box_y), Inches(box_w), Inches(box_h), fill=WHITE, border=BORDER, radius=0.02)
            if img_path.exists():
                from PIL import Image

                with Image.open(img_path) as im:
                    iw, ih = im.size
                pad = 0.16
                avail_w = box_w - pad * 2
                avail_h = box_h - pad * 2
                scale = min(avail_w / iw, avail_h / ih)
                pic_w = iw * scale
                pic_h = ih * scale
                pic_x = box_x + (box_w - pic_w) / 2
                pic_y = box_y + (box_h - pic_h) / 2
                slide.shapes.add_picture(str(img_path), Inches(pic_x), Inches(pic_y), width=Inches(pic_w), height=Inches(pic_h))

            # Right caption panel (top-aligned, crisp subtle radius)
            panel = _clean_card(slide, Inches(9.8), Inches(1.38), Inches(2.88), Inches(5.20), fill=WHITE, border=BORDER, radius=0.03)
            tf = panel.text_frame
            tf.vertical_anchor = MSO_ANCHOR.TOP
            tf.word_wrap = True
            tf.margin_left = Inches(0.24)
            tf.margin_right = Inches(0.20)
            tf.margin_top = Inches(0.28)
            ph = tf.paragraphs[0]
            ph.text = "Key Takeaways"
            ph.font.size = Pt(13.5)
            ph.font.bold = True
            ph.font.color.rgb = BLUE_DARK
            for pt_text in s["points"]:  # type: ignore[union-attr]
                p = tf.add_paragraph()
                p.text = f"• {pt_text}"
                p.font.size = Pt(11.5)
                p.font.color.rgb = TEXT_DARK
                p.space_before = Pt(12)

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    target = OUT_PPTX
    try:
        prs.save(str(target))
    except PermissionError:
        target = OUT_PPTX.with_name(OUT_PPTX.stem + "_fixed.pptx")
        prs.save(str(target))
        print(f"NOTE: Original file was open/locked; saved fixed deck to {target}")
    print(f"Saved PowerPoint deck: {target} ({len(SLIDES)} slides)")


def build_html() -> None:
    slides_html = []
    for i, s in enumerate(SLIDES):
        if s["kind"] == "title":
            slides_html.append(f"""
            <section class="slide title-slide {'active' if i == 0 else ''}">
              <div class="badge">OPEN-SOURCE DEMO · v1.2.0</div>
              <h1>{s['title']}</h1>
              <h2>{s['subtitle']}</h2>
              <p class="meta">{s['meta']}</p>
              <div class="stats">
                <div class="stat"><strong>56</strong><span>Real ClinicalTrials.gov Criteria (NCT07158489)</span></div>
                <div class="stat"><strong>24</strong><span>Enriched Synthetic FHIR Patient Profiles</span></div>
                <div class="stat"><strong>29</strong><span>Text-Based Clinical PDF Reports</span></div>
                <div class="stat"><strong>15 + 1</strong><span>Unit &amp; Docker E2E Tests Passing</span></div>
              </div>
            </section>""")
        elif s["kind"] == "bullets":
            items = "".join(
                f'<div class="bcard"><h3>{h}</h3><p>{b}</p></div>'
                for h, b in s["bullets"]  # type: ignore[union-attr]
            )
            slides_html.append(f"""
            <section class="slide">
              <div class="tag">{s['tag']}</div>
              <h2 class="stitle">{s['title']}</h2>
              <div class="blist">{items}</div>
            </section>""")
        else:
            img_path = SHOTS_DIR / str(s["image"])
            if img_path.exists():
                b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
                img_tag = f'<img src="data:image/png;base64,{b64}" alt="{s["title"]}" />'
            else:
                img_tag = '<div class="missing">Screenshot not found</div>'
            pts = "".join(f"<li>{p}</li>" for p in s["points"])  # type: ignore[union-attr]
            slides_html.append(f"""
            <section class="slide">
              <div class="tag">{s['tag']}</div>
              <h2 class="stitle">{s['title']}</h2>
              <div class="split">
                <div class="imgbox">{img_tag}</div>
                <aside class="notes"><h4>Key Takeaways</h4><ul>{pts}</ul></aside>
              </div>
            </section>""")

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>TrialMatch Clinical — Presentation Deck</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #F5F8FA; color: #1E293B; height: 100vh; overflow: hidden; display: flex; flex-direction: column; }}
  .deck {{ flex: 1; position: relative; padding: 28px 48px 16px; display: flex; align-items: center; justify-content: center; }}
  .slide {{ display: none; width: 100%; max-width: 1320px; height: calc(100vh - 96px); background: #fff; border: 1px solid #E2E8F0; border-top: 5px solid #0088CA; border-radius: 14px; padding: 36px 44px; flex-direction: column; justify-content: flex-start; box-shadow: 0 8px 28px rgba(15,23,42,.05); overflow: auto; }}
  .slide.active {{ display: flex; }}
  .title-slide {{ justify-content: center; border-top: 0; border-left: 12px solid #0088CA; }}
  .badge {{ display: inline-block; width: fit-content; background: #E0F2FE; color: #006BA1; border: 1px solid #BAE6FD; padding: 6px 14px; border-radius: 999px; font-size: 12px; font-weight: 700; letter-spacing: .04em; margin-bottom: 18px; }}
  .title-slide h1 {{ font-size: 56px; font-weight: 800; letter-spacing: -0.02em; color: #1E293B; }}
  .title-slide h2 {{ font-size: 26px; font-weight: 500; color: #006BA1; margin-top: 10px; }}
  .title-slide .meta {{ margin-top: 14px; color: #5C6B73; font-size: 15px; }}
  .stats {{ margin-top: 40px; display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }}
  .stat {{ background: #F5F8FA; border: 1px solid #E2E8F0; border-radius: 10px; padding: 18px; display: flex; flex-direction: column; gap: 6px; }}
  .stat strong {{ font-size: 32px; color: #0088CA; }}
  .stat span {{ font-size: 13px; color: #5C6B73; }}
  .tag {{ font-size: 12px; font-weight: 700; letter-spacing: .06em; color: #006BA1; margin-bottom: 6px; }}
  .stitle {{ font-size: 28px; font-weight: 700; color: #1E293B; margin-bottom: 20px; }}
  .blist {{ display: grid; gap: 12px; }}
  .bcard {{ background: #F5F8FA; border: 1px solid #E2E8F0; border-radius: 10px; padding: 16px 20px; }}
  .bcard h3 {{ font-size: 16px; color: #006BA1; margin-bottom: 4px; }}
  .bcard p {{ font-size: 14px; color: #334155; line-height: 1.45; }}
  .split {{ flex: 1; display: grid; grid-template-columns: 1fr 290px; gap: 18px; min-height: 0; align-items: start; }}
  .imgbox {{ border: 1px solid #E2E8F0; border-radius: 10px; overflow: hidden; background: #fff; }}
  .imgbox img {{ width: 100%; display: block; }}
  .notes {{ background: #F5F8FA; border: 1px solid #E2E8F0; border-radius: 10px; padding: 20px; }}
  .notes h4 {{ color: #006BA1; font-size: 14px; margin-bottom: 12px; }}
  .notes ul {{ padding-left: 18px; display: grid; gap: 12px; font-size: 13.5px; color: #334155; line-height: 1.5; }}
  footer {{ height: 52px; border-top: 1px solid #E2E8F0; background: #fff; display: flex; align-items: center; justify-content: space-between; padding: 0 48px; font-size: 13px; color: #5C6B73; }}
  .nav button {{ background: #fff; border: 1px solid #CBD5E1; border-radius: 7px; padding: 6px 14px; font-size: 13px; font-weight: 600; color: #1E293B; cursor: pointer; margin-left: 6px; }}
  .nav button:hover {{ border-color: #0088CA; color: #0088CA; }}
  .nav button.primary {{ background: #0088CA; color: #fff; border-color: #0088CA; }}
</style>
</head>
<body>
  <div class="deck">{"".join(slides_html)}</div>
  <footer>
    <div>TrialMatch Clinical · Clean-Room Open-Source Presentation · Use ← / → arrow keys</div>
    <div class="nav">
      <span id="counter">1 / {len(SLIDES)}</span>
      <button onclick="go(-1)">← Prev</button>
      <button class="primary" onclick="go(1)">Next →</button>
    </div>
  </footer>
<script>
  const slides = Array.from(document.querySelectorAll('.slide'));
  let cur = 0;
  function show(i) {{
    cur = Math.max(0, Math.min(slides.length - 1, i));
    slides.forEach((s, idx) => s.classList.toggle('active', idx === cur));
    document.getElementById('counter').textContent = (cur + 1) + ' / ' + slides.length;
  }}
  function go(d) {{ show(cur + d); }}
  document.addEventListener('keydown', e => {{
    if (e.key === 'ArrowRight' || e.key === ' ') go(1);
    if (e.key === 'ArrowLeft') go(-1);
  }});
  show(0);
</script>
</body>
</html>"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Saved HTML deck: {OUT_HTML} ({len(SLIDES)} slides)")


if __name__ == "__main__":
    build_pptx()
    build_html()
