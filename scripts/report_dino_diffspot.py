"""Verify saved DINO DiffSpot outputs and publish screenshot-free aggregate evidence."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'src'))
from regression_lens.data.diffspot import read_json, read_jsonl, digest, write_json
from regression_lens.evaluation.diffspot import score_base, score_vlm


def text_summary(judged, decisions, base, threshold):
    def index(rows, key):
        result = {r[key]: r for r in rows}
        if len(result) != len(rows):
            raise ValueError('Duplicate IDs')
        return result
    j, d, b = index(judged, 'id'), index(decisions, 'sample_id'), index(base, 'sample_id')
    if not j or set(j) != set(d) or set(j) != set(b):
        raise ValueError('ID coverage mismatch')
    changed = [r for r in j.values() if r['split'] != 'no_diff']
    accepted = [r for r in changed if d[r['id']]['decision'] == 'accept']
    def describe(rows):
        verdicts = Counter(m['verdict'] for r in rows for m in r['judge_label']['mutations'])
        correct = sum(r['is_true_positive'] for r in rows)
        return dict(n=len(rows), correct=correct,
                    correct_fraction=correct/len(rows) if rows else None,
                    mutation_verdicts=dict(verdicts),
                    pairs_with_hallucinations=sum(bool(r['judge_label']['hallucinations']) for r in rows),
                    hallucinated_claims=sum(len(r['judge_label']['hallucinations']) for r in rows))
    overlap = Counter()
    for r in changed:
        sid = r['id']
        detected, keep = b[sid]['score'] >= threshold, d[sid]['decision'] == 'accept'
        overlap[f'detected_{str(detected).lower()}_accepted_{str(keep).lower()}'] += 1
    return dict(all_changed=describe(changed), accepted_changed=describe(accepted),
                changed_detection_acceptance_overlap=dict(overlap),
                judge_providers=dict(Counter(r['provider'] for r in judged)),
                judge_cost_usd=sum(r.get('cost', 0) for r in judged))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--dataset', type=Path, required=True)
    p.add_argument('--out', type=Path, default=REPO/'docs/results/diffspot/dino')
    p.add_argument('--peer-ref', help='Optional fetched ref for auditing merged peer provenance')
    a = p.parse_args()
    root, out = a.bundle, a.out
    with tempfile.TemporaryDirectory(prefix='dino-diffspot-report-', dir=REPO/'outputs') as work:
        first = score_base(a.dataset, root/'frozen.json', 'selected-dino', root/'base.jsonl', Path(work)/'test1')
        second = score_vlm(a.dataset, root/'frozen.json', 'selected-dino', root/'base.jsonl',
                           root/'kimi-official.jsonl', root/'kimi-full/verification.jsonl', root/'judged.jsonl',
                           root/'judge-inputs/judge-metadata.json', Path(work)/'test2')
    if first != read_json(root/'test1/metrics.json') or second != read_json(root/'test2/metrics.json'):
        raise ValueError('Recomputed scorer output differs from saved report')
    if read_json(root/'test2/official_scores.json')['report'] != second['official_metrics']:
        raise ValueError('Official report mismatch')
    frozen, manifest = read_json(root/'frozen.json'), read_json(a.dataset/'manifest.json')
    run = read_json(root/'kimi-full/run.json')
    if run['settings'] != read_json(root/'kimi-full/settings.json'):
        raise ValueError('Kimi settings mismatch')
    if run['settings']['source_prediction_sha256'] != digest(root/'base.jsonl'):
        raise ValueError('Kimi source hash mismatch')
    if run['settings']['prompt_sha256'] != frozen['kimi']['prompt_sha256']:
        raise ValueError('Kimi prompt hash mismatch')
    extras = text_summary(read_jsonl(root/'judged.jsonl'), read_jsonl(root/'kimi-full/verification.jsonl'),
                          read_jsonl(root/'base.jsonl'), frozen['runs'][0]['threshold'])
    extras['kimi_cost_usd'] = run['cost_usd']
    extras['total_cost_usd'] = run['cost_usd']+extras['judge_cost_usd']
    out.mkdir(parents=True, exist_ok=True)
    for old, new in [('test1/metrics.json', 'test1_metrics.json'), ('test2/metrics.json', 'test2_metrics.json'),
                     ('test2/official_scores.json', 'test2_official_scores.json'), ('frozen.json', 'frozen.json'),
                     ('kimi-full/run.json', 'kimi_run.json'), ('judge-inputs/judge-metadata.json', 'judge-metadata.json')]:
        shutil.copyfile(root/old, out/new)
    write_json(out/'text_quality.json', extras)
    audit = dict(recomputed_test1_exact_match=True, recomputed_test2_exact_match=True,
                 local_dataset_manifest_matches_frozen=True, source_revision=manifest['source_revision'],
                 artifacts={str(f.relative_to(root)):digest(f) for f in sorted(root.rglob('*')) if f.is_file()},
                 dataset_manifest_sha256=digest(a.dataset/'manifest.json'),
                 peer_manifest_sha256='de40c330d3633ae647b9eb2d49b40496b1313e6c972c018fc278422fc90451ac',
                 cross_model_dataset_equality='Shared ZIP confirmed; DINO/FC-Siam manifest serialization reconciled in shared provenance audit; SigLIP/SAM2 metadata discrepancy remains unexplained.',
                 dataset_origin_confirmation='User confirmed on 2026-11-30 that all teammates used the same diffspot-v1 ZIP; peer ZIP checksums and unchanged extraction were not independently inspected.',
                 checkpoint_rehashed_locally=False, real_checkpoint_parity='4 pairs passed on lab; user supplied output',
                 scope='Offline scoring/provenance verification only; no model/API rerun')
    write_json(out/'verification.json', audit)
    if a.peer_ref:
        commit = subprocess.check_output(['git','rev-parse',a.peer_ref], text=True).strip()
        peers = {}
        tracks = [('SigLIP','siglip','siglip_diffspot','siglip_ft4_s0-frozen.json'),
                  ('SAM2 B','sam2','convnext_sam2','sam2_B-frozen.json'),
                  ('FC-Siam-diff','fc_siam_diff','fc_siam_diff_diffspot','fc_siam_diff-frozen.json')]
        for name, folder, legacy, filename in tracks:
            for path in (f'docs/results/diffspot/{folder}/{filename}', f'docs/results/{legacy}/{filename}'):
                result = subprocess.run(['git','show',f'{commit}:{path}'],capture_output=True)
                if result.returncode == 0:
                    peer = json.loads(result.stdout)
                    break
            else:
                raise ValueError(f'Missing peer configuration for {name} at {commit}')
            peers[name] = dict(source=path, dataset_manifest_sha256=peer['dataset_manifest_sha256'],
                matches={key:peer[key] == frozen[key] for key in
                         ('dataset_manifest_sha256','official_provenance_sha256','design2code_split_sha256','scorer_sha256')},
                kimi_settings_equal=peer['kimi'] == frozen['kimi'])
        write_json(out/'peer_provenance.json', dict(commit=commit, peers=peers,
            conclusion='Shared ZIP confirmed; DINO/FC-Siam manifest serialization reconciled in shared provenance audit; SigLIP/SAM2 metadata discrepancy remains unexplained.'))
    one, two = first['supplementary'], second['supplementary']
    values = [('DINO detection recall', one['detection']['recall']),
              ('DINO detection F1', one['detection']['f1']), ('DINO AUROC', one['auroc_diff_vs_no_diff']),
              ('Kimi acceptance recall', two['accepted_issue_detection']['recall']),
              ('Official description recall', second['official_metrics']['diff_overall_recall']),
              ('Official overall accuracy', second['official_metrics']['overall_accuracy']),
              ('Correct text among accepted changes', extras['accepted_changed']['correct_fraction']),
              ('Proposal mean IoU', two['proposal_localization']['mean_iou_all_changed']),
              ('Proposal pointing', two['proposal_localization']['pointing_all_changed']),
              ('Final mean IoU all changed', two['final_localization']['mean_iou_all_changed']),
              ('Final mean IoU returned boxes', two['final_localization']['mean_iou_conditional']),
              ('Correct text and localization IoU50', two['correctly_described_and_localized_recall_iou50'])]
    with (out/'metrics.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream); writer.writerow(['metric', 'value']); writer.writerows(values)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    panels = [(['DINO detection', 'Kimi acceptance', 'Correct description', 'Correct text + IoU >= .5'],
               [one['detection']['recall'], two['accepted_issue_detection']['recall'],
                second['official_metrics']['diff_overall_recall'], two['correctly_described_and_localized_recall_iou50']],
               'Different success criteria / all 3,900 changes'),
              (['Proposal boxes', 'Retained / all changes', 'Retained / returned only'],
               [v for k,v in values if k in ('Proposal mean IoU','Final mean IoU all changed','Final mean IoU returned boxes')],
               'Box IoU / denominators differ'),
              (['Correct', 'Partial', 'Missed'],
               [extras['accepted_changed']['mutation_verdicts'].get(k,0)/extras['accepted_changed']['n']
                for k in ('correct','partial','missed')], 'Text verdict / 2,104 accepted changes')]
    for ax, (labels, numbers, title) in zip(axes, panels):
        bars = ax.barh(labels[::-1], numbers[::-1], color='#2563eb')
        ax.bar_label(bars, labels=[f'{n:.1%}' for n in numbers[::-1]], padding=4)
        ax.set_xlim(0,1.12); ax.set_title(title, fontsize=10); ax.spines[['top','right']].set_visible(False)
    fig.suptitle('DINOv2 B + Kimi: detection, localization and text are separate outcomes')
    fig.tight_layout(); fig.savefig(out/'results.png', dpi=180); plt.close(fig)
    print(json.dumps(extras, indent=2))
    print('Verified and published:', out)


if __name__ == '__main__':
    main()
