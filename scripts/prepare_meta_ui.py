"""Save numeric agreement and attribute results for the interactive meta-analysis UI."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scripts import meta_analysis as study
from music_genome import meta
from music_genome.dataset import load_manifest, manifest_fingerprint


def main():
    tracks = load_manifest(verify_audio=False)
    ids, vectors, groups, scales, named = study.load_spaces(tracks)
    lookup = {t.track_id: t for t in tracks}
    labels = np.array([lookup[i].genre_tags[0] for i in ids])
    queries = meta.stratified_queries(labels, 50)
    report = {'manifest_sha256': manifest_fingerprint(tracks), 'tracks': len(ids),
              'spaces': study.SPACES, 'labels': study.LABELS,
              'agreement': study.run_agreement(ids, vectors, groups, scales, named, labels, queries)}
    path = ROOT / 'music_genome/analysis/meta/agreement_results.json'
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(report, indent=1, allow_nan=False))
    temporary.replace(path)
    print(path)


if __name__ == '__main__':
    main()
