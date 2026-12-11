"""OCR is sent only to the private local Paddle service, never to an external API."""
import io
import os
from pathlib import Path

import httpx


def enabled():return os.getenv('PADDLE_OCR_ENABLED','false').lower()=='true'


def recognize(image):
    if not enabled():return None
    address=os.getenv('PADDLE_API_URL','')
    if not address:raise ValueError('Private PADDLE_API_URL required')
    output=io.BytesIO();image.convert('RGB').save(output,format='PNG')
    with httpx.Client(timeout=40,trust_env=False) as client:
        response=client.post(address.rstrip('/')+'/recognize',content=output.getvalue(),headers={'content-type':'image/png'})
    if response.status_code!=200:raise ValueError('OCR service unavailable')
    value=response.json()
    lines=value.get('lines',[])
    if not isinstance(lines,list) or len(lines)>1000:raise ValueError('Invalid OCR output')
    for line in lines:
        if not isinstance(line.get('text'),str) or not 0<=line.get('confidence',-1)<=1:raise ValueError('Invalid OCR line')
    if sum(len(line['text']) for line in lines)>200000:raise ValueError('OCR text size limit')
    return {'text':'\n'.join(line['text'] for line in lines),'lines':lines,'confidence':min((line['confidence'] for line in lines if line['text'].strip()),default=0),'model':value.get('model','PaddleOCR')}


def scan(path:Path):
    if not enabled():return None
    import pypdfium2 as pdfium
    pages=[];metadata=[]
    with pdfium.PdfDocument(str(path)) as pdf:
        for index in range(len(pdf)):
            page=pdf[index]
            bitmap=page.render(scale=1.5)
            try:
                value=recognize(bitmap.to_pil())
                pages.append(value['text']);metadata.append(value)
            finally:
                bitmap.close();page.close()
    return pages,metadata
