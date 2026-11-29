"""Label-only rendering; scientific data and raw result freezes stay intact."""
from pathlib import Path
import os,sys,json,hashlib
os.environ['OPENBLAS_NUM_THREADS']='1';sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
import export_maps as export
import pandas as pd
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
if __name__=='__main__':
    audit=[]
    for out in [HERE,HERE/'Geometry_Scaled_Root_Law']:
        p=out/'Data/N3_PHYSICAL_PARAMETER_MAP.csv';before=sha(p)
        d=pd.read_csv(p,keep_default_na=False,na_values=[''])
        export.HERE=out;export.FIG=out/'Figures';export.DATA=out/'Data'
        export.plots(d,only_opening=True,write_numbers=False)
        assert sha(p)==before
        audit.append(dict(hypothesis_directory=str(out),summary_csv_sha256_unchanged=before,
            change='Visible opening -> Opening at; Major opening -> Larger opening. Physical numerical thresholds unchanged.'))
    (HERE/'FINAL_LABEL_AUDIT.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    print('LABEL_ONLY_COMPLETE',flush=True)
