from pathlib import Path
import sys,json,pickle,warnings
sys.stdout.reconfigure(encoding='utf-8');sys.dont_write_bytecode=True
sys.path.insert(0,r'F:\CodexOutputs\日常小问题\Submission_Figures_20261117\_tmp\python_packages')
import matplotlib;matplotlib.use('Agg')
P=Path(r'F:\CodexOutputs\日常小问题\Submission_Figures_20261117\_tmp\si_captured')
for n in ['Figure_S02','SI_S7_continued_carrier_control','SI_32_revised','S5_fields','SI_itineraries_resolution_corrected','M7_registered_shapes','SI_27_revised','SI_19','S4_slice_RLRLR','S16_complete_recovery_series']:
 with warnings.catch_warnings():
  warnings.simplefilter('ignore');f=pickle.loads((P/(n+'.pickle')).read_bytes())
 print(n)
 for i,a in enumerate(f.axes):
  print(i,'label',a.get_label(),'x',a.get_xlabel(),'y',a.get_ylabel(),'title',a.get_title(),'texts',[t.get_text() for t in a.texts][:12],'lines',[(l.get_label(),len(l.get_xdata())) for l in a.lines][:15])
 print('Legends',[[t.get_text() for t in lg.get_texts()] for lg in f.legends])
