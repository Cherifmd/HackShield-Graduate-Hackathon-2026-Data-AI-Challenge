import {FormEvent,useEffect,useState} from 'react';
import {Policy,api,appendFiles,eur,coverageLabel} from '../lib/portal';

export default function ClaimForm({policies,onCreated}:{policies:Policy[];onCreated:(id:string)=>void}){
 const [policyId,setPolicyId]=useState(policies[0]?.policy_id||''),[busy,setBusy]=useState(false),[error,setError]=useState('');
 useEffect(()=>{if(!policies.some(p=>p.policy_id===policyId))setPolicyId(policies[0]?.policy_id||'')},[policies,policyId]);
 const policy=policies.find(p=>p.policy_id===policyId);
 async function submit(event:FormEvent<HTMLFormElement>){
  event.preventDefault();setBusy(true);setError('');
  const f=new FormData(event.currentTarget),id=String(f.get('claim_id'));
  const claim={claim_id:id,policy_id:policyId,domain:'auto',incident:{date:f.get('date')||null,type:f.get('type'),description:f.get('description'),vehicle:f.get('vehicle')||null,zone:f.get('zone')||null,estimated_amount_eur:f.get('amount')?Number(f.get('amount')):null},attachments:[]};
  const payload=new FormData();payload.set('claim',JSON.stringify(claim));payload.set('synthetic_data',f.get('synthetic')?'true':'false');payload.set('remote_consent',f.get('consent')?'true':'false');appendFiles(payload,f);
  try{await api('/claims',{method:'POST',body:payload});onCreated(id)}catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 return <form className="upload-form panel" onSubmit={submit}><div className="panel-title"><span>＋</span><h2>Déclaration et contrat d’assurance</h2></div>{error&&<div className="alert error" role="alert">{error}</div>}<div className="form-grid">
  <label>Référence du dossier<input name="claim_id" defaultValue={'CLM-UP-'+Date.now().toString().slice(-8)} required pattern="[A-Za-z0-9-]{1,80}"/></label>
  <label>Contrat d’assurance<select name="policy_id" value={policyId} onChange={e=>setPolicyId(e.target.value)} required>{policies.map(p=><option value={p.policy_id} key={p.policy_id}>{p.policy_id}</option>)}</select></label>
  {policy&&<div className="wide policy-card"><strong>Garanties : {Array.isArray(policy.coverage)?policy.coverage.map(coverageLabel).join(', '):coverageLabel(policy.coverage)}</strong><p>Du {policy.effective_from} au {policy.effective_to} · Franchise {eur(Number(policy.deductible_eur))}</p><small>Les garanties et la franchise sont celles de votre contrat.</small></div>}
  <label>Date du sinistre<input name="date" type="date" defaultValue="2026-11-17"/></label><label>Événement<select name="type"><option value="collision">Collision</option><option value="mechanical_failure">Panne mécanique sans collision</option><option value="unknown">À préciser</option></select></label>
  <label>Montant déclaré (EUR)<input name="amount" type="number" min="0" max="10000000" step="0.01" defaultValue="1850"/></label><label>Véhicule<input name="vehicle" maxLength={200}/></label><label>Zone concernée<input name="zone" maxLength={200}/></label><label className="wide">Description de l’événement<textarea name="description" maxLength={10000} rows={3}/></label>
  <label className="wide dropzone">Pièces disponibles<input name="files" type="file" multiple accept=".txt,.pdf,.svg,.png,.jpg,.jpeg,.wav,.mp3,.m4a"/><small>12 pièces maximum · 10 Mo par pièce · 30 Mo au total. Joignez les justificatifs dont vous disposez.</small></label>
  <label className="wide check"><input type="checkbox" name="synthetic" required/>Je confirme utiliser exclusivement les données du dossier de démonstration.</label><label className="wide check"><input type="checkbox" name="consent"/>J’autorise le traitement de ces pièces par un prestataire externe et confirme disposer des droits nécessaires.</label>
  <div className="wide"><button className="primary" disabled={busy||!policy} type="submit">Enregistrer le dossier ↗</button><p className="muted">Le dossier est reçu même si des informations ou des pièces manquent.</p></div>
 </div></form>;
}
