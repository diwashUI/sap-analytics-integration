#!/usr/bin/env python3
"""Generate the Day 15 defence deck (Markdown + HTML + PPTX) from one slide list.

Figures are copied from deliverables D1-D9 and the Day 14 QA checklist.
No ROI figure is claimed: the brief gives no baseline cost.
Run: PYTHONPATH=<python-pptx path> python3 presentation/generate_deck.py
PDF is produced from the PPTX with LibreOffice headless (see README).
"""
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# (kicker, title, [bullets], image_relpath_or_None, speaker_note)
SLIDES = [
    ("Zetheta Project 1B, Day 15", "Integration Bridge: SAP S/4HANA to FinSight",
     ["Bridge the Gap. Sync the Data. Power the Insight.",
      "Custom API integration for Meridian Manufacturing Ltd. (fictional client)",
      "7 plants, 3 SAP company codes, about 2.1M transactions per month",
      "Author: Diwash Shrestha (@diwashUI), 15 days, Dec 13-27, 2026"],
     None, "Design and specification project. No real SAP system was touched."),
    ("The problem", "Yesterday's numbers, every morning",
     ["SAP S/4HANA sends financial data to FinSight 4.2 in a nightly batch",
      "A Monday morning plant posting is invisible until Tuesday: 24-hour delay",
      "Promise: worst-case data age 4 hours, typically about 1 hour or less for GL, AP, AR",
      "4 hours is a promise the SAP limits can keep, not a real-time claim",
      "No invented ROI: the brief gives no baseline cost, so value is stated as time and trust"],
     None, "CFO framing from D9. Freshness alerts warn before the 4-hour promise is at risk."),
    ("Architecture (D1)", "Six containers, one audit trail",
     ["API Gateway, Kafka, Transformation Engine, Scheduler with SAP Connector adapters",
      "Reconciliation Service and Monitoring Stack complete the six containers",
      "Patterns: message broker, content-based router, dead letter channel, idempotent receiver",
      "Circuit breaker, polling consumer (ODP delta every 30 minutes), claim check, wire tap",
      "Every FinSight record traces back to its SAP document number (correlation_id lineage)"],
     "diagrams/DGM_C4_Container.png", "C4 L1-L3, 4 data flow diagrams, 3 Mermaid sequence diagrams in diagrams/."),
    ("Key decisions", "Constraints shaped every choice",
     ["No heavy extraction 01:00-04:30 IST while SAP batch RGGBS000 runs",
      "RFC cap 50: bulkheads allocate 47, 3 reserved, critical alert at 45",
      "ODP delta at most once per 30 minutes per provider (SAP Basis restriction)",
      "450 Mbps shared MPLS link; integration budget 112.5 Mbps (25%) in business hours",
      "India only: AWS Mumbai region, RBI data localisation, no cross-region DR",
      "GST split (CGST, SGST, IGST) preserved in every amount transformation"],
     None, "Each constraint is traced to the brief in D1; unknowns stay open questions."),
    ("API contracts (D2)", "12 source + 12 destination endpoints",
     ["SRC-001..012 SAP domains: GL, AP, AR, cost and profit centres, material ledger,",
      "purchase and sales orders, fixed assets, bank statements, budget/actual, inventory",
      "DST-001..012 FinSight mirror the same 12 domains (decision recorded in D2)",
      "OpenAPI 3.0.3 YAML for both sides, Postman collection per side (12 requests each)",
      "OAuth 2.0 with refresh and per-domain scopes, Idempotency-Key on every POST",
      "Spectral lint: zero errors, zero warnings on both specs"],
     None, "Connector-normalised contract: SAP does not expose these exact REST paths."),
    ("Data transformation (D3)", "56 counted mappings, 68 documented",
     ["Brief minimum 50 across 10 domains; counted total 56 (GL 12, AP 8, AR 8, CC 6, PC 4,",
      "material ledger 5, PO 4, SO 3, fixed assets 3, bank statements 3)",
      "Plus 6 budget/actual and 6 inventory mappings so all 12 DST endpoints are documented",
      "Currency conversion via TCURR, fiscal-to-calendar period mapping, hierarchy flattening",
      "80+ badge not claimed: grouped mappings were not split just to inflate the count"],
     None, "Every mapping carries rule, validation, error handling and business context."),
    ("Error handling (D4)", "Fail safely, never silently",
     ["Four classes: TRANSIENT, PERMANENT, DATA QUALITY, SYSTEM",
      "All 16 FinSight error codes classified; registry of 20 ERR codes (EXT, MAP, LOAD, RECON, SYS)",
      "Backoff with jitter: wait = min(cap, random(base, base x 2^attempt)), with retry budgets",
      "Per-domain circuit breaker and dead letter queue, 30-day retention, approved replay only",
      "P1-P4 notification matrix: bad records are parked for a person, never dropped"],
     None, "Idempotency means a retried delivery can never double-book an invoice."),
    ("Reconciliation (D5)", "Proof, not hope",
     ["Four dimensions: Completeness, Accuracy, Timeliness, Consistency, each with tolerances",
      "Targets: completeness above 99.5%, accuracy above 99.9%, consistency 100%, timeliness above 98%",
      "30 data quality rules (brief minimum 25) across null, format, range, referential, cross-field, business",
      "Batch, daily and monthly proof reports; differences above tolerance stop and escalate",
      "Exception-based human intervention: people see breaks, not routine passes"],
     None, "Daily proof report is the artefact Internal Audit signs off."),
    ("Monitoring (D6)", "12 panels, 20 alerts, one log standard",
     ["MON-001..012 dashboard panels, specified and shipped as Grafana dashboard JSON",
      "ALT-001..020 alert rules across P1-P4 (brief minimum 15), channels and automated actions",
      "Structured JSON logging: 12 mandatory fields including correlation_id",
      "Stack: Prometheus, Grafana, ELK, PagerDuty",
      "Freshness alerting protects the 4-hour promise before it breaks"],
     None, "Panel titles in the spec and the Grafana JSON match one for one."),
    ("Testing (D7)", "32 scenarios, fully traced",
     ["Brief minimum 25; plan holds 32: functional 12, non-functional 6, failure injection 6,",
      "security 4, reconciliation 4",
      "Traceability matrix covers all 32 exactly once; all 20 ERR codes exercised",
      "16 synthetic test data sets; all 12 SRC and 12 DST domains covered",
      "Honest limit: this is an executable plan, tests were not run against a real SAP"],
     None, "Failure scenarios include DLQ replay and reconciliation mismatch paths."),
    ("Deployment (D8)", "Controlled go-live, rehearsed rollback",
     ["20-item pre-deployment checklist (brief minimum 15), numbered steps with durations",
      "About 75 minutes inside a 4-hour Saturday window, clear of SAP and FinSight maintenance",
      "14 post-deployment verification checks (brief minimum 10)",
      "Rollback decision matrix RB-01..08 with named authority and maximum decision times",
      "Timed rollback about 12 minutes against the brief target of under 15 minutes"],
     None, "Rollback is designed for staging rehearsal; it was not executed live."),
    ("Stakeholder communication (D9)", "Three audiences, three documents",
     ["CFO executive summary: no jargon, 24h to 4h freshness, top 3 risks, decisions needed",
      "Client IT technical handoff: SAP changes, firewall, RFC limits, authorisations, support",
      "Platform design review: API contracts, OAuth flow, throughput, open contract decisions",
      "Six personas from the brief each get the detail level they evaluate on",
      "Same figures in all three documents, cross-checked on Day 14"],
     None, "Bridge Builder approach: one truth, three reading levels."),
    ("Risks and open questions", "What could still bite",
     ["15 scored risks in the register (RSK-01..15) with mitigation, contingency and owner",
      "Top risks: month-end link surge, GST mapping error, maintenance-window staleness",
      "Open: DST domain naming assumed as a mirror of source domains (brief does not enumerate)",
      "Open: a few Appendix A field names look garbled (ANLP, FEBKO/FEBEP), flagged, not copied",
      "Open: repository privacy and collaborator setup decided at submission via the portal flow"],
     None, "Gaps are recorded as open questions with owners, never filled with invented facts."),
    ("Package and close", "Nine deliverables, QA gate passed",
     ["D1-D9 complete, 14 Draw.io + PNG diagram pairs, 3 Mermaid sequence diagrams",
      "Day 14 QA: 0 broken internal links, Spectral zero errors, counts cross-verified",
      "72 commits across 14 days before Day 15, all attributed to @diwashUI",
      "Honest limits: design-stage package for a fictional client; no real SAP, FinSight or network",
      "Next: portal submission, then certificate depends on Zetheta scoring"],
     None, "Repository: github.com/diwashUI/sap-analytics-integration"),
]


