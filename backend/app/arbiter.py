"""Pure arbitration boundary: no file, database, provider or settings access."""
from datetime import date
from decimal import Decimal

from .models import Snapshot


class CitationInvalid(ValueError):
    rejected_output = None


def context(snapshot):
    s=Snapshot.model_validate(snapshot)
    by_id={e.evidence_id:e for e in s.evidences}
    kinds={e.attributes.get('kind'):e for e in s.evidences if e.attributes.get('kind') not in ('estimate','clause')}
    clauses={e.attributes['clause_id']:e for e in s.evidences if e.attributes.get('kind')=='clause'}
    return s,by_id,kinds,clauses


def arbitrate(snapshot: dict) -> dict:
    s,by_id,kinds,clauses=context(snapshot)
    declaration=kinds.get('declaration')
    policy=kinds.get('policy')
    checks=kinds.get('checks')
    facts=declaration.attributes if declaration else {}
    pol=policy.attributes if policy else {}
    check=checks.attributes if checks else {}
    refs=[e.evidence_id for e in (declaration,policy,checks) if e]
    risk='unknown' if not s.fraud.available else ('high' if s.fraud.score>=check.get('threshold',.6) else 'low')
    decision='undetermined'; route='human_review'; applicable=['C-03']; amount=None
    explanation='Les preuves ou les conditions de garantie sont insuffisantes. Un complément ou une revue humaine est nécessaire.'
    event=facts.get('event_type')
    relevant=[by_id[r] for r in check.get('relevant_estimates',[]) if r in by_id and by_id[r].attributes.get('kind')=='estimate']
    temporal=False
    if all((facts.get('incident_date'),pol.get('effective_from'),pol.get('effective_to'))):
        temporal=date.fromisoformat(pol['effective_from'])<=date.fromisoformat(facts['incident_date'])<=date.fromisoformat(pol['effective_to'])
    if s.fraud.available and s.fraud.signals and check.get('material_contradictions'):
        route='fraud_review'; applicable=(['C-01'] if event=='collision' else [])+['C-04']
        explanation='Des contradictions matérielles entre la déclaration et les pièces liées nécessitent une revue spécialisée. Elles ne prouvent pas une fraude.'
        refs += [r for rs in s.fraud.signal_evidence.values() for r in rs]
    elif check.get('cross_modal_ambiguity'):
        explanation='La transcription audio contient des informations différentes du formulaire. Une confirmation humaine est nécessaire ; aucune fraude n’est déduite de la voix.'
        refs+=check.get('cross_modal_references',[])
    elif event=='mechanical_failure' and policy and temporal and facts.get('description'):
        decision='not_covered'; route='automatic'; applicable=['C-02']
        explanation='La déclaration décrit une panne mécanique sans collision assurée, exclue par C-02. Aucun règlement n’est calculé.'
    elif (event=='collision' and temporal and 'collision_damage' in pol.get('coverage',[]) and facts.get('description') and relevant and not check.get('document_ambiguity') and s.consistency.status=='consistent'):
        gross=Decimal(relevant[0].attributes['amount_eur'])
        deductible=Decimal(str(pol['deductible_eur']))
        amount=float(max(Decimal('0'),gross-deductible).quantize(Decimal('.01')))
        decision='covered'; route='automatic'; applicable=['C-01','C-05']
        refs.append(relevant[0].evidence_id)
        explanation=f'Collision garantie, preuves documentaires cohérentes. Devis {gross} EUR − franchise {deductible} EUR = {amount:.2f} EUR.'
    for clause in applicable:
        if clause not in clauses:
            raise CitationInvalid('citation_invalid: clause absente '+clause)
        refs.append(clauses[clause].evidence_id)
    refs=list(dict.fromkeys(refs))
    confidence=min((by_id[r].confidence for r in refs),default=0)
    result={'claim_id':s.claim_id,'decision':decision,'route':route,'fraud_score':s.fraud.score,'fraud_available':s.fraud.available,'fraud_risk':risk,'fraud_signals':s.fraud.signals,'eligible_amount_eur':amount,'confidence':confidence,'confidence_method':'minimum des transcriptions utilisées ; non calibré','citations':refs,'clauses':applicable,'explanation':explanation,'needs_human_review':route!='automatic','states':['needs_human_review'] if route!='automatic' else []}
    try:
        validate_citations(result,snapshot)
    except CitationInvalid as error:
        error.rejected_output=result
        raise
    return result


