import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location('comparison', Path(__file__).parents[1]/'scripts/build_diffspot_comparison.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_four_track_comparison_preserves_coverage_and_unavailable_metrics():
    rows = {r['model']:r for r in module.collect()}
    assert len(rows) == 4
    assert rows['FC-Siam-diff']['proposal_box_count'] == 3391
    assert rows['DINOv2 B']['proposal_box_count'] == 3900
    assert rows['SAM2 B']['correct_text_and_iou50'] is None
    assert rows['SAM2 B']['type_macro_f1'] is None
    assert rows['DINOv2 B']['type_macro_f1'] is None
    assert rows['FC-Siam-diff']['description_correct_count'] == 1227
    assert rows['DINOv2 B']['description_correct_count'] == 1211
    assert rows['DINOv2 B']['kimi'] == rows['FC-Siam-diff']['kimi']


def test_missing_track_fails_instead_of_publishing_partial_comparison(tmp_path):
    with pytest.raises(FileNotFoundError):
        module.collect(tmp_path)
