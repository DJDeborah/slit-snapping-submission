from pathlib import Path
import hashlib,json,html,zipfile,shutil
from lxml import etree as ET
R=Path('F:/CodexOutputs/Main_Figures_Ju_Revision_20261128')
panels=json.loads((R/'data/panel_manifest.json').read_text(encoding='utf-8'))
supp=json.loads((R/'data/supplement_manifest.json').read_text(encoding='utf-8'))
def H(t):return html.escape(t)
rows=[]
for p in panels+supp:
 n=p['file'];rows.append(f'<article id="{n}"><h2>{H(n)}</h2><a href="figures/{n}.svg"><img loading="lazy" src="figures/{n}.png" alt="{H(n)}"></a><p>{H(p["caption"])}</p><details><summary>为什么这样组织</summary><p>{H(p["logic"])}</p></details><p class="links"><a href="figures/{n}.svg">SVG</a> · <a href="figures/{n}.pdf">PDF</a> · <a href="figures/{n}.png">PNG</a></p></article>')
nav=' '.join(f'<a href="#{p["file"]}">{p["file"].replace("Figure","")}</a>' for p in panels)
text='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ju review main figure revision</title><style>body{font:17px/1.65 Arial,"Microsoft YaHei",sans-serif;color:#243640;background:#edf1f3;margin:0}header,main{max-width:980px;margin:auto;padding:24px}header{background:white}h1{font-size:28px}nav a{display:inline-block;padding:5px 9px;background:#e6eef0;margin:3px;color:#126775}article{background:white;margin:24px 0;padding:26px;border-radius:8px}img{display:block;width:100%;height:auto}h2{font-size:20px}details{background:#f1f5f7;padding:12px}.links a{margin-right:12px;color:#126775}a{color:#126775}</style><header><h1>主图、对应构形与写作逻辑</h1><p>2026-11-28 修订，以 11/22 round3 为基准。六张主图分为十四个清晰图版；截面、变量和事件定义与曲线对应。点击图可查看矢量版本。</p><p><a href="Main_figures_and_captions.docx">主图与图注 Word</a> · <a href="Main_revised.docx">修订正文</a> · <a href="SI_revised.docx">修订 SI</a> · <a href="Panel_logic_and_change_record.md">修改记录</a></p><nav>'''+nav+'''</nav></header><main>'''+''.join(rows)+'''</main></html>'''
(R/'Figure_review.html').write_text(text,encoding='utf-8')

evidence=[]
def ev(ident,path,role):
 p=Path(path);evidence.append({'id':ident,'path':str(p.relative_to(R)).replace('\\','/'),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'role':role});return ident
def suffix(s):return next((R/'data').glob('*'+s))
ev('E1',R/'data/return_decomposition.json','theory')
ev('E2',suffix('_recovery_complete_effect_sizes.csv'),'theory')
ev('E3',R/'data/key_FEM_results.json','numerical-verification')
ev('E4',suffix('_verified_marker_observations.csv'),'experiment')
ev('E5',suffix('_specimen5_means_recomputed.csv'),'experiment')
ev('E6',suffix('_event_thresholds.csv'),'theory')
ev('E7',suffix('_Figure3_head_curves_plotted.csv'),'calibration')
ev('E8',suffix('_experimental16_motion_mapping.json'),'experiment')
ev('E9',R/'data/ROM_FEM_U20_comparison.csv','numerical-verification')
ev('E10',R/'data/FEM_quality_and_scope.csv','numerical-verification')
claims=[
 ('C1','At the saved RL upper-release event the lower mean mouth returns 3.356 mm while its aperture increases; 92.682% of the return is the model-root translation contribution.','supported',['E1']),
 ('C2','Two fixed-law RL geometries preserve the modeled itinerary and return while their fold-to-upper-release pre-event force changes have opposite signs.','supported',['E2']),
 ('C3','The narrow-neck FEM retains opening and return but does not reproduce the positive later-force trend under either loading duration.','supported',['E3','E10']),
 ('C4','Specimen 3 crosses its initial marker position across an interval containing a force drop; the transient is unresolved.','supported',['E4']),
 ('C5','Specimen 5 has three decreasing displacement-weighted stage-average forces over the stated windows.','supported',['E5']),
 ('C6','Seven prepared-state five-slit positions change later return and intermediate-stage span in the model.','supported',['E6']),
 ('C7','End-exchange observations show different later opening outcomes with a known transition-timing mismatch.','supported',['E7']),
 ('C8','Six measured assembly representatives map into a sixteen-placement catalogue under declared transforms.','supported',['E8']),
 ('C9','RR/RL common-observer FEM comparisons show agreement and discrepancies at the registered geometries.','supported',['E9']),
 ('C10','The proposed OFF–ON–OFF device combines motion with separable force readouts.','proposed',[]),
 ('C11','Five-slit position predictions have independent matching-geometry FEM validation.','untested',[])
]
figs=[]
for i,p in enumerate(panels,1):
 ident='F'+str(i);evid='EP'+str(i);ev(evid,R/'figures'/(p['file']+'.png'),'proposal' if p['file']=='Figure1' else 'theory');figs.append({'id':ident,'caption':p['caption'],'evidence_ids':[evid]})
mapping={'claims':[dict(id=i,text=t,status=s,evidence_ids=e) for i,t,s,e in claims],'evidence':evidence,'figures':figs,'required_assets':[c[0] for c in claims]+[f['id'] for f in figs]}
(R/'manuscript-map.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf-8')
with zipfile.ZipFile(R/'Main_revised.docx') as z:
 root=ET.fromstring(z.read('word/document.xml'));maintext='\n'.join(''.join(n.itertext()) for n in [])
 maintext=' '.join(root.xpath('.//w:t/text()|.//m:t/text()',namespaces={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}))
audit=maintext+'\n\n'+'\n'.join('[claim:'+i+'] '+t+' Status: '+s for i,t,s,e in claims)+'\n'+'\n'.join('[figure:'+f['id']+'] '+f['caption'] for f in figs)
(R/'_tmp/audit_draft.txt').write_text(audit,encoding='utf-8')
checks=json.loads((R/'data/shape_checks.json').read_text());assert max(x['mouth_observer_error_mm'] for x in checks)<1e-7;assert max(x['closure_error_mm'] for x in checks)<1e-6
(R/'data/shape_check_summary.json').write_text(json.dumps({'states':len(checks),'max_closure_error_mm':max(x['closure_error_mm'] for x in checks),'max_mouth_observer_error_mm':max(x['mouth_observer_error_mm'] for x in checks),'scope':'Kinematics of saved states; no new equilibrium or transient validation.'},indent=2))
# Only currently indexed figure sheets are packaged; superseded in-task drafts stay in _tmp.
old=R/'_tmp/superseded';old.mkdir(exist_ok=True)
for ext in ['png','pdf','svg']:
 p=R/'figures'/('Figure3_a_h.'+ext)
 if p.exists() and not (old/p.name).exists():p.rename(old/p.name)
print('Gallery, source/claim map and kinematic checks complete. Main sheets:',len(panels))
shutil.copy2(__file__,R/'code/package_revision.py')
