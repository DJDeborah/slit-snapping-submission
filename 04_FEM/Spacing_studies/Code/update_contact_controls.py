from pathlib import Path
import sys,json,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent));from run_controlled import OUT,dump
root=Path('F:/codex-home%/abaqus-runs/controlled_multislit_spacing_20261020');results={}
for name in ['A_uniform','B_short_ends','C_short_middle']:
 f=OUT/'NativeData'/(name+'_P10');run=root/('CTRL_'+name+'_P10');st=run/('CTRL_'+name+'_P10.sta');success=st.exists() and 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in st.read_text(errors='replace')
 result=dict(completed=False,solver_completed=success,control='Only normal penalty stiffness multiplied by10.',source_run=str(run),status='awaiting final extraction' if success else 'incomplete continuation')
 if (f/'metadata.json').exists():
  m=json.loads((f/'metadata.json').read_text());a=json.loads((f/'curve.json').read_text());b=json.loads((OUT/'NativeData'/name/'curve.json').read_text());g=np.array(a[-1]['gaps_mm']);g0=np.array(b[-1]['gaps_mm'])
  result.update(completed=success and m['complete_time'],last_U_mm=a[-1]['U_mm'],max_final_aperture_difference_mm=float(max(abs(g-g0))),final_apertures_mm=g,
   pattern_retained=bool(np.array_equal(g>3,g0>3)),pattern_definition='Same support above3mm at final hold, with full aperture vector retained.',
   final_minimum_COPEN_mm=a[-1]['min_COPEN_mm'],status='completed' if success and m['complete_time'] else 'partial',source_odb_sha256=hashlib.sha256(Path(m['odb']).read_bytes()).hexdigest() if success else None)
 results[name]=result
dump(OUT/'contact_control_summary.json',results);print(json.dumps(results,indent=2,default=lambda x:x.tolist()))
