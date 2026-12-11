import hashlib,json,pathlib,urllib.request
manifest=json.loads(pathlib.Path('/workspace/config/ocr-models.json').read_text())
for model in manifest['models']:
    base=model['source']+'/resolve/'+model['revision']+'/'
    for item in model['files']:
        path=pathlib.Path('/opt/models/ocr')/model['model_id']/item['file']
        path.parent.mkdir(parents=True,exist_ok=True)
        with urllib.request.urlopen(base+item['file'],timeout=120) as response, path.open('wb') as out:
            while block:=response.read(1024*1024): out.write(block)
        if path.stat().st_size!=item['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:
            raise RuntimeError('OCR model integrity mismatch')
print('OCR model files verified')
