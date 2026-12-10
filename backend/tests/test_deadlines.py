import time

from app.orchestration import bounded_agent


def unresponsive():
    time.sleep(15)
    return {}


def test_unresponsive_agent_is_terminated():
    start=time.perf_counter()
    result=bounded_agent('hung',unresponsive,(),.2)
    assert time.perf_counter()-start<6
    assert 'délai dépassé' in result['errors'][0]
