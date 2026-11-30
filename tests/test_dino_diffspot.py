import numpy as np
import pytest
from PIL import Image

torch = pytest.importorskip('torch')
from regression_lens.models.dino_diffspot import Predictor, create_predictor
from regression_lens.models.dino_head import SpatialHead


def test_fingerprint_rejected_before_model_loading(tmp_path):
    checkpoint = tmp_path/'checkpoint.pt'
    checkpoint.write_bytes(b'not weights')
    with pytest.raises(ValueError, match='SHA256'):
        create_predictor(dict(checkpoint=str(checkpoint), checkpoint_sha256='0'*64))


def test_image_only_prediction_is_symmetric_and_clipped():
    class Backbone:
        patch = 14

        def features(self, images):
            return torch.stack([torch.full((2, 32, 32), np.asarray(im).mean()/255)
                                for im in images]).float()

    previous = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        predictor = Predictor(Backbone(), SpatialHead(channels=2), 'cpu')
        a, b = Image.new('RGB', (451, 29), 'white'), Image.new('RGB', (450, 31), 'black')
        first, second = predictor(a, b), predictor(b, a)
        assert first == second
        assert 0 <= first['score'] <= 1
        x, y, w, h = first['box']
        assert 0 <= x < x+w <= 451 and 0 <= y < y+h <= 31
        assert set(first) == {'score', 'point', 'box'}
    finally:
        torch.set_num_threads(previous)
