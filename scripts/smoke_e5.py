"""Real quantized E5 retrieval on five explicitly listed synthetic queries."""
import json
import os
import time
from pathlib import Path

from app.contracts import retrieve
from app.dense import encode,load

ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'models/e5/multilingual-e5-small-int8'
os.environ['E5_MODEL_PATH']=str(folder)
queries=[('C-01','Les dommages à ma voiture lors d’un choc sont-ils garantis ?'),('C-02','Une panne du moteur sans accident est-elle exclue ?'),('C-03','Quelles preuves raisonnables faut-il joindre au dossier ?'),('C-04','Que faire si les justificatifs contredisent la déclaration ?'),('C-05','Comment soustraire la franchise au montant de réparation ?')]
records=[]
for expected,query in queries:
    start=time.perf_counter();clauses,mode=retrieve(query)
    assert mode=='bm25+multilingual-e5-small/rrf',mode
    assert len(clauses)==5
    records.append({'query':query,'expected_first':expected,'ranking':[e.attributes['clause_id'] for e in clauses],'duration_ms':round((time.perf_counter()-start)*1000,3)})
vectors=encode(folder,['query: contrat automobile','passage: Le contrat garantit les collisions.'])
assert vectors.shape==(2,384)
manifest=load(str(folder))[2]
report={'status':'actual_local_int8_model_verified','model':manifest['model_id'],'revision':manifest['revision'],'queries':records,'top1_agreement':sum(r['ranking'][0]==r['expected_first'] for r in records)/len(records),'dimension':384,'limitations':['Five short synthetic queries with author-assigned relevance, no independent retrieval benchmark','All five clauses are retained for rule checks, independently of ranking','Quantized ONNX export may differ from float32; pgvector persistence not used']}
(ROOT/'results/e5-smoke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'status':report['status'],'queries':len(records),'top1_agreement':report['top1_agreement'],'dimension':384}))
