"""Plot existing saved states; no solve, fit, filtering or field interpolation."""
from pathlib import Path
import csv
import hashlib
import json
import shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
SOURCE = Path(r'F:\CodexOutputs\项目演化审查\板书框架重构_20261023\证据补充\fixed_node225_existing_equilibrium_path.csv')
REGISTRATION = SOURCE.with_suffix('.json')
INPUT = HERE / 'force_point_path_source.csv'
REG_COPY = HERE / 'force_point_path_source_registration.json'
HERE.mkdir(parents=True, exist_ok=True)
shutil.copy2(SOURCE, INPUT)
shutil.copy2(REGISTRATION, REG_COPY)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text(encoding='utf-8-sig'))
records = list(csv.DictReader(INPUT.open(encoding='utf-8-sig', newline='')))
reg = read(REG_COPY)
keys = ['U_mm', 'P_N', 'ux_Q_mm', 'uy_Q_mm', 'x_Q_mm', 'y_Q_mm']
d = {k: np.array([float(r[k]) for r in records]) for k in keys}
assert len(records) == 267
assert np.all(np.diff(d['U_mm']) > 0)
assert all(r['positive_definite'].lower() == 'true' for r in records)
assert reg['node_index_zero_based'] == 225
assert sha(SOURCE) == sha(INPUT)

# Check the displayed values against every original curve/state record.
native = {}
errors = {'input_mm': 0.0, 'force_N': 0.0, 'node_displacement_mm': 0.0}
for i, r in enumerate(records):
    path = Path(r['source_curve'])
    if str(path) not in native:
        states_path = path.with_name('states.npz')
        native[str(path)] = (read(path), np.load(states_path)['U'], states_path)
    curve, states, _ = native[str(path)]
    j = int(r['source_frame'])
    errors['input_mm'] = max(errors['input_mm'], abs(float(curve[j]['U']) - d['U_mm'][i]))
    errors['force_N'] = max(errors['force_N'], abs(float(curve[j]['force']) - d['P_N'][i]))
    u = states[j].reshape(-1, 2)[225]
    errors['node_displacement_mm'] = max(errors['node_displacement_mm'], float(np.max(abs(u - [d['ux_Q_mm'][i], d['uy_Q_mm'][i]]))))
assert max(errors.values()) < 1e-12
reference = np.asarray(reg['reference_X_mm'])
assert np.max(abs(d['x_Q_mm'] - reference[0] - d['ux_Q_mm'])) < 1e-12
assert np.max(abs(d['y_Q_mm'] - reference[1] - d['uy_Q_mm'])) < 1e-12

events = []
for label, pair, color in [('E1', (4.84, 5.06), '#A66B00'), ('E2', (12.87550, 12.87561), '#7053A4')]:
    indices = [int(np.flatnonzero(np.isclose(d['U_mm'], u, rtol=0, atol=1e-9))[0]) for u in pair]
    a, b = indices
    assert b == a + 1
    events.append({'label': label, 'indices_zero_based': indices, 'color': color, 'U_minus_mm': float(d['U_mm'][a]), 'U_plus_mm': float(d['U_mm'][b]), 'delta_U_mm': float(d['U_mm'][b] - d['U_mm'][a]), 'P_minus_N': float(d['P_N'][a]), 'P_plus_N': float(d['P_N'][b]), 'delta_P_N': float(d['P_N'][b] - d['P_N'][a]), 'x_minus_mm': float(d['x_Q_mm'][a]), 'x_plus_mm': float(d['x_Q_mm'][b]), 'y_minus_mm': float(d['y_Q_mm'][a]), 'y_plus_mm': float(d['y_Q_mm'][b]), 'delta_x_mm': float(d['x_Q_mm'][b] - d['x_Q_mm'][a]), 'delta_y_mm': float(d['y_Q_mm'][b] - d['y_Q_mm'][a])})

