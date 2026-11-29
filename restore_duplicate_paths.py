from pathlib import Path
import csv,shutil,hashlib
root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'Indexes/DUPLICATE_FILE_MAP.csv').open(encoding='utf-8-sig')))
restored=0;missing=0
for r in rows:
 source=root/r['canonical'];target=root/r['omitted_duplicate']
 if not source.exists():missing+=1;continue
 if target.exists():continue
 target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target);restored+=1
print('Restored',restored,'duplicate paths;',missing,'canonical files not yet downloaded.')
