"""Copy an explicit source allowlist, excluding secrets/models/caches from reproduction."""
import json
import shutil
import uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
target=ROOT/'.runtime'/('clean-'+uuid.uuid4().hex[:12])
assert target.resolve().is_relative_to((ROOT/'.runtime').resolve())
target.mkdir(parents=True)
directories=['backend','frontend','config','contracts','ml','scripts','.github','docs','ocr']
ignored={'.git','.venv','.runtime','node_modules','.next','__pycache__','.pytest_cache','test-results','playwright-report','.ipynb_checkpoints'}
count=0
for directory in directories:
    for source in (ROOT/directory).rglob('*'):
        rel=source.relative_to(ROOT)
        if not source.is_file() or any(part in ignored for part in rel.parts): continue
        if source.name.startswith('.env') or source.suffix.lower() in ('.pt','.onnx','.safetensors','.log','.pyc','.tsbuildinfo'): continue
        if directory=='ml' and any(p in ('datasets','runs','artifacts') for p in rel.parts): continue
        destination=target/rel;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,destination);count+=1
for directory in ['data/sample-claim','data/synthetic-dataset']:
    shutil.copytree(ROOT/directory,target/directory)
for filename in ['README.md','BRIEF.md','ARCHITECTURE.md','DATASETS.md','EVALUATION.md','EVALUATOR_GUIDE.md','RESULTS_EXPECTATIONS.md','SUBMISSION.md','COLLABORATION.md','.env.example','.gitignore','.gitattributes','.dockerignore','pytest.ini','compose.yaml','compose.repro.yaml','compose.models.yaml','compose.audio.yaml','compose.e5.yaml','compose.ocr.yaml']:
    source=ROOT/filename
    if source.is_file():shutil.copy2(source,target/filename)
(target/'results').mkdir()
(ROOT/'.runtime/clean-copy.json').write_text(json.dumps({'path':str(target),'source_files':count,'env_present':(target/'.env').exists(),'weights_present':bool(list(target.rglob('*.pt')))},indent=2),encoding='utf-8')
print(str(target))
