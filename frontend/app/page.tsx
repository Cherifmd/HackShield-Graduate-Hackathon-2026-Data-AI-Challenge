'use client';
import {FormEvent,useCallback,useEffect,useRef,useState} from 'react';
import AnalysisResult from './components/AnalysisResult';
import ClaimForm from './components/ClaimForm';
import WorkflowActions from './components/WorkflowActions';
import MetricsPanel from './components/MetricsPanel';
import {Detail,Event,Policy,Result,User,Workflow,api,labels,post,stageLabel} from './lib/portal';

type ClaimItem={claim_id:string;workflow:Workflow};
type Monitor={counts:Record<string,number>;mean_ms:number|null;p95_ms:number|null;cost_status:string;tokens_observed:number;successful_remote_calls:number;agent_errors:Record<string,number>;window:string;jobs:{job_id:string;claim_id:string;state:string;attempts:number;error_code:string|null}[];models:Record<string,string|null>};
const examples=[['CLM-SYN-001','Collision documentée'],['CLM-SYN-002','Pièce manquante'],['CLM-SYN-003','Informations contradictoires'],['CLM-SYN-004','Panne mécanique'],['CLM-DEMO-001','Examen de recevabilité']];
const eventLabels:Record<string,string>={'claim.received':'Dossier reçu','analysis.queued':'Analyse en file','analysis.started':'Analyse démarrée','validation.started':'Vérification des pièces','validation.completed':'Pièces contrôlées','agent.started':'Lecture des pièces','agent.completed':'Pièces examinées','contract.started':'Examen des garanties','contract.completed':'Contrat vérifié','consistency.started':'Audit de cohérence','consistency.completed':'Cohérence évaluée','arbitration.started':'Étude de la prise en charge','arbitration.completed':'Proposition calculée','analysis.completed':'Analyse terminée','analysis.failed':'Analyse interrompue','complement.requested':'Complément demandé','revision.created':'Nouvelle révision','decision.approved':'Décision validée'};

