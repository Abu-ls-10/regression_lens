"""Generate team DiffSpot tables and charts from committed aggregate scorer files."""
import argparse
import csv
import json
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]/'docs/results/diffspot'
TRACKS = [('DINOv2 B', 'dino', 'frozen.json'),
          ('SigLIP', 'siglip', 'siglip_ft4_s0-frozen.json'),
          ('SAM2 B', 'sam2', 'sam2_B-frozen.json'),
          ('FC-Siam-diff', 'fc_siam_diff', 'fc_siam_diff-frozen.json')]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def collect(root=ROOT):
    records = []
    for name, folder, frozen_name in TRACKS:
        path = root/folder
        first, official = read(path/'test1_metrics.json'), read(path/'test2_official_scores.json')
        frozen = read(path/frozen_name)
        base, text = first['supplementary'], official['report']
        if first['preliminary'] or first['run'] != frozen['runs'][0]['id']:
            raise ValueError(f'Wrong run identity: {name}')
        if first['official_metrics']['n_total'] != 4400 or text['n_total'] != 4400 or official['n_judged'] != 4400:
            raise ValueError(f'Incomplete coverage: {name}')
        second = read(path/'test2_metrics.json') if (path/'test2_metrics.json').exists() else None
        if second and (second['official_metrics'] != text or second['run'] != first['run']):
            raise ValueError(f'Test 2 report mismatch: {name}')
        types = base['type_classification']['metrics']
        records.append(dict(model=name, directory=folder, run=first['run'], threshold=base['threshold'],
            detection_accuracy=base['detection']['accuracy'], detection_precision=base['detection']['precision'],
            detection_recall=base['detection']['recall'], detection_f1=base['detection']['f1'],
            auroc=base['auroc_diff_vs_no_diff'],
            no_change_specificity=base['detector_only_report']['no_diff_specificity'],
            pointing_all_changed=base['localization']['pointing_all_changed'],
            mean_iou_all_changed=base['localization']['mean_iou_all_changed'],
            mean_iou_returned=base['localization']['mean_iou_conditional'],
            proposal_box_count=base['localization']['n_box'],
            proposal_point_count=base['localization']['n_point'],
            localized_recall_iou50=base['localization']['localized_recall_iou50'],
            type_macro_f1=types['macro_f1'] if types else None,
            description_accuracy=text['overall_accuracy'], description_recall=text['diff_overall_recall'],
            description_correct_count=text['n_tp'], description_no_change_specificity=text['no_diff_specificity'],
            accepted_issue_recall=second['supplementary']['accepted_issue_detection']['recall'] if second else None,
            final_mean_iou_all_changed=second['supplementary']['final_localization']['mean_iou_all_changed'] if second else None,
            correct_text_and_iou50=second['supplementary']['correctly_described_and_localized_recall_iou50'] if second else None,
            manifest_sha256=frozen['dataset_manifest_sha256'],
            scorer_sha256=frozen['scorer_sha256'], official_provenance_sha256=frozen['official_provenance_sha256'],
            kimi=frozen['kimi']))
    return records


