from pathlib import Path
from collections import Counter
import importlib.util,json,re,hashlib
from docx import Document
ROOT=Path(__file__).resolve().parents[1];WS=ROOT.parent
spec=importlib.util.spec_from_file_location('auditbase',WS/'Submission_Review_20261021/Code/final_structural_audit.py');ab=importlib.util.module_from_spec(spec);spec.loader.exec_module(ab)
main=ab.read_doc(ROOT/'Manuscripts/State_Based_Main_20261021.docx');si=ab.read_doc(ROOT/'Manuscripts/State_Based_Supporting_Information_20261021.docx')
oldsi=ab.read_doc(WS/'Submission_Review_20261021/Manuscripts/Reviewed_Supporting_Information_20261021.docx')
out={'documents':{},'findings':[]}
for name,doc,ec,fc in [('Main',main,16,6),('SI',si,67,35)]:
 prefix='' if name=='Main' else 'S'
 eq=ab.numbered_check(doc['equations'],[prefix+str(i) for i in range(1,ec+1)])
 fig=ab.numbered_check(doc['figures'],[prefix+str(i) for i in range(1,fc+1)])
 refissues=[n for n,t in doc['references'].items() if main['references'].get(n)!=t]
 missing=sorted({n for row in doc['citation_spans'] for n in row['numbers'] if n not in main['references'] or n not in doc['references']})
 first=[]
 for row in doc['citation_spans']:
  for n in row['numbers']:
   if n not in first:first.append(n)
 invalid=[]
 for r in doc['named_figure_equation_references']:
  allowed=({str(i) for i in range(1,7)}|{'S'+str(i) for i in range(1,36)}) if r['kind']=='Figure' else ({str(i) for i in range(1,17)}|{'S'+str(i) for i in range(1,68)})
  if not set(r['targets'])<=allowed:invalid.append(r)
 d=Document(doc['path']);sections={};active=None
 for p in d.paragraphs:
  if re.match('^2\.[1-6]\. ',p.text):active=p.text;sections[active]={'body_words':0,'figure_count':0,'equations':0}
  elif p.style.name=='Heading 1':active=None
  if active:
   sections[active]['figure_count']+=len(p._p.xpath('.//wp:inline'))
   sections[active]['equations']+=bool(re.fullmatch(r'\s*\(\d+\)\s*',p.text))
   if p.style.name!='Caption':sections[active]['body_words']+=len(p.text.split())
 out['documents'][name]={'path':doc['path'],'sha256':doc['sha256'],'native_math':doc['math_count'],'numbered_equations':eq,'figures':fig,'reference_count':len(doc['references']),'reference_list_mismatches':refissues,'missing_citations':missing,'first_citation_order':first,'invalid_named_references':invalid,'sections':sections,'tables':doc['table_count']}
 if eq['status']!='PASS' or fig['status']!='PASS' or refissues or missing or invalid:out['findings'].append(name+' structural issue')
 if name=='Main' and (len(sections)!=6 or any(s['figure_count']!=1 for s in sections.values())):out['findings'].append('Six section / one figure condition failed')
 if name=='Main' and first!=sorted(first):out['findings'].append('Main citation order')
out['baseline_SI_math_preserved']=not (Counter(oldsi['math_hashes'])-Counter(si['math_hashes']))
if not out['baseline_SI_math_preserved']:out['findings'].append('SI native math lost')
cross=json.loads((ROOT/'Analysis/final_crosswalk.json').read_text(encoding='utf-8'))
out['spacing_arrays_preserved_during_renumbering']=cross['geometry_vectors_preserved']
out['status']='PASS' if not out['findings'] else 'FAIL'
(ROOT/'Analysis/Final_Structural_Audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(out['status'],out['findings'])
for n,x in out['documents'].items():print(n,x['native_math'],len(x['numbered_equations']['found']),len(x['figures']['found']),x['reference_count'],x['reference_list_mismatches'],x['missing_citations'])
