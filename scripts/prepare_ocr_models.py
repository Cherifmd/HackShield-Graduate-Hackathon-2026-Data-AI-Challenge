"""Explicit downloads of official small Paddle OCR models; no startup downloads."""
import hashlib
import json
import shutil
from pathlib import Path

import httpx

ROOT=Path(__file__).resolve().parents[1]
target=ROOT/'models/ocr';target.mkdir(parents=True,exist_ok=True)
names=['PP-OCRv5_mobile_det','latin_PP-OCRv5_mobile_rec']
files=['config.json','inference.json','inference.pdiparams','inference.yml']
if shutil.disk_usage(target).free<2*1024**3:raise SystemExit('At least 2 GiB free required')
records=[]
try:
    with httpx.Client(timeout=120,follow_redirects=True,trust_env=False) as client:
        for name in names:
            repo='PaddlePaddle/'+name
            response=client.get(f'https://huggingface.co/api/models/{repo}?blobs=true');response.raise_for_status()
            metadata=response.json();revision=metadata['sha'];entries={f['rfilename']:f for f in metadata['siblings']}
            folder=target/name;folder.mkdir(exist_ok=True);artifacts=[]
            for filename in files:
                entry=entries[filename];expected=entry.get('lfs',{}).get('sha256');size=entry['size'];path=folder/filename
                if size>80*1024**2:raise ValueError('Model file size limit')
                if not path.is_file() or path.stat().st_size!=size or (expected and hashlib.sha256(path.read_bytes()).hexdigest()!=expected):
                    partial=path.with_suffix(path.suffix+'.partial');count=0
                    with client.stream('GET',f'https://huggingface.co/{repo}/resolve/{revision}/{filename}') as download:
                        download.raise_for_status()
                        with partial.open('wb') as output:
                            for chunk in download.iter_bytes(1024*1024):
                                count+=len(chunk)
                                if count>80*1024**2:raise ValueError('Download size limit')
                                output.write(chunk)
                    if count!=size or (expected and hashlib.sha256(partial.read_bytes()).hexdigest()!=expected):raise ValueError('Model integrity mismatch')
                    partial.replace(path)
                artifacts.append({'file':filename,'bytes':size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_sha256_verified':bool(expected)})
            records.append({'model_id':name,'source':f'https://huggingface.co/{repo}','revision':revision,'license':'Apache-2.0','files':artifacts})
        manifest={'models':records,'usage':'CPU PaddleOCR 3.8; orientation and unwarping disabled; Latin recognition for French.'}
        (ROOT/'config/ocr-models.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':'verified','models':names,'bytes':sum(f['bytes'] for model in records for f in model['files'])}))
except Exception as error:raise SystemExit('OCR model preparation failed: '+type(error).__name__)