def audit_dataset(root, dataset):
    """Recompute FC-Siam Test 1 and explain line-ending fingerprints read-only."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
    from regression_lens.data.diffspot import load_prepared, read_jsonl
    from regression_lens.evaluation.diffspot import base_metrics, validate_base
    manifest, annotations = load_prepared(dataset)
    folder = root/'fc_siam_diff'
    frozen = read(folder/'fc_siam_diff-frozen.json')
    metrics = read(folder/'test1_metrics.json')
    computed = base_metrics(validate_base(read_jsonl(folder/'test1_predictions.jsonl'), annotations,
                                         frozen['runs'][0]), annotations, frozen['runs'][0])
    if computed != metrics['supplementary']:
        raise ValueError('FC-Siam Test 1 scores differ on this dataset')
    def sha(value):
        return hashlib.sha256(value).hexdigest()
    prediction_hash = sha((folder/'test1_predictions.jsonl').read_bytes().replace(b'\r\n',b'\n'))
    if prediction_hash != read(folder/'test2_metrics.json')['base_predictions_sha256']:
        raise ValueError('FC-Siam prediction fingerprint differs')
    for filename,key in [('inference.jsonl','inference_sha256'),('annotations.jsonl','annotations_sha256')]:
        manifest[key] = sha((dataset/filename).read_bytes().replace(b'\r\n',b'\n'))
    taxonomy = Path(__file__).resolve().parents[1]/'src/regression_lens/data/diffspot_taxonomy_v1.json'
    manifest['mapping_sha256'] = sha(taxonomy.read_bytes().replace(b'\r\n',b'\n'))
    normalized = sha((json.dumps(manifest,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode())
    matched = normalized == frozen['dataset_manifest_sha256']
    value = dict(fc_siam_test1_all_supplementary_metrics_reproduced=True,
        fc_siam_prediction_LF_bytes_match_saved_hash=True,
        dino_original_manifest_sha256=read(root/'dino/frozen.json')['dataset_manifest_sha256'],
        fc_siam_manifest_sha256=frozen['dataset_manifest_sha256'], normalized_manifest_sha256=normalized,
        normalized_manifest_matches_fc_siam=matched,
        normalization='Read-only reconstruction: CRLF to LF in inference, annotations, taxonomy; update digest fields; serialize manifest with LF. No original files changed.',
        conclusion='DINO/FC-Siam manifest difference is reconciled by line-ending normalization.' if matched else 'Manifest difference not reconciled by line endings.',
        remaining='SigLIP/SAM2 de40c330 not reconciled; shared ZIP origin confirmed by user; peer manifest unavailable.',
        fc_siam_test2_verification='Aggregate/official reports agree; raw judge labels and verification responses unavailable for full local Test 2 rescoring.')
    (root/'provenance-audit.json').write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--dataset', type=Path, help='Optional prepared dataset for FC-Siam Test 1/provenance audit')
    a = p.parse_args()
    rows = collect(a.root)
    if a.dataset:
        audit_dataset(a.root,a.dataset)
    reference = rows[0]
    for row in rows[1:]:
        for field in ('kimi', 'scorer_sha256', 'official_provenance_sha256'):
            if row[field] != reference[field]:
                raise ValueError(f'Incompatible shared settings: {row["model"]}/{field}')
    (a.root/'comparison.json').write_text(json.dumps(dict(
        source='Committed aggregate reports; verification levels differ by track',
        missing='null means unavailable, not zero', models=rows), indent=2)+'\n', encoding='utf-8')
    fields = [key for key in rows[0] if key != 'kimi']
    with (a.root/'comparison.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields); writer.writeheader()
        writer.writerows({key:row[key] for key in fields} for row in rows)
    measures = [('Test 1 detection recall','detection_recall'), ('Test 1 AUROC','auroc'),
                ('Proposal pointing / all changed','pointing_all_changed'),
                ('Proposal IoU / all changed','mean_iou_all_changed'),
                ('Test 2 description recall','description_recall'),
                ('Correct text + accepted IoU >= .5','correct_text_and_iou50')]
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2,3,figsize=(15,8))
    for ax,(title,key) in zip(axes.flat,measures):
        values = [row[key] for row in rows]
        bars = ax.barh([r['model'] for r in rows][::-1], [v or 0 for v in values][::-1], color='#2563eb')
        ax.bar_label(bars, labels=['unavailable' if v is None else (f'{v:.6f}' if key=='auroc' else f'{v:.3f}') for v in values[::-1]], padding=3)
        ax.set_xlim(0,1.16);ax.set_title(title,fontsize=10);ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Regression Lens: four detector families on DiffSpot\nShared scoring; different proposal coverage and model recipes')
    fig.tight_layout();fig.savefig(a.root/'comparison.png',dpi=180);plt.close(fig)
    table=['# Team DiffSpot metrics', '', 'Generated from committed aggregate JSON; see [interpretation and provenance](README.md).', '',
           '| Metric | '+' | '.join(r['model'] for r in rows)+' |', '|---|'+'---:|'*len(rows)]
    labels=[('Detection precision','detection_precision'),('Detection recall','detection_recall'),
            ('Detection F1','detection_f1'),('Detection accuracy','detection_accuracy'),('AUROC','auroc'),
            ('Identical-control specificity','no_change_specificity'),('Proposal boxes / 3900','proposal_box_count'),
            ('Pointing / all changed','pointing_all_changed'),('Mean IoU / all changed','mean_iou_all_changed'),
            ('Mean IoU / returned boxes','mean_iou_returned'),('Localized recall IoU50','localized_recall_iou50'),
            ('Mapped type macro-F1','type_macro_f1'),('Kimi acceptance recall','accepted_issue_recall'),
            ('Official overall accuracy','description_accuracy'),('Official description recall','description_recall'),
            ('Correct descriptions / 3900','description_correct_count'),
            ('Official no-change specificity','description_no_change_specificity'),
            ('Final IoU / all changed','final_mean_iou_all_changed'),
            ('Correct text + accepted box IoU50','correct_text_and_iou50')]
    for label,key in labels:
        values=['unavailable' if r[key] is None else str(r[key]) if isinstance(r[key],int) else (f'{r[key]:.6f}' if key=='auroc' else f'{r[key]:.4f}') for r in rows]
        table.append('| '+label+' | '+' | '.join(values)+' |')
    (a.root/'comparison.md').write_text('\n'.join(table)+'\n',encoding='utf-8')
    print('Generated comparison for',len(rows),'tracks:',a.root)


if __name__ == '__main__':
    main()