def validate_citations(decision, snapshot):
    s,by_id,kinds,clauses=context(snapshot)
    refs=decision.get('citations',[])
    if not refs or any(r not in by_id for r in refs):
        raise CitationInvalid('citation_invalid: preuve absente')
    if decision.get('claim_id')!=s.claim_id:
        raise CitationInvalid('citation_invalid: autre sinistre')
    required={'declaration','checks'}
    if decision['decision'] in ('covered','not_covered'): required.add('policy')
    cited_kinds={by_id[r].attributes.get('kind') for r in refs}
    if not required <= cited_kinds:
        raise CitationInvalid('citation_invalid: faits de décision absents')
    facts=kinds['declaration'].attributes
    if decision['route']=='fraud_review':
        expected=({'C-01'} if facts.get('event_type')=='collision' else set())|{'C-04'}
        if not s.fraud.signals or not kinds['checks'].attributes.get('material_contradictions'):
            raise CitationInvalid('citation_invalid: contradiction non établie')
    elif decision['decision']=='covered':
        expected={'C-01','C-05'}
        if facts.get('event_type')!='collision':
            raise CitationInvalid('citation_invalid: collision non établie')
        policy=kinds['policy'].attributes
        if (not all((facts.get('incident_date'),policy.get('effective_from'),policy.get('effective_to')))
            or not date.fromisoformat(policy['effective_from'])<=date.fromisoformat(facts['incident_date'])<=date.fromisoformat(policy['effective_to'])
            or 'collision_damage' not in policy.get('coverage',[])
            or s.consistency.status!='consistent'
            or kinds['checks'].attributes.get('document_ambiguity')
            or not facts.get('description')):
            raise CitationInvalid('citation_invalid: conditions de garantie non soutenues')
        relevant=kinds['checks'].attributes.get('relevant_estimates',[])
        estimates=[by_id[r] for r in refs if r in relevant and by_id[r].attributes.get('kind')=='estimate']
        if not estimates:
            raise CitationInvalid('citation_invalid: devis pertinent absent')
        computed=max(Decimal('0'),Decimal(estimates[0].attributes['amount_eur'])-Decimal(str(kinds['policy'].attributes['deductible_eur']))).quantize(Decimal('.01'))
        if Decimal(str(decision['eligible_amount_eur']))!=computed:
            raise CitationInvalid('citation_invalid: montant non soutenu')
    elif decision['decision']=='not_covered':
        expected={'C-02'}
        if facts.get('event_type')!='mechanical_failure':
            raise CitationInvalid('citation_invalid: exclusion hors sujet')
        policy=kinds['policy'].attributes
        if (not all((facts.get('incident_date'),policy.get('effective_from'),policy.get('effective_to')))
            or not date.fromisoformat(policy['effective_from'])<=date.fromisoformat(facts['incident_date'])<=date.fromisoformat(policy['effective_to'])
            or kinds['checks'].attributes.get('cross_modal_ambiguity')
            or kinds['checks'].attributes.get('material_contradictions')
            or not facts.get('description')):
            raise CitationInvalid('citation_invalid: exclusion non soutenue par les faits actuels')
    else:
        expected={'C-03'}
    if decision['route'] not in ('automatic','human_review','fraud_review'):
        raise CitationInvalid('citation_invalid: route invalide')
    if decision['decision']=='undetermined' and decision.get('eligible_amount_eur') is not None:
        raise CitationInvalid('citation_invalid: montant indéterminé attendu')
    if set(decision.get('clauses',[])) != expected:
        raise CitationInvalid('citation_invalid: clause existante mais hors sujet')
    for clause in expected:
        if clause not in clauses or clauses[clause].evidence_id not in refs or not clauses[clause].attributes.get('text'):
            raise CitationInvalid('citation_invalid: clause non soutenue')
    # Reject extra unrelated contract citations even if their IDs exist.
    if any(by_id[r].attributes.get('kind')=='clause' and by_id[r].attributes.get('clause_id') not in expected for r in refs):
        raise CitationInvalid('citation_invalid: citation contractuelle hors sujet')
    return True
