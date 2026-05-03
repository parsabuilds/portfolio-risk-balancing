"""
Build the final project report PDF.

Output: ../report/Report_ParsaRajabi.pdf

Course requirement (per Project Guideline.docx):
  - 4-20 pages, single-spaced, 10pt Times New Roman.
  - Sections in this order: Abstract, Introduction, Background/Motivation,
    Problem Definition, Proposed Solution, Methods, Implementation &
    Experimental Results, Discussion, Limitations, Conclusion, References.

Target: 6 pages total = 1 cover + 5 body pages.
"""

from __future__ import annotations
from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, PageBreak, Image, Table, TableStyle,
                                KeepTogether)
from reportlab.platypus.doctemplate import NextPageTemplate
from reportlab.pdfgen import canvas


HERE = Path(__file__).parent
RESULTS = HERE / "results"
OUT = HERE / "report" / "Report_ParsaRajabi.pdf"


# ---- Colors / Styles -----------------------------------------------------

TEAL = HexColor("#0e6e6e")           # primary accent
TEAL_LIGHT = HexColor("#3aa8a8")     # secondary accent
TEAL_BG = HexColor("#e6f2f2")        # very light teal for table row tints
INK = HexColor("#1a1a1a")
GREY = HexColor("#666666")
LIGHT_GREY = HexColor("#cccccc")

BODY_FONT = "Times-Roman"
BOLD_FONT = "Times-Bold"
ITALIC_FONT = "Times-Italic"

styles = {
    "title": ParagraphStyle("title", fontName=BOLD_FONT, fontSize=22,
                            leading=26, alignment=TA_LEFT, textColor=INK,
                            spaceAfter=8),
    "subtitle": ParagraphStyle("subtitle", fontName=ITALIC_FONT, fontSize=13,
                               leading=16, alignment=TA_LEFT, textColor=GREY,
                               spaceAfter=10),
    "cover_label": ParagraphStyle("cover_label", fontName=BODY_FONT, fontSize=9.5,
                                  leading=11, alignment=TA_LEFT, textColor=GREY,
                                  spaceAfter=1),
    "cover_value": ParagraphStyle("cover_value", fontName=BOLD_FONT, fontSize=12.5,
                                  leading=15, alignment=TA_LEFT, textColor=INK,
                                  spaceAfter=10),
    "h1": ParagraphStyle("h1", fontName=BOLD_FONT, fontSize=12, leading=14,
                         spaceBefore=6, spaceAfter=2, textColor=TEAL),
    "h2": ParagraphStyle("h2", fontName=BOLD_FONT, fontSize=10.5, leading=13,
                         spaceBefore=3, spaceAfter=1, textColor=HexColor("#333333")),
    "body": ParagraphStyle("body", fontName=BODY_FONT, fontSize=10, leading=12.4,
                           alignment=TA_JUSTIFY, spaceAfter=3),
    "body_compact": ParagraphStyle("body_compact", fontName=BODY_FONT, fontSize=10,
                                   leading=12.0, alignment=TA_JUSTIFY, spaceAfter=2),
    "abstract": ParagraphStyle("abstract", fontName=BODY_FONT, fontSize=10,
                               leading=12.6, alignment=TA_JUSTIFY,
                               leftIndent=12, rightIndent=12, spaceAfter=6,
                               borderPadding=6, borderColor=TEAL_LIGHT,
                               borderWidth=0, textColor=INK),
    "caption": ParagraphStyle("caption", fontName=ITALIC_FONT, fontSize=9,
                              leading=11, alignment=TA_CENTER, spaceAfter=8,
                              textColor=GREY),
    "ref": ParagraphStyle("ref", fontName=BODY_FONT, fontSize=9, leading=11,
                          leftIndent=18, firstLineIndent=-18, spaceAfter=2,
                          alignment=TA_LEFT),
}


# ---- Cover page decoration (left side bar, distinct from OS report) -----

