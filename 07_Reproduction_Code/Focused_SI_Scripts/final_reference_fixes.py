from pathlib import Path
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
p=O/'Code/build_focused_documents.py';s=p.read_text(encoding='utf-8')
s=s.replace("r'Figure S12 gives the complete event sequences in both planes\\.'","r'Figure S12 gives the complete event sequences (?:in|on) both planes\\.'")
s=s.replace("for table in full.tables:\n for i,row", """for table in full.tables:
 if [c.text for c in table.rows[0].cells]==['point','name','role','read by']:
  for p in table.rows[1].cells[-1].paragraphs:whole(p,'Main Figures 2–5; Figure S13 (onset sweep); Section S16 (experiments)')
 for i,row""")
needle=" replace(p,r'Figure S18','Figure S10')"
assert needle in s
s=s.replace(needle,needle+"""
 replace(p,r'Equation \\(S18\\)', 'Equation (S29)')
 replace(p,r'Equation \\(S19\\)', 'Equation (S32)')
 replace(p,r'Equation \\(S20\\)', 'Equation (S41)')
 replace(p,r'Equation \\(S21\\)', 'Equation (S42)')""")
p.write_text(s,encoding='utf-8')
