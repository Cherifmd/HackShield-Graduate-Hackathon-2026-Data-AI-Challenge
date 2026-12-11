"""One shared comparison pass: consistency and risk use the same facts."""
from datetime import date
from decimal import Decimal

from .agents import ev
from .models import Consistency, Fraud
from .settings import RULES


def compare(evidences, errors):
    declaration=next(e for e in evidences if e.attributes.get('kind')=='declaration')
    facts=declaration.attributes
    estimates=[e for e in evidences if e.attributes.get('kind')=='estimate']
    signals={}
    issues=[]
    relevant=[]
    cross_modal_refs=[]
    mechanical=facts.get('event_type')=='mechanical_failure'
    for estimate in estimates:
        attrs=estimate.attributes
        zone=attrs.get('zone','').lower()
        linked=bool(attrs.get('reference') or attrs.get('vehicle') or attrs.get('estimate_date'))
        # Attachment membership establishes provenance, but not relevance to this event.
        bodywork=any(word in zone for word in ('aile','portiere','portière','carrosserie','bumper','door','body'))
        is_relevant=linked and not (mechanical and bodywork)
        if not is_relevant:
            issues.append('devis_potentiellement_hors_sujet: lien sémantique au sinistre non établi')
            continue
        if attrs.get('extraction_ambiguous'):
            issues.append('devis_ambigu: valeurs multiples ou contradictoires dans la pièce')
            continue
        relevant.append(estimate)
        refs=[declaration.evidence_id,estimate.evidence_id]
        incident=facts.get('incident_date')
        if incident and attrs.get('estimate_date') and date.fromisoformat(attrs['estimate_date'])<date.fromisoformat(incident):
            signals.setdefault('date_mismatch',[]).extend(refs)
            issues.append(f"date_mismatch: devis {attrs['estimate_date']} antérieur au sinistre {incident}")
        announced=facts.get('amount_eur')
        if announced is not None:
            a,b=Decimal(announced),Decimal(attrs['amount_eur'])
            if abs(a-b)>max(Decimal('1'),abs(b)*Decimal(str(RULES['amount_relative_tolerance']))):
                signals.setdefault('amount_mismatch',[]).extend(refs)
                issues.append(f'amount_mismatch: déclaration {a} EUR / devis {b} EUR')
        for key in ('vehicle','zone'):
            if facts.get(key) and attrs.get(key) and facts[key].strip().casefold()!=attrs[key].strip().casefold():
                signals.setdefault(key+'_mismatch',[]).extend(refs)
                issues.append(key+'_mismatch: valeurs déclarée et documentaire différentes ; revue nécessaire')
    if len({Decimal(e.attributes['amount_eur']) for e in relevant})>1:
        issues.append('devis_ambigu: plusieurs devis avec montants différents')
    # ASR is a hypothesis. Explicit contradictory speech goes to a human and is
    # never converted into an acoustic fraud score or a financial estimate.
    for transcript in (e for e in evidences if e.attributes.get('kind')=='transcript'):
        spoken=transcript.attributes.get('facts',{})
        conflicts=[]
        for key in ('incident_date','event_type'):
            if facts.get(key) and spoken.get(key) and facts[key]!=spoken[key]:conflicts.append(key)
        if facts.get('amount_eur') and spoken.get('amount_eur'):
            a,b=Decimal(facts['amount_eur']),Decimal(spoken['amount_eur'])
            if abs(a-b)>max(Decimal('1'),abs(a)*Decimal(str(RULES['amount_relative_tolerance']))):conflicts.append('amount_eur')
        if conflicts:
            issues.append('audio_a_confirmer: '+', '.join(conflicts)+' diffère entre parole transcrite et formulaire ; aucune fraude déduite')
            cross_modal_refs.extend([declaration.evidence_id,transcript.evidence_id])
    available=bool(relevant) or mechanical
    score=max((RULES['signal_weights'][s] for s in signals),default=0.0)
    fraud=Fraud(score=score,signals=list(signals),available=available,signal_evidence={s:list(dict.fromkeys(refs)) for s,refs in signals.items()})
    status='inconsistent' if signals else ('ambiguous' if issues or (not relevant and not mechanical) or any('extraction_failed' in e or 'invalid_input' in e for e in errors) else 'consistent')
    derived=ev('ev-checks-common','form','pipeline#consistency','Comparaisons déterministes des pièces liées et contrôle de suffisance.',kind='checks',relevant_estimates=[e.evidence_id for e in relevant],issues=issues,material_contradictions=bool(signals),cross_modal_ambiguity=bool(cross_modal_refs),cross_modal_references=list(dict.fromkeys(cross_modal_refs)),document_ambiguity=any('devis_ambigu' in i for i in issues),threshold=RULES['fraud_review_threshold'],risk_available=available)
    return fraud,Consistency(status=status,issues=issues),derived