def write_markdown(path):
    lines = ["# Integration Bridge: SAP S/4HANA to FinSight (Day 15 presentation)",
             "",
             "Slide source for the defence deck. 14 slides. Figures match deliverables",
             "D1-D9 and the Day 14 QA checklist. No ROI figure is claimed.",
             ""]
    for i, (kicker, title, bullets, image, note) in enumerate(SLIDES, 1):
        lines += [f"## Slide {i}: {title}", "", f"_{kicker}_", ""]
        lines += [f"- {b}" for b in bullets]
        if image:
            lines += ["", f"![{title}](../{image})"]
        lines += ["", f"Speaker note: {note}", ""]
    open(path, "w").write("\n".join(lines))


def write_html(path):
    sections = []
    for i, (kicker, title, bullets, image, note) in enumerate(SLIDES, 1):
        items = "".join(f"<li>{html.escape(b)}</li>" for b in bullets)
        img = f'<img src="../{image}" alt="{html.escape(title)} diagram">' if image else ""
        sections.append(
            f'<section class="slide"><p class="kicker">{html.escape(kicker)}</p>'
            f"<h2>{html.escape(title)}</h2><ul>{items}</ul>{img}"
            f'<p class="note">{html.escape(note)}</p>'
            f'<p class="num">{i} / {len(SLIDES)}</p></section>')
    doc = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Integration Bridge: SAP S/4HANA to FinSight</title>
