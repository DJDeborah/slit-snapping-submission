"""Builds the presentation deck (JMPS narrative, 16:9) from Figures_round3.

Output: ../Slides_JointReadout_2026-11-22.pptx (+ PDF via LibreOffice when available).
"""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'Figures_round3'
OUT = ROOT / 'Slides_JointReadout_2026-11-22.pptx'

INK = RGBColor(0x24, 0x36, 0x40); GRAY = RGBColor(0x72, 0x81, 0x8B)
TEAL = RGBColor(0x16, 0x7D, 0x88); PURPLE = RGBColor(0x95, 0x51, 0x94)
GOLD = RGBColor(0xB4, 0x7C, 0x1C); RED = RGBColor(0xB0, 0x43, 0x71)
WHITE = RGBColor(0xFF, 0xFF, 0xFF); PALE = RGBColor(0xF4, 0xF6, 0xF7)

prs = Presentation()
prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = prs.slide_width, prs.slide_height


def tb(slide, x, y, w, h, text, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT, italic=False, spacing=1.0):
    box = slide.shapes.add_textbox(x, y, w, h); tf = box.text_frame; tf.word_wrap = True
    lines = text.split('\n')
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = ln
        if ln == '': p.text = ' '
        p.alignment = align; p.line_spacing = spacing
        for r in p.runs:
            r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
            r.font.color.rgb = color; r.font.name = 'Arial'
    return box


def pic(slide, path, x, y, w, h, border=True):
    im = Image.open(path); iw, ih = im.size; s = min(w / iw, h / ih)
    nw, nh = int(iw * s), int(ih * s)
    px = x + (w - nw) // 2; py = y + (h - nh) // 2
    p = slide.shapes.add_picture(str(path), px, py, nw, nh)
    if border:
        p.line.color.rgb = RGBColor(0xD5, 0xDB, 0xDF); p.line.width = Pt(0.75)
    return p


def head(slide, kicker, title, accent=TEAL):
    bar = slide.shapes.add_shape(1, 0, 0, Inches(0.14), H)
    bar.fill.solid(); bar.fill.fore_color.rgb = accent; bar.line.fill.background()
    tb(slide, Inches(0.38), Inches(0.24), Inches(9), Inches(0.3), kicker, 12, True, accent)
    tb(slide, Inches(0.38), Inches(0.52), Inches(12.4), Inches(0.9), title, 24, True, INK)


def note(slide, text, y=6.55):
    tb(slide, Inches(0.38), Inches(y), Inches(12.5), Inches(0.75), text, 11, False, GRAY)


def foot(slide, n):
    tb(slide, Inches(12.3), Inches(7.05), Inches(0.8), Inches(0.3), str(n), 11, False, GRAY, PP_ALIGN.RIGHT)


# 1 -------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 1
tb(s, Inches(0.8), Inches(0.7), Inches(11.5), Inches(0.5), 'Sequential force drops with transverse return from interacting slit instabilities', 13, True, TEAL)
tb(s, Inches(0.8), Inches(1.15), Inches(11.5), Inches(1.4), 'One constrained energy, two solution selectors,\nthree countable force quantities', 34, True, INK)
tb(s, Inches(0.8), Inches(2.9), Inches(10.5), Inches(0.6), 'Same event sequence — same transverse return — yet the next pre-event force rises by 6.39% or falls by 9.80%.', 18, False, RED)
pic(s, FIG.parent / 'Figure4_top_crop.png', Inches(0.6), Inches(3.5), Inches(7.2), Inches(3.7))
tb(s, Inches(7.55), Inches(3.7), Inches(5.1), Inches(2.6),
   'Three questions this deck answers\n\n'
   '1  Where does the model/FEM mismatch come from?\n'
   '2  How many constraint equations, and what does a single-cut model lack?\n'
   '3  What do loss, recovery and stage mean each measure — and what is new when they appear together?', 14, False, INK, spacing=1.15)
tb(s, Inches(7.55), Inches(6.35), Inches(5.1), Inches(0.6), 'Dijia Zhong · Jaehyung Ju — Global College, SJTU', 12, False, GRAY)
foot(s, n)

