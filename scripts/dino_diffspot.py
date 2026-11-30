"""DINO image-only prediction and saved Design2Code parity check. No training/API calls."""
import argparse
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'src'))

from regression_lens.data.diffspot import read_json, read_jsonl, digest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    for command in ('parity', 'predict'):
        q = sub.add_parser(command)
        q.add_argument('--model-config', type=Path, required=True)
        q.add_argument('--out', type=Path, required=True)
        if command == 'parity':
            q.add_argument('--evaluation', type=Path, required=True)
            q.add_argument('--data-root', type=Path, required=True)
            q.add_argument('--n', type=int, default=4)
        else:
            q.add_argument('--dataset', type=Path, required=True)
            q.add_argument('--inference', type=Path, help='Defaults to full dataset inference.jsonl')
    a = p.parse_args()
    if a.out.exists():
        p.error('Output already exists; preserve it and use a new path')
    config = read_json(a.model_config)
    if a.command == 'parity':
        if a.n <= 0:
            p.error('--n must be positive')
        rows = read_jsonl(a.evaluation/'predictions.jsonl')[:a.n]
        metadata = {r['sample_id']: r for r in read_json(a.data_root/'master_dataset_with_benign.json')}
        checkpoint = Path(config['checkpoint'])
        evaluation_config = read_json(a.evaluation.parent/'config.json')
        entry = evaluation_config['checkpoints'][a.evaluation.name]
        if entry['checkpoint_sha256'] != digest(checkpoint):
            raise ValueError('Parity evaluation belongs to another checkpoint')
    else:
        rows = read_jsonl(a.inference or a.dataset/'inference.jsonl')
    if not rows or len({r['sample_id'] for r in rows}) != len(rows):
        raise ValueError('Expected nonempty unique sample IDs')
    from regression_lens.models.dino_diffspot import create_predictor
    from regression_lens.models.dino_runtime import open_pair
    from regression_lens.evaluation.dino_boxes import heatmap_box
    import numpy as np

    predictor = create_predictor(config)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    temporary = a.out.with_suffix(a.out.suffix+'.partial')
    if temporary.exists():
        raise ValueError('Partial output exists; preserve it or choose a fresh output')
    with temporary.open('x', encoding='utf-8') as stream:
        for i, row in enumerate(rows):
            record = metadata[row['sample_id']] if a.command == 'parity' else row
            images = open_pair(a.data_root if a.command == 'parity' else a.dataset, record)
            prediction = predictor(*images)
            if a.command == 'parity':
                if abs(prediction['score']-row['score']) > 1e-6 or not np.allclose(prediction['point'], row['point'], atol=1e-6, rtol=0):
                    raise ValueError(f"Score/point parity failed: {row['sample_id']}")
                with np.load(a.evaluation/f'{i:05d}.npz') as maps:
                    width, height = (max(im.size[k] for im in images) for k in (0, 1))
                    box, _ = heatmap_box(maps['location'], maps['valid'], width, height)
                if prediction['box'] != box:
                    raise ValueError(f"Box parity failed: {row['sample_id']}")
            stream.write(json.dumps(dict(sample_id=row['sample_id'], **prediction))+'\n')
            stream.flush()
            print(f'{i+1}/{len(rows)} {row["sample_id"]}', flush=True)
    temporary.replace(a.out)
    print(f'{a.command} passed: {len(rows)} pairs; output {a.out}')


if __name__ == '__main__':
    main()
