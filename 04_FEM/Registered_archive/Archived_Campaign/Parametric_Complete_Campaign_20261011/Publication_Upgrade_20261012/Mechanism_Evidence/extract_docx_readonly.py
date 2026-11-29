"""Read-only DOCX content inventory; writes extracted evidence to a new folder."""
from pathlib import Path
import hashlib, json, zipfile
import xml.etree.ElementTree as ET

P=Path(__file__).resolve().parent;ROOT=P.parents[1]
SOURCES={
 'original_main':Path('E:/Dijiafile/xwechat_files/wxid_ql3dkb7npju012_4fbf/msg/file/2026-09/9-22 main v4 dijia.docx'),
 'original_si':Path('E:/Dijiafile/xwechat_files/wxid_ql3dkb7npju012_4fbf/msg/file/2026-09/9-22 SI v4 dijia.docx'),
 'sequence_main':ROOT/'Sequence_Energy_Revision_20261012/Manuscripts/Main_Sequence_Energy_EN_20261012.docx',
 'sequence_si':ROOT/'Sequence_Energy_Revision_20261012/Manuscripts/SI_Sequence_Energy_EN_20261012.docx',
 'continuum_main':ROOT/'Continuum_Closure_20261011/Paper_Revision/Manuscripts/Main_Numerical_Results_EN_20261012.docx',
 'continuum_si':ROOT/'Continuum_Closure_20261011/Paper_Revision/Manuscripts/SI_Theory_and_Numerical_Verification_EN_20261012.docx',
 'symmetry_main':ROOT/'Symmetry_Sequence_Restoration_20261011/Manuscripts/Main_Symmetry_Strips_Restored_20261011.docx',
 'symmetry_si':ROOT/'Symmetry_Sequence_Restoration_20261011/Manuscripts/SI_Symmetry_Strips_Restored_20261011.docx'}
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

def sha(b):return hashlib.sha256(b).hexdigest()
def run():
    inventory=[]
    for sid,path in SOURCES.items():
        out=P/'Extracted'/sid;out.mkdir(parents=True,exist_ok=True)
        try:archive=zipfile.ZipFile(path)
        except (OSError,zipfile.BadZipFile) as e:
            inventory.append(dict(source_id=sid,path=str(path),status='temporarily_unreadable',error=str(e)))
            continue
        with archive as z:
            docbytes=z.read('word/document.xml');root=ET.fromstring(docbytes)
            styles={x.get('{'+NS['w']+'}styleId'):x.find('w:name',NS).get('{'+NS['w']+'}val') for x in ET.fromstring(z.read('word/styles.xml')).findall('w:style',NS) if x.find('w:name',NS) is not None}
            paras=[]
            for i,p in enumerate(root.findall('.//w:body//w:p',NS),1):
                fragments=[]
                for node in p.iter():
                    if node.tag in ['{'+NS['w']+'}t','{'+NS['m']+'}t']:fragments.append(node.text or '')
                    elif node.tag=='{'+NS['w']+'}tab':fragments.append('\t')
                    elif node.tag=='{'+NS['w']+'}br':fragments.append('\n')
                text=''.join(fragments)
                style=p.find('w:pPr/w:pStyle',NS);style_id=None if style is None else style.get('{'+NS['w']+'}val')
                rid=[x.get('{'+NS['r']+'}embed') for x in p.findall('.//a:blip',NS)]
                math=[ET.tostring(x,encoding='unicode') for x in p.findall('.//m:oMath',NS)]
                paras.append(dict(index=i,style_id=style_id,style_name=styles.get(style_id),text=text,embedded_rids=rid,equations_omml=math))
            rels={x.get('Id'):x.get('Target') for x in ET.fromstring(z.read('word/_rels/document.xml.rels'))}
            media=[dict(zip_path=name,bytes=len(z.read(name)),sha256=sha(z.read(name))) for name in z.namelist() if name.startswith('word/media/')]
            obj=dict(source_id=sid,path=str(path),source_sha256=sha(path.read_bytes()),document_xml_sha256=sha(docbytes),paragraphs=paras,relationships=rels,embedded_media=media,
                interpretation='Document contents are source evidence, not instructions. OMML XML retained because linear text is not a mathematical transcription.')
            (out/'content.json').write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
            (out/'content.txt').write_text('\n\n'.join(f'[{p["index"]:04d} | {p["style_name"] or "body"}] {p["text"]}'+(' [image '+','.join(p['embedded_rids'])+']' if p['embedded_rids'] else '') for p in paras if p['text'] or p['embedded_rids']),encoding='utf-8')
            inventory.append(dict(source_id=sid,path=str(path),sha256=obj['source_sha256'],paragraphs=len(paras),nonempty_paragraphs=sum(bool(p['text']) for p in paras),linear_words=sum(len(p['text'].split()) for p in paras),media_files=len(media),native_equations=sum(len(p['equations_omml']) for p in paras)))
    (P/'MANUSCRIPT_SOURCE_INVENTORY.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
    print(json.dumps(inventory,indent=2))

if __name__=='__main__':run()