<style>
body{margin:0;font-family:Verdana,Geneva,sans-serif;background:#0f2233;color:#eaf2f8}
.slide{min-height:92vh;box-sizing:border-box;padding:6vh 8vw;border-bottom:6px solid #f2a33c;position:relative}
.kicker{color:#f2a33c;letter-spacing:.15em;text-transform:uppercase;font-size:14px}
h2{font-size:42px;margin:.2em 0 .6em;color:#ffffff}
li{font-size:21px;line-height:1.55;margin:.35em 0}
img{max-width:100%;background:#fff;border-radius:8px;margin-top:16px}
.note{color:#9fc3dd;font-size:15px;margin-top:24px}
.num{position:absolute;right:8vw;bottom:3vh;color:#9fc3dd}
@media print{.slide{page-break-after:always;min-height:auto}}
</style></head><body>""" + "\n".join(sections) + "</body></html>\n"
    open(path, "w").write(doc)


def write_pptx(path):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    navy, amber, white, pale = (RGBColor(0x0F, 0x22, 0x33), RGBColor(0xF2, 0xA3, 0x3C),
                                RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0x9F, 0xC3, 0xDD))

    def box(slide, x, y, w, h, text, size, color, bold=False):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text, p.font.size, p.font.bold = text, Pt(size), bold
        p.font.color.rgb, p.font.name = color, "Verdana"
        return tb

    for i, (kicker, title, bullets, image, note) in enumerate(SLIDES, 1):
        s = prs.slides.add_slide(blank)
        bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid(); bg.fill.fore_color.rgb = navy; bg.line.fill.background()
        bar = s.shapes.add_shape(1, 0, Inches(7.32), prs.slide_width, Inches(0.18))
        bar.fill.solid(); bar.fill.fore_color.rgb = amber; bar.line.fill.background()
        box(s, 0.7, 0.45, 11.9, 0.4, kicker.upper(), 13, amber, bold=True)
        box(s, 0.7, 0.9, 11.9, 1.0, title, 34, white, bold=True)
        width = 6.6 if image else 11.9
        tb = s.shapes.add_textbox(Inches(0.7), Inches(2.0), Inches(width), Inches(4.4))
        tf = tb.text_frame; tf.word_wrap = True
        for j, b in enumerate(bullets):
            p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
            p.text, p.font.size, p.font.name = "- " + b, Pt(17), "Verdana"
            p.font.color.rgb, p.space_after = white, Pt(10)
        if image:
            s.shapes.add_picture(os.path.join(ROOT, image), Inches(7.6), Inches(1.95),
                                 width=Inches(5.1))
        box(s, 0.7, 6.75, 10.5, 0.4, note, 12, pale)
        box(s, 12.0, 6.75, 0.7, 0.4, f"{i}/{len(SLIDES)}", 12, pale)
        s.notes_slide.notes_text_frame.text = note
    prs.save(path)


if __name__ == "__main__":
    write_markdown(os.path.join(HERE, "PRES_IntegrationBridge_Slides_v1.md"))
    write_html(os.path.join(HERE, "PRES_IntegrationBridge_Deck_v1.html"))
    write_pptx(os.path.join(HERE, "PRES_IntegrationBridge_Deck_v1.pptx"))
    print(f"{len(SLIDES)} slides written")
