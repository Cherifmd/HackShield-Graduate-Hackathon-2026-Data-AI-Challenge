import { NextRequest } from 'next/server';
export const dynamic='force-dynamic';
async function proxy(request:NextRequest,context:{params:Promise<{path:string[]}>}){
  const {path}=await context.params;
  const headers=new Headers();
  const type=request.headers.get('content-type'); if(type)headers.set('content-type',type);
  const token=process.env.APP_ACCESS_TOKEN;
  if(token)headers.set('authorization',`Bearer ${token}`);
  headers.set('x-vericlaim-local','web-demo');
  try {
    const body=request.method==='GET'?undefined:await request.arrayBuffer();
    if(body&&body.byteLength>33*1024*1024)return Response.json({detail:'Dossier trop volumineux'},{status:413});
    const response=await fetch(`${process.env.API_INTERNAL_URL||'http://127.0.0.1:8000'}/${path.map(encodeURIComponent).join('/')}`,{method:request.method,headers,body,cache:'no-store',signal:AbortSignal.timeout(180000)});
    const resultHeaders=new Headers({'cache-control':'no-store','x-content-type-options':'nosniff'});
    for(const name of ['content-type','content-disposition','content-security-policy']){const v=response.headers.get(name);if(v)resultHeaders.set(name,v)}
    return new Response(response.body,{status:response.status,headers:resultHeaders});
  } catch {return Response.json({detail:'API indisponible. Vérifiez le service backend.'},{status:503})}
}
export {proxy as GET,proxy as POST};
