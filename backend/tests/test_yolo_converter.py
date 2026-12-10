import json

import pytest
from PIL import Image

from ml.convert_via import box, convert


def test_normalization_and_reject():
    assert box({'name':'rect','x':10,'y':20,'width':40,'height':20},100,100)==(.3,.3,.4,.2)
    assert box({'name':'polygon','all_points_x':[10,50,50],'all_points_y':[20,20,40]},100,100)==(.3,.3,.4,.2)
    with pytest.raises(ValueError):
        box({'name':'rect','x':-1,'y':0,'width':2,'height':3},100,100)


def test_conversion_and_leakage(tmp_path):
    images = tmp_path/'images'
    images.mkdir()
    annotations, groups = {}, {}
    for split in ('train','val','test'):
        name = split+'.png'
        Image.new('RGB',(100,100),{'train':'red','val':'blue','test':'green'}[split]).save(images/name)
        groups[name] = split
        doc = {name:{'filename':name,'regions':[{'shape_attributes':{'name':'rect','x':10,'y':20,'width':40,'height':20},'region_attributes':{'damage':'dent'}}]}}
        path = tmp_path/(split+'.json')
        path.write_text(json.dumps(doc))
        annotations[split] = str(path)
    rows = convert(images,annotations,tmp_path/'out',['dent'],groups)
    assert len(rows)==3
    assert len(list((tmp_path/'out/labels').rglob('*.txt')))==3
    groups['test.png']='train'
    with pytest.raises(ValueError,match='leakage'):
        convert(images,annotations,tmp_path/'bad',['dent'],groups)
