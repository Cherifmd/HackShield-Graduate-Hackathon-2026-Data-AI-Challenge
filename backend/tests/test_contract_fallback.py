from app.contracts import retrieve


def test_dense_unavailable_keeps_all_exclusions(monkeypatch):
    monkeypatch.setenv('E5_MODEL_PATH','/model/does-not-exist')
    clauses,mode=retrieve('collision damage')
    assert mode=='bm25/e5_unavailable_fallback'
    assert {e.attributes['clause_id'] for e in clauses}=={'C-01','C-02','C-03','C-04','C-05'}


def test_lexical_contract_version(monkeypatch):
    monkeypatch.delenv('E5_MODEL_PATH',raising=False)
    clauses,mode=retrieve('mechanical failure without collision')
    assert mode=='bm25'
    assert all(len(e.attributes['contract_version'])==64 for e in clauses)
