"""Regression checks for representation switching and handcrafted metric semantics."""

import csv
import io

import numpy as np
import pytest

from music_genome import handcrafted as hc
from music_genome.simple_explorer import (
    Explorer,
    collection_csv,
    initial_state,
    matching_options,
)


@pytest.fixture
def explorer(tracks):
    explorer = Explorer(tracks)
    z = np.random.default_rng(42).normal(size=(len(tracks), len(hc.FEATURE_NAMES)))
    raw = z.copy()
    raw[:, hc.FEATURE_NAMES.index("rhythm.tempo_bpm")] = np.arange(len(tracks)) + 80

    class Store:
        ids = explorer.ids

        def cached_search(self, query, weights):
            return hc.weighted_rank(
                z,
                z[explorer.ids.index(query["value"])],
                self.ids,
                weights,
                {g: 1.0 for g in hc.GROUPS},
                exclude_id=query["value"],
            )

        def attributes(self, ranges):
            return hc.attribute_filter(
                raw, self.ids, {hc.ATTRIBUTES[k]: v for k, v in ranges.items()}
            )

    explorer.handcrafted = Store()
    return explorer


def test_handcrafted_weights_ranges_and_export(explorer):
    state = {
        **initial_state(),
        "model": "Handcrafted",
        "query": {"kind": "example", "value": explorer.ids[0]},
        "selected_id": explorer.ids[2],
        "order": "Similarity",
        "attribute_ranges": {"Tempo (BPM)": [81, 85]},
    }
    ids, matches = explorer.collection(state)
    assert len(ids) == 5 and all(81 <= 80 + explorer.ids.index(i) <= 85 for i in ids)
    grid, summary, details, _ = explorer.build(state)
    assert grid.total == 5 and "weighted distance" in summary
    assert "cosine_similarity" not in details and "weighted_distance" in details
    assert sum(details["group_contributions"].values()) == pytest.approx(
        details["weighted_distance"]
    )
    rows = list(csv.DictReader(io.StringIO(collection_csv(explorer, state))))
    assert [r["track_id"] for r in rows] == ids and "weighted_distance" in rows[0]
    changed = {**state, "weights": {g: float(g == "rhythm") for g in hc.GROUPS}}
    assert explorer.collection(changed)[1] != matches


@pytest.mark.parametrize(
    "weights,ranges",
    [
        ([0] * 6, "{}"),
        ([1] * 6, "{"),
        ([1] * 6, "[]"),
        ([1] * 6, '{"unknown": [1, 2]}'),
        ([1] * 6, '{"Tempo (BPM)": [140, 80]}'),
        ([float("nan")] * 6, "{}"),
    ],
)
def test_invalid_matching_options(weights, ranges):
    with pytest.raises(ValueError):
        matching_options(weights, ranges)


def test_valid_matching_options():
    weights, ranges = matching_options([1] * 6, '{"Tempo (BPM)": [80, 140]}')
    assert weights == dict.fromkeys(hc.GROUPS, 1.0)
    assert ranges == {"Tempo (BPM)": [80, 140]}


def test_query_picture_stays_independent_of_selection(tracks, monkeypatch):
    from music_genome.spectro import display, store

    explorer = Explorer(tracks)
    images = {
        t.track_id: (np.full((128, 256), i, dtype=np.uint8), 1.0)
        for i, t in enumerate(tracks)
    }
    monkeypatch.setattr(store, "load_images", lambda transform, catalog: images)
    state = {
        **initial_state(),
        "query": {"kind": "example", "value": tracks[0].track_id},
        "selected_id": tracks[1].track_id,
    }
    before = explorer.representation_image(state, query=True)
    selected = explorer.representation_image(state)
    np.testing.assert_array_equal(
        np.asarray(before), np.asarray(display.colourise(images[tracks[0].track_id][0]))
    )
    np.testing.assert_array_equal(
        np.asarray(selected),
        np.asarray(display.colourise(images[tracks[1].track_id][0])),
    )
    state["selected_id"] = tracks[-1].track_id
    np.testing.assert_array_equal(
        np.asarray(before), np.asarray(explorer.representation_image(state, query=True))
    )