def cover_decoration(canv: canvas.Canvas, doc):
    canv.saveState()
    # Left vertical accent strip.
    canv.setFillColor(TEAL)
    canv.rect(0, 0, 0.55 * inch, LETTER[1], fill=1, stroke=0)
    # Three small lighter ticks for visual interest.
    canv.setFillColor(TEAL_LIGHT)
    canv.rect(0.55 * inch, LETTER[1] - 1.5 * inch, 0.10 * inch, 0.65 * inch,
              fill=1, stroke=0)
    canv.rect(0.55 * inch, LETTER[1] - 3.0 * inch, 0.06 * inch, 0.30 * inch,
              fill=1, stroke=0)
    canv.rect(0.55 * inch, LETTER[1] - 4.0 * inch, 0.04 * inch, 0.20 * inch,
              fill=1, stroke=0)
    # Vertical course label inside the strip (rotated 90 degrees).
    canv.setFillColor(white)
    canv.setFont(BOLD_FONT, 10)
    canv.translate(0.30 * inch, 0.75 * inch)
    canv.rotate(90)
    canv.drawString(0, 0, "ARTIFICIAL INTELLIGENCE  -  FINAL PROJECT  -  SPRING 2026")
    canv.restoreState()


def page_decoration(canv: canvas.Canvas, doc):
    """Header/footer for every body page."""
    canv.saveState()
    # Slim left-edge accent rule (echoes the cover side bar).
    canv.setStrokeColor(TEAL)
    canv.setLineWidth(2.2)
    canv.line(0.45 * inch, 0.6 * inch, 0.45 * inch, LETTER[1] - 0.5 * inch)

    # Header: project short title + page number on right.
    canv.setFillColor(TEAL)
    canv.setFont(BOLD_FONT, 9)
    canv.drawString(0.75 * inch, LETTER[1] - 0.45 * inch,
                    "Portfolio Risk Balancing Decision System")
    canv.setFillColor(GREY)
    canv.setFont(BODY_FONT, 8.5)
    canv.drawRightString(LETTER[0] - 0.55 * inch, LETTER[1] - 0.45 * inch,
                         f"Page {doc.page - 1}")
    canv.setStrokeColor(LIGHT_GREY)
    canv.setLineWidth(0.4)
    canv.line(0.75 * inch, LETTER[1] - 0.55 * inch,
              LETTER[0] - 0.55 * inch, LETTER[1] - 0.55 * inch)

    # Footer: name + KSU-ID.
    canv.setFillColor(GREY)
    canv.setFont(BODY_FONT, 8.5)
    canv.drawString(0.75 * inch, 0.45 * inch,
                    "Parsa Rajabi  -  KSU 000946906  -  Artificial Intelligence Final Project")
    canv.restoreState()


# ---- Cover page content --------------------------------------------------

