"""Local E5 ONNX adapter, without Transformers or network access."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from .settings import ROOT


@lru_cache(maxsize=1)
def load(path):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    folder=Path(path)
    manifest=json.loads((ROOT/'config/e5-model.json').read_text(encoding='utf-8'))
    for record in manifest['files']:
        file=folder/record['file']
        if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest()!=record['sha256']:raise ValueError('E5 model integrity mismatch')
    tokenizer=Tokenizer.from_file(str(folder/'onnx/tokenizer.json'))
    tokenizer.enable_truncation(max_length=512)
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id('<pad>') or 0,pad_token='<pad>')
    options=ort.SessionOptions();options.intra_op_num_threads=2;options.inter_op_num_threads=1
    session=ort.InferenceSession(str(folder/'onnx/model_qint8_avx512_vnni.onnx'),sess_options=options,providers=['CPUExecutionProvider'])
    return tokenizer,session,manifest


def encode(path,texts):
    import numpy as np
    tokenizer,session,manifest=load(str(path))
    encoded=tokenizer.encode_batch(texts)
    values={'input_ids':np.array([item.ids for item in encoded],dtype=np.int64),'attention_mask':np.array([item.attention_mask for item in encoded],dtype=np.int64),'token_type_ids':np.array([item.type_ids for item in encoded],dtype=np.int64)}
    inputs={item.name:values[item.name] for item in session.get_inputs()}
    output=session.run(None,inputs)[0]
    if output.ndim==3:
        mask=values['attention_mask'][...,None]
        output=(output*mask).sum(axis=1)/np.maximum(mask.sum(axis=1),1)
    if output.ndim!=2 or output.shape[1]!=384:raise ValueError('Unexpected E5 output shape')
    norms=np.linalg.norm(output,axis=1,keepdims=True)
    if not np.isfinite(output).all() or np.any(norms==0):raise ValueError('Invalid E5 vectors')
    return output/norms