# 2 -------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 2
head(s, 'Background — and what is not new', 'Three known results frame the question; none of them is re-claimed')
cols = [
    (TEAL, 'Serial multistability', 'Units snap one at a time; the force drops, rebuilds, then stays. Nothing moves backward by itself.', '[1–3]'),
    (PURPLE, 'Hysterons and curved beams', 'A later event can flip an earlier element back — while the force falls.', '[4,5]'),
    (GOLD, 'Slit beams', 'Two cuts already show cooperative/antagonistic opening, position maps and an S-shaped three-slit reversal.', '[11]'),
]
x0 = 0.55
for i, (c, t, b, ref) in enumerate(cols):
    x = Inches(x0 + i * 4.25)
    bx = s.shapes.add_shape(1, x, Inches(1.75), Inches(3.95), Inches(3.6))
    bx.fill.solid(); bx.fill.fore_color.rgb = PALE; bx.line.color.rgb = c; bx.line.width = Pt(1.5)
    tb(s, x + Inches(0.22), Inches(1.95), Inches(3.5), Inches(0.5), t, 18, True, c)
    tb(s, x + Inches(0.22), Inches(2.55), Inches(3.5), Inches(2.2), b, 14, False, INK, spacing=1.2)
    tb(s, x + Inches(0.22), Inches(4.85), Inches(3.5), Inches(0.4), ref, 13, True, GRAY)
tb(s, Inches(0.55), Inches(5.55), Inches(12.2), Inches(0.9),
   'Open: which contact releases first in a multi-slit beam; whether release and snapping are one event; whether the transverse return fixes the force that follows.', 17, True, INK)
note(s, 'Not new: interaction, reversal, position maps. The contribution is the calculus that separates release, curvature, loss, recovery and stage mean.')
foot(s, n)

# 3 -------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 3
head(s, 'Formulation', 'One stored energy; compatibility by 2 scalars, contact by n unilateral inequalities')
pic(s, FIG / 'Figure2_reordered.png' if (FIG / 'Figure2_reordered.png').exists() else FIG / 'Figure2_revised.png', Inches(0.35), Inches(1.45), Inches(8.1), Inches(4.6))
tb(s, Inches(8.65), Inches(1.5), Inches(4.3), Inches(4.2),
   'Π(q) = bending/stretching of segments\n'
   '        + lip–section alignment + opening laws\n\n'
   'c(q, U) = 0          two scalar equations\n'
   'θᵢ ≥ 0, pᵢ ≥ 0, pᵢθᵢ = 0     one per slit\n\n'
   'R = λ_y from the same stationary problem;\n'
   'no −PU term under displacement control.\n\n'
   'pᵢ is a contact moment (N·mm), not a\npressure and not the grip force.', 14, False, INK, spacing=1.2)
note(s, 'Every coefficient is fixed once and does not change with the contact set — nothing in the model switches laws at an event.')
foot(s, n)

# 4 -------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 4
head(s, 'Question 1 — the FEM / analytical mismatch', 'One genuine mismatch; the other four reported differences are definitions', accent=PURPLE)
rows = [
    ('RR–TrBc transfer input', 'exp. 0.114–0.118 vs beam model 0.192 (U/D₀)', 'genuine: ratio ≈ 1.6', RED),
    ('E2 force vs energy', 'ΔR = 33.230 mN, ΔΠ = 68.535 μJ', 'not a mismatch: endpoints at different U (input work between)', GRAY),
    ('common-U check', '33.085 mN at U = 12.76 mm', 'not a mismatch: different quantity (0.44% apart)', GRAY),
    ('five-slit scale E_ref', '0.779997 MPa', '9Kμ/(3K+μ) = 0.7799971 with ν = 0.49: exact', GRAY),
    ('“~10⁻⁵ mm” margin', 'source gives 7.2×10⁻⁸ → 10⁻⁴ mm threshold', 'transcription slip; source value now quoted', GRAY),
]
y = 1.75
for a, b, c, col in rows:
    bx = s.shapes.add_shape(1, Inches(0.5), Inches(y), Inches(12.3), Inches(0.82))
    bx.fill.solid(); bx.fill.fore_color.rgb = PALE; bx.line.fill.background()
    tb(s, Inches(0.7), Inches(y + 0.10), Inches(3.0), Inches(0.6), a, 14, True, INK)
    tb(s, Inches(3.7), Inches(y + 0.10), Inches(4.6), Inches(0.6), b, 12.5, False, INK)
    tb(s, Inches(8.5), Inches(y + 0.10), Inches(4.2), Inches(0.6), c, 12.5, True, col)
    y += 0.90
