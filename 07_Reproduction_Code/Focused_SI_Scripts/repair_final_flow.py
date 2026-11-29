from pathlib import Path
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
p=O/'Code/build_focused_documents.py';s=p.read_text(encoding='utf-8')
s=s.replace("for el in picblock(full,z,maxh=162):target.addprevious(el)","for el in picblock(full,z,newpage=False,maxh=162):target.addprevious(el)")
s=s.replace("target_p.paragraph_format.page_break_before=True","target_p.paragraph_format.page_break_before=False")
needle="# Body typography and preserved equation layout follow the Ju source."
block="""# Flow body and short figures together while keeping each caption attached.
for p in full.paragraphs:
 if not (p.text.startswith('S1.') or p.text.startswith('Part B') or p.text.startswith('Part C')):
  p.paragraph_format.page_break_before=False
 for br in list(p._p.xpath('.//w:br[@w:type=\"page\"]')):br.getparent().remove(br)
 replace(p,r'These one-slit maps are not a substitute for the two-slit-neck-width boundary of Figure S7 and Section S10\\.4\\.', 'These one-slit maps complement the two-slit neck-width boundary in Main Figure 4 and the registrations in Section S11.3.')
 replace(p,r'Figure S12 gives the complete event sequences in both planes\\.', 'Figure S12 shows the position plane at a fixed lower-neck width of 10 mm.')
 replace(p,r'Figures S1–S16 accompany the five Main figures specified for this revision\\.', 'Figures S1–S16 supply geometry, kinematic definitions and supplementary tests for Main Figures 1–5.')
for table in full.tables:
 for i,row in enumerate(table.rows):
  for cell in row.cells:
   for p in cell.paragraphs:p.paragraph_format.keep_with_next=(i<len(table.rows)-1)
"""
assert needle in s;s=s.replace(needle,block+needle)
s=s.replace("replace(p,r'\\bcondensed SI\\b','full SI');replace(p,r'\\b25-page SI\\b','full SI')","""replace(p,r'\\bcondensed SI\\b','full SI');replace(p,r'\\b25-page SI\\b','full SI')
 replace(p,r'condensed Supporting Information','full Supporting Information')
 replace(p,r'The SI uses \\(S1\\)–\\(S25\\)\\.', 'The full SI retains equations (S1)–(S58) and their suffixed additions.')
 replace(p,r'Figure S18','Figure S10')
 replace(p,r'Table S2 reports the measured specimen 5 stage means', 'SI Section S12.3 reports the measured specimen 5 stage means')""")
p.write_text(s,encoding='utf-8')
p=O/'Code/render_qa.py';s=p.read_text(encoding='utf-8')
s=s.replace("re.findall(r'Figure S(\\d+)\\.',t)","re.findall(r'(?m)^Figure S(\\d+)\\.',t)")
p.write_text(s,encoding='utf-8')
