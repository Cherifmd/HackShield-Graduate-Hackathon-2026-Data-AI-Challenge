import { NextRequest } from 'next/server';
export const dynamic='force-dynamic';
async function proxy(request:NextRequest,context:{params:Promise<{path:string[]}>}){
  const {path}=await context.params;
  const headers=new Headers();
  const type=request.headers.get('content-type'); if(type)headers.set('content-type',type);
  for(const name of ['cookie','origin']){const value=request.headers.get(name);if(value)headers.set(name,value)}
  try {
    const body=request.method==='GET'?undefined:await request.arrayBuffer();
    if(body&&body.byteLength>33*1024*1024)return Response.json({detail:'Dossier trop volumineux'},{status:413});
    const response=await fetch(`${process.env.API_INTERNAL_URL||'http://127.0.0.1:8000'}/${path.map(encodeURIComponent).join('/')}${request.nextUrl.search}`,{method:request.method,headers,body,cache:'no-store',signal:AbortSignal.timeout(180000)});
    const resultHeaders=new Headers({'cache-control':'no-store','x-content-type-options':'nosniff'});
    for(const name of ['content-type','content-disposition','content-security-policy','set-cookie']){const v=response.headers.get(name);if(v)resultHeaders.set(name,v)}
    return new Response(response.body,{status:response.status,headers:resultHeaders});
  } catch {return Response.json({detail:'API indisponible. Vérifiez le service backend.'},{status:503})}
}
export {proxy as GET,proxy as POST};
