import hashlib
import os
import re

from rank_bm25 import BM25Okapi

from .agents import ev
from .settings import DATA


def retrieve(query: str,contract_id=None,expected_version=None):
    path=DATA/'synthetic-dataset/contracts/auto-policy-synthetic.md'
    text=path.read_text(encoding='utf-8')
    version=hashlib.sha256(path.read_bytes()).hexdigest()
    if contract_id not in (None,'hackathon-auto') or (expected_version and expected_version!=version):
        raise ValueError('Contract version unavailable or rules profile unsupported')
    sections=re.findall(r'## Clause (C-\d{2}) - ([^\n]+)\n(.*?)(?=\n## Clause|\Z)',text,re.S)
    tokens=lambda s: re.findall(r'\w+',s.lower())
    corpus=[title+' '+body.strip() for _,title,body in sections]
    scores=BM25Okapi([tokens(s) for s in corpus]).get_scores(tokens(query))
    lexical=sorted(range(len(sections)),key=lambda i:float(scores[i]),reverse=True)
    rankings=[lexical]
    mode='bm25'
    path_model=os.getenv('E5_MODEL_PATH')
    if path_model:
        try:
            from pathlib import Path
            if (Path(path_model)/'onnx/model_qint8_avx512_vnni.onnx').is_file():
                from .dense import encode
                vectors=encode(path_model,['query: '+query]+['passage: '+s for s in corpus])
            else:
                from sentence_transformers import SentenceTransformer
                model=SentenceTransformer(path_model,local_files_only=True,device='cpu')
                vectors=model.encode(['query: '+query]+['passage: '+s for s in corpus],normalize_embeddings=True)
            dense=sorted(range(len(sections)),key=lambda i:float(vectors[0]@vectors[i+1]),reverse=True)
            rankings.append(dense)
            mode='bm25+multilingual-e5-small/rrf'
        except Exception:
            mode='bm25/e5_unavailable_fallback'
    rrf={i:sum(1/(60+ranking.index(i)+1) for ranking in rankings) for i in range(len(sections))}
    order=sorted(rrf,key=rrf.get,reverse=True)
    # Every condition/exclusion is retained, regardless of retrieval rank.
    evidences=[]
    for i in order:
        clause,title,body=sections[i]
        evidences.append(ev('ev-contract-'+clause.lower(),'contract','auto-policy-synthetic.md#'+clause,title+': '+body.strip(),kind='clause',clause_id=clause,text=body.strip(),contract_version=version,retrieval_rank=order.index(i)+1,rrf_score=rrf[i],examined=True))
    if {e.attributes['clause_id'] for e in evidences}!={'C-01','C-02','C-03','C-04','C-05'}:
        raise ValueError('extraction_failed: clauses manquantes')
    return evidences,mode
