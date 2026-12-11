export type User={user_id:string;username:string;role:'client'|'manager'};
export type Workflow={state:string;revision:number;version:number;active_run_id:string|null;approved_review_id:string|null};
export type Policy={policy_id:string;coverage:string[]|string;deductible_eur:number;effective_from:string;effective_to:string;contract_version?:string};
export type Incident={date?:string;type?:string;description:string;estimated_amount_eur?:number;vehicle?:string;zone?:string};
export type Detail={claim:{claim_id:string;incident:Incident;estimated_amount_eur?:number;attachments:string[]};policy:Policy;workflow:Workflow;complements:{request_id:string;message:string;fields:string[];state:string}[];reviews:{review_id:string;revision:number;approved_at:string;reason:string}[];jobs:{state:string;job_id:string;error_code:string|null}[]};
export type Evidence={evidence_id:string;source_type:string;source_ref:string;claim:string;confidence:number;attributes:Record<string,unknown>};
export type Decision={decision:string;route:string;fraud_score?:number;fraud_available?:boolean;eligible_amount_eur:number|null;explanation:string;clauses:string[];citations:string[];needs_human_review:boolean};
export type Result={decision:Decision;run_id:string;revision:number;snapshot?:{evidences:Evidence[];consistency:{status:string;issues:string[]}};attachments?:{id:string;name:string;category:string;errors:string[]}[];traces?:{name:string;duration_ms:number;errors:string[];model:string}[];duration_ms?:number;retrieval_mode?:string;errors?:string[]};
export type Event={sequence:number;event_type:string;run_id:string;created_at:string;payload:Record<string,unknown>};
export const labels:Record<string,string>={received:'Reçu',queued:'En file d’analyse',analyzing:'Analyse en cours',ready_for_approval:'À valider',in_review:'Revue gestionnaire',fraud_review:'Vérification spécialisée',needs_information:'Complément demandé',approved:'Décision validée',failed:'Analyse à reprendre',covered:'Couverture proposée',not_covered:'Exclusion contractuelle',undetermined:'Décision en attente',automatic:'Traitement automatique',human_review:'Revue humaine'};
export const eur=(n:number)=>new Intl.NumberFormat('fr-FR',{style:'currency',currency:'EUR'}).format(n);
export async function api(path:string,init?:RequestInit){
  const response=await fetch('/api'+path,{...init,cache:'no-store'});
  const data=await response.json();
  if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'Entrée invalide');
  return data;
}
export const post=(path:string,body:unknown)=>api(path,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});
export function appendFiles(target:FormData,source:FormData){for(const file of source.getAll('files'))if(file instanceof File&&file.size)target.append('files',file)}
