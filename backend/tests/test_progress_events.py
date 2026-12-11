from app.pipeline import analyze,load_example


def test_progress_events_are_generated_by_actual_steps():
    events=[]
    result=analyze(*load_example('CLM-SYN-001'),on_event=lambda kind,payload:events.append((kind,payload)))
    kinds=[e[0] for e in events]
    assert kinds[0]=='validation.started'
    assert kinds[-1]=='arbitration.completed'
    assert 'contract.completed' in kinds and 'consistency.completed' in kinds
    assert len([e for e in events if e[0]=='agent.started'])==len(result['traces'])
    assert len([e for e in events if e[0]=='agent.completed'])==len(result['traces'])
