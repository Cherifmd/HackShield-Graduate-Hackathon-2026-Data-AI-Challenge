"""Hard deadlines: an unresponsive parser/model runs in a terminable child process."""
import multiprocessing
import time


def _worker(pipe,name,function,args):
    from .pipeline import run_agent
    try:
        pipe.send(run_agent(name,function,*args))
    finally:
        pipe.close()


def bounded_agent(name,function,args,timeout):
    context=multiprocessing.get_context('spawn')
    parent,child=context.Pipe(duplex=False)
    process=context.Process(target=_worker,args=(child,name,function,args),daemon=True)
    start=time.perf_counter()
    process.start(); child.close()
    try:
        if parent.poll(timeout):
            result=parent.recv()
            result['duration_ms']=round((time.perf_counter()-start)*1000,3)
            return result
        return {'name':name,'evidences':[],'errors':['extraction_failed: délai dépassé'],'model':'timeout','version':'1.0.0','duration_ms':round((time.perf_counter()-start)*1000,3),'attempts':1}
    except EOFError:
        return {'name':name,'evidences':[],'errors':['extraction_failed: processus interrompu'],'model':'unavailable','version':'1.0.0','duration_ms':round((time.perf_counter()-start)*1000,3),'attempts':1}
    finally:
        parent.close()
        process.join(timeout=.1)
        if process.is_alive(): process.terminate(); process.join(timeout=2)
        if process.is_alive(): process.kill(); process.join(timeout=2)
