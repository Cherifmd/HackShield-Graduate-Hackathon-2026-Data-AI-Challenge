import hashlib, json, pathlib, urllib.request
root=pathlib.Path("/workspace")
for name,target in [("audio-model.json","/opt/models/audio"),("e5-model.json","/opt/models/e5")]:
    manifest=json.loads((root/"config"/name).read_text())
    base=manifest["source"]+"/resolve/"+manifest["revision"]+"/"
    for item in manifest["files"]:
        path=pathlib.Path(target)/item["file"]
        path.parent.mkdir(parents=True,exist_ok=True)
        with urllib.request.urlopen(base+item["file"],timeout=120) as response, path.open("wb") as out:
            while block:=response.read(1024*1024): out.write(block)
        if path.stat().st_size!=item["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest()!=item["sha256"]:
            raise RuntimeError("Model integrity check failed")
print("Audio and E5 model files verified")
