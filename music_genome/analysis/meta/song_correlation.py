"""Ranking agreement for ID-aligned queries and candidates."""
import itertools
import numpy as np
from scipy.stats import rankdata


def handcrafted_ablation_scores(z, queries, groups, scales):
    """Baseline and leave-one-group-out scores with frozen reference calibration.

    Retained groups keep equal weights, renormalized after each removal.
    No feature preprocessing or group scale is fitted to the query sample.
    """
    from music_genome.meta import group_closeness
    if len(groups) < 2:
        raise ValueError('Ablation requires at least two descriptor groups.')
    closeness = group_closeness(z[queries], z, groups, scales)
    result = {'Handcrafted': np.mean(list(closeness.values()), axis=0)}
    for excluded in groups:
        result['without_' + excluded] = np.mean(
            [value for name, value in closeness.items() if name != excluded], axis=0)
    return result


def ranking_correlations(scores):
    """Spearman per query, with average tied ranks and jointly excluded candidates.

    Every method must use the same query/candidate order and exclusion mask.
    Rank once per method, then correlate the centred, normalized rank vectors.
    """
    names = list(scores)
    if len(names) < 2:
        raise ValueError('At least two methods are required.')
    normalized, mask = {}, None
    for name in names:
        matrix = np.asarray(scores[name], dtype=float)
        if matrix.ndim != 2 or not len(matrix):
            raise ValueError('Scores must be nonempty query-by-candidate matrices.')
        finite = np.isfinite(matrix)
        if mask is None:
            mask = finite
        elif finite.shape != mask.shape or not np.array_equal(finite, mask):
            raise ValueError('Methods must have identical candidate shapes and exclusion masks.')
        if np.any(finite.sum(axis=1) < 3):
            raise ValueError('Each query requires at least three eligible candidates.')
        ranks = rankdata(np.where(finite, matrix, np.nan), axis=1, nan_policy='omit')
        centred = ranks - np.nanmean(ranks, axis=1, keepdims=True)
        centred = np.where(finite, centred, 0.)
        norm = np.linalg.norm(centred, axis=1, keepdims=True)
        if np.any(norm == 0):
            raise ValueError('Spearman correlation is undefined for constant query scores.')
        normalized[name] = centred / norm
    return {a+'|'+b: np.clip(np.sum(normalized[a] * normalized[b], axis=1), -1., 1.)
            for a, b in itertools.combinations(names, 2)}
