import hashlib
import json
import sys
from types import SimpleNamespace

import pytest

from app import vision_models


def test_versioned_model_replacement(tmp_path,monkeypatch):
    (tmp_path/'config').mkdir()
    registry={'active_model':'v1','models':{'v1':{'weights_path':'models/a.pt','sha256':'a'*64,'classes':['dent'],'origin_approved':True},'v2':{'weights_path':'models/b.pt','sha256':'b'*64,'classes':['dent'],'origin_approved':True}}}
    (tmp_path/'config/vision-models.json').write_text(json.dumps(registry))
    monkeypatch.setattr(vision_models,'ROOT',tmp_path)
    monkeypatch.delenv('YOLO_MODEL_ID',raising=False)
    monkeypatch.delenv('YOLO_WEIGHTS_SHA256',raising=False)
    assert vision_models.specification()['model_id']=='v1'
    monkeypatch.setenv('YOLO_MODEL_ID','v2')
    assert vision_models.specification()['sha256']=='b'*64
    assert vision_models.specification()['path']==tmp_path/'models/b.pt'


def test_checkpoint_class_vocabulary_is_checked(tmp_path,monkeypatch):
    path=tmp_path/'model.pt';path.write_bytes(b'simulated checkpoint contract')
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    monkeypatch.setitem(sys.modules,'torch',SimpleNamespace(set_num_threads=lambda n:None))
    monkeypatch.setitem(sys.modules,'ultralytics',SimpleNamespace(YOLO=lambda *a,**k:SimpleNamespace(names={0:'wrong-class'})))
    with pytest.raises(ValueError,match='classes'):
        vision_models._load(str(path),digest,('dent',))


def test_disabled_model_does_not_load_private_weights(monkeypatch):
    monkeypatch.setenv('YOLO_ENABLED','false');monkeypatch.setenv('YOLO_WEIGHTS_PATH','')
    assert vision_models.infer(None) is None