export default function Home(){
 const [user,setUser]=useState<User|null>(null),[loading,setLoading]=useState(true),[registering,setRegistering]=useState(false),[view,setView]=useState('workspace');
 const [claims,setClaims]=useState<ClaimItem[]>([]),[policies,setPolicies]=useState<Policy[]>([]),[selected,setSelected]=useState(''),[detail,setDetail]=useState<Detail|null>(null),[result,setResult]=useState<Result|null>(null),[events,setEvents]=useState<Event[]>([]);
 const [error,setError]=useState(''),[saved,setSaved]=useState(''),[busy,setBusy]=useState(false),[metrics,setMetrics]=useState<Record<string,unknown>|null>(null),[monitor,setMonitor]=useState<Monitor|null>(null),[health,setHealth]=useState<{mode:string;features:Record<string,unknown>}|null>(null);
 const selection=useRef('');
 const generation=useRef(0),pendingJob=useRef(false),latestVersion=useRef(0);
 const manager=user?.role==='manager';
 useEffect(()=>{api('/health').then(setHealth).catch(()=>{});api('/auth/me').then(setUser).catch(()=>{}).finally(()=>setLoading(false))},[]);
 const refresh=useCallback(async(id:string)=>{
  if(pendingJob.current)return;
  const epoch=generation.current;
  const [items,d,ev]=await Promise.all([api('/claims'),api(`/claims/${id}`),api(`/claims/${id}/events`)]);
  if(selection.current!==id||epoch!==generation.current||d.workflow.version<latestVersion.current)return;
  latestVersion.current=d.workflow.version;
  setClaims(items);setDetail(d);setEvents(ev);
  if(!['queued','analyzing'].includes(d.workflow.state)){
   try{const r=await api(`/claims/${id}/result`);if(selection.current===id&&epoch===generation.current&&latestVersion.current===d.workflow.version)setResult(r)}catch{if(selection.current===id&&epoch===generation.current&&latestVersion.current===d.workflow.version)setResult(null)}
  }else setResult(null);
 },[]);
 useEffect(()=>{
  if(!user)return;
  let active=true;
  api('/policies').then((items:{policy:Policy}[])=>{if(active)setPolicies(items.map(p=>p.policy))}).catch(e=>{if(active)setError(e.message)});
  api('/claims').then((items:ClaimItem[])=>{if(!active)return;setClaims(items);if(items.length&&!selection.current){latestVersion.current=0;selection.current=items[0].claim_id;setSelected(items[0].claim_id)}}).catch(e=>{if(active)setError(e.message)});
  return()=>{active=false};
 },[user]);
 useEffect(()=>{
  if(!selected||!user)return;
  let active=true;
  const update=()=>refresh(selected).catch(e=>{if(active)setError(e.message)});
  void update();const timer=setInterval(update,1500);
  return()=>{active=false;clearInterval(timer)};
 },[selected,user,refresh]);
 useEffect(()=>{
  if(!manager||!['metrics','monitoring'].includes(view))return;
  const update=()=>api('/monitoring').then(setMonitor).catch(e=>setError(e.message));
  void update();if(view==='metrics')api('/metrics').then(setMetrics).catch(e=>setError(e.message));
  const timer=setInterval(update,4000);return()=>clearInterval(timer);
 },[view,manager]);
 function choose(id:string){generation.current++;latestVersion.current=0;selection.current=id;setSelected(id);setDetail(null);setResult(null);setEvents([]);setError('');setSaved('');setView('workspace')}
 async function signIn(event:FormEvent<HTMLFormElement>){event.preventDefault();setBusy(true);setError('');const f=new FormData(event.currentTarget);try{const u=await post(registering?'/auth/register':'/auth/login',{username:String(f.get('username')).trim().toLowerCase(),password:f.get('password')});setUser(u);setView('workspace')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 async function logout(){setBusy(true);try{await post('/auth/logout',{});generation.current++;latestVersion.current=0;setUser(null);setClaims([]);setPolicies([]);setMonitor(null);setMetrics(null);setDetail(null);setResult(null);setSelected('');selection.current='';setSaved('');setError('')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 async function run(){setBusy(true);setError('');setSaved('');setResult(null);generation.current++;pendingJob.current=true;try{await api(`/claims/${selected}/jobs`,{method:'POST'});pendingJob.current=false;await refresh(selected)}catch(e){setError((e as Error).message)}finally{pendingJob.current=false;setBusy(false)}}
 const running=detail&&['queued','analyzing'].includes(detail.workflow.state);
 const activeEvents=events.filter(e=>!detail?.workflow.active_run_id||e.run_id===detail.workflow.active_run_id||running).slice(-14);

 if(loading)return <div className="auth-screen"><p role="status">Chargement de VeriClaim…</p></div>;
 if(!user)return <main className="auth-screen"><section className="panel auth-card"><a className="brand" href="/">VeriClaim<small>GESTION DES SINISTRES</small></a><div className="eyebrow">VOTRE ESPACE ASSURANCE AUTOMOBILE</div><h1>{registering?'Votre espace client.':'Chaque dossier, suivi.'}</h1><p>Déclarez votre sinistre, suivez son avancement et retrouvez les courriers de votre gestionnaire.</p>{error&&<div className="alert error" role="alert">{error}</div>}<form onSubmit={signIn}><label>Identifiant<input name="username" autoComplete="username" required pattern="[a-zA-Z0-9._-]{3,60}" minLength={3} maxLength={60}/></label><label>Mot de passe<input name="password" type="password" autoComplete={registering?'new-password':'current-password'} required minLength={10} maxLength={128}/></label><button className="primary" disabled={busy}>{registering?'Créer mon espace client':'Se connecter'}</button></form><button className="text-button" onClick={()=>{setRegistering(!registering);setError('')}}>{registering?'J’ai déjà un compte':'Créer un compte client'}</button><div className="note">Version de démonstration. Les accès gestionnaires sont délivrés par l’administrateur.</div></section></main>;

 return <div className="app"><aside className="sidebar"><a className="brand" href="/" aria-label="VeriClaim accueil"><span className="brandmark">V<span>✓</span></span><span>VeriClaim<small>LE SENS DE LA PREUVE</small></span></a><div className="workspace-tag"><span className="dot"/> CELLUNOVA <span className="tag">AXA 2026</span></div><div className="nav-label">{manager?'ESPACE GESTIONNAIRE':'ESPACE CLIENT'}</div><nav><button className={view==='workspace'?'active':''} onClick={()=>setView('workspace')}>▤ <span>{manager?'Dossiers de sinistres':'Mes dossiers'}</span><b>{claims.length}</b></button><button className={view==='upload'?'active':''} onClick={()=>setView('upload')}>＋ <span>Déposer un dossier</span></button>{manager&&<><button className={view==='monitoring'?'active':''} onClick={()=>setView('monitoring')}>◎ <span>Suivi des traitements</span></button><button className={view==='metrics'?'active':''} onClick={()=>setView('metrics')}>▥ <span>Mesures & évaluation</span></button></>}</nav><div className="sidebar-bottom"><span className="dot"/> {health?'Services disponibles':'Connexion aux services'}<p>Gestion des sinistres automobiles<br/>Suivi des dossiers et des garanties<br/>Relation client</p><strong>{user.username}<small>{manager?'Gestionnaire':'Client'}</small></strong></div></aside><main><header><span>Gestion des sinistres <i>/</i> <strong>{manager?'Gestionnaire':'Client'} · {user.username}</strong></span><button className="secondary" onClick={logout} disabled={busy}>Se déconnecter</button></header><div className="content">
  <div className="eyebrow">ASSURANCE AUTOMOBILE</div><div className="heading"><div><h1>{view==='upload'?'Un nouveau dossier.':view==='metrics'?'Chaque résultat, mesuré.':view==='monitoring'?'Les traitements, en direct.':manager?'Des décisions qui s’expliquent.':'Votre dossier, étape par étape.'}</h1><p>{manager?'Examinez les preuves, demandez un complément et validez une proposition étayée.':'Déposez vos pièces, suivez le traitement et consultez la décision validée.'}</p></div><span className="demo-badge">ESPACE DE DÉMONSTRATION</span></div>
  {error&&<div className="alert error" role="alert">{error}</div>}{saved&&<div className="alert success" role="status">{saved}</div>}
  {view==='upload'&&<ClaimForm policies={policies} onCreated={id=>{choose(id);setSaved('Dossier reçu. Vous pouvez lancer son analyse, même si des pièces manquent.')}}/>}
  {view==='workspace'&&<>
   {manager&&<section><div className="section-label">PARCOURS DE GESTION</div><div className="example-grid">{examples.map(([id,label],i)=><button key={id} className={'example '+(selected===id?'selected':'')} onClick={()=>choose(id)}><span>{String(i+1).padStart(2,'0')}</span><strong>{label}</strong><small>{id}</small></button>)}</div></section>}
   {claims.length>0?<><section className="case-toolbar"><div><span className="folder-icon">▤</span><div><label htmlFor="case">Dossier sélectionné</label><select id="case" value={selected} onChange={e=>choose(e.target.value)}>{claims.map(c=><option value={c.claim_id} key={c.claim_id}>{c.claim_id} · {labels[c.workflow.state]||c.workflow.state}</option>)}</select></div></div><button className="primary" disabled={busy||!!running||!detail||['approved','needs_information'].includes(detail.workflow.state)} onClick={run}>{running?'Analyse en cours':'Analyser le dossier'} ↗</button></section>
    {detail&&<>
     <div className="workflow-banner"><strong>{labels[detail.workflow.state]||detail.workflow.state}</strong><span>Révision {detail.workflow.revision} · Police {detail.policy.policy_id}</span><small>Franchise {Number(detail.policy.deductible_eur).toLocaleString('fr-FR')} EUR · {detail.policy.effective_from} au {detail.policy.effective_to}</small></div>
     {events.length>0&&<details className="panel timeline" open={!!running}><summary>Historique du dossier</summary><ol aria-live="polite">{activeEvents.map(e=><li key={e.sequence}><time>{new Date(e.created_at).toLocaleTimeString('fr-FR')}</time><span>{eventLabels[e.event_type]||e.event_type}{typeof e.payload.agent==='string'?' · '+stageLabel(e.payload.agent):''}</span>{typeof e.payload.duration_ms==='number'&&<small>{e.payload.duration_ms.toFixed(0)} ms</small>}</li>)}</ol>{running&&<p role="status">Le traitement continue en arrière-plan. Cette page se met à jour automatiquement.</p>}</details>}
     {!manager&&<section className="panel client-pieces"><div className="panel-title"><h2>Mes pièces</h2></div><div className="panel-body">{detail.claim.attachments.map((ref,i)=><a className="piece" key={ref} href={`/api/claims/${selected}/sources/piece-${i}`} target="_blank" rel="noreferrer">Pièce {i+1} · {ref.split('.').pop()?.toUpperCase()} ↗</a>)}{!detail.claim.attachments.length&&<p>Aucune pièce jointe. Le gestionnaire peut vous demander un complément.</p>}</div></section>}
     {result&&<AnalysisResult result={result} id={selected} manager={manager} approved={detail.workflow.state==='approved'}/>}
     {!result&&!running&&<div className="empty"><span>◈</span><h2>{detail.workflow.state==='approved'?'Décision validée.':'Votre dossier est enregistré.'}</h2><p>{manager?'Lancez l’analyse pour examiner les pièces et obtenir une proposition.':'Votre décision sera disponible après validation du gestionnaire.'}</p></div>}
     <WorkflowActions key={selected} id={selected} detail={detail} result={result} manager={manager} onChange={()=>refresh(selected)}/>
    </>}
   </>:<div className="empty"><span>＋</span><h2>Votre premier dossier.</h2><p>Déposez une déclaration et les pièces disponibles pour commencer.</p><button className="primary" onClick={()=>setView('upload')}>Déposer un dossier</button></div>}
  </>}
  {view==='monitoring'&&monitor&&<section className="panel"><div className="panel-title"><h2>Activité opérationnelle</h2><small>{monitor.window}</small></div><div className="panel-body"><div className="metric-cards">{Object.entries(monitor.counts).map(([state,count])=><div key={state}><small>{({queued:'En file',running:'En cours',completed:'Terminés',failed:'Échecs'} as Record<string,string>)[state]}</small><strong>{count}</strong></div>)}</div><p>Durée moyenne : {monitor.mean_ms===null?'non mesurée':(monitor.mean_ms/1000).toFixed(2)+' s'} · p95 : {monitor.p95_ms===null?'non mesuré':(monitor.p95_ms/1000).toFixed(2)+' s'} · Coût : {monitor.cost_status}</p><div className="note"><p>Contrôle visuel : {health?.features.yolo_configured?'Activé':'Non activé'}</p><p>Déclaration audio : {monitor.models.audio==='local'?'Activée':'Non activée'}</p><p>Recherche contractuelle : disponible</p></div><div className="table-scroll"><table className="measure-table"><thead><tr><th>Dossier</th><th>État</th><th>Tentatives</th><th>Erreur</th></tr></thead><tbody>{monitor.jobs.map(j=><tr key={j.job_id}><td><button className="text-button" onClick={()=>choose(j.claim_id)}>{j.claim_id}</button></td><td>{j.state}</td><td>{j.attempts}</td><td>{j.error_code||'—'}</td></tr>)}</tbody></table></div></div></section>}
  {view==='metrics'&&<section className="panel"><div className="panel-title"><h2>Résultats mesurés et périmètre</h2></div><div className="panel-body">{metrics?.status==='not_measured'?<p>Évaluation non exécutée.</p>:<MetricsPanel metrics={metrics}/>}<div className="note">Les indicateurs ci-dessous portent sur le jeu de validation. Contrôle visuel : précision 31,6 %, rappel 28 %, mAP50 25,6 % sur le jeu VehiDE. L’évaluation indépendante reste à compléter.</div></div></section>}
  {view==='monitoring'&&monitor&&<section className="panel operation-usage"><div className="panel-body"><p>{monitor.successful_remote_calls} appel(s) distant(s) réussi(s) · {monitor.tokens_observed} unités de traitement mesurées</p><p className="muted">Incidents de traitement : {Object.entries(monitor.agent_errors).map(([code,count])=>`${code} : ${count}`).join(' · ')||'aucune dans les travaux terminés de cette fenêtre'}. Les appels échoués sans relevé fournisseur ne permettent pas de calculer un coût.</p></div></section>}
  <footer><span><b>VeriClaim</b> · CELLUNOVA</span><span>Traçable par conception. Humain par décision.</span><span>HackShield 2026</span></footer>
 </div></main></div>;
}
