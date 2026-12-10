"""Real private-model integration smoke on generated pixels, not a photo benchmark."""
import io
import json
import os
from pathlib import Path

from PIL import Image,ImageDraw

from .agents import vision_agent
from .ingestion import inspect_file
from .settings import ROOT, STORAGE
from .vision_models import infer, specification


def main():
    spec=specification()
    image=Image.new('RGB',(640,480),'#eeeeee');draw=ImageDraw.Draw(image)
    draw.rectangle((80,180,560,340),fill='#468594');draw.rectangle((200,100,400,210),fill='#468594')
    draw.ellipse((120,300,220,400),fill='black');draw.ellipse((420,300,520,400),fill='black')
    draw.line((250,230,280,270,310,230,340,260),fill='red',width=8)
    path=STORAGE/'smoke-yolo-synthetic.png';path.parent.mkdir(parents=True,exist_ok=True);image.save(path)
    os.environ['YOLO_ENABLED']='true'
    os.environ['YOLO_ORIGIN_APPROVED']='true'
    first=infer(image)
    warm=infer(image)
    assert first is not None and first['classes']==spec['classes']
    result=vision_agent(path,inspect_file(path),'smoke',mode='local',remote_authorized=False)
    evidence=next(e for e in result['evidences'] if e.attributes.get('kind')=='yolo_detection')
    report={'status':'real_yolo_inference_succeeded','input':'generated_synthetic_pixels_not_photo_benchmark','model_id':first['model_id'],'sha256':first['weights_sha256'],'classes':first['classes'],'first_inference_ms':first['duration_ms'],'warm_inference_ms':warm['duration_ms'],'detections':warm['detections'],'evidence':evidence.model_dump(mode='json'),'errors':result['errors'],'no_damage_ground_truth_available':True}
    output=Path(os.getenv('RESULTS_PATH',str(ROOT/'results')))
    output.mkdir(parents=True,exist_ok=True)
    (output/'yolo-smoke.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({'status':report['status'],'classes':first['classes'],'detection_count':len(warm['detections']),'first_inference_ms':first['duration_ms'],'warm_inference_ms':warm['duration_ms']}))


if __name__=='__main__': main()