note(s, 'Action: (i) state E_ref ≡ 9Kμ/(3K+μ) explicitly in S10.1 — it shows transfer is not a fitted stiffness; '
        '(ii) caption the E2 energy gap as input work; (iii) one-dimensional sensitivity scan of the fitted end compliance '
        'to show 0.192 → 0.114–0.118 is reachable without touching the slit law.', y=6.35)
foot(s, n)

# 5 -------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 5
head(s, 'Question 2 — how many constraint equations', 'Two kinematic scalars + one inequality per slit; N = 2 gives four, five slits give seven', accent=GOLD)
items = [
    ('Kinematic', 'c(q, U) = 0: 2 scalar equations (x, y) with multipliers λ; R = λ_y; nodal expansion → 2 per slit'),
    ('Unilateral contact', 'θᵢ = ϑᵢ − ϑᵢᶜ ≥ 0 with pᵢ ≥ 0, pᵢθᵢ = 0: N scalar inequalities; contact angle ϑᵢᶜ from tip–line intersection'),
    ('Charts', '2^N active sets; two-slit: 4 charts, 27/31 roots, 10/5 admissible, 3/1 stable at U = 20 mm; five-slit: 32 charts scanned'),
    ('Along a branch', 'dpᵢ/dU from implicit differentiation; release = pᵢ = 0; snapping decided by k^rel on the admitted cone'),
]
y = 1.5
for t, b in items:
    bxx = s.shapes.add_shape(1, Inches(0.5), Inches(y), Inches(12.3), Inches(0.95))
    bxx.fill.solid(); bxx.fill.fore_color.rgb = PALE; bxx.line.fill.background()
    tb(s, Inches(0.7), Inches(y + 0.12), Inches(2.6), Inches(0.7), t, 15, True, GOLD)
    tb(s, Inches(3.35), Inches(y + 0.12), Inches(9.2), Inches(0.7), b, 12.5, False, INK, spacing=1.1)
    y += 1.05
tb(s, Inches(0.5), Inches(5.85), Inches(12.3), Inches(0.8),
   'A single-cut model holds the slit CLOSED instead of holding its faces APART: one inequality, no cross term, no H_zz Schur — Eq. (8) has no counterpart there.', 15, True, RED)
note(s, 'Constraint count is therefore not one object but three layers — stationarity (2 eq.), admissibility (N ineq.), stability (sign of a Schur complement).', y=6.6)
foot(s, n)

# 6 -------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 6
head(s, 'Question 2 — what the single-cut model cannot express', 'Interaction and release stability are two readings of one condensed Hessian')
tb(s, Inches(0.55), Inches(1.5), Inches(6.0), Inches(4.6),
   'Relax z once (envelope theorem):\n\n'
   '   K = Φ_θθ − Φ_θz H_zz⁻¹ Φ_zθ\n'
   '   c_θU = Φ_θU − Φ_θz H_zz⁻¹ Φ_zU\n\n'
   'Open {1}, closed {2}:\n\n'
   '   dp₂/dU = c₂U − K₂₁ K₁₁⁻¹ c₁U        Eq. (8)\n\n'
   '• K₂₁ ≠ 0 although the direct slit-law\n  cross coefficient vanishes — the carrier\n  transmits it.\n'
   '• sign(K₂₁) inherits −k_α σ/2: the mouth\n  word enters once, locally.\n'
   '• k^open (Eq. 6) is the same Schur block.', 15, False, INK, spacing=1.25)
