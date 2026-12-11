"""Explicit, bounded public model download. Never called by API startup/inference."""
import hashlib
import json
import shutil
from pathlib import Path

import httpx

ROOT=Path(__file__).resolve().parents[1]
REPO='Systran/faster-whisper-base'
FILES={'config.json','model.bin','tokenizer.json','vocabulary.txt'}
target=ROOT/'models/audio/faster-whisper-base'
target.mkdir(parents=True,exist_ok=True)
if shutil.disk_usage(target).free<1024**3: raise SystemExit('At least 1 GiB free is required')
try:
    with httpx.Client(timeout=120,follow_redirects=True,trust_env=False) as client:
        response=client.get(f'https://huggingface.co/api/models/{REPO}?blobs=true')
        response.raise_for_status()
        metadata=response.json();revision=metadata['sha'];entries={f['rfilename']:f for f in metadata['siblings']}
        records=[]
        for name in sorted(FILES):
            entry=entries[name];expected=entry.get('lfs',{}).get('sha256');size=entry.get('size',0)
            if size>200*1024**2: raise ValueError('Model file size limit')
            path=target/name
            if not path.is_file() or path.stat().st_size!=size or (expected and hashlib.sha256(path.read_bytes()).hexdigest()!=expected):
                partial=path.with_suffix(path.suffix+'.partial')
                count=0
                with client.stream('GET',f'https://huggingface.co/{REPO}/resolve/{revision}/{name}') as download:
                    download.raise_for_status()
                    with partial.open('wb') as output:
                        for chunk in download.iter_bytes(1024*1024):
                            count+=len(chunk)
                            if count>200*1024**2: raise ValueError('Download size limit')
                            output.write(chunk)
                if count!=size: raise ValueError('Incomplete download')
                if expected and hashlib.sha256(partial.read_bytes()).hexdigest()!=expected: raise ValueError('Model SHA-256 mismatch')
                partial.replace(path)
            records.append({'file':name,'bytes':size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_sha256_verified':bool(expected)})
        manifest={'model_id':'faster-whisper-base','source':f'https://huggingface.co/{REPO}','revision':revision,'license':'MIT','files':records,'usage':'Local CPU int8 transcription; no acoustic fraud scoring'}
        (target/'model-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        (ROOT/'config/audio-model.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':'verified','model':manifest['model_id'],'bytes':sum(f['bytes'] for f in records),'revision':revision}))
except Exception as error:
    # HTTP exceptions can contain signed redirect URLs. Report only error class.
    raise SystemExit('Model preparation failed: '+type(error).__name__)
