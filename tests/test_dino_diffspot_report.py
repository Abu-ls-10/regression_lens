import importlib.util
from pathlib import Path

import pytest

pytest.importorskip('numpy')
spec = importlib.util.spec_from_file_location('dino_report', Path(__file__).parents[1]/'scripts/report_dino_diffspot.py')
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def test_text_quality_keeps_acceptance_and_hallucinations_separate():
    judged, decisions, base = [], [], []
    for sid, verdict, decision, score in [('a','correct','accept',.9),
                                         ('b','partial','accept',.1),
                                         ('c','missed','reject',.9)]:
        judged.append(dict(id=sid, split='easy', is_true_positive=verdict=='correct', provider='host', cost=.01,
                           judge_label=dict(mutations=[dict(verdict=verdict)], hallucinations=['extra'] if sid=='a' else [])))
        decisions.append(dict(sample_id=sid, decision=decision))
        base.append(dict(sample_id=sid, score=score))
    result = report.text_summary(judged, decisions, base, .5)
    assert result['all_changed']['correct_fraction'] == 1/3
    assert result['accepted_changed']['correct_fraction'] == .5
    assert result['accepted_changed']['pairs_with_hallucinations'] == 1
    assert result['accepted_changed']['mutation_verdicts'] == {'correct':1, 'partial':1}
    assert result['changed_detection_acceptance_overlap']['detected_false_accepted_true'] == 1
    with pytest.raises(ValueError, match='coverage'):
        report.text_summary(judged, decisions[:-1], base, .5)
    with pytest.raises(ValueError, match='Duplicate'):
        report.text_summary(judged+judged[:1], decisions, base, .5)
