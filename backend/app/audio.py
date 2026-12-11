"""Bounded local speech transcription. ASR hypotheses never determine settlement."""
import hashlib
import json
import math
import os
import re
from datetime import date
from pathlib import Path

from .settings import ROOT

MAX_SECONDS=180


def verify_model(path):
    manifest=json.loads((ROOT/'config/audio-model.json').read_text(encoding='utf-8'))
    folder=Path(path).resolve()
    for entry in manifest['files']:
        file=folder/entry['file']
        if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest()!=entry['sha256']:
            raise ValueError('Audio model integrity mismatch')
    return manifest


def decode_bounded(path):
    import av
    import numpy as np
    chunks=[];count=0
    with av.open(str(path)) as container:
        if not container.streams.audio: raise ValueError('Audio stream absent')
        stream=container.streams.audio[0]
        if container.duration and container.duration/av.time_base>MAX_SECONDS: raise ValueError('Audio duration limit')
        resampler=av.AudioResampler(format='s16',layout='mono',rate=16000)
        for frame in container.decode(stream):
            for output in resampler.resample(frame):
                samples=output.to_ndarray().reshape(-1)
                count+=len(samples)
                if count>MAX_SECONDS*16000: raise ValueError('Audio duration limit')
                chunks.append(samples)
        for output in resampler.resample(None):
            samples=output.to_ndarray().reshape(-1);count+=len(samples)
            if count>MAX_SECONDS*16000: raise ValueError('Audio duration limit')
            chunks.append(samples)
    if not chunks: raise ValueError('Empty audio')
    signal=np.concatenate(chunks).astype(np.float32)/32768.0
    return signal,{'duration_seconds':round(count/16000,3),'sample_rate':16000,'rms':float(np.sqrt(np.mean(signal**2)))}


def speech_facts(text):
    """Only explicit statements; keep hypotheses separate from form/document facts."""
    from .agents import parse_money
    facts={};normalized=text.casefold()
    dates=[]
    for match in re.finditer(r'date du sinistre.{0,25}?(\d{4}-\d{2}-\d{2}|\d{1,2}[/.]\d{1,2}[/.]\d{4}|\d{1,2}\s+[a-zéûô]+\s+\d{4})',normalized):
        raw=match[1]
        try:
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}',raw): parsed=date.fromisoformat(raw)
            elif re.search(r'[/.]',raw):
                day,month,year=map(int,re.split(r'[/.]',raw));parsed=date(year,month,day)
            else:
                day,month,year=raw.split()
                months=['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre']
                parsed=date(int(year),months.index(month)+1,int(day))
            dates.append(parsed.isoformat())
        except ValueError:continue
    if len(set(dates))==1:facts['incident_date']=dates[0]
    amounts=[]
    for raw in re.findall(r'montant(?: déclaré)?\s*(?:est de|est|de|:)\s*([\d .,\u202f\xa0]+)\s*(?:euros?|eur|€)',normalized):
        try:amounts.append(str(parse_money(raw.strip())))
        except ValueError:continue
    if len(set(amounts))==1:facts['amount_eur']=amounts[0]
    if re.search(r'panne mécanique sans collision',normalized):facts['event_type']='mechanical_failure'
    elif re.search(r'sinistre est (?:une )?collision',normalized):facts['event_type']='collision'
    return facts


def transcribe(path,info,identifier):
    from .agents import ev
    if os.getenv('AUDIO_MODE','disabled')!='local' or not os.getenv('WHISPER_MODEL_PATH'):
        return {'evidences':[],'errors':['provider_unavailable: audio local non activé'],'model':'disabled','version':'2.0.0'}
    manifest=verify_model(os.environ['WHISPER_MODEL_PATH'])
    signal,quality=decode_bounded(path)
    if quality['rms']<0.0001:
        return {'evidences':[],'errors':['low_quality: audio silencieux ; aucune transcription inventée'],'model':manifest['model_id'],'version':'2.0.0'}
    from faster_whisper import WhisperModel
    model=WhisperModel(os.environ['WHISPER_MODEL_PATH'],device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
    segments,metadata=model.transcribe(signal,language='fr',beam_size=3,condition_on_previous_text=False,vad_filter=True)
    evidences=[];errors=[]
    for n,segment in enumerate(segments):
        if n>=200:raise ValueError('Transcription segment limit')
        text=segment.text.strip()[:3000]
        if not text:continue
        logprob=getattr(segment,'avg_logprob',None)
        no_speech=getattr(segment,'no_speech_prob',1.0)
        usable=logprob is not None and logprob>=-1.0 and no_speech<0.6
        confidence=min(.95,math.exp(logprob)) if logprob is not None else 0.0
        evidence=ev(f'ev-audio-{identifier}-{n}','audio',f'{path.name}#t={segment.start:.2f},{segment.end:.2f}',text,
                    kind='transcript',start=segment.start,end=segment.end,not_used_for_fraud=True,model=manifest['model_id'],model_revision=manifest['revision'],document_sha256=info['sha256'],
                    quality=quality,avg_logprob=logprob,no_speech_probability=no_speech,facts=speech_facts(text) if usable else {},hypothesis=True,requires_confirmation=True,confidence_method='exp(avg_logprob), plafonné à 0,95 ; non calibré')
        evidence.confidence=confidence
        evidences.append(evidence)
        if not usable:errors.append('low_quality: transcription incertaine ; faits non extraits')
    if not evidences:errors.append('low_quality: aucune parole exploitable détectée')
    return {'evidences':evidences,'errors':list(dict.fromkeys(errors)),'model':manifest['model_id'],'version':'2.0.0'}
