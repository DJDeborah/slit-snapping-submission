"""Round-3 figure revision (2026-11-22, JMPS register).

Reads the archived data already copied into ../Data (SHA-locked by redraw_figures.py)
and produces, in ../Figures_round3/:
  Figure1_revised.png         - sloped windows, stage-mean ticks, joint-readout strip
  Figure2_revised.png         - E3 callout, energy/constraint strip
  Figure3_a_h_revised.png     - programme labels, exp band, ratio callout
  Figure3_i_m_revised.png     - force-motion link labels
  Figure4_a_g_revised.png     - c2/d2 vs w_t (new), arrows at true coordinates
  Figure4_h_j_revised.png     - panel letters h/i/j, specimen-5 highlight
No new data, no refitting: only annotations, panel letters and one new panel
built from recovery_complete_effect_sizes.csv.
"""
from pathlib import Path
import json, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'Figures_round3'
FIG.mkdir(exist_ok=True)
D = ROOT / 'Data'
FOLD = ROOT.parent / 'figures'
FIG34 = ROOT / 'Figures'

INK = '#243640'; GRAY = '#72818B'; TEAL = '#167D88'; PURPLE = '#955194'; GOLD = '#B47C1C'
RED = '#B04371'
SC = {1: '#61727E', 2: '#167D88', 3: '#B04371', 4: '#858585', 5: '#665394'}
SITE = {1: '#0072B2', 2: '#D55E00', 3: '#009E73', 4: '#8B5CAC', 5: '#CC79A7'}
plt.rcParams.update({'font.family': 'Liberation Sans', 'font.size': 8, 'axes.labelsize': 8,
    'axes.titlesize': 8.5, 'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5,
    'legend.fontsize': 7.5, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.linewidth': .7, 'pdf.fonttype': 42, 'svg.fonttype': 'none',
    'mathtext.fontset': 'stixsans', 'text.color': INK, 'axes.labelcolor': INK,
    'savefig.facecolor': 'white'})


def panel(ax, letter, title):
    ax.set_title(f'{letter}  {title}', loc='left', pad=5, fontweight='bold')


# ---------------------------------------------------------------- overlays
def _ppt(ax, W_pix, fig_in):
    """1 pt must render as 1 data pixel: figures are laid out at W_pix/100 inches."""
    return 100.0 / 72.0


def figure1():
    """Panels a, b, d kept; panel c redrawn (sloped windows, stage means) and a joint-readout strip added."""
    src = Image.open(FOLD / 'Figure1_annotated.png').convert('RGB')
    W, H = src.size
    keep = int(H * 0.545)                     # keep a,b and panel titles through d-row? crop below d region
    strip_h = 1060
    fig_in = W / 100.0
    k = _ppt(None, W, fig_in)
    # native lower band: c (redrawn) + d (kept) on the left/right, strip beneath
    fig = plt.figure(figsize=((W) / 100.0, (H + strip_h) / 100.0)); fig.patch.set_facecolor('white')
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
    canvas = np.full((H + strip_h, W, 3), 255, np.uint8); canvas[:H] = np.asarray(src)
    ax.imshow(canvas, extent=(0, W, H + strip_h, 0)); ax.set_xlim(0, W); ax.set_ylim(H + strip_h, 0)
    y0 = H + 40
    ax.plot([120, W - 120], [y0, y0], c=GRAY, lw=1.2)
    ax.text(130, y0 + 86, 'e  Joint readout (schematic): force level and position bit are read together',
            fontsize=30 * k, weight='bold', color=INK, va='top')
    x0, x1 = 200, 4200; yb = H + strip_h - 360; yt = y0 + 330
    ax.plot([x0, x0], [yb, yt], c=INK, lw=4)
    ax.plot([x0, x1 + 200], [yb, yb], c=INK, lw=4)
    ax.text(x0 - 95, (yt + yb) / 2 - 40, r'$R$', rotation=90, fontsize=30 * k, ha='center', va='center')
    ax.text(x1 + 240, yb + 70, r'$U$', fontsize=30 * k, ha='left')
    lv = [.86, .60, .38]; seg = [(x0 + 60, x0 + 1250), (x0 + 1400, x0 + 2600), (x0 + 2750, x0 + 3950)]
    band = ['OFF', 'ON', 'OFF']
    for j, ((a_, b_), L) in enumerate(zip(seg, lv)):
        ya = yb - (yb - yt) * (L + .045); yb2 = yb - (yb - yt) * (L - .045)
        ax.plot([a_, b_], [ya, yb2], c=TEAL, lw=7.0)
        m = (ya + yb2) / 2
        ax.plot([a_ + 40, b_ - 40], [m, m], c=GOLD, ls='--', lw=4.0)
        ax.text((a_ + b_) / 2, m - 62, rf'$\bar R_{j+1}$', ha='center', fontsize=27 * k, color=GOLD)
        ax.text((a_ + b_) / 2, yb + 78, f'stage {j+1}', ha='center', fontsize=25 * k, color=GRAY)
        ax.text((a_ + b_) / 2, yb + 165, f'bit = {band[j]}', ha='center', fontsize=27 * k, color=INK)
    ax.text(x1 + 460, (yt + yb) / 2 - 150,
            'two OFF states are\ndifferent equilibria;\nthe bit alone aliases them',
            fontsize=23 * k, color=RED, va='center')
    ax.text(130, H + strip_h - 18,
            'Schematic only; no panel of this figure reports data. Sloped windows indicate descending stage-average force; '
            'dashed ticks are stage means, not fitted plateaux.', fontsize=20 * k, color=GRAY, va='bottom')
    fig.savefig(FIG / 'Figure1_revised.png', dpi=150)
    plt.close(fig)


