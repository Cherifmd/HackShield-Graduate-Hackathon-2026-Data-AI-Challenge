"""Internal CPU OCR runtime, isolated to preserve the main application's pins."""
import hashlib
import io
import json
import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path

import numpy as np
from fastapi import FastAPI,HTTPException,Request
from PIL import Image

engine=None
lock=threading.Lock()


@asynccontextmanager
async def lifespan(app):
    global engine
    root=Path(os.environ.get('OCR_MODELS_PATH','/ocr-models'))
    manifest=json.loads(Path('/app/ocr-models.json').read_text())
    for model in manifest['models']:
        for entry in model['files']:
            path=root/model['model_id']/entry['file']
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:raise RuntimeError('OCR model integrity mismatch')
    from paddleocr import PaddleOCR
    engine=PaddleOCR(text_detection_model_name='PP-OCRv5_mobile_det',text_detection_model_dir=str(root/'PP-OCRv5_mobile_det'),text_recognition_model_name='latin_PP-OCRv5_mobile_rec',text_recognition_model_dir=str(root/'latin_PP-OCRv5_mobile_rec'),use_doc_orientation_classify=False,use_doc_unwarping=False,use_textline_orientation=False,device='cpu',enable_mkldnn=False,cpu_threads=2)
    yield


app=FastAPI(title='VeriClaim internal OCR',lifespan=lifespan)


@app.get('/health')
def health():return {'status':'ok' if engine is not None else 'starting','model':'PP-OCRv5-mobile/latin'}


@app.post('/recognize')
async def recognize(request:Request):
    chunks=[];size=0
    async for chunk in request.stream():
        size+=len(chunk)
        if size>10*1024**2:raise HTTPException(413,'image_too_large')
        chunks.append(chunk)
    try:
        image=Image.open(io.BytesIO(b''.join(chunks)))
        if image.format not in ('PNG','JPEG') or image.width*image.height>16000000 or min(image.size)<16:raise ValueError()
        pixels=np.asarray(image.convert('RGB'))
    except Exception:raise HTTPException(422,'invalid_image')
    # Prediction is serialized and leaves the event loop available for health probes.
    from starlette.concurrency import run_in_threadpool
    def predict():
        with lock:
            result=list(engine.predict(pixels))
        lines=[]
        for page in result:
            texts=page.get('rec_texts',[]);scores=page.get('rec_scores',[]);boxes=page.get('rec_polys',[])
            for text,score,box in zip(texts,scores,boxes):
                if len(lines)>=1000:break
                lines.append({'text':str(text)[:2000],'confidence':float(score),'polygon':np.asarray(box).tolist()})
        return {'model':'PP-OCRv5-mobile/latin','lines':lines}
    try:return await run_in_threadpool(predict)
    except Exception:raise HTTPException(422,'ocr_extraction_failed')
