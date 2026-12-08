"""Meta-analysis metrics on tiny hand-checked fixtures."""
import numpy as np
import pytest

from music_genome.spectro import analysis


def test_retrieval_metrics_known_case():
    # Two tight clusters; labels match clusters, so neighbours are perfect.
    matrix = np.array([[1, 0], [0.99, 0.1], [0.98, 0.2], [0, 1], [0.1, 0.99], [0.2, 0.98]], dtype=float)
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)
    labels = np.array(["a", "a", "a", "b", "b", "b"])
    result = analysis.retrieval_metrics(matrix, labels, k=2)
    assert np.allclose(result["p_at_k"], 1) and np.allclose(result["ap"], 1)
    assert np.allclose(result["chance"], 2 / 5)
    assert all(row not in result["neighbours"][row] for row in range(6))
    # Excluding the same artist removes the only same-label partners of track 0.
    artists = np.array(["x", "x", "x", "y", "z", "w"])
    filtered = analysis.retrieval_metrics(matrix, labels, artists, k=2)
    assert filtered["p_at_k"][0] == 0 and filtered["chance"][0] == 0


def test_overlap_hubness_and_bootstrap():
    same = np.array([[1, 2], [0, 2], [0, 1]])
    assert np.allclose(analysis.jaccard_overlap(same, same), 1)
    assert analysis.random_jaccard(1001, 10) == pytest.approx(0.1 / 19.9, rel=1e-6)
    summary, counts = analysis.hubness(np.array([[1], [0], [0]]), 3)
    assert counts.tolist() == [2, 1, 0] and summary["never_retrieved_fraction"] == pytest.approx(1 / 3)
    ci = analysis.bootstrap_ci(np.ones(50))
    assert ci["mean"] == 1 and ci["ci95"] == [1, 1]
    assert analysis.paired_difference(np.ones(20), np.zeros(20))["separated"]


def test_perturbations_and_rank():
    rate = 22050
    tone = 0.3 * np.sin(2 * np.pi * 440 * np.arange(rate) / rate).astype(np.float32)
    assert np.allclose(analysis.perturb(tone, "gain:-6"), tone * 10 ** (-6 / 20))
    assert len(analysis.perturb(tone, "tempo:2")) == pytest.approx(rate / 2, abs=600)
    quiet = analysis.perturb(tone, "lowpass:200")
    assert np.abs(quiet).max() < 0.05  # 440 Hz is well above the cut-off
    noisy = analysis.perturb(tone, "noise:0", seed=1)
    assert np.mean((noisy - tone) ** 2) == pytest.approx(np.mean(tone ** 2), rel=0.1)
    matrix = np.eye(3)
    assert analysis.rank_of(matrix, np.array([0, 1, 0.5]), 1) == 1
    assert analysis.rank_of(matrix, np.array([0, 1, 0.5]), 0) == 3
