"""Preserve failed P1 attempts; register isolated, byte-identical P2 retries."""
from pathlib import Path
import copy
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
BACK = ROOT / 'FEM_Backend'
TARGETS = {'N2_RR_W12_G0p24_P0', 'N2_RL_W12_G0p24_P0', 'N3_S1_W12_G0p12_P0'}
RUN_ROOT = Path('F:/codex-home%/abaqus-runs/parametric_complete_20261011/GRID_SINGLE_CPU')
manifest_path = BACK / 'JOBS_SAFE_MANIFEST.json'
manifest = json.loads(manifest_path.read_text())
if {j['case_id'] for j in manifest['jobs'] if j['case_id'] in TARGETS} != TARGETS:
    raise RuntimeError('Incomplete retry registration')
for source, snapshot in [('JOBS_SAFE_MANIFEST.json', 'JOBS_SAFE_PRIMARY_97_SNAPSHOT.json'),
                         ('QUEUE_SAFE_PROGRESS.json', 'QUEUE_PRIMARY_97_SNAPSHOT.json')]:
    destination = BACK / snapshot
    if not destination.exists():
        shutil.copy2(BACK / source, destination)
audit = []
for index, old in enumerate(manifest['jobs']):
    if old['case_id'] not in TARGETS:
        continue
    if old['job'].startswith('P2_'):
        continue
    raw = Path(old['input']).read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != old['input_sha256']:
        raise RuntimeError('Registered input hash mismatch: ' + old['case_id'])
    new = copy.deepcopy(old)
    new['job'] = 'P2_' + old['case_id']
    folder = RUN_ROOT / new['job']
    if folder.exists():
        raise RuntimeError('Fresh retry directory already exists: ' + str(folder))
    folder.mkdir(parents=True)
    new['directory'] = str(folder)
    for key, suffix in [('input', '.inp'), ('odb', '.odb'), ('sta', '.sta')]:
        new[key] = str(folder / (new['job'] + suffix))
    new['previous_infrastructure_attempt'] = old['directory']
    new['retry_definition'] = 'New job name/directory; identical input bytes and all physics/protocol; one CPU, 400mb solver memory.'
    assert new['cpus'] == 1 and new['memory'] == '400mb'
    Path(new['input']).write_bytes(raw)
    (folder / 'REGISTRATION.json').write_text(json.dumps(new, indent=2), encoding='utf-8')
    manifest['jobs'][index] = new
    audit.append({'case_id': old['case_id'], 'old_directory': old['directory'],
                  'new_directory': str(folder), 'unchanged_input_sha256': sha})
manifest['last_three_retry'] = audit
temporary = manifest_path.with_suffix('.tmp')
temporary.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
temporary.replace(manifest_path)
(BACK / 'LAST_THREE_RETRY_REGISTRATION.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
print(json.dumps(audit, indent=2))