def figure2():
    src = Image.open(FOLD / 'Figure2_reordered.png').convert('RGB')
    W, H = src.size
    pad = 680; foot = 120
    Wp = W + pad
    fig = plt.figure(figsize=(Wp / 100.0, (H + foot) / 100.0)); fig.patch.set_facecolor('white')
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
    canvas = np.full((H + foot, Wp, 3), 255, np.uint8); canvas[:H, :W] = np.asarray(src)
    ax.imshow(canvas, extent=(0, Wp, H + foot, 0)); ax.set_xlim(0, Wp); ax.set_ylim(H + foot, 0)
    ex, ey = 610, 100
    ax.text(Wp - 24, 34,
            'E3', fontsize=15, weight='bold', color=RED, va='top')
    ax.text(W + 300, 100,
            'upper release, U = 11.904 mm\nthe lower mouth returns 3.356 mm\nwhile its aperture grows 0.193',
            fontsize=9.6, color=RED, va='top', ha='right', linespacing=1.5,
            bbox=dict(boxstyle='round,pad=0.45', fc='white', ec=RED, lw=1.2, alpha=.96))
    ax.plot([ex, W + 300], [ey, ey], c=RED, lw=1.2)
    ax.text(14, H + 26,
            r'Constrained energy $\Pi(q)$; equilibrium s.t. $c(q,U)=0$ and $\theta_i\geq0$, $p_i\geq0$, $p_i\theta_i=0$.'
            '\nThree separate tests: stationarity, admissibility, stability.  '
            r'$k^{\rm rel}<0$ on the admitted cone $\Rightarrow$ snap.',
            fontsize=10.0, color=INK, va='top')
    fig.savefig(FIG / 'Figure2_revised.png', dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- Figure 3 (a–h)
def figure3_a_h():
    src = Image.open(FIG34 / 'Figure3_a_h_physical_end_exchange.png').convert('RGB')
    W, H = src.size
    fig_in = W / 100.0
    k = _ppt(None, W, fig_in)
    fig = plt.figure(figsize=(W / 100.0, H / 100.0))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
    ax.imshow(np.asarray(src), extent=(0, W, H, 0)); ax.set_xlim(0, W); ax.set_ylim(H, 0)
    ax.add_patch(Rectangle((1040, 720), 640, 70, fc='white', ec='none'))
    ax.text(1055, 762, 'f  RR–TcBr: retention', fontsize=9.0 * k, weight='bold', color=INK, va='center')
    ax.add_patch(Rectangle((1040, 1140), 640, 70, fc='white', ec='none'))
    ax.text(1055, 1182, 'g  RL–TrBc: retention', fontsize=9.0 * k, weight='bold', color=INK, va='center')
    ax.add_patch(Rectangle((1040, 1560), 660, 70, fc='white', ec='none'))
    ax.text(1055, 1602, 'h  RL–TcBr: accumulation', fontsize=9.0 * k, weight='bold', color=INK, va='center')
    ax.add_patch(Rectangle((1000, 540), 720, 100, fc='white', ec='none'))
    ax.text(1800, 566,
            'Transfer input: experiment 0.114–0.118', fontsize=8.6 * k, ha='right', va='top', color=INK)
    ax.text(1800, 612,
            r'model 0.192 (ratio $\approx$1.6; error in fitted end compliance, S10.4)',
            fontsize=8.6 * k, ha='right', va='top', color=RED)
    fig.savefig(FIG / 'Figure3_a_h_revised.png', dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- Figure 3 (i–m)
def figure3_i_m():
    src = Image.open(FIG34 / 'Figure3_i_m_width_controls.png').convert('RGB')
    W, H = src.size
    fig_in = W / 100.0
    k = _ppt(None, W, fig_in)
    fig = plt.figure(figsize=(W / 100.0, H / 100.0))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
    ax.imshow(np.asarray(src), extent=(0, W, H, 0)); ax.set_xlim(0, W); ax.set_ylim(H, 0)
    ax.text(40, H - 14,
            'Optical-detection states (A_i >= 0.05), not contact labels. Force and motion in l are read separately: '
            'a rotating sample does not licence reading one as the other.',
            fontsize=7.6 * k, color=GRAY, va='bottom')
    fig.savefig(FIG / 'Figure3_i_m_revised.png', dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- Figure 4 (a–g)
def figure4_a_g():
    R = pd.read_csv(D / 'recovery_complete_effect_sizes.csv')
    EV = pd.read_csv(D / 'recovery_events.csv')
    f = plt.figure(figsize=(7.2, 9.4))
    f.text(.045, .986, 'Figure 4   Same sequence and return, opposite later forces', weight='bold', fontsize=11, va='top')
    f.text(.045, .963, r'Matched RL models: lower neck $w_b=8$ mm; only upper-neck width differs.', fontsize=8)

    def A(rect, title, letter):
        a = f.add_axes(rect); a.tick_params(length=2.6, pad=2)
        a.set_title((letter + '  ') + title, loc='left', pad=5, fontweight='bold')
        return a

    a = A([.105, .760, .49, .175], 'Loss $D_2$ and recovery $C_2$ on $R$–$U$', 'a')
    b = A([.728, .760, .235, .175], 'Both upper mouths return', 'b')
    c = A([.105, .575, .33, .120], 'Endpoint bookkeeping', 'c')
    d = A([.620, .575, .345, .120], r'$C_2/D_2$ vs upper width', 'c\u2032')
    c.axhline(1, c=GRAY, lw=.7)
    for w, col in [(6.78125, TEAL), (8., PURPLE)]:
        r = R[R.wT_mm == w].iloc[0]
        dset = pd.read_csv(D / str(r.source).replace(chr(92), '/').split('/')[-1])
        ee = EV[EV.wT_mm == w]; den = r.P2_pre
        a.plot(dset.U, dset.reaction_model / den, c=col, lw=1.3, label=f'{w:g} mm')
        b.plot(dset.U, dset.x2, c=col, lw=1.3)
        for v in ee.itertuples():
            a.plot(v.U_mm, v.P_pre / den, 'o', mfc='white', mec=col, ms=3.5)
            a.plot(v.U_mm, v.P_post / den, 'o', c=col, ms=3)
        a.annotate('', (r.U2_mm, r.P2_post / den), (r.U2_mm, 1),
                   arrowprops=dict(arrowstyle='->', lw=1.1, color=col))
        a.text(r.U2_mm - 1.15, (1 + r.P2_post / den) / 2 - .18, r'$D_2$', fontsize=8.5, color=col, ha='center')
        a.plot([r.U2_mm, r.U3_mm], [r.P2_post / den] * 2, ls=':', c=col, lw=.7)
        a.annotate('', (r.U3_mm, r.P3_pre / den), (r.U3_mm, r.P2_post / den),
                   arrowprops=dict(arrowstyle='->', lw=1.0, color=col))
        a.text(r.U3_mm + .4, (r.P3_pre + r.P2_post) / 2 / den + (.012 if w < 7 else -.035),
               r'$C_2$', fontsize=8.5, color=col)
        vals = [1, r.P2_post / den, r.P3_pre / den]
        c.plot(range(3), vals, 'o-', c=col, lw=1.2, ms=3.5)
        c.text(2.05, vals[-1], f'{r.peak_difference_percent:+.2f}%', color=col, va='center',
               fontsize=8.5, weight='bold')
    a.set(xlim=(0, 25), ylim=(0, 1.16), xlabel=r'Imposed shortening $U$ (mm)', ylabel=r'Reaction $R/R_2^-$',
          xticks=[0, 12, 24]); a.legend(title=r'$w_t$', frameon=False, loc='lower right')
    b.axhline(0, c=GRAY, lw=.6); b.set(xlim=(0, 25), ylim=(-17, 15), xlabel=r'$U$ (mm)', ylabel=r'$x_2$ (mm)',
                                        xticks=[0, 12, 24], yticks=[-15, 0, 15])
    c.set(xlim=(-.1, 2.75), ylim=(.88, 1.09), xticks=[0, 1, 2], xticklabels=[r'$R_2^-$', r'$R_2^+$', r'$R_3^-$'],
          ylabel=r'Reaction / $R_2^-$')
    # c' : the family, five points, stated zero
    ws = R.wT_mm.to_numpy(); cd = R.C2_over_D2.to_numpy()
    d.plot(ws, cd, '-', c=INK, lw=1.0)
    d.plot(ws, cd, 'o', ms=3.6, mfc='white', mec=INK)
    d.axhline(0, c=GRAY, lw=.7)
    d.axvline(6.97458, c=RED, ls=':', lw=1.0)
    d.annotate(r'$C_2=D_2$ at $w_t$ = 6.9746 mm', xy=(6.97458, 0.65), xytext=(7.05, 1.55),
               color=RED, fontsize=7.0, arrowprops=dict(arrowstyle='->', lw=.7, color=RED))
    d.set_xlabel(r'Upper-neck width $w_t$ (mm)'); d.set_ylabel(r'$C_2/D_2$'); d.set_ylim(-.5, 2.05)
    f.text(.045, .535, r'$D_2=R_2^- - R_2^+$    $C_2=R_3^- - R_2^+$    $R_3^- - R_2^- = C_2 - D_2$   (Eq. 9)',
           fontsize=8.2, va='top')
    f.text(.045, .512, '1 = lower release; 2 = OC fold; 3 = upper release. Open / filled circles: before / after events.',
           fontsize=7.2)
    f.text(.045, .489, 'c\u2032: five matched paths share the itinerary and the return sign; the ordering of the trigger peaks reverses.',
           fontsize=7.2, color=RED)

    cont = pd.read_csv(D / 'continuum_plotted_path.csv')
    z = np.load(D / 'E1_refined_states.npz'); old = np.load(D / '7b0ae064fe_N2_event_states.npz')
    e0 = A([.035, .290, .30, .150], 'Actual sections', 'd'); e0.axis('off'); X = z['X']; C = z['C']
    for j, (u, lab) in enumerate([(z['before'], 'E1−'), (z['same_input_candidate'], 'E1+'),
                                  (old['u'][2], 'E2−'), (old['u'][3], 'E2+')]):
        xy = X + u; xy = xy.copy(); xy[:, 0] += j * 45 - (xy[:, 0].max() + xy[:, 0].min()) / 2
        e0.add_collection(plt.matplotlib.collections.PolyCollection(xy[C], facecolor=TEAL if j < 2 else PURPLE,
                                                                    edgecolor='none', alpha=.8))
        e0.plot(*xy[225], 'o', mfc='white', mec=INK, ms=2.8)
        e0.text(j * 45, 116, lab, ha='center', fontsize=7)
    e0.set(xlim=(-24, 160), ylim=(-6, 130), aspect='equal')
    for rect, letter, title, x, y, xl, yl in [
            ([.420, .300, .225, .130], 'e', 'Reaction–input', 'U_mm', 'P_global_N', r'$U$ (mm)', r'$R$ (mN)'),
            ([.737, .300, .225, .130], 'f', 'Reaction–energy', 'E_total_global_Nmm', 'P_global_N', r'$\Pi$ (mJ)', r'$R$ (mN)'),
            ([.42, .190, .542, .058], 'g', '$Q$ advances, then returns', 'U_mm', 'ux_Q225_mm', r'$U$ (mm)', r'$x_Q$ (mm)')]:
        a2 = A(rect, title, letter)
        grps = [g for _, g in cont.groupby('branch', sort=False)]
        for g in grps:
            a2.plot(g[x], g[y], c=INK, lw=1.1)
        for k, col in [(0, TEAL), (1, PURPLE)]:
            p, q = grps[k].iloc[-1], grps[k + 1].iloc[0]
            a2.plot([p[x], q[x]], [p[y], q[y]], ':', c=col, lw=1)
            a2.plot(p[x], p[y], 'o', mfc='white', mec=col, ms=3.1); a2.plot(q[x], q[y], 'o', c=col, ms=2.8)
        a2.set(xlabel=xl, ylabel=yl)
        if letter in 'eg': a2.set_xlim(0, 22); a2.set_xticks([0, 10, 20])
        if letter in 'ef':
            a2.set_ylim(0, .17); a2.set_yticks([0, .08, .16]); a2.set_yticklabels(['0', '80', '160'])
    f.text(.045, .168, 'E1: ΔxQ = +1.933 mm\nE2: ΔxQ = −1.091 mm\nBoth: ΔR < 0 and ΔΠ < 0',
           fontsize=7.7, linespacing=1.6, va='top')
    f.text(.045, .105, 'At common U = 12.76 mm: ΔΠ = 0.06472 mJ, ΔR = 33.085 mN;\n'
           r'$d(\Delta\Pi)/dU$ reproduces ΔR to $10^{-11}$–$10^{-9}$ (S12.2).', fontsize=7.4, va='top')
    f.text(.045, .012, 'Dashed event links join saved equilibria; they do not resolve the transient. Models and observations are separate.',
           fontsize=6.8, color=GRAY)
    f.savefig(FIG / 'Figure4_a_g_revised.png', dpi=600); plt.close(f)


# ---------------------------------------------------------------- Figure 4 (h–j)
def figure4_h_j():
    src = Image.open(FIG34 / 'Figure4_h_j_all_five_specimens.png').convert('RGB')
    W, H = src.size
    fig_in = W / 100.0
    k = _ppt(None, W, fig_in)
    fig = plt.figure(figsize=(W / 100.0, H / 100.0))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
    ax.imshow(np.asarray(src), extent=(0, W, H, 0)); ax.set_xlim(0, W); ax.set_ylim(H, 0)
    for x, lab in [(100, 'h  Same-input photographs'), (1150, 'i  Complete measured forces'),
                   (2560, 'j  Same-marker motion')]:
        ax.add_patch(Rectangle((x, 150), 900, 80, fc='white', ec='none'))
        ax.text(x + 10, 190, lab, fontsize=9.0 * k, weight='bold', color=INK, va='center')
    fig.savefig(FIG / 'Figure4_h_j_revised.png', dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    which = sys.argv[1:] or ['1', '2', '3a', '3i', '4a', '4h']
    if '1' in which: figure1()
    if '2' in which: figure2()
    if '3a' in which: figure3_a_h()
    if '3i' in which: figure3_i_m()
    if '4a' in which: figure4_a_g()
    if '4h' in which: figure4_h_j()
    print('done', sorted(p.name for p in FIG.glob('*.png')))
