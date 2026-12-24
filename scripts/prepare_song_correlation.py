"""Save full-catalogue ranking agreement for 100 queries across all 15 spaces."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from music_genome import handcrafted, meta
from music_genome.analysis.meta.song_correlation import ranking_correlations, handcrafted_ablation_scores
from music_genome.atlas_sources import REPRESENTATIONS, load_representation, representation_label
from music_genome.dataset import load_manifest, manifest_fingerprint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    tracks = load_manifest(verify_audio=False)
    from music_genome.spectro import store
    shared = {t.track_id for t in tracks}
    for name in store.REPRESENTATIONS:
        _, config = store.load_features(name, tracks)
        shared.intersection_update(config['track_ids'])
    hand = handcrafted.HandcraftedStore(tracks)
    shared.intersection_update(hand.ids)
    eligible = [t for t in tracks if t.track_id in shared]
    if len(eligible) < 100:
        raise ValueError('The study requires 100 songs covered by every method.')
    ids = [t.track_id for t in eligible]
    labels = np.array([t.genre_tags[0] for t in eligible])
    queries = meta.stratified_queries(labels, 100, seed=args.seed)
    scores, identities, ablations = {}, {}, {}
    for name in REPRESENTATIONS:
        source, matrix, config = load_representation(name, tracks)
        lookup = {t.track_id: i for i, t in enumerate(source)}
        aligned = np.asarray(matrix[[lookup[i] for i in ids]], dtype=np.float64)
        identities[name] = {'config': config,
                            'aligned_matrix_sha256': hashlib.sha256(aligned.tobytes()).hexdigest()}
        if name == 'Handcrafted':
            ablations = handcrafted_ablation_scores(aligned, queries,
                handcrafted.group_indices(), hand.prep['group_scales'])
            native = ablations['Handcrafted']
        else:
            native = 1 - cdist(aligned[queries], aligned, metric='cosine')
        if not np.isfinite(native).all():
            raise ValueError(f'{name}: nonfinite scores')
        scores[name] = meta.mask_scores(native, queries)
        print(f'{name}: 100 queries × {len(ids)-1:,} candidates (self excluded)', flush=True)
    correlations = ranking_correlations(scores)
    ablations = {name: meta.mask_scores(value, queries) for name, value in ablations.items()}
    ablation_correlations = ranking_correlations(ablations)
    report = {'schema': 2, 'queries': 100, 'seed': args.seed,
              'tracks': len(ids), 'candidates_per_query': len(ids)-1,
              'manifest_sha256': manifest_fingerprint(tracks),
              'catalog_ids': ids, 'query_ids': [ids[i] for i in queries],
              'query_genre_counts': dict(Counter(labels[queries])),
              'spaces': list(REPRESENTATIONS),
              'labels': {n: representation_label(n) for n in REPRESENTATIONS},
              'method': 'Mean per-query Spearman correlation over full candidate rankings; average tied ranks',
              'scores': 'Raw cosine before CSLS; Handcrafted negative equal-weight calibrated group distance',
              'exclusions': 'Self excluded; known same-artist candidates retained',
              'uncertainty': '95% query-bootstrap intervals (1,000 resamples, seed 42); gallery held fixed',
              'feature_provenance': identities,
              'agreement': {'pairs': {key: {'spearman': meta.bootstrap_ci(value)}
                                      for key, value in correlations.items()}},
              'per_query_spearman': {key: value.tolist() for key, value in correlations.items()}}
    report['handcrafted_ablations'] = {
        'spaces': list(ablations),
        'labels': {'Handcrafted': 'All six groups',
                   **{'without_' + name: 'Without ' + name for name in handcrafted.group_indices()}},
        'method': 'Leave one descriptor group out; retained groups have equal renormalized weights; frozen preprocessing and calibration',
        'agreement': {'pairs': {key: {'spearman': meta.bootstrap_ci(value)}
                                for key, value in ablation_correlations.items()}},
        'per_query_spearman': {key: value.tolist() for key, value in ablation_correlations.items()}}
    output = ROOT / 'music_genome/analysis/meta/song_correlation_results.json'
    temporary = output.with_suffix('.tmp')
    temporary.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    temporary.replace(output)
    print(output)


if __name__ == '__main__':
    main()
