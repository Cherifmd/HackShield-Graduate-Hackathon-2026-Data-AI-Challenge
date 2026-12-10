"""Versioned private YOLO models, pinned by SHA-256 and checked class vocabulary."""
import hashlib
import json
import os
import time
from functools import lru_cache
from pathlib import Path

from .settings import ROOT, STORAGE


def specification():
    registry=json.loads((ROOT/'config/vision-models.json').read_text(encoding='utf-8'))
    identifier=os.getenv('YOLO_MODEL_ID') or registry['active_model']
    if identifier not in registry['models']:
        raise ValueError('extraction_failed: unknown YOLO_MODEL_ID')
    spec=dict(registry['models'][identifier])
    override=os.getenv('YOLO_WEIGHTS_PATH','')
    path=Path(override or spec['weights_path'])
    if not path.is_absolute():path=ROOT/path
    spec.update(model_id=identifier,path=path,sha256=os.getenv('YOLO_WEIGHTS_SHA256') or spec['sha256'])
    approved=os.getenv('YOLO_ORIGIN_APPROVED')
    spec['origin_approved']=approved.lower()=='true' if approved else spec.get('origin_approved',False)
    return spec


def availability():
    try:
        spec=specification()
        enabled=os.getenv('YOLO_ENABLED','false').lower()=='true' or bool(os.getenv('YOLO_WEIGHTS_PATH'))
        return {'configured':enabled and spec['path'].is_file(),'enabled':enabled,'model_id':spec['model_id'],'sha256':spec['sha256'],'classes':spec['classes']}
    except (ValueError,KeyError):
        return {'configured':False,'model_id':None,'classes':[]}


@lru_cache(maxsize=2)
def _load(path,digest,classes):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:
        raise ValueError('extraction_failed: empreinte des poids YOLO non validée')
    import torch
    torch.set_num_threads(2)
    os.environ['YOLO_AUTOINSTALL']='false'
    os.environ.setdefault('YOLO_CONFIG_DIR',str(STORAGE/'ultralytics'))
    from ultralytics import YOLO
    import ultralytics
    if hasattr(ultralytics,'settings'):
        ultralytics.settings.update({'sync':False})
    model=YOLO(path,task='detect')
    actual=[model.names[i] for i in sorted(model.names)]
    if actual!=list(classes):
        raise ValueError('extraction_failed: classes YOLO différentes du registre')
    return model


def infer(image):
    if os.getenv('YOLO_ENABLED','false').lower()!='true' and not os.getenv('YOLO_WEIGHTS_PATH'):
        return None
    spec=specification()
    if not spec['path'].is_file():return None
    if not spec['origin_approved'] or len(spec['sha256'])!=64:
        raise ValueError('extraction_failed: origine des poids YOLO non validée')
    # Verify every inference before using the cache: replacing a file cannot bypass its hash.
    digest=hashlib.sha256(spec['path'].read_bytes()).hexdigest()
    if digest!=spec['sha256']:
        raise ValueError('extraction_failed: empreinte des poids YOLO non validée')
    start=time.perf_counter()
    model=_load(str(spec['path']),digest,tuple(spec['classes']))
    result=model.predict(image,device='cpu',verbose=False,imgsz=spec['image_size'],conf=spec['confidence_threshold'],save=False)[0]
    detections=[]
    for box in result.boxes:
        class_id=int(box.cls.item())
        detections.append({'class_id':class_id,'class':result.names[class_id],'confidence':round(float(box.conf.item()),6),'xyxy':[round(float(v),3) for v in box.xyxy.tolist()[0]]})
    return {'detections':detections,'model_id':spec['model_id'],'model_version':digest[:12],'weights_sha256':digest,'classes':spec['classes'],'confidence_threshold':spec['confidence_threshold'],'image_size':spec['image_size'],'original_dimensions':list(image.size),'duration_ms':round((time.perf_counter()-start)*1000,3),'coordinate_system':'pixel xyxy in original image','independent_test_available':False,'limitation':spec['limitation'],'no_detection_does_not_prove_absence':True,'not_for_financial_or_fraud_or_coverage_decision':True}
