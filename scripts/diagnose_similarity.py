"""Check cosine arithmetic independently and record each model's score baseline."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cosine

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_genome.dataset import load_manifest, manifest_fingerprint
from music_genome.features import load_features
from music_genome.settings import CACHE, MODELS
from music_genome.similarity import rank, score_baseline


if __name__ == "__main__":
    tracks = load_manifest()
    report = {"manifest_sha256": manifest_fingerprint(tracks), "tracks": len(tracks), "models": {}}
    for model in MODELS:
        matrix, config = load_features(model, tracks)
        rng = np.random.default_rng(42)
        first = rng.integers(len(matrix), size=128)
        second = (first + rng.integers(1, len(matrix), size=128)) % len(matrix)
        independent = np.array([1 - cosine(matrix[a], matrix[b]) for a, b in zip(first, second)])
        direct = np.sum(matrix[first] * matrix[second], axis=1)
        np.testing.assert_allclose(independent, direct, atol=1e-6)
        ids = [track.track_id for track in tracks]
        result = rank(matrix, matrix[0], ids, 8, exclude_id=ids[0])
        for track_id, score in result:
            expected = 1 - cosine(matrix[0], matrix[ids.index(track_id)])
            assert abs(score - expected) < 1e-6
        report["models"][model] = {"baseline": score_baseline(matrix, pairs=20000),
            "dimensions": matrix.shape[1], "all_finite": bool(np.isfinite(matrix).all()),
            "max_unit_norm_error": float(np.abs(np.linalg.norm(matrix, axis=1) - 1).max()),
            "max_scipy_cosine_error": float(np.abs(independent - direct).max()),
            "checkpoint": config["checkpoint"], "revision": config["revision"], "example_top8": result}
    (CACHE / "similarity_diagnostics.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