plt.rcParams.update({'font.family': 'Arial', 'font.size': 9, 'axes.labelsize': 9, 'axes.titlesize': 9.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'legend.fontsize': 8, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.linewidth': .65, 'xtick.major.width': .65, 'ytick.major.width': .65, 'xtick.major.size': 3, 'ytick.major.size': 3, 'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42, 'svg.fonttype': 'none', 'savefig.facecolor': 'white'})
fig = plt.figure(figsize=(6.5, 4.35), facecolor='white')
ax = fig.add_axes([.095, .36, .365, .50])
ap = fig.add_axes([.595, .36, .37, .50])
ink = '#293C4C'
cuts = [0] + [e['indices_zero_based'][1] for e in events] + [len(records)]
for start, stop in zip(cuts[:-1], cuts[1:]):
    s = slice(start, stop)
    ax.plot(d['U_mm'][s], d['P_N'][s], '-', color=ink, lw=1.05, zorder=1)
    ap.plot(d['x_Q_mm'][s], d['y_Q_mm'][s], '-', color=ink, lw=1.05, zorder=1)
ax.scatter(d['U_mm'], d['P_N'], s=4.0, c=ink, alpha=.75, edgecolors='none', zorder=2)
ap.scatter(d['x_Q_mm'], d['y_Q_mm'], s=4.0, c=ink, alpha=.75, edgecolors='none', zorder=2)

for e in events:
    a, b = e['indices_zero_based']; color=e['color']
    for aa, x, y in [(ax, d['U_mm'], d['P_N']), (ap, d['x_Q_mm'], d['y_Q_mm'])]:
        # Straight dashed endpoint connector only, without a direction arrow.
        aa.plot(x[[a,b]], y[[a,b]], '--', color=color, lw=1.05, dashes=(3,2), zorder=3)
        aa.plot(x[a], y[a], 'o', ms=5.0, mfc='white', mec=color, mew=1.05, zorder=5)
        aa.plot(x[b], y[b], 'o', ms=5.0, mfc=color, mec=color, mew=1.05, zorder=5)
    placements = {'E1': [(3,7), (4,-13)], 'E2': [(4,5), (4,-13)]}[e['label']]
    for j, suffix, (dx,dy) in zip([a,b], ['−','+'], placements):
        ax.annotate(e['label']+suffix, (d['U_mm'][j],d['P_N'][j]), xytext=(dx,dy), textcoords='offset points', color=color, fontsize=8.5, ha='left', zorder=6)
    placements_p = {'E1': [(-4,7),(3,-13)], 'E2': [(4,-2),(-34,5)]}[e['label']]
    for j, suffix, (dx,dy) in zip([a,b], ['−','+'], placements_p):
        ap.annotate(e['label']+suffix, (d['x_Q_mm'][j],d['y_Q_mm'][j]), xytext=(dx,dy), textcoords='offset points', color=color, fontsize=8.5, ha='left', zorder=6)

ax.set(xlim=(-.3,22.6), ylim=(-.003,.169), xlabel='Imposed shortening $U$ (mm)', ylabel='Compressive reaction $P$ (N)', xticks=[0,5,10,15,20], yticks=[0,.05,.10,.15])
ap.set(xlim=(27.7,50.2), ylim=(20.0,39.2), xlabel='$x_p$ (mm; right +)', ylabel='$y_p$ (mm; up +)', xticks=[30,35,40,45,50], yticks=[20,25,30,35])
ap.set_aspect('equal', adjustable='box')
ap.plot(d['x_Q_mm'][0],d['y_Q_mm'][0], 's', ms=4, mfc='white', mec=ink, mew=.8, zorder=4)
ap.annotate('$p_0$', (d['x_Q_mm'][0],d['y_Q_mm'][0]), xytext=(-1,7), textcoords='offset points', fontsize=9)
for aa in [ax,ap]:
    aa.grid(True, color='#D9E0E5', linewidth=.45, alpha=.7)
    aa.set_axisbelow(True)
ax.set_title('Saved force–input states', loc='left', pad=9)
ap.set_title('Same material point $p$ (index 225)', loc='left', pad=9)
fig.text(.025,.892,'a',fontweight='bold',fontsize=11)
fig.text(.52,.892,'b',fontweight='bold',fontsize=11)
fig.text(.095,.963,'110-mm two-slit continuum: force and fixed-point path',fontsize=10.5,fontweight='bold',va='top')

