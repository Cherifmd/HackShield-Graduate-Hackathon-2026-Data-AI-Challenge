"""Evaluation harness only. Official answer files are never loaded by the pipeline/API."""
import argparse
import json
import statistics
import platform
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .arbiter import validate_citations
from .pipeline import analyze, load_example
from .settings import DATA, ROOT


def percentile(values,p):
    values=sorted(values)
    if not values: return None
    position=(len(values)-1)*p
    low=int(position); high=min(low+1,len(values)-1)
    return values[low]+(values[high]-values[low])*(position-low)


def evaluate(output,mode='local'):
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    # Labels are evaluated in this test harness, never passed to any extractor/model.
    labels=json.loads((DATA/'synthetic-dataset/expected-results.json').read_text())
    public=[]; runs=[]
    for label in labels:
        claim,policy,base=load_example(label['claim_id'])
        result=analyze(claim,policy,base,mode=mode)
        d=result['decision']; validate_citations(d,result['snapshot']); runs.append(result)
        public.append({'claim_id':claim['claim_id'],'decision':d['decision'],'route':d['route'],'decision_correct':d['decision']==label['coverage_decision'],'route_correct':d['route']==label['route'],'required_clauses_present':set(label['required_citations'])<=set(d['clauses']),'risk':d['fraud_risk'],'risk_correct':d['fraud_risk']==label['fraud_risk'],'eligible_amount_eur':d['eligible_amount_eur'],'duration_ms':result['duration_ms'],'errors':result['errors']})
    # This split is evaluated only after the public regression implementation is frozen.
    heldout_specs=json.loads((ROOT/'backend/tests/heldout.json').read_text())
    heldout=[]
    with tempfile.TemporaryDirectory(prefix='vericlaim-test-') as folder:
        base=Path(folder)
        for i,spec in enumerate(heldout_specs):
            event=spec['type']; date=spec['date']; amount=spec['amount']
            path=base/f'estimate-{i}.txt'
            zone='moteur' if event=='mechanical_failure' else 'portiere avant gauche'
            path.write_text(f'Reference: NEW-{i}\nVehicule: fictif\nZone: {zone}\nMontant total TTC: {amount} EUR\nDate du devis: {date}\n',encoding='utf-8')
            claim={'claim_id':f'HELDOUT-{i}','incident':{'type':event,'date':date,'description':'Panne moteur sans collision' if event=='mechanical_failure' else 'Choc en stationnement'},'estimated_amount_eur':amount,'attachments':[path.name]}
            policy={'policy_id':f'POL-H-{i}','coverage':['collision_damage'],'deductible_eur':spec['deductible'],'effective_from':'2026-01-01','effective_to':'2026-12-31'}
            result=analyze(claim,policy,base,allowed_root=base,mode='local')
            d=result['decision']
            heldout.append({'name':spec['name'],'decision':d['decision'],'route':d['route'],'net':d['eligible_amount_eur'],'correct':d['decision']==spec['expected'] and d['eligible_amount_eur']==spec['net'],'duration_ms':result['duration_ms']})
    sample=analyze(*load_example('CLM-DEMO-001'),mode=mode)
    durations=[r['duration_ms'] for r in runs]
    agent_errors=Counter(t['name'] for r in runs for t in r['traces'] if t['errors'])
    agent_totals=Counter(t['name'] for r in runs for t in r['traces'])
    tokens=sum(e['attributes'].get('usage',{}).get('totalTokenCount',0) for r in runs for e in r['snapshot']['evidences'])
    valid=sum(len(r['decision']['citations']) for r in runs)
    metrics={'status':'measured','generated_at':datetime.now(timezone.utc).isoformat(),'mode':mode,'profile':'HACKATHON_AXA','public':{'n':len(public),'decision_accuracy':sum(p['decision_correct'] for p in public)/len(public),'routing_accuracy':sum(p['route_correct'] for p in public)/len(public),'abstention_rate':sum(r['decision']['needs_human_review'] for r in runs)/len(runs),'valid_citations':valid,'citation_validity_rate':1.0,'rule_relevance_checks_passed':True,'semantic_relevance_human_audit':None,'latency_mean_ms':statistics.mean(durations),'latency_p95_ms':percentile(durations,.95),'cases':public},'heldout':{'n':len(heldout),'accuracy':sum(r['correct'] for r in heldout)/len(heldout),'cases':heldout,'protocol':'Synthetic authored before rules; first evaluated after public regression; no prompt tuning. Tiny convenience split, no population inference.'},'sample_claim':{'decision':sample['decision']['decision'],'route':sample['decision']['route'],'limitation':'Effective dates absent from embedded policy; human review rather than assumed coverage.'},'extraction':{'estimate_amount_exact_match_public':sum(any(e['attributes'].get('kind')=='estimate' and e['attributes'].get('amount_eur')=='1850.00' for e in r['snapshot']['evidences']) for r in runs if any(p['category']=='document' for p in r['attachments']))/3,'denominator':3,'fields':'TTC amount from three references to the same synthetic estimate; no independent document benchmark'},'agents':{'calls':dict(agent_totals),'calls_with_errors':dict(agent_errors)},'fraud':{'score_is_risk_not_label':True,'ground_truth_fraud_labels':False,'precision':None,'recall':None,'pr_auc':None,'unknown_scores_excluded_from_mean':True,'mean_available_score':statistics.mean(r['decision']['fraud_score'] for r in runs if r['decision']['fraud_available']),'aggregation':'maximum, correlated contradictions never added'},'tokens':tokens if mode=='hybrid' else 0,'estimated_api_cost_eur':0 if mode=='local' else None,'local_cpu_cost_eur':None,'cost_note':'Local mode has no provider calls; host electricity/time not estimated. Hybrid price unavailable until verified tariff and billing tier.','photo_benchmark':{'n':0,'yolo':None,'gemini':None,'combined':None,'status':'independent_photo_test_not_available'},'limitations':['Public cases are regression cases, not generalization evidence.','Held-out split has four constructed cases, not 200 independent cases.','Vision quality is heuristic; no damage manufactured.','OCR/audio/E5 adapters optional and not benchmarked unless separately reported.']}
    metrics['runtime']={'python':platform.python_version(),'platform':platform.platform(),'inference_concurrency':2,'timing':'single run per case; wall clock includes process startup'}
    metrics['provider_successful_observations']=sum(e['attributes'].get('kind')=='vision_observation' for r in runs for e in r['snapshot']['evidences'])
    name='metrics.json' if mode=='local' else 'metrics-hybrid.json'
    (output/name).write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')
    (output/('example-decision.json' if mode=='local' else 'example-decision-hybrid.json')).write_text(json.dumps(runs[0]['decision'],ensure_ascii=False,indent=2),encoding='utf-8')
    (output/'example-evidence-store.json').write_text(json.dumps(runs[0]['snapshot'],ensure_ascii=False,indent=2),encoding='utf-8')
    report=f'''# Mesures VeriClaim / CELLUNOVA

Mode : {mode}. Cas publics : {len(public)}. Décisions correctes : {sum(p['decision_correct'] for p in public)}/{len(public)}. Routage correct : {sum(p['route_correct'] for p in public)}/{len(public)}.

Latence moyenne : {statistics.mean(durations):.2f} ms ; p95 : {percentile(durations,.95):.2f} ms. Une exécution par dossier, sans intervalle de confiance ni prétention de représentativité.

Test tenu à l'écart : {sum(r['correct'] for r in heldout)}/{len(heldout)}. Jeu minuscule, synthétique, écrit avant les règles. Les quatre cas officiels sont publics et servent à la régression.

Citations : {valid} références existantes et contrôles de pertinence déterministes réussis. Une validation sémantique humaine indépendante reste à mesurer.

Sample-claim : revue humaine ; dates de police absentes. Devis réutilisé de 004 : carrosserie potentiellement hors sujet pour panne moteur ; aucune contradiction comptée sur ce document. Une variante avec devis moteur pertinent est évaluée dans le jeu tenu à l'écart.

Pas de vérité terrain de fraude avérée : PR-AUC, rappel et faux positifs statistiques indisponibles. L'indice de risque n'est pas une probabilité calibrée.

YOLO/Gemini/combinaison sur photos : non mesurés. Pilote YOLO privé intégré ; ses métriques VehiDE sont des mesures de validation, sans test photo indépendant. Les contrôles réels audio, E5 et OCR sont consignés séparément lorsqu'ils sont disponibles. Aucune dépense Azure, aucune ressource créée.
'''
    (output/'report.md').write_text(report,encoding='utf-8')
    print(json.dumps({'output':str(output),'mode':mode,'public_correct':sum(p['decision_correct'] and p['route_correct'] for p in public),'public_n':len(public),'heldout_correct':sum(r['correct'] for r in heldout),'heldout_n':len(heldout)}))
    return metrics


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',default='results'); parser.add_argument('--mode',choices=['local','hybrid'],default='local')
    args=parser.parse_args(); evaluate(args.output,args.mode)
