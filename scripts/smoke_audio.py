"""Actual optional model check on operator-generated French synthetic speech."""
import json
import os
import platform
import re
import time
import unicodedata
import wave
from pathlib import Path

import numpy as np

from app import audio
from app.agents import audio_agent
from app.ingestion import inspect_file

ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'.runtime/audio-smoke'
clear=folder/'clear.wav'
if not clear.is_file():raise SystemExit('Run scripts/create_synthetic_audio.ps1 first, or provide the documented synthetic WAV.')
os.environ['AUDIO_MODE']='local'
os.environ['WHISPER_MODEL_PATH']=str(ROOT/'models/audio/faster-whisper-base')
reference='Le sinistre est une collision en stationnement. La date du sinistre est le 17 novembre 2026. Le montant est de 1850 euros.'
signal,quality=audio.decode_bounded(clear)
rng=np.random.default_rng(42)
variants={'clear':signal,'noisy_10db':np.clip(signal+rng.normal(0,quality['rms']/(10**(.5)),len(signal)),-1,1),'silence':np.zeros(32000,dtype=np.float32)}


def tokens(text):
    return re.findall(r'\w+',unicodedata.normalize('NFKD',text).encode('ascii','ignore').decode().lower())


def wer(reference,prediction):
    first,second=tokens(reference),tokens(prediction)
    previous=list(range(len(second)+1))
    for i,a in enumerate(first,1):
        current=[i]
        for j,b in enumerate(second,1):current.append(min(current[-1]+1,previous[j]+1,previous[j-1]+(a!=b)))
        previous=current
    return previous[-1]/len(first)


records=[]
for name,samples in variants.items():
    path=folder/(name+'.wav')
    with wave.open(str(path),'wb') as output:
        output.setnchannels(1);output.setsampwidth(2);output.setframerate(16000);output.writeframes((samples*32767).astype('<i2').tobytes())
    start=time.perf_counter();result=audio_agent(path,inspect_file(path),name.replace('_','-'))
    text=' '.join(e.claim for e in result['evidences'])
    records.append({'fixture':name,'seconds':round(time.perf_counter()-start,3),'transcript':text,'wer':wer(reference,text) if name!='silence' else None,'evidence_count':len(result['evidences']),'errors':result['errors'],'evidences':[e.model_dump(mode='json') for e in result['evidences']]})
assert records[0]['evidence_count']>0,'No clear speech transcribed'
assert records[2]['evidence_count']==0,'Silence must not produce facts'
manifest=audio.verify_model(os.environ['WHISPER_MODEL_PATH'])
report={'status':'actual_local_model_verified','model':manifest['model_id'],'revision':manifest['revision'],'runtime':platform.platform(),'fixtures':'One French Windows Hortense synthetic utterance, one deterministic noisy copy, one silence. No real speaker benchmark.','reference':reference,'normalization':'WER: lowercase, accent removal, punctuation removal; numbers remain literal','samples':records,'cost_api_eur':0,'limitations':['Single synthetic voice and sentence; no generalization claim','French language forced; dialects and spontaneous speech not evaluated','ASR hypotheses require confirmation; no acoustic or accent-based fraud scoring']}
(ROOT/'results/audio-smoke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'status':report['status'],'samples':[{'fixture':r['fixture'],'seconds':r['seconds'],'wer':r['wer'],'evidences':r['evidence_count']} for r in records]}))
