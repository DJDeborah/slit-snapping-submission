from regular_continuum import *
ROOT=Path(__file__).resolve().parent
for word in ['RLR','RRL','RLL']:
    p=defaults();p['sides']=word;run_case(p,ROOT/'Pilot'/('N3_'+word+'_V10'),steps=60)