bx = s.shapes.add_shape(1, Inches(6.9), Inches(1.6), Inches(5.9), Inches(4.3))
bx.fill.solid(); bx.fill.fore_color.rgb = PALE; bx.line.color.rgb = TEAL; bx.line.width = Pt(1.25)
tb(s, Inches(7.15), Inches(1.8), Inches(5.4), Inches(3.9),
   'State-resolved decomposition at U = 6 mm, w_b = 8 mm\n(units 10⁻⁴ rad⁻¹ mm⁻¹)\n\n'
   'RR  w_t = 3:  −1.9863  +1.6379  →  −0.3483\n'
   'RR  w_t = 5:  −0.8025  +1.3439  →  +0.5415\n'
   'RL   w_t = 3:  +2.3382  −1.6168  →  +0.7214\n'
   'RL   w_t = 5:  +1.9496  −2.2817  →  −0.3321\n\n'
   'Opening-induced term keeps the orientation-\ndictated sign; the total reverses within each\nfamily between neighbouring neck widths.', 13.5, False, INK, spacing=1.2)
note(s, 'Interventions: suppressing carrier curvature moves RL upper release 11.904 → 8.949 mm; one curved element per span recovers it to 0.082 mm.')
foot(s, n)

# 7 -------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 7
head(s, 'Event theory', 'Release, fold, snapping are three separate certificates — and the RL unit shows all three')
tb(s, Inches(0.5), Inches(1.45), Inches(6.0), Inches(4.9),
   'Release     pⱼ = 0 on a regular branch\n'
   'Snapping    k^rel < 0 on the admitted cone\n'
   'Fold        singular point at constant contact set\n\n'
   'RR  E1 = 2.475 mm  smooth (k^rel > 0)\n'
   'RL   E2 = 2.985 mm  release, snap\n'
   '     F  = 3.015 mm  interior fold (0.030 mm later)\n'
   'RL   E3 = 11.904 mm  upper release; lower mouth\n'
   '     returns 3.356 mm while A₁ grows 0.193\n\n'
   'The backward stroke is driven by the release of\n'
   'a DIFFERENT inequality — not a re-closure.\n\n'
   'Neck control: with RL laws fixed and w_t: 8 → 4 mm,\n'
   'the lower release turns continuous over 0.704 mm;\n'
   'sign change at w_t = 5.265 mm.', 15, False, INK, spacing=1.25)
pic(s, FIG / 'Figure2_revised.png', Inches(6.7), Inches(1.5), Inches(6.3), Inches(4.9))
foot(s, n)

# 8 -------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 8
head(s, 'Question 3 — three force quantities', 'Loss, recovery, stage mean: definitions first, then the counterexample')
pic(s, FIG / 'Figure4_a_g_revised.png', Inches(0.3), Inches(1.35), Inches(6.6), Inches(5.9))
tb(s, Inches(7.1), Inches(1.55), Inches(5.9), Inches(5.5),
   'Loss   Dₘ = Rₘ⁻ − Rₘ⁺\n        comparison of two branches at fixed U\n\n'
   'Recovery   Cₘ = Rₘ₊₁⁻ − Rₘ⁺\n        two points on one recovering branch\n\n'
   'Identity  Rₘ₊₁⁻ − Rₘ⁻ = Cₘ − Dₘ   (Eq. 9)\n\n'
   'Stage mean  R̄ₘ = (1/|Jₘ|) ∫ R dU\n        interval average; allows local rises\n\n'
   'At common U:  ΔΠ = 0.06472 mJ, ΔR = 33.085 mN;\n'
   'd(ΔΠ)/dU reproduces ΔR to 10⁻¹¹–10⁻⁹.\n\n'
   'Softening between events: k_U = K_b − cᵀH_aa⁻¹c;\n'
   '244/244 states turn positive when both opening\n'
   'increments are held (115 + 129); holding only Q\n'
   'works on B1 and never on B2.', 14, False, INK, spacing=1.22)
foot(s, n)

# 9 -------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 9
head(s, 'Question 3 — the counterexample', 'Return does not fix the next force level; five matched paths reverse the ordering')
pic(s, FIG.parent / 'Figure4_top_crop.png', Inches(6.0), Inches(1.6), Inches(7.1), Inches(4.6))
tb(s, Inches(0.5), Inches(1.55), Inches(5.7), Inches(4.6),
   'Five RL paths: w_b = 8 mm,\nw_t = 6.78125, 6.8125, 6.875, 7.000, 8.000 mm\n\n'
   'Same itinerary: lower release → OC fold →\n'
   'upper release.  Same sign reversal of x₂.\n\n'
   'C₂/D₂ spans 1.811 → −0.030;\n'
   'C₂ = D₂ at w_t = 6.9746 mm.\n\n'
   'Pre-event force at the two ends: +6.39% and −9.80%.\n\n'
   'A later release lands at a different point of the\n'
   'recovering branch; recovery is a destination-\n'
   'branch property, not a stroke property.', 15, False, INK, spacing=1.25)
