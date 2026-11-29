"""Round-3 main figures + captions (docx), embedding Figures_round3 images."""
from pathlib import Path
import docx
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'Figures_round3'
OUT = ROOT / 'Main_figures_and_captions_round3_2026-11-22.docx'

doc = Document()
st = doc.styles['Normal']; st.font.name = 'Arial'; st.font.size = Pt(10)

FIGURES = [
    ('Figure 1', 'Figure1_revised.png',
     'Figure 1. Design target for a sequential, dual-output slit layer (conceptual). '
     'a) A slit layer embedded in a proposed robotic fingertip: axial shortening U changes the axial reaction R and the transverse position of one selected region. '
     'b) Four schematic configurations I–IV show the changing beam shape and the tracked region. '
     'c) Schematic reaction–shortening response with three load-bearing windows; the sloped segments indicate descending stage-average force, and the dashed ticks are stage means, not fitted plateaux. '
     'd) A local optical or contact readout would register OFF–ON–OFF. '
     'e) Joint readout: force level and position bit are read together; the two OFF states are different equilibria, so the bit alone aliases them. '
     'Schematic only; no panel reports data. Quantitative states and events are in Figures 2–6.'),
    ('Figure 2', 'Figure2_revised.png',
     'Figure 2. Equilibrium states and the transverse return in two-slit beams. '
     'a,b) Reference RR/RL geometry; both grips fix rotation and transverse translation, the upper grip imposes U. '
     'c) Excess apertures along the selected histories. '
     'd) Mouth R, root S and carrier attachment C on each lip. '
     'e) Absolute directions and relative rotation increments. '
     'f,g) RL and RR branch projections; solid, dashed and dotted curves denote stable admissible, unstable admissible and contact-inadmissible equilibria; gold marks the selected history; E1–E3 mark releases and F the fold. '
     'h,i) Sections at U = 20 mm, one per contact chart; L2 has positive curvature but requires p₂ < 0 and is inadmissible. '
     'Inset: at E3 (upper release at U = 11.904 mm) the lower mouth returns 3.356 mm while its aperture grows by 0.193 — the return is driven by the release of a different inequality, not a re-closure. '
     'Footer: constrained energy Π(q) with c(q,U) = 0 and unilateral contact; three separate tests — stationarity, admissibility, stability; k^rel < 0 on the admitted cone means snap. '
     'The finite root search is not proven complete.'),
    ('Figure 3', 'Figure3_a_h_revised.png',
     'Figure 3. End exchange changes the opening sequence; neck width sets the delivered force. '
     'a–d) Printed RR–TrBc, RR–TcBr, RL–TrBc and RL–TcBr specimens at the labelled shortenings; TrBc places a rectangular section above and a crossbar below, TcBr exchanges them. '
     'e–h) Lower/upper head displacements normalized by the initial root span D₀: experiment (circles), beam model (solid) and FEM (dashed). '
     'e) Transfer: the model predicts the transfer input at U/D₀ = 0.192 while the experiment gives 0.114–0.118; the ratio ≈ 1.6 is confined to the fitted end compliance (Section S10.4) and is reported as a model-assessment result. '
     'f) RR–TcBr: retention. g) RL–TrBc: retention. h) RL–TcBr: accumulation. '
     'The site sequence alone does not determine which programme is realized; the end sections do, with every local slit coefficient held fixed.'),
    ('Figure 3 (continued)', 'Figure3_i_m_revised.png',
     'Figure 3 continued. Neck width as a design variable. '
     'i,j) Complete aperture-detection programmes over 289 designs per calibrated family, followed to U = 24.2 mm with A_i ≥ 0.05 defining the displayed bit; these are optical-detection states, not contact labels. '
     'RR: 241 lower-only, 42 transfer, 3 accumulation, 3 upper-only; RL: 138 lower-only, 151 accumulation. '
     'k) Normalized axial response at fixed upper-neck width 10 mm while the lower neck varies 2–10 mm. '
     'l) The same response against signed lower/upper mean-mouth translations; force and motion are plotted together but neither is read as the other. '
     'm) Fitted slopes over the common final interval U = 12–24.2 mm; the 5-mm design varies by 0.835% of its interval mean, and 2–4 mm recover while 6–10 mm decline. '
     'These are interval responses, not event drops.'),
    ('Figure 4', 'Figure4_a_g_revised.png',
     'Figure 4. The same event sequence and transverse return can accompany opposite later forces. '
     'a,b) Matched RL models with w_b = 8 mm and w_t = 6.78125 mm (teal) or 8 mm (purple): complete reaction histories and upper-mouth displacement. Both retain lower release, the OC fold and upper release, and the same sign reversal of x₂. '
     'D₂ = R₂⁻ − R₂⁺ is a comparison of branches at one input; C₂ = R₃⁻ − R₂⁺ accumulates along the recovering branch; R₃⁻ − R₂⁻ = C₂ − D₂ (Eq. 9). '
     'c) Endpoint bookkeeping: +6.39% and −9.80%. '
     'c′) The five matched paths (w_t = 6.78125, 6.8125, 6.875, 7.000, 8.000 mm) give C₂/D₂ from 1.811 to −0.030 with C₂ = D₂ at w_t = 6.9746 mm: an identical itinerary and return do not fix the ordering of trigger peaks; the later release lands at a different point of the recovering branch. '
     'd) Actual sections at the four event endpoints of the stationary continuum. '
     'e–g) Reaction–input, reaction–energy and the transverse coordinate of one material point Q: Q advances at the first transition (+1.933 mm) and returns at the second (−1.091 mm) while R and Π fall at both. '
     'At common U = 12.76 mm the two branches differ by 0.06472 mJ and 33.085 mN, and the input derivative of the energy difference reproduces the reaction difference to 10⁻¹¹–10⁻⁹ (Section S12.2).'),
    ('Figure 4 (continued)', 'Figure4_h_j_revised.png',
     'Figure 4 continued. Experimental motion and stage-average force in separately identified specimens. '
     'h) Silicone specimens 1–5 at U_jaw ≈ 14.8 mm. '
     'i) Complete measured forces; specimen 5 opens S2 → S1 → S5 and its displacement-weighted stage means descend 0.6114 → 0.3076 → 0.2095 N (−65.7%), with local reloading retained inside the stages. '
     'j) Six verified material-marker positions per specimen; in specimen 3 the M2 mark crosses its initial transverse position (−8.13 → +7.96 mm) across the S1 opening and force drop. '
     'Bars show tracking and registration sensitivity, not replicate statistics. One specimen per layout; rapid events are not resolved. These stage means and the model-side event ordering are separate claims from separate cohorts.'),
    ('Figure 5', 'Figure5.png',
     'Figure 5. Six symmetry classes of ordered assemblies of two-slit units. '
     'a) Lower–upper placement pairs (g_L, g_U) with e, r₂, m_v and m_h acting on the complete section — shape, word and state together. '
     'b) Complete force records for six measured representatives. '
     'c) All sixteen ordered placements with programme lanes; colour with solid border and grey with dashed border denote measured and transformed entries. '
     'With equivalent ends the sixteen ordered placements form six classes (4+4+2+2+2+2; Burnside confirms); fixed unequal ends leave eight, so which unit faces the driven grip is part of the problem. '
     'Ten catalogue members are pre-declared symmetry transports, not additional experiments. '
     'The independently solved C0 family gives matching-boundary residuals ≤ 6.40 × 10⁻⁴ N against driven-end transient differences of ≈ 0.10 N.'),
    ('Figure 6', 'Figure6.png',
     'Figure 6. Slit position and mouth direction select first release and the stable-stage span. '
     'a–c) RLRLR, RRLRR and RRRRR reference cores (L = 80 mm, fixed end rotation and transverse position, sites [16, y₂, 40, y₄, 64] mm); at the marked common positions the first-releasing sites are S3, S2 and S1 at U_c = 7.014, 7.784 and 11.576 mm. '
     'd–f) First-releasing site over the common position domain (729 sampled positions per map) with contours of U_c/L. '
     'g–i) Position–matching sections at y₄ = 59.2 mm with only the S2 matching coefficient changed; the ratio-0.3 design has S1 holding less initial moment than S2 yet S2 releases first, because the reserve rates cross. '
     'j) First-release input at fixed pair offset. k) Selected CCOOC-stage span in the local extension (0.903–3.548 mm). l) Complete force paths in that extension. '
     'All paths start from a checked stable all-closed state at U_core = 4 mm; release and the stability of the released motion are certified separately. Maps summarize solved designs and do not locate unsampled boundaries.'),
]

for head, img, cap in FIGURES:
    p = doc.add_paragraph(); r = p.add_run(head); r.bold = True; r.font.size = Pt(11)
    ip = doc.add_paragraph(); ip.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ip.add_run().add_picture(str(FIG / img), width=Cm(16.4))
    cp = doc.add_paragraph(cap); cp.paragraph_format.space_after = Pt(12)
    doc.add_page_break() if head != FIGURES[-1][0] else None

doc.save(OUT)
print('saved', OUT)
