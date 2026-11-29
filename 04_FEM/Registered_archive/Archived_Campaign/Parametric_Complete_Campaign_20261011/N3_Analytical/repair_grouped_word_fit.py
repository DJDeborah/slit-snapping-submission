import sys,pathlib
p=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(p));import export_maps as e;import pandas as pd
out=p/'Geometry_Scaled_Root_Law';e.HERE=out;e.FIG=out/'Figures';e.DATA=out/'Data'
d=pd.read_csv(e.DATA/'N3_PHYSICAL_PARAMETER_MAP.csv',keep_default_na=False,na_values=[''])
e.plots(d,only_opening=True,write_numbers=False,families=['N3_S2'])
print('GROUP_LABEL_FIT_COMPLETE',flush=True)
