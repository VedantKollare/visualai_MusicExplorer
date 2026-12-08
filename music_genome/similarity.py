"""Exact cosine retrieval in one model's feature space."""
import numpy as np


def normalise(vectors):
    """Reject unusable features before cosine scoring."""
    array = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(array, axis=-1, keepdims=True)
    if not np.isfinite(array).all() or np.any(norms < 1e-10):
        raise ValueError("Embedding contains invalid values or has zero length.")
    return array / norms


def rank(matrix, query, track_ids, k, exclude_id=None, allowed_ids=None):
    """Return stable (track ID, score) pairs, highest similarity first."""
    matrix, query = normalise(matrix), normalise(query).reshape(-1)
    if matrix.ndim != 2 or matrix.shape != (len(track_ids), len(query)):
        raise ValueError("Query dimensions or track IDs do not match the feature cache.")
    if k < 1:
        raise ValueError("K must be positive.")
    scores = np.clip(matrix @ query, -1, 1)
    indices = np.argsort(-scores, kind="stable")
    return [(track_ids[i], float(scores[i])) for i in indices
            if track_ids[i] != exclude_id and
            (allowed_ids is None or track_ids[i] in allowed_ids)][:k]


def score_baseline(matrix, pairs=4096, seed=42):
    """Describe different-track cosines without changing retrieval scores."""
    matrix = normalise(matrix)
    if len(matrix) < 2:
        return None
    rng = np.random.default_rng(seed)
    count = min(pairs, len(matrix) * (len(matrix) - 1))
    first = rng.integers(len(matrix), size=count)
    second = (first + rng.integers(1, len(matrix), size=count)) % len(matrix)
    scores = np.sum(matrix[first] * matrix[second], axis=1)
    low, median, high = np.quantile(scores, [.05, .5, .95])
    return {"sampled_pairs": count, "seed": seed, "p05": float(low), "median": float(median),
            "p95": float(high), "mean_direction_norm": float(np.linalg.norm(matrix.mean(axis=0)))}