handles=[Line2D([0],[0],color=ink,lw=1,marker='o',ms=2,label='Saved stable states'),Line2D([0],[0],color='#666666',lw=1,ls='--',label='Event endpoints only'),Line2D([0],[0],color='#555555',lw=0,marker='o',mfc='white',ms=4,label='Before (−)'),Line2D([0],[0],color='#555555',lw=0,marker='o',mfc='#555555',ms=4,label='After (+)')]
fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.211),ncol=4,frameon=False,handlelength=1.8,columnspacing=1.0,handletextpad=.45)

table_ax=fig.add_axes([.075,.078,.90,.125]); table_ax.axis('off')
cells=[['Event', '$U^-$ (mm)', '$U^+$ (mm)', '$\Delta P$ (N)', '$\Delta x_p$ (mm)', '$\Delta y_p$ (mm)'], ['E1','4.84','5.06','−0.01644','+2.709','−1.506'], ['E2','12.87550','12.87561','−0.03323','−1.091','+1.877']]
tbl=table_ax.table(cellText=cells,colWidths=[.10,.18,.18,.17,.18,.19],cellLoc='center',loc='center',bbox=[0,0,1,1])
tbl.auto_set_font_size(False);tbl.set_fontsize(8)
for (row,col),cell in tbl.get_celld().items():
    cell.set_edgecolor('#D2D9DE');cell.set_linewidth(.45);cell.PAD=.025
    cell.set_facecolor('#EEF2F4' if row==0 else 'white')
    if row==0:cell.set_text_props(weight='bold')
    if row>0 and col==0:cell.set_text_props(weight='bold',color=events[row-1]['color'])
fig.text(.075,.035,'Dashed connectors show finite endpoint differences; motion within each event is unresolved.',fontsize=7.5,ha='left',va='center')
fig.text(.075,.009,'All 267 native states are plotted. Solid segments join saved states; no new states are interpolated.',fontsize=7.5,ha='left',va='center')

files=[]
for suffix in ['png','svg','pdf']:
    p=HERE/f'force_point_path.{suffix}'
    fig.savefig(p,dpi=360)
    files.append({'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size})
plt.close(fig)
caption=('Existing 110-mm two-slit continuum: compressive reaction and the two-dimensional path of one fixed lower-lip material point p (zero-based node index 225). All 267 saved states are shown. Solid segments connect states within the saved stable branches. Open and filled colored circles mark the before/after endpoints of E1 and E2 in both panels. Dashed straight connectors denote endpoint differences only, without a resolved dynamic trajectory. The first input bracket is 4.84–5.06 mm; the second is 12.87550–12.87561 mm. Coordinates are actual x_p,y_p in millimetres, with right and up positive. Force, input and point displacement match the original curve/state arrays; the finite reaction differences are direct record differences, not a derivative of a same-input source–candidate energy difference.')
(HERE/'force_point_path_caption.txt').write_text(caption,encoding='utf-8')
manifest={'figure':'force_point_path','created_for':'three_blocks_20261025','canvas_inches':[6.5,4.35],'body_font_pt':9,'all_points_plotted':267,'node_index_zero_based':225,'reference_X_mm':reference.tolist(),'input_original':{'path':str(SOURCE),'sha256':sha(SOURCE)},'input_snapshot':{'path':str(INPUT),'sha256':sha(INPUT)},'registration_snapshot':{'path':str(REG_COPY),'sha256':sha(REG_COPY)},'native_sources':[{'curve_path':p,'curve_sha256':sha(p),'states_path':str(v[2]),'states_sha256':sha(v[2])} for p,v in native.items()],'all_267_native_comparison_max_absolute_errors':errors,'events':events,'stable_state_flag':'All 267 input rows have positive_definite=True.','spatial_coordinates':'Actual x_Q_mm,y_Q_mm from CSV, not the two-lip mean. Right and up positive.','rendering':'Within-branch lines join stored samples only. Dashed straight event connectors have no arrowheads and are not a dynamic path.','new_solve':False,'fit':False,'smoothing':False,'numerical_interpolation':False,'outputs':files,'caption':caption,'script':{'path':str(Path(__file__).resolve()),'sha256':sha(Path(__file__))}}
(HERE/'force_point_path_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'files':files,'native_comparison_errors':errors,'events':events},indent=2))
