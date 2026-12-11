"""Review candidate/staged files without ever printing secret values."""
import json
import re
import subprocess
from pathlib import Path

from dotenv import dotenv_values

ROOT=Path(__file__).resolve().parents[1]
EXPECTED='https://github.com/Cherifmd/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge.git'
remote=subprocess.check_output(['git','remote','get-url','origin'],cwd=ROOT,text=True).strip()
branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
assert remote==EXPECTED and branch=='BRANCH_CELLUNOVA','Wrong delivery target'
paths=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
private=dotenv_values(ROOT/'.env') if (ROOT/'.env').is_file() else {}
secrets=[v.encode() for k,v in private.items() if v and any(s in k for s in ('KEY','TOKEN','SECRET')) and len(v)>=12]
for name in ('manager-access.json','docker-manager-access.json'):
    path=ROOT/'.runtime'/name
    if path.is_file():
        password=json.loads(path.read_text(encoding='utf-8')).get('password')
        if password:secrets.append(password.encode())
failures=[];count=0
for relative in sorted(set(paths)-{''}):
    path=ROOT/relative
    if not path.is_file(): continue
    count+=1
    parts=path.relative_to(ROOT).parts
    if (path.name.startswith('.env') and path.name!='.env.example') or path.suffix.lower() in ('.pt','.onnx','.safetensors','.log','.pyc') or any(p in ('node_modules','.runtime','.next','__pycache__','private','models') for p in parts):
        failures.append({'file':relative,'reason':'forbidden_artifact'})
    raw=path.read_bytes()
    if any(secret in raw for secret in secrets) or re.search(rb'AIza[0-9A-Za-z_-]{30,}',raw):
        failures.append({'file':relative,'reason':'secret_pattern_detected'})
    if path.suffix=='.ipynb':
        doc=json.loads(raw)
        if any(c.get('outputs') for c in doc['cells']):failures.append({'file':relative,'reason':'notebook_outputs'})
workflow=(ROOT/'.github/workflows/ci.yml').read_text()
assert not re.search(r'\baz\s+(?:deployment|group|vm)|docker\s+push|azure/login|azure/webapps-deploy',workflow,re.I)
tracked_env=subprocess.check_output(['git','ls-files','--','.env'],cwd=ROOT,text=True).strip()
assert not tracked_env,'Tracked .env'
subprocess.run(['git','diff','--check'],cwd=ROOT,check=True)
subprocess.run(['git','diff','--cached','--check'],cwd=ROOT,check=True)
report={'status':'passed' if not failures else 'failed','branch':branch,'origin':remote,'candidate_files':count,'private_values_scanned_without_printing':len(secrets),'forbidden_artifacts':failures,'notebook_outputs':'empty','azure_deployment_workflow':False}
(ROOT/'results/delivery-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
if failures: raise SystemExit(1)
