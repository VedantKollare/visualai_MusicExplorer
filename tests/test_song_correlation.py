import numpy as np
import pytest
from scipy.stats import spearmanr

from music_genome.analysis.meta.song_correlation import ranking_correlations, handcrafted_ablation_scores


def test_query_correlations_match_scipy_with_ties_and_self_exclusion():
    a = np.array([[-np.inf, 1., 1., 3., 4.], [1., -np.inf, 4., 2., 3.]])
    b = np.array([[-np.inf, 3., 3., 2., 1.], [4., -np.inf, 1., 2., 3.]])
    result = ranking_correlations({'a': a, 'b': b, 'copy': a})
    expected = [spearmanr(x[np.isfinite(x)], y[np.isfinite(y)]).statistic for x, y in zip(a, b)]
    np.testing.assert_allclose(result['a|b'], expected)
    np.testing.assert_allclose(result['a|copy'], 1.)


def test_correlations_reject_mismatched_candidates_and_undefined_scores():
    with pytest.raises(ValueError, match='exclusion masks'):
        ranking_correlations({'a': [[1., 2., 3., -np.inf]], 'b': [[1., 2., -np.inf, 3.]]})
    with pytest.raises(ValueError, match='constant'):
        ranking_correlations({'a': [[1., 1., 1.]], 'b': [[1., 2., 3.]]})


def test_ablation_scores_match_native_weighted_distance_and_renormalization():
    from music_genome.meta import handcrafted_scores
    z = np.random.default_rng(12).normal(size=(15, 6))
    groups = {'rhythm': [0, 1], 'timbre': [2, 3, 4], 'dynamics': [5]}
    scales = {'rhythm': 1.2, 'timbre': .9, 'dynamics': 2.}
    queries = np.array([2, 7, 9])
    variants = handcrafted_ablation_scores(z, queries, groups, scales)
    np.testing.assert_allclose(variants['Handcrafted'],
        handcrafted_scores(z[queries], z, groups, scales), atol=1e-8)
    for removed in groups:
        weights = {group: float(group != removed) for group in groups}
        np.testing.assert_allclose(variants['without_' + removed],
            handcrafted_scores(z[queries], z, groups, scales, weights), atol=1e-8)
