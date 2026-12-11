"""Adapter contracts with simulated models; no real OCR/Whisper/YOLO benchmark."""
import sys
import wave
from types import SimpleNamespace

from PIL import Image

from app import agents
from app.ingestion import inspect_file


def test_audio_adapter_simulated_transcript_with_real_wav(tmp_path,monkeypatch):
    path=tmp_path/'synthetic.wav'
    with wave.open(str(path),'wb') as output:
        output.setnchannels(1);output.setsampwidth(2);output.setframerate(16000);output.writeframes(b'\0\0'*16000)
    class SimulatedWhisper:
        def __init__(self,*args,**kwargs): pass
        def transcribe(self,*args,**kwargs):
            return iter([SimpleNamespace(start=0.0,end=1.0,text='Déclaration fictive de collision.')]),None
    monkeypatch.setitem(sys.modules,'faster_whisper',SimpleNamespace(WhisperModel=SimulatedWhisper))
    from app import audio
    monkeypatch.setattr(audio,'verify_model',lambda path:{'model_id':'simulated-whisper','revision':'simulated-only'})
    monkeypatch.setattr(audio,'decode_bounded',lambda path:([0.1]*16000,{'rms':.1,'duration_seconds':1,'sample_rate':16000}))
    monkeypatch.setenv('AUDIO_MODE','local');monkeypatch.setenv('WHISPER_MODEL_PATH',str(tmp_path/'simulated-model'))
    result=agents.audio_agent(path,inspect_file(path),'test')
    evidence=result['evidences'][0]
    assert '#t=0.00,1.00' in evidence.source_ref
    assert evidence.attributes['not_used_for_fraud']
    assert result['evidences'][0].attributes['model']=='simulated-whisper'


def test_yolo_adapter_origin_rejection(tmp_path,monkeypatch):
    path=tmp_path/'untrusted.pt';path.write_bytes(b'not trusted weights')
    monkeypatch.setenv('YOLO_WEIGHTS_PATH',str(path));monkeypatch.setenv('YOLO_WEIGHTS_SHA256','0'*64)
    monkeypatch.setenv('YOLO_ORIGIN_APPROVED','false')
    import pytest
    with pytest.raises(ValueError,match='origine'):
        agents.yolo_predict(Image.new('RGB',(64,64),'gray'))


def test_simulated_detection_never_sets_financial_or_fraud_facts(tmp_path,monkeypatch):
    path=tmp_path/'synthetic.png'
    image=Image.new('RGB',(128,128),'gray')
    from PIL import ImageDraw
    draw=ImageDraw.Draw(image);draw.line((0,0,128,128),fill='black',width=5);image.save(path)
    monkeypatch.setattr(agents,'yolo_predict',lambda image:[{'class':'dent','confidence':.87,'xyxy':[20,20,60,60]}])
    result=agents.vision_agent(path,inspect_file(path),'test')
    detection=next(e for e in result['evidences'] if e.attributes['kind']=='yolo_detection')
    assert detection.attributes['detections'][0]['class']=='dent'
    assert not any(k in detection.attributes for k in ('amount_eur','fraud_score','coverage'))


def test_gemini_failure_does_not_drop_yolo_evidence(tmp_path,monkeypatch):
    path=tmp_path/'synthetic.png'
    from PIL import ImageDraw
    image=Image.new('RGB',(128,128),'gray');ImageDraw.Draw(image).line((0,0,128,128),fill='black',width=5);image.save(path)
    def unavailable(*args): raise ValueError('provider unavailable')
    monkeypatch.setattr(agents,'gemini_extract',unavailable)
    monkeypatch.setattr(agents,'yolo_predict',lambda image:{'detections':[{'class':'dent','confidence':.4,'xyxy':[1,1,20,20]}],'model_id':'simulated-only'})
    result=agents.vision_agent(path,inspect_file(path),'test','hybrid',True)
    assert any(e.attributes.get('kind')=='yolo_detection' for e in result['evidences'])
    assert any('Gemini' in e for e in result['errors'])
