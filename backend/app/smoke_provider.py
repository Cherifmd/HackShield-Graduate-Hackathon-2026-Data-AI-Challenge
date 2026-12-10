"""Minimal synthetic request. Reports status and usage, never keys or HTTP bodies."""
import io
import json
import time
import re

from PIL import Image, ImageDraw

from .agents import gemini_extract
from .settings import ROOT


def main():
    image=Image.new('RGB',(256,192),'#eeeeee')
    draw=ImageDraw.Draw(image)
    draw.rectangle((30,65,225,140),fill='#5892a0')
    draw.rectangle((80,35,175,85),fill='#5892a0')
    draw.ellipse((50,120,90,160),fill='black'); draw.ellipse((170,120,210,160),fill='black')
    buf=io.BytesIO(); image.save(buf,format='PNG')
    start=time.perf_counter()
    try:
        observation,usage,model=gemini_extract(buf.getvalue())
        report={'status':'real_request_succeeded','model':model,'duration_ms':round((time.perf_counter()-start)*1000,3),'usage':usage,'schema_valid':True,'input':'generated_synthetic_drawing','not_photo_benchmark':True}
    except Exception as exc:
        report={'status':'real_request_failed','error_type':type(exc).__name__,'duration_ms':round((time.perf_counter()-start)*1000,3),'no_response_or_key_logged':True}
        match=re.fullmatch(r'provider_unavailable: Gemini HTTP (\d{3})',str(exc))
        if match: report['http_status']=int(match[1])
    (ROOT/'results').mkdir(exist_ok=True)
    (ROOT/'results/provider-smoke.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__': main()
