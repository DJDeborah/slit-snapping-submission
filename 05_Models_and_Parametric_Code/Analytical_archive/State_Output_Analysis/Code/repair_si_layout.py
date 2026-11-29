from pathlib import Path
from docx import Document
ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'Manuscripts/State_Based_Supporting_Information_20261021.docx'
d=Document(path)
intro=next(p for p in d.paragraphs if p.text.startswith('These point motions and the two-lip'))
eq=next(p for p in d.paragraphs if p.text.strip()=='(S67)')
comment=next(p for p in d.paragraphs if p.text.startswith('Both products are negative for p.'))
refined=next(p for p in d.paragraphs if p.text.startswith('Across the refined second-event bracket'))
intro._p.addnext(eq._p);eq._p.addnext(comment._p);comment._p.addnext(refined._p)
intro.paragraph_format.keep_with_next=True;eq.paragraph_format.keep_with_next=True
d.save(path)
print('SI S67 reunited with its definition and interpretation; complete refinement paragraph retained.')
