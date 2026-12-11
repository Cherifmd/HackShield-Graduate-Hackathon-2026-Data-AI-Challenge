import {Result,eur,labels} from '../lib/portal';

export default function AnalysisResult({result,id,manager,approved}:{result:Result;id:string;manager:boolean;approved:boolean}){
 const d=result.decision;
 return <>
  <div className={manager?'analysis-grid':'client-decision'}>
   {manager&&<section className="panel"><div className="panel-title"><span>01</span><h2>Les pièces du dossier</h2></div><div className="panel-body">
    {result.attachments?.map(p=><div className="piece" key={p.id}><a href={`/api/claims/${id}/sources/${p.id}`} target="_blank" rel="noreferrer"><strong>{p.name}</strong><small>{p.category} ↗</small></a>{/\.(svg|png|jpe?g)$/i.test(p.name)&&<img className="piece-preview" alt="Pièce synthétique du dossier" src={`/api/claims/${id}/sources/${p.id}`}/ >}{/\.(wav|mp3|m4a)$/i.test(p.name)&&<audio controls preload="none" src={`/api/claims/${id}/sources/${p.id}`} aria-label="Écouter la déclaration audio"/>}</div>)}
    <div className="sub-label">EXÉCUTION OBSERVÉE</div>{result.traces?.map((t,i)=><div className="trace" key={i}><span className={t.errors.length?'status amber':'status'}/><span><strong>{t.name}</strong><small>{t.model}</small></span><small>{t.duration_ms.toFixed(0)} ms</small></div>)}
    {result.errors?.map((e,i)=><div className="issue" key={i}>{e}</div>)}
    <div className="note">YOLO apporte des observations visuelles. Ses scores ne prouvent ni coût, ni fraude, ni garantie.</div>
   </div></section>}
   {manager&&result.snapshot&&<section className="panel"><div className="panel-title"><span>02</span><h2>Les preuves & les liens</h2></div><div className="panel-body">
    <div className={'consistency '+result.snapshot.consistency.status}>Cohérence : {result.snapshot.consistency.status}</div>
    {result.snapshot.consistency.issues.map((issue,i)=><div className="issue" key={i}>{issue}</div>)}
    {result.snapshot.evidences.map(e=><article className={'evidence '+(d.citations.includes(e.evidence_id)?'cited':'')} key={e.evidence_id}><div><span className="evidence-type">{e.source_type==='contract'?'CONTRAT':e.source_type.toUpperCase()}</span>{d.citations.includes(e.evidence_id)&&<small>Citée ✓</small>}</div><a href={`/api/claims/${id}/evidence/${e.evidence_id}/source`} target="_blank" rel="noreferrer"><p>{e.claim}</p><code>{e.evidence_id}</code><small className="source">{e.source_ref} ↗</small></a><details className="evidence-attributes"><summary>Consulter les faits structurés</summary><pre>{JSON.stringify(e.attributes,null,2)}</pre></details></article>)}
   </div></section>}
   <section className="panel decision-panel"><div className="panel-title"><span>03</span><h2>{approved?'La décision validée':'La proposition de décision'}</h2></div><div className="panel-body"><div className={'decision-icon '+d.route}>{d.needs_human_review?'◎':'✓'}</div><span className="eyebrow">{labels[d.route]}</span><h2 className="decision-title">{labels[d.decision]}</h2><p className="explanation">{d.explanation}</p>
    {d.eligible_amount_eur!==null&&<div className="amount"><span>MONTANT ÉLIGIBLE APRÈS FRANCHISE</span><strong>{eur(d.eligible_amount_eur)}</strong></div>}
    {manager&&<div className="risk"><span>Indice de risque</span><b>{d.fraud_available?`${Math.round((d.fraud_score||0)*100)} %`:'Indisponible'}</b><div><i style={{width:d.fraud_available?`${(d.fraud_score||0)*100}%`:'0%'}}/></div><small>Indice de vérification ; ne constitue pas une preuve de fraude.</small></div>}
    <div className="sub-label">CLAUSES APPLICABLES</div><div className="clause-tags">{d.clauses.map(c=><span className="secondary" key={c}>{c}</span>)}</div>
    <a className="secondary download" href={`/api/claims/${id}/letter`} target="_blank" rel="noreferrer">↓ {approved?'Télécharger la lettre validée':'Télécharger le projet de lettre'}</a><div className="note">Démonstration fictive. Aucun envoi réel.{!approved&&' Une validation gestionnaire est requise.'}</div>
   </div></section>
  </div>{manager&&<div className="run-foot">Exécution {result.run_id} · Révision {result.revision||1} · {result.duration_ms?.toFixed(0)} ms · Recherche {result.retrieval_mode}</div>}
 </>;
}
