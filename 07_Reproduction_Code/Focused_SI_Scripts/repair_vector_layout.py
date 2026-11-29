from pathlib import Path
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
p=O/'Code/build_focused_documents.py';s=p.read_text(encoding='utf-8')
needle="# Body typography and preserved equation layout follow the Ju source."
patch="""# Repair the source inline column-vector layout without altering its native math.
for p in full.paragraphs:
 if p.text.strip()=='(S5)' and p._p.xpath('./m:oMath'):
  node=p._p.xpath('./m:oMath')[0]
  node.getparent().remove(node)
  wrap=OxmlElement('m:oMathPara');prop=OxmlElement('m:oMathParaPr');jc=OxmlElement('m:jc');jc.set(qn('m:val'),'center')
  prop.append(jc);wrap.append(prop);wrap.append(node)
  p._p.insert(1,wrap)
  for tab in list(p._p.xpath('.//w:tab')):tab.getparent().remove(tab)
"""
assert needle in s;s=s.replace(needle,patch+needle)
p.write_text(s,encoding='utf-8')
