from pathlib import Path
import subprocess
OUT=Path(r'F:\codex-home%\visualizations\2026\09\01\01a05b6c-2c42-7443-8227-4a482d2ed025\low_damping_rr_rl_20260906')
with (OUT/'extraction_launcher.log').open('w') as log:
    r=subprocess.run([r'D:\Program Files\Dassault Systemes\SIMULIA\Commands\abaqus.bat','python',str(Path(__file__).with_name('extract.py').resolve()),str(OUT)],stdout=log,stderr=subprocess.STDOUT)
print('Extraction launcher returned',r.returncode, 'metadata files',len([p for p in (OUT/'extracted').glob('*.json') if not p.name.endswith('_shapes.json')]))