note(s, 'What is not claimed: that this ordering decides experimental stage means — a separate cohort answers that separately.')
foot(s, n)

# 10 ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 10
head(s, 'Physical cohort — a separate question, a separate answer', 'One specimen per layout: stage means descend; the marker crosses its reference')
pic(s, FIG / 'Figure4_h_j_revised.png', Inches(0.3), Inches(1.35), Inches(8.2), Inches(4.95))
tb(s, Inches(8.8), Inches(1.6), Inches(4.2), Inches(4.9),
   'Specimen 5:  S2 → S1 → S5\n'
   'stage means  0.6114 → 0.3076 → 0.2095 N\n'
   '(−65.7%); local rises retained inside stages\n\n'
   'Specimen 3:  mark M2 crosses its initial\n'
   'position, −8.13 → +7.96 mm, across the\n'
   'S1 opening and force drop\n\n'
   'Resolved losses per specimen: 1/3/2/1/3\n\n'
   'Bounds: one specimen per layout; six verified\n'
   'marker positions; rapid event unresolved.', 13.5, False, INK, spacing=1.2)
note(s, 'The model comparison does not test these numbers; the records do not test the model ordering. Two claims, two cohorts, no pooling.')
foot(s, n)

# 11 ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 11
head(s, 'Symmetry', 'Visible word does not fix the problem; the ordered placement pair does')
pic(s, FIG / 'Figure5.png', Inches(0.3), Inches(1.35), Inches(8.6), Inches(4.95))
tb(s, Inches(9.15), Inches(1.6), Inches(3.9), Inches(4.8),
   'D₂ = {e, r₂, m_v, m_h} acts on the whole\n'
   'section: shape, word and state together.\n\n'
   '16 ordered placements → 6 classes\n'
   '(4+4+2+2+2+2); Burnside confirms.\n\n'
   'Fixed unequal ends → 8 classes:\n'
   'which unit faces the driven grip is physics.\n\n'
   '10 of 16 catalogue members are declared\n'
   'symmetry transports — not experiments.\n\n'
   'C0 check: matching-boundary residual\n'
   '≤ 6.40 × 10⁻⁴ N vs ≈ 0.10 N driven-end\n'
   'transient differences.', 13, False, INK, spacing=1.2)
note(s, 'Class matrix re-ordered lower-first: rows read A E B F / C A D B / B F A E / D B C A; operation labels e, m_v, m_h.')
foot(s, n)

# 12 ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 12
head(s, 'Selection — position and direction', 'Common local laws, three direction patterns, three different winners')
pic(s, FIG / 'Figure6.png', Inches(0.3), Inches(1.35), Inches(8.6), Inches(4.95))
tb(s, Inches(9.15), Inches(1.6), Inches(3.9), Inches(4.9),
   'Same sites [16, 32.4, 40, 49.2, 64] mm;\n'
   'three words → S3, S2, S1 first, at\n'
   '7.014, 7.784, 11.576 mm.\n\n'
   'Not the weakest link: at matching ratio 0.3\n'
   'S1 holds less initial reserve than S2, yet S2\n'
   'releases first — the reserve rates cross.\n\n'
   'Stability split: every single-site S1/S5 first\n'
   'release opens stably; all joint S1+S5 and all\n'
   '34 centre-wins snap (37 of 729).\n\n'
   'Stable stage: RLRLR CCOOC for 1.708 mm\n'
   '(1.708058), 0.997–1.050 N; spans 0.903–3.548\n'
   'mm over the local extension.', 12.5, False, INK, spacing=1.18)
note(s, 'Prepared-state maps, not virgin loading routes; near exchange boundaries competing moments differ by ~10⁻⁴ mm — not a manufacturing tolerance.')
foot(s, n)

