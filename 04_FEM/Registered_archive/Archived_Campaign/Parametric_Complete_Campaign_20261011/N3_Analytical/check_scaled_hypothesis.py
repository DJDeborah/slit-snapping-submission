"""Source closure and whole-window half-step QA for the W^3 alternative."""
from pathlib import Path
import os,sys
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
import check_campaign as check
from geometry_scaled_root_adapter import build_scaled_model
check.HERE=HERE/'Geometry_Scaled_Root_Law';check.build_model=build_scaled_model

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--case');a=ap.parse_args()
    if a.case:check.refined_case(a.case,step=.05,quad=32)
    else:print(check.source_check(),flush=True)
