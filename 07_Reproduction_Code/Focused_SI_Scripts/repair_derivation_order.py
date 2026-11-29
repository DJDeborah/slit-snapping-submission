from pathlib import Path
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
p=O/'Code/build_focused_documents.py';s=p.read_text(encoding='utf-8')
s=s.replace("These extra plates have been omitted from the focused figure set.","")
s=s.replace("# Add the exact earlier one-slit geometry and parameter-identification equations.","""# Make room for the restored one-slit derivation without changing equation numbering.
for p in iterparas(full):replace(p,r'\\bS10\\.3\\b','S10.4')
# Add the exact earlier one-slit geometry and parameter-identification equations.""")
s=s.replace("'S10.3a One-slit benchmark and exact geometric derivatives'","'S10.3 One-slit benchmark and exact geometric derivatives'")
s=s.replace("'S10.3b Kink position and signed pretilt'","'S10.3.1 Kink position and signed pretilt'")
s=s.replace("p.text.startswith('S10.3 ')", "p.text.startswith('S10.4 ')")
s=s.replace("p.text.startswith(z['insert_before'])","p.text.startswith('S10.4 ' if z['insert_before']=='S10.3' else z['insert_before'])")
s=s.replace("nd.text.replace('S10.3a ','').replace('S10.3b ','')","nd.text.replace('S10.3.1 ','').replace('S10.3 ','')")
p.write_text(s,encoding='utf-8')
