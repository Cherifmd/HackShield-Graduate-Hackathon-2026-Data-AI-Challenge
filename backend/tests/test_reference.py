"""Public labels are used only in tests; production never imports this module."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LABELS = json.loads((ROOT / 'data/synthetic-dataset/expected-results.json').read_text())


@pytest.mark.parametrize('label', LABELS, ids=lambda x: x['claim_id'])
def test_official_reference(label):
    from app.pipeline import analyze, load_example
    claim, policy, base = load_example(label['claim_id'])
    result = analyze(claim, policy, base)
    decision = result['decision']
    assert decision['decision'] == label['coverage_decision']
    assert decision['route'] == label['route']
    assert set(label['required_citations']) <= set(decision['clauses'])
    assert decision['fraud_risk'] == label['fraud_risk']
    if label['claim_id'] == 'CLM-SYN-001':
        assert decision['eligible_amount_eur'] == 1550
    if label['claim_id'] == 'CLM-SYN-003':
        assert {'date_mismatch', 'amount_mismatch'} <= set(decision['fraud_signals'])


def test_sample_embedded_policy():
    from app.pipeline import analyze, load_example
    claim, policy, base = load_example('CLM-DEMO-001')
    result = analyze(claim, policy, base)
    # The embedded policy lacks effective dates: abstention is safer than inventing them.
    assert result['decision']['route'] == 'human_review'


def test_missing_estimate():
    from app.pipeline import analyze, load_example
    claim, policy, base = load_example('CLM-SYN-001')
    claim['attachments'] = [p for p in claim['attachments'] if not p.endswith('.txt')]
    result = analyze(claim, policy, base)
    assert result['decision']['route'] == 'human_review'
    assert result['decision']['eligible_amount_eur'] is None
