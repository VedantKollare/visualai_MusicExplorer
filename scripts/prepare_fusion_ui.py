"""Save exact full-catalog and held-out-artist fusion estimates for the native UI plot."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scripts import meta_analysis as study
from music_genome import meta
from music_genome.dataset import load_manifest, manifest_fingerprint
from music_genome.settings import CACHE


def main():
    tracks = load_manifest(verify_audio=False)
    ids, vectors, groups, scales, _ = study.load_spaces(tracks)
    lookup = {t.track_id: t for t in tracks}
    labels = np.array([lookup[i].genre_tags[0] for i in ids])
    artists = np.array([lookup[i].artist for i in ids])
    identity = {'manifest': manifest_fingerprint(tracks), 'ids': ids, 'labels': labels.tolist(),
                'artists': artists.tolist(), 'rrf_k': meta.RRF_K,
                'vectors': {r: hashlib.sha256(v.tobytes()).hexdigest() for r,v in vectors.items()}}
    key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:16]
    folder = CACHE / 'meta_analysis' / ('ui_fusion_' + key)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'per_query.npz'
    teams = meta.subsets(study.SPACES)
    if path.exists():
        with np.load(path, allow_pickle=False) as saved:
            p10 = {m: {t: saved[m+'|'+study.team_name(t)] for t in teams} for m in study.METHODS}
            chance = saved['chance']
    else:
        _, p10, _, chance, _ = study.run_fusion(ids, vectors, groups, scales, labels, artists,
                                               include_ap=False, block=128)
        arrays = {'chance': chance}
        arrays.update({m+'|'+study.team_name(t): p10[m][t] for m in study.METHODS for t in teams})
        temporary = path.with_suffix('.tmp')
        with temporary.open('wb') as stream:
            np.savez_compressed(stream, **arrays)
        temporary.replace(path)
    rows = []
    for rep in study.SPACES:
        stat = meta.bootstrap_ci(p10['rrf'][frozenset([rep])])
        rows.append({'Comparison': study.LABELS[rep], 'Method': 'Single representation',
                     'Mean': stat['mean'], 'Lower': stat['ci95'][0], 'Upper': stat['ci95'][1],
                     'Evaluation': 'Full shared catalog'})
    rng = np.random.default_rng(42)
    unique = np.unique(artists)
    selected_artists = set(rng.choice(unique, size=len(unique)//2, replace=False).tolist())
    selection = np.array([artist in selected_artists for artist in artists])
    everyone = frozenset(study.SPACES)
    for method, label in study.METHODS.items():
        chosen = max((t for t in teams if len(t)>1), key=lambda t: p10[method][t][selection].mean())
        for team, mask, suffix, evaluation in [
            (everyone, np.ones(len(ids), dtype=bool), 'all five', 'Full shared catalog'),
            (chosen, ~selection, study.team_name(chosen)+' (held-out artists)', 'Held-out artist half')]:
            stat = meta.bootstrap_ci(p10[method][team][mask])
            rows.append({'Comparison':label+' · '+suffix, 'Method':label, 'Mean':stat['mean'],
                         'Lower':stat['ci95'][0], 'Upper':stat['ci95'][1], 'Evaluation':evaluation})
    report = {'chance': float(chance.mean()), 'rows':rows, 'tracks':len(ids),
              'manifest_sha256':manifest_fingerprint(tracks), 'held_out_queries':int((~selection).sum())}
    output = ROOT / 'music_genome/analysis/meta/original_fusion_results.json'
    output.write_text(json.dumps(report, indent=1, allow_nan=False))
    print(output)


if __name__ == '__main__':
    main()