def make_cover():
    flow = []
    flow.append(Spacer(1, 1.6 * inch))
    flow.append(Paragraph(
        "Reasoning About Risk:",
        styles["title"]))
    flow.append(Paragraph(
        "A Comparative Study of Five AI<br/>Decision Strategies for Portfolio Allocation",
        styles["title"]))
    flow.append(Spacer(1, 0.18 * inch))
    flow.append(Paragraph(
        "Rule-based reasoning, fuzzy logic, mean-variance utility, "
        "constraint-satisfaction search, and a genetic algorithm "
        "compared on a 10-asset universe including Bitcoin.",
        styles["subtitle"]))
    flow.append(Spacer(1, 1.6 * inch))

    # Author block laid out as a 2-column table (label / value pairs).
    info = [
        ["Author", "Parsa Rajabi"],
        ["KSU-ID", "000946906"],
        ["Course", "CS 4731 - Introduction to Artificial Intelligence"],
        ["Topic", "9. Portfolio Risk Balancing Decision System"],
        ["Submission", "May 4, 2026"],
    ]
    rows = []
    for label, value in info:
        rows.append([
            Paragraph(label.upper(), styles["cover_label"]),
            Paragraph(value, styles["cover_value"]),
        ])
    cover_table = Table(rows, colWidths=[1.4 * inch, 5.0 * inch])
    cover_table.setStyle(TableStyle([
        ("LINEBEFORE", (1, 0), (1, -1), 1.2, TEAL),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (1, 0), (1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    flow.append(cover_table)
    flow.append(PageBreak())
    return flow


# ---- Helper: numbers from results/summary.json ---------------------------

import json
SUMMARY = json.loads((RESULTS / "summary.json").read_text())


def fmt_pct(x: float, digits: int = 1) -> str:
    return f"{x*100:.{digits}f}%"


# ---- Body content --------------------------------------------------------

def make_body():
    flow = []

    # ============== Abstract ==============
    flow.append(Paragraph("Abstract", styles["h1"]))
    flow.append(Paragraph(
        "Choosing how to spread money across stocks, bonds, and "
        "alternatives like Bitcoin is fundamentally a "
        "<i>decision-making</i> problem: the system must reason about a "
        "trade-off between expected growth and the stability of that "
        "growth. This project builds a portfolio risk-balancing decision "
        "system, then implements <b>five different AI strategies</b> "
        "behind a single uniform interface so they can be compared head-to-"
        "head: a Rule-Based Expert System, a Mamdani Fuzzy-Logic "
        "Controller, a Mean-Variance Utility-Based Agent, a Constraint-"
        "Satisfaction problem solved with stochastic hill-climbing, and a "
        "Genetic Algorithm. Each strategy is evaluated on three canonical "
        "investor profiles over a 10-asset universe (US/international "
        "equities, government and corporate bonds, REITs, gold, cash, and "
        "Bitcoin). Results expose a classic textbook tension: the "
        "utility-based agent achieves the highest risk-adjusted return "
        "(Sharpe&nbsp;0.58 for the Moderate profile) but concentrates 81% "
        "of the Aggressive portfolio in a single equity index plus 15% in "
        "Bitcoin, while the Genetic Algorithm holds an effective 9.8 "
        "assets and survives a -30% equity stress test 13 percentage "
        "points better. The five strategies span the AI taxonomy "
        "(symbolic, fuzzy, optimisation, search, evolutionary) and "
        "illustrate that <i>no single approach dominates</i>; each fits a "
        "different point on the explainability-vs-optimality frontier.",
        styles["abstract"]))

    # ============== 1. Introduction ==============
    flow.append(Paragraph("1. Introduction", styles["h1"]))
    flow.append(Paragraph(
        "A retiree with five years of expenses left to fund and a "
        "twenty-year-old with their first paycheck are facing the same "
        "question - <i>how should I divide this money across available "
        "investments?</i> - but they should arrive at very different "
        "answers. The retiree cannot afford a 30% drawdown; the student "
        "can. Translating a human's risk profile into a concrete "
        "allocation across many assets is exactly the kind of "
        "preference-driven decision-making problem that artificial "
        "intelligence is designed to handle.",
        styles["body"]))
    flow.append(Paragraph(
        "Per the project guideline, the focus is on the <i>reasoning</i> "
        "behind the allocation, not on real trading. This frees the "
        "study from any need to forecast prices and lets it concentrate "
        "on the AI question: given the same inputs, how do different "
        "families of AI techniques arrive at their decisions, and what "
        "are the trade-offs between them? To answer this, the project "
        "implements five strategies drawn from textbook AI categories "
        "[1] - symbolic rules, fuzzy reasoning, utility maximisation, "
        "constraint satisfaction with local search, and evolutionary "
        "computation - and evaluates them in a single uniform harness.",
        styles["body"]))

    # ============== 2. Background and Motivation ==============
    flow.append(Paragraph("2. Background and Motivation", styles["h1"]))
    flow.append(Paragraph(
        "The financial-economics root of the problem is Markowitz's "
        "Modern Portfolio Theory [2], which formalises the risk-return "
        "trade-off as a quadratic-programming problem: maximise expected "
        "return minus a risk-aversion penalty proportional to portfolio "
        "variance. Its strength is mathematical optimality; its "
        "well-known weakness is that the unconstrained solution often "
        "concentrates the entire portfolio in one or two assets - the "
        "so-called \"corner solution\" [3]. Practitioners therefore add "
        "diversification rules (no single holding above 30%, at least "
        "four asset classes represented), which immediately turns the "
        "problem into a constrained AI search problem rather than a pure "
        "optimisation.",
        styles["body"]))
    flow.append(Paragraph(
        "From the AI side, the problem touches every chapter of an "
        "introductory AI text [1]: an investor profile is a percept "
        "stream that a rational agent must map to actions (weights); "
        "fuzziness in the profile (\"somewhat conservative\") motivates "
        "fuzzy-set theory [4]; the trade-off between objectives motivates "
        "utility-based agents; the explicit constraints motivate CSPs and "
        "local search; and the multi-modal fitness landscape motivates "
        "evolutionary search [5]. The project's motivation is to put all "
        "five families on the same workload so the trade-offs become "
        "concrete instead of theoretical.",
        styles["body"]))

    # ============== 3. Problem Definition ==============
    flow.append(Paragraph("3. Problem Definition", styles["h1"]))
    flow.append(Paragraph(
        "Given (i) a vector of expected returns "
        "<font face='Times-Italic'>&mu;</font> &isin; "
        "&#8477;<sup>N</sup> for <i>N</i>=10 assets, (ii) a covariance "
        "matrix <font face='Times-Italic'>&Sigma;</font> &isin; "
        "&#8477;<sup>N&times;N</sup> capturing volatility and "
        "correlations, and (iii) an investor profile (risk tolerance "
        "<i>R</i>&isin;{1..10}, horizon in years, liquidity need, "
        "tolerance for speculative assets), output a weight vector "
        "<i>w</i> with <i>w</i><sub>i</sub>&ge;0 and "
        "&Sigma;<i>w</i><sub>i</sub>=1 that the system can <b>justify</b> "
        "as a sound trade-off between expected return <i>w</i>·&mu; and "
        "portfolio risk &radic;(<i>w</i>·&Sigma;·<i>w</i>). The output "
        "must satisfy realistic diversification constraints (no asset "
        "above 30%, at least four meaningful holdings) and must respect "
        "hard exclusions implied by the profile (e.g. no Bitcoin for "
        "investors who reject speculative assets).",
        styles["body"]))

    # ============== 4. Proposed Solution ==============
    flow.append(Paragraph("4. Proposed Solution", styles["h1"]))
    flow.append(Paragraph(
        "Build five AI strategies, each behind a uniform "
        "<font face='Courier' size='9'>strategy(profile) -> "
        "(weights, reasoning_trace)</font> interface, and run all five on "
        "three canonical profiles plus a sensitivity sweep across the "
        "full risk-tolerance range. The five strategies are deliberately "
        "chosen to span the AI taxonomy - one per major family - so the "
        "comparison is between <i>kinds of reasoning</i>, not minor "
        "variants of the same idea. Every strategy returns not just the "
        "weights but a human-readable trace of why those weights were "
        "chosen, satisfying the guideline's emphasis on \"reasoning "
        "about trade-offs.\"",
        styles["body"]))

    # ============== 5. Methods ==============
    flow.append(Paragraph("5. Methods", styles["h1"]))

    flow.append(Paragraph("5.1 Asset universe and statistics", styles["h2"]))
    flow.append(Paragraph(
        "Ten assets cover the four classes that any introductory finance "
        "text considers core: equities (US large- and small-cap, "
        "international developed, emerging markets), bonds (US "
        "Treasuries, US corporates), alternatives (REITs, Gold, "
        "Bitcoin), and cash. Annualised expected returns and volatilities "
        "are taken from Damodaran's NYU long-run dataset [6] and World "
        "Gold Council figures, with Bitcoin's expected return capped at "
        "25% (forward-looking, well below its historical 2014-2024 "
        "annualised return) and its volatility set to 70% to reflect its "
        "dominant feature: extreme variance. Correlations follow the "
        "standard textbook story - equities cluster together, Treasuries "
        "are mildly negatively correlated with equities, gold is roughly "
        "uncorrelated, and Bitcoin has a moderate positive correlation "
        "(~0.30) with risk-on assets.",
        styles["body"]))

    flow.append(Paragraph("5.2 The five AI strategies", styles["h2"]))
    sched_table = Table([
        ["#", "Strategy", "AI family", "Core idea", "Reasoning artefact"],
        ["1", "Rule-Based",     "Symbolic / production rules",
         "IF-THEN rules over class targets",
         "Numbered rule-firing trace"],
        ["2", "Fuzzy",           "Fuzzy logic (Mamdani)",
         "Triangular MFs + min-max composition",
         "Membership values + rule strengths"],
        ["3", "Mean-Variance",   "Utility-based agent",
         "max w·μ - (λ/2)·w·Σ·w (SLSQP)",
         "Optimal utility value at λ"],
        ["4", "CSP+Search",      "Constraint satisfaction + local search",
         "Backtracking seed + stochastic hill-climb",
         "Constraint set + accepted moves"],
        ["5", "Genetic",          "Evolutionary",
         "Tournament + crossover + mutation",
         "Fitness curve over generations"],
    ], colWidths=[0.25 * inch, 0.95 * inch, 1.7 * inch, 2.2 * inch, 1.85 * inch])
    sched_table.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), BOLD_FONT, 9.0),
        ("FONT", (0, 1), (-1, -1), BODY_FONT, 9.0),
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, TEAL_BG]),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, GREY),
        ("BOX", (0, 0), (-1, -1), 0.6, INK),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    flow.append(sched_table)
    flow.append(Spacer(1, 2))
    flow.append(Paragraph(
        "<b>Rule-Based</b> uses a base risk-tolerance lookup, then fires "
        "adjustment rules for short horizon, high liquidity need, and the "
        "speculative-asset filter. <b>Fuzzy</b> uses three triangular "
        "membership functions per input dimension and seven Mamdani-style "
        "rules; defuzzification is a strength-weighted average. "
        "<b>Mean-Variance</b> maps risk tolerance <i>R</i> to a "
        "risk-aversion coefficient λ&nbsp;=&nbsp;11&minus;<i>R</i> and "
        "solves the constrained quadratic program with SciPy's SLSQP. "
        "<b>CSP+Search</b> encodes eight constraints (simplex, no shorts, "
        "30% per-asset cap, profile-driven class bands, liquidity floor, "
        "speculative filter, and a 4-asset diversification floor), uses "
        "backtracking to find a feasible seed, and stochastically "
        "hill-climbs the utility under all constraints. <b>Genetic</b> "
        "evolves a population of 80 portfolios for 200 generations under "
        "tournament selection, BLX-style arithmetic crossover, and "
        "annealed Gaussian mutation, with a fitness function that adds an "
        "explicit HHI-concentration penalty to the utility.",
        styles["body"]))

    flow.append(Paragraph("5.3 Evaluation metrics", styles["h2"]))
    flow.append(Paragraph(
        "We report (a) <b>expected return</b> <i>w</i>·μ, "
        "(b) <b>volatility</b> &radic;(<i>w</i>·Σ·<i>w</i>), "
        "(c) <b>Sharpe ratio</b> (E[R]&minus;<i>r</i><sub>f</sub>)/σ "
        "with <i>r</i><sub>f</sub>=2.5%, the standard risk-adjusted "
        "performance score, (d) the <b>Herfindahl-Hirschman Index</b> "
        "HHI&nbsp;=&nbsp;&Sigma;<i>w</i><sub>i</sub><sup>2</sup> as a "
        "concentration measure (lower=more diversified) and its "
        "reciprocal, the <b>effective number of holdings</b> 1/HHI, and "
        "(e) the <b>1-year stress return</b> under a synthetic shock "
        "(equities&nbsp;-30%, REIT&nbsp;-25%, BTC&nbsp;-50%, Treasuries "
        "+2%, gold&nbsp;+10%) which exposes which portfolios are robust "
        "vs fragile.",
        styles["body"]))

    # ============== 6. Implementation and Experimental Results ==============
    flow.append(Paragraph("6. Implementation and Experimental Results", styles["h1"]))
    flow.append(Paragraph(
        "All code is Python 3 using only NumPy, SciPy, and Matplotlib. "
        "The project is ~700 lines spread across "
        "<font face='Courier' size='9'>assets.py, profiles.py, "
        "strategies/{rule_based,fuzzy,mean_variance,csp_search,genetic}"
        ".py, metrics.py, plotting.py, experiments.py</font>. "
        "<font face='Courier' size='9'>experiments.py</font> reproduces "
        "every figure and table below from a single command.",
        styles["body"]))

    # ---- Helper: build the headline results table for a given profile.
    def headline_row(prof_label):
        rows = [["Strategy", "E[R]", "σ", "Sharpe", "HHI", "Eff.&nbsp;N", "Stress"]]
        prof = SUMMARY["profiles"][prof_label]
        for s in prof["strategies"]:
            rows.append([
                s["name"],
                fmt_pct(s["expected_return"], 1),
                fmt_pct(s["volatility"], 1),
                f"{s['sharpe']:.2f}",
                f"{s['hhi']:.2f}",
                f"{s['effective_n']:.1f}",
                fmt_pct(s["stress_return"], 1),
            ])
        return rows

    # Replace nbsp in header for ReportLab.
    rows = headline_row("Aggressive Student")
    rows[0][5] = "Eff.N"

    res_table = Table(rows, colWidths=[1.05 * inch, 0.75 * inch, 0.65 * inch,
                                        0.7 * inch, 0.6 * inch, 0.65 * inch,
                                        0.85 * inch])
    res_table.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), BOLD_FONT, 9),
        ("FONT", (0, 1), (-1, -1), BODY_FONT, 9.5),
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("BACKGROUND", (0, 3), (-1, 3), TEAL_BG),  # Mean-Variance row tint
        ("FONT", (0, 3), (-1, 3), BOLD_FONT, 9.5),
        ("BACKGROUND", (0, 5), (-1, 5), HexColor("#eaf5ea")),  # Genetic row tint
        ("INNERGRID", (0, 0), (-1, -1), 0.25, GREY),
        ("BOX", (0, 0), (-1, -1), 0.6, INK),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))

    flow.append(Paragraph(
        "<b>Experiment A - canonical profiles.</b> Each strategy is run "
        "on three profiles (Conservative Retiree R=2, Moderate "
        "Professional R=6, Aggressive Student R=9). Table&nbsp;1 shows "
        "the headline numbers for the Aggressive Student, where the "
        "differences between strategies are starkest because every "
        "strategy is operating with maximum freedom to take risk.",
        styles["body"]))
    flow.append(KeepTogether([
        res_table,
        Paragraph("<b>Table 1.</b> Aggressive Student (R=9). "
                  "Mean-Variance has the highest Sharpe (0.51) but the "
                  "worst concentration (HHI 0.68, 1.5 effective assets) "
                  "and the worst stress-test loss. Genetic survives "
                  "stress 13&nbsp;pp better thanks to its diversification "
                  "penalty.",
                  styles["caption"]),
    ]))

    flow.append(Paragraph(
        "Figure&nbsp;1 makes the concentration story visual: the "
        "Mean-Variance bar is dominated by a single asset (US Large-Cap, "
        "81%) plus a 15% Bitcoin sleeve, while the Genetic bar holds "
        "every asset class in non-trivial proportion.",
        styles["body"]))
    flow.append(KeepTogether([
        Image(str(RESULTS / "alloc_aggressive_student.png"),
              width=6.0 * inch, height=2.55 * inch, hAlign="CENTER"),
        Paragraph("<b>Figure 1.</b> Allocations chosen by each strategy "
                  "for the Aggressive Student profile. Mean-Variance "
                  "concentrates aggressively in LARGE+BTC; Genetic and "
                  "CSP+Search spread broadly; Rule-Based and Fuzzy land "
                  "in between.",
                  styles["caption"]),
    ]))

    flow.append(Paragraph(
        "Figure&nbsp;2 plots the same five portfolios on the risk-return "
        "plane against the efficient frontier and the individual assets. "
        "All five strategies sit close to the frontier - none is "
        "obviously dominated - which is the more informative result: the "
        "differences are not about who is \"better\" in absolute terms, "
        "but about <i>where on the frontier each strategy chooses to "
        "land</i>, which depends on what each one is optimising.",
        styles["body"]))
    flow.append(KeepTogether([
        Image(str(RESULTS / "riskret_aggressive_student.png"),
              width=5.6 * inch, height=3.25 * inch, hAlign="CENTER"),
        Paragraph("<b>Figure 2.</b> Risk-return positioning of each "
                  "strategy (large markers) against single assets (grey) "
                  "and the efficient frontier (dashed). Mean-Variance "
                  "lies highest on the frontier; Genetic deliberately "
                  "trades return for diversification.",
                  styles["caption"]),
    ]))

    flow.append(Paragraph(
        "<b>Experiment B - sensitivity sweep.</b> Holding horizon and "
        "liquidity fixed, the risk-tolerance score <i>R</i> is swept from "
        "1 to 10. Figure&nbsp;3 plots each strategy's resulting equity "
        "share. Rule-Based produces the cleanest monotonic line because "
        "its lookup table is monotonic by construction; Mean-Variance "
        "and CSP+Search rise smoothly because they optimise a continuous "
        "utility with λ=11&minus;<i>R</i>; Fuzzy steps in three "
        "plateaus that mirror the {low, medium, high} membership "
        "regions; Genetic stays nearly flat because its diversification "
        "penalty keeps every class represented regardless of <i>R</i>.",
        styles["body"]))
    flow.append(KeepTogether([
        Image(str(RESULTS / "sensitivity.png"),
              width=5.6 * inch, height=2.85 * inch, hAlign="CENTER"),
        Paragraph("<b>Figure 3.</b> Equity share as a function of risk "
                  "tolerance. Each strategy's response curve has a "
                  "characteristic shape that reflects its underlying "
                  "AI mechanism.",
                  styles["caption"]),
    ]))

    flow.append(Paragraph(
        "<b>Experiment C - stress test.</b> Figure&nbsp;4 shows 1-year "
        "returns under normal vs stress regimes for the Aggressive "
        "Student profile. Mean-Variance loses 33% in stress while "
        "Genetic loses only 20%, even though Genetic gives up ~3 "
        "percentage points of expected return in the normal regime. "
        "This is the most direct measurement of the diversification-vs-"
        "concentration trade-off the project set out to study.",
        styles["body"]))
    flow.append(KeepTogether([
        Image(str(RESULTS / "stress_aggressive_student.png"),
              width=5.6 * inch, height=2.7 * inch, hAlign="CENTER"),
        Paragraph("<b>Figure 4.</b> Normal vs stress 1-year returns "
                  "(equities -30%, BTC -50%, REIT -25%, Treasuries +2%, "
                  "gold +10%) for the Aggressive Student profile.",
                  styles["caption"]),
    ]))

    # ============== 7. Discussion ==============
    flow.append(Paragraph("7. Discussion", styles["h1"]))
    flow.append(Paragraph(
        "Three results stand out. <b>(1) The classic Markowitz pathology "
        "is real and quantifiable.</b> Without an explicit "
        "diversification term in the objective, the utility-based agent "
        "gladly puts 81% of an aggressive portfolio into a single "
        "equity index plus 15% of it into Bitcoin, because that is "
        "indeed the utility-maximising answer. The fix is not to "
        "abandon Markowitz but to add the constraints the practitioner "
        "knew were missing - which is exactly what the CSP+Search "
        "strategy does.",
        styles["body"]))
    flow.append(Paragraph(
        "<b>(2) Each strategy's response curve is a fingerprint of its "
        "AI mechanism.</b> Figure&nbsp;3 is the most pedagogically "
        "useful result of the project: the Rule-Based line is linear, "
        "Fuzzy is piecewise (one step per fuzzy region), Mean-Variance "
        "and CSP+Search rise smoothly, and Genetic is flat. Looking at "
        "the curve alone, one could identify the underlying AI family "
        "without seeing any code.",
        styles["body"]))
    flow.append(Paragraph(
        "<b>(3) There is no universal winner; it is an "
        "explainability-vs-optimality trade-off.</b> Mean-Variance has "
        "the highest Sharpe ratio in every experiment but the least "
        "explainable result (\"the optimiser said so\"). The Rule-Based "
        "system is fully auditable - every weight traces back to a "
        "named rule - but cannot adapt continuously. Fuzzy and "
        "CSP+Search occupy the middle ground, which is why financial "
        "regulators and robo-advisors in practice gravitate toward "
        "constraint-based and rule-based hybrid systems even though a "
        "pure optimiser would yield a higher Sharpe ratio on paper.",
        styles["body"]))

    # ============== 8. Limitations ==============
    flow.append(Paragraph("8. Limitations", styles["h1"]))
    flow.append(Paragraph(
        "(i) <b>Static statistics.</b> Returns and the covariance matrix "
        "are taken as fixed long-run estimates; in reality both drift "
        "(μ particularly so), and the Mean-Variance strategy is "
        "famously sensitive to estimation error in μ. (ii) "
        "<b>Single-period decisions.</b> No multi-period rebalancing or "
        "transaction-cost modelling; this is consistent with the "
        "guideline's no-trading focus but limits the realism of the "
        "stress experiment. (iii) <b>Synthetic stress shock.</b> The "
        "stress regime is a single hand-crafted scenario; a fuller "
        "evaluation would Monte-Carlo many shocks. (iv) <b>Profile "
        "completeness.</b> Three canonical profiles plus a 1-D "
        "sensitivity sweep is enough to expose the qualitative "
        "differences between strategies, but does not characterise the "
        "full 4-D profile space exhaustively.",
        styles["body"]))

    # ============== 9. Conclusion ==============
    flow.append(Paragraph("9. Conclusion", styles["h1"]))
    flow.append(Paragraph(
        "Five AI strategies, one per major textbook family, were "
        "implemented behind a uniform interface and compared on a "
        "10-asset portfolio allocation problem including Bitcoin. The "
        "comparison confirms a classic finding from operations research "
        "and AI: <i>a single objective produces a fragile answer</i>. "
        "Mean-Variance optimisation gives the best risk-adjusted return "
        "but concentrates dangerously when allowed to; explicit "
        "diversification - whether via fuzzy rules, hard constraints, or "
        "evolutionary penalty terms - costs a few percentage points of "
        "return but buys substantial robustness, as the stress test "
        "made concrete. The right choice for a real robo-advisor is "
        "therefore not any one of these strategies but a hybrid: a "
        "rule-based front end that filters out impermissible allocations, "
        "a constrained optimiser that searches what remains, and a "
        "diversification penalty that prevents corner solutions. The "
        "code, metrics harness, and plotting infrastructure built here "
        "would extend cleanly to such a hybrid.",
        styles["body"]))

    # ============== References ==============
    refs = [
        "[1] S. Russell and P. Norvig, <i>Artificial Intelligence: A "
        "Modern Approach</i>, 4th ed., Pearson, 2021. (Chapters on "
        "rule-based agents, utility-based agents, CSPs, and local search.)",

        "[2] H. Markowitz, \"Portfolio Selection,\" "
        "<i>The Journal of Finance</i>, vol. 7, no. 1, pp. 77-91, 1952. "
        "(Original mean-variance optimisation paper.)",

        "[3] R. C. Merton, \"On Estimating the Expected Return on the "
        "Market: An Exploratory Investigation,\" <i>Journal of Financial "
        "Economics</i>, vol. 8, pp. 323-361, 1980. (Documents the "
        "estimation-error sensitivity of Markowitz.)",

        "[4] L. A. Zadeh, \"Fuzzy sets,\" <i>Information and Control</i>, "
        "vol. 8, no. 3, pp. 338-353, 1965. (Founding paper for fuzzy "
        "logic.)",

        "[5] D. E. Goldberg, <i>Genetic Algorithms in Search, "
        "Optimization, and Machine Learning</i>, Addison-Wesley, 1989.",

        "[6] A. Damodaran, \"Historical Returns on Stocks, Bonds and "
        "Bills: 1928-Current,\" NYU Stern School of Business, 2024. "
        "https://pages.stern.nyu.edu/~adamodar/  (Source of the "
        "long-run expected-return and volatility estimates used.)",

        "[7] F. M. Mamdani and S. Assilian, \"An experiment in "
        "linguistic synthesis with a fuzzy logic controller,\" "
        "<i>International Journal of Man-Machine Studies</i>, vol. 7, "
        "no. 1, pp. 1-13, 1975. (Mamdani inference, used in the Fuzzy "
        "strategy.)",
    ]
    refs_block = [Paragraph("References", styles["h1"])]
    for r in refs:
        refs_block.append(Paragraph(r, styles["ref"]))
    flow.append(KeepTogether(refs_block))

    return flow


# ---- Document assembly ---------------------------------------------------

def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)

    doc = BaseDocTemplate(
        str(OUT), pagesize=LETTER,
        leftMargin=0.75 * inch, rightMargin=0.55 * inch,
        topMargin=0.7 * inch, bottomMargin=0.7 * inch,
        title="Reasoning About Risk - AI Portfolio Allocation",
        author="Parsa Rajabi",
    )

    cover_frame = Frame(0.85 * inch, 0.75 * inch,
                        LETTER[0] - 1.4 * inch, LETTER[1] - 1.5 * inch,
                        id="cover", leftPadding=0, rightPadding=0,
                        topPadding=0, bottomPadding=0)
    body_frame = Frame(doc.leftMargin, doc.bottomMargin,
                       LETTER[0] - doc.leftMargin - doc.rightMargin,
                       LETTER[1] - doc.topMargin - doc.bottomMargin,
                       id="body")

    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[cover_frame], onPage=cover_decoration),
        PageTemplate(id="body", frames=[body_frame], onPage=page_decoration),
    ])

    cover = make_cover()
    cover.insert(-1, NextPageTemplate("body"))
    flow = cover + make_body()

    doc.build(flow)
    print(f"Wrote {OUT}  ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    build()
