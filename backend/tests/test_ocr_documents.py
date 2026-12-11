from PIL import Image

from app import agents,ocr
from app.ingestion import inspect_file


def recognition(confidence=.99):
    text='Devis fictif\nDate du devis : 17/11/2026\nTotal TTC : 1 850 EUR'
    return {'text':text,'confidence':confidence,'model':'simulated-paddle-adapter','lines':[{'text':line,'confidence':confidence,'polygon':[[0,0],[100,0],[100,20],[0,20]]} for line in text.splitlines()]}


def test_photographed_estimate_uses_document_adapter_and_not_damage_model(tmp_path,monkeypatch):
    path=tmp_path/'photo-devis.png';Image.new('RGB',(256,256),'white').save(path)
    monkeypatch.setattr(ocr,'enabled',lambda:True)
    monkeypatch.setattr(ocr,'recognize',lambda image:recognition())
    def forbidden(image):raise AssertionError('A photographed estimate must not go to damage detection')
    monkeypatch.setattr(agents,'yolo_predict',forbidden)
    value=agents.vision_agent(path,inspect_file(path),'photo')
    evidence=value['evidences'][0]
    assert evidence.attributes['amount_eur']=='1850.00'
    assert evidence.attributes['estimate_date']=='2026-11-17'
    assert evidence.attributes['original_format']=='png'
    assert not evidence.attributes['extraction_ambiguous']
    assert evidence.confidence==.99
    assert value['model']=='PaddleOCR+rules'


def test_uncertain_ocr_cannot_support_automatic_financial_decision(tmp_path,monkeypatch):
    path=tmp_path/'scan.pdf';path.write_bytes(b'%PDF- simulated input already inspected')
    result=recognition(.60)
    monkeypatch.setattr(agents,'scan_ocr',lambda path:([result['text']],[result]))
    value=agents.document_agent(path,{'pages':[''],'original_format':'pdf','sha256':'0'*64},'scan')
    assert value['evidences'][0].attributes['extraction_ambiguous']
    assert value['evidences'][0].confidence==.60


def test_ocr_provider_failure_keeps_no_invented_amount(tmp_path,monkeypatch):
    path=tmp_path/'unreadable.png';Image.new('RGB',(256,256),'white').save(path)
    monkeypatch.setattr(ocr,'enabled',lambda:True)
    def unavailable(image):raise ConnectionError('simulated unavailable')
    monkeypatch.setattr(ocr,'recognize',unavailable)
    value=agents.vision_agent(path,inspect_file(path),'failed')
    assert not any(e.attributes.get('kind')=='estimate' for e in value['evidences'])
    assert any('OCR' in error for error in value['errors'])