# 13 ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 13
head(s, 'Three design levers', 'Where it opens · how it opens · how much load it carries — set by different derivatives')
cols = [
    (TEAL, '1  Where', 'First site = zero of the moment history.\nPosition and mouth word select; the initial reserve does not.'),
    (PURPLE, '2  How', 'Release curvature k^rel on the admitted cone.\nEnd sections move smooth ↔ snap without touching the slit law.'),
    (GOLD, '3  How much', 'Dₘ lost, Cₘ recovered; stage mean R̄ₘ.\nDestination branch sets recovery; the stroke does not.'),
]
for i, (c, t, b) in enumerate(cols):
    x = Inches(0.55 + i * 4.25)
    bx = s.shapes.add_shape(1, x, Inches(1.7), Inches(3.95), Inches(3.2))
    bx.fill.solid(); bx.fill.fore_color.rgb = PALE; bx.line.color.rgb = c; bx.line.width = Pt(1.5)
    tb(s, x + Inches(0.22), Inches(1.9), Inches(3.5), Inches(0.5), t, 20, True, c)
    tb(s, x + Inches(0.22), Inches(2.55), Inches(3.5), Inches(2.1), b, 14, False, INK, spacing=1.2)
tb(s, Inches(0.55), Inches(5.35), Inches(12.3), Inches(1.2),
   'To design a slit beam: determine which configurations it visits, how far the tracked region moves at each transition, '
   'and how much axial force it carries between transitions — three objectives, three derivatives, one energy.', 17, True, INK)
foot(s, n)

# 14 ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 14
head(s, 'What is established, what is bounded', 'Every caveat names its panel or its cohort')
est = ('Established\n'
       '• Release ≠ fold ≠ snap; three tests (Fig. 2)\n'
       '• Ends rewrite the programme with frozen laws (Fig. 3)\n'
       '• Loss/recovery bookkeeping (Fig. 4a–c; Eq. 9)\n'
       '• Return insufficient: five matched paths (Fig. 4c′)\n'
       '• Stage means descend, separate cohort (Fig. 4h–j)\n'
       '• Six classes under full transformations (Fig. 5)\n'
       '• First site from moment histories (Fig. 6)')
bnd = ('Bounded\n'
       '• One specimen per layout; no cycling/rate data\n'
       '• Five-slit forces use a reference scale, not fitted to silicone\n'
       '• Prepared-state maps, not virgin loading routes\n'
       '• One barrier mesh-dependent; transients unresolved\n'
       '• RR–TrBc timing displaced by ≈1.6 (Fig. 3e; S10.4)\n'
       '• Readout strip conceptual; sensor not tested (Fig. 1e)')
tb(s, Inches(0.6), Inches(1.6), Inches(6.0), Inches(4.8), est, 14.5, False, INK, spacing=1.3)
tb(s, Inches(6.9), Inches(1.6), Inches(6.0), Inches(4.8), bnd, 14.5, False, RED, spacing=1.3)
foot(s, n)

# 15 ------------------------------------------------------------------
s = prs.slides.add_slide(BLANK); n = 15
head(s, 'One slide answer to the three questions', '')
tb(s, Inches(0.6), Inches(1.5), Inches(12.2), Inches(5.0),
   '1  Mismatch.  Genuine only for RR–TrBc timing (0.192 vs 0.114–0.118, ratio ≈ 1.6). The 33.230 vs 33.085 mN and the 68.5 μJ gaps are different-U vs same-U accounting, not model error. E_ref = 0.779997 MPa = 9Kμ/(3K+μ) exactly.\n\n'
   '2  Constraints.  2 kinematic scalars + n unilateral inequalities (N+2; nodal 2+2n), with 2^N contact charts; single-cut models carry one closed-slit constraint, no cross term, no Schur — Eq. (8) and the interaction they study here do not exist there.\n\n'
   '3  Force/motion.  A stroke sign says nothing about Dₘ; Cₘ is set by the destination branch; five matched paths with identical sequence and return span C₂/D₂ = 1.811 → −0.030. Together, they make first site, release route and force level three independent design levers — the contribution of the paper.', 16, False, INK, spacing=1.35)
foot(s, n)

prs.save(OUT)
print('saved', OUT)
