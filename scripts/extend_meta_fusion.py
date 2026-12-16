"""Evaluate spectrogram-only and spectrogram/handcrafted fusion on all shared songs."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import sys

os.environ.setdefault('HF_HUB_OFFLINE', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
from scripts import meta_analysis as study
from music_genome import meta
from music_genome.dataset import load_manifest, manifest_fingerprint
from music_genome.settings import CACHE


def run():
    tracks = load_manifest(verify_audio=False)
    ids, vectors, groups, scales, _ = study.load_spaces(tracks)
    lookup = {t.track_id: t for t in tracks}
    labels = np.array([lookup[i].genre_tags[0] for i in ids])
    artists = np.array([lookup[i].artist for i in ids])
    spectrograms = frozenset(study.SPECTRO)
    targets = [spectrograms, spectrograms | {'Handcrafted'}]
    teams = [t for t in meta.subsets(study.SPACES) if len(t) <= 2 or t in targets]
    identity = {'manifest': manifest_fingerprint(tracks), 'track_ids': ids,
                'vectors': {name: hashlib.sha256(value.tobytes()).hexdigest() for name, value in vectors.items()},
                'methods': ['concat', 'rrf'], 'k': study.K, 'rrf_k': meta.RRF_K}
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:16]
    folder = CACHE / 'meta_analysis' / ('extension_' + key)
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / 'per_query.npz'
    scores, tops = {}, {}
    chance = None
    if archive.exists():
        with np.load(archive, allow_pickle=False) as saved:
            chance = saved['chance']
            for method in study.METHODS:
                scores[method] = {team: saved[f'{method}|{study.team_name(team)}|p10'] for team in teams}
                for team in teams:
                    tops[method, team] = saved[f'{method}|{study.team_name(team)}|top']
    else:
        _, scores, _, chance, _ = study.run_fusion(ids, vectors, groups, scales, labels, artists,
            block=128, teams=teams, include_ap=False, team_tops=tops)
        arrays = {'chance': chance, 'track_ids': np.array(ids)}
        for method in study.METHODS:
            for team in teams:
                arrays[f'{method}|{study.team_name(team)}|p10'] = scores[method][team]
                arrays[f'{method}|{study.team_name(team)}|top'] = tops[method, team]
        temporary = archive.with_suffix('.tmp')
        with temporary.open('wb') as output:
            np.savez_compressed(output, **arrays)
        temporary.replace(archive)
    singles = {r: scores['rrf'][frozenset([r])] for r in study.SPACES}
    rows = []
    tests = []
    for method in study.METHODS:
        for team in targets:
            values = scores[method][team]
            comparisons = {}
            for name in ['stft_pca', 'mel_pca', 'cqt_pca', 'Handcrafted']:
                comparisons[name] = meta.paired_test(values, singles[name])
                tests.append(comparisons[name])
            if 'Handcrafted' in team:
                # Also compare adding handcrafted with the better of the two component recommenders.
                component = scores[method][spectrograms]
                better = component if component.mean() >= singles['Handcrafted'].mean() else singles['Handcrafted']
                comparisons['better_component'] = meta.paired_test(values, better)
                tests.append(comparisons['better_component'])
            rows.append({'method': method, 'team': study.team_name(team),
                         'p_at_10': meta.bootstrap_ci(values), 'comparisons': comparisons})
    for test, adjusted in zip(tests, meta.holm([t['p'] for t in tests])):
        test['p_holm'] = adjusted
    disagreement = {}
    for method in study.METHODS:
        entries = []
        for team in [t for t in teams if len(t) == 2] + targets:
            members = [r for r in study.SPACES if r in team]
            overlaps = [meta.jaccard_rows(tops['rrf', frozenset([a])], tops['rrf', frozenset([b])])
                        for a, b in itertools.combinations(members, 2)]
            best = max(members, key=lambda r: singles[r].mean())
            gain = meta.paired_test(scores[method][team], singles[best])
            entries.append({'team': study.team_name(team), 'size': len(team), 'baseline': best,
                            'disagreement': float(1 - np.mean(overlaps)), 'gain': gain})
        # Compare the three-space recommender directly with the handcrafted recommender.
        overlap = meta.jaccard_rows(tops[method, spectrograms], tops['rrf', frozenset(['Handcrafted'])])
        component = scores[method][spectrograms]
        better = component if component.mean() >= singles['Handcrafted'].mean() else singles['Handcrafted']
        incremental = {'disagreement': float(1 - overlap.mean()),
                       'gain': meta.paired_test(scores[method][targets[1]], better)}
        gain_tests = [entry['gain'] for entry in entries] + [incremental['gain']]
        for test, adjusted in zip(gain_tests, meta.holm([test['p'] for test in gain_tests])):
            test['p_holm'] = adjusted
        disagreement[method] = {'teams': entries, 'spectrograms_vs_handcrafted': incremental}
    report = {'identity': identity, 'tracks': len(ids), 'chance': float(chance.mean()),
              'singles': {r: meta.bootstrap_ci(v) for r, v in singles.items()},
              'fusion': rows, 'disagreement': disagreement,
              'evaluation': 'All shared songs, self and same artist excluded; fixed teams; precision@10; equal weights.',
              'multiple_tests': len(tests)}
    target = ROOT / 'music_genome/analysis/meta/fusion_results.json'
    temporary = target.with_suffix('.tmp')
    temporary.write_text(json.dumps(report, indent=1, allow_nan=False))
    temporary.replace(target)
    from music_genome.analysis.meta.fusion_figures import render
    render(report)
    print('Saved', target, flush=True)


if __name__ == '__main__':
    run()
