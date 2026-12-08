"""Protect tag browsing, scan experiments and exported query evidence."""
import csv
import io
from dataclasses import replace

import numpy as np
import pytest
from PIL import Image

from music_genome.dataset import filter_tracks, tag_choices
from music_genome.explorer import Explorer, initial_state
from music_genome.exports import collection_csv, grid_png
from music_genome.grid import GAP, PITCH, render_grid, scanning_cells
from music_genome.settings import LAYOUTS
from music_genome.similarity import normalise


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize("count,columns", [(0, 4), (1, 1), (3, 6), (7, 3), (16, 4), (33, 6), (64, 8)])
def test_traversals_cover_partial_rectangles(count, columns, layout):
    cells = scanning_cells(count, columns, layout)
    assert len(cells) == len(set(cells)) == count
    assert all(0 <= row < (count + columns - 1) // columns and 0 <= col < columns for row, col in cells)


def test_spiral_direction_and_zigzag_paths():
    inward = scanning_cells(16, 4, "Spiral inward")
    assert inward == scanning_cells(16, 4, "Spiral outward")[::-1]
    assert inward[:5] == [(0, 0), (0, 1), (0, 2), (0, 3), (1, 3)]
    assert scanning_cells(8, 4, "Zigzag")[-4:] == [(1, 3), (1, 2), (1, 1), (1, 0)]


def test_tag_counts_are_multilabel_and_exact(tracks):
    items = [replace(tracks[0], genre_tags=("rock", "pop")),
             replace(tracks[1], genre_tags=("rock",), mood_tags=("calm",)),
             replace(tracks[2], genre_tags=("poprock",), mood_tags=("calm",))]
    assert dict(tag_choices(items)) == {"All tags": "", "pop (1)": "pop", "poprock (1)": "poprock", "rock (2)": "rock"}
    assert filter_tracks(items, tag="rock") == items[:2]
    assert filter_tracks(items, "Test tone 1", tag="rock") == items[1:2]
    assert filter_tracks(items, tag_group="Mood", tag="calm") == items[1:]
    assert filter_tracks(items, tag_group="Instrument", tag="piano") == []


def test_comparison_preserves_ids_scores_selection_and_clicks(tracks):
    explorer = Explorer(tracks)
    explorer.features["CLAP"] = normalise(np.random.default_rng(42).normal(size=(20, 8))), {}
    state = {**initial_state(), "query": {"kind": "example", "value": tracks[0].track_id},
             "order": "Similarity", "k": 19, "page_size": 8, "page": 2, "compare": True, "show_path": True,
             "selected_id": tracks[4].track_id}
    ids, scores = explorer.collection(state)
    primary = explorer.build(state)[0]
    for layout in LAYOUTS:
        comparison = explorer.comparison({**state, "compare_layout": layout})
        assert list(comparison.cells.values()) == list(primary.cells.values()) == ids[8:16]
        for (row, col), track_id in comparison.cells.items():
            assert comparison.track_at(GAP + col * PITCH + 10, GAP + row * PITCH + 10) == track_id
        assert explorer.collection(state)[1] == scores
    assert state["selected_id"] == tracks[4].track_id


def test_path_changes_pixels_but_not_selection(tracks):
    ids = [t.track_id for t in tracks[:8]]
    plain = render_grid(tracks, ids, layout="Zigzag")
    traced = render_grid(tracks, ids, layout="Zigzag", show_path=True)
    assert plain.cells == traced.cells
    assert plain.image.tobytes() != traced.image.tobytes()
    assert Image.open(io.BytesIO(grid_png(traced))).size == traced.image.size


def test_navigation_and_shuffle_keep_query_and_filters(tracks):
    explorer = Explorer(tracks)
    state = {**initial_state(), "page_size": 8, "tag": "test", "selected_id": tracks[0].track_id}
    assert explorer.move_page(state, -1)["page"] == 1
    state = explorer.move_page(state, 1)
    assert state["page"] == 2
    assert explorer.move_page({**state, "page": 999}, 1)["page"] == 3
    shuffled = explorer.reshuffle(state)
    assert shuffled["seed"] == 43 and shuffled["order"] == "Random" and shuffled["page"] == 1
    assert shuffled["tag"] == state["tag"] and shuffled["selected_id"] == state["selected_id"]
    assert explorer.move_page({**state, "metadata_filter": "no matches"}, 1)["page"] == 1


def test_exports_follow_ranked_filtered_collection_across_pages(tracks):
    explorer = Explorer(tracks)
    explorer.features["CLAP"] = normalise(np.random.default_rng(42).normal(size=(20, 8))), {}
    state = {**initial_state(), "query": {"kind": "example", "value": tracks[0].track_id},
             "order": "Similarity", "k": 19, "page_size": 8, "page": 2, "tag": "test"}
    ids, matches = explorer.collection(state)
    rows = list(csv.DictReader(io.StringIO(collection_csv(explorer, state))))
    assert len(rows) == 19 and [row["track_id"] for row in rows] == ids
    assert [float(row["cosine_similarity"]) for row in rows] == [score for _, score in matches]
    assert [int(row["similarity_rank"]) for row in rows] == list(range(1, 20))
    state.update(query=None, order="Original")
    rows = list(csv.DictReader(io.StringIO(collection_csv(explorer, state))))
    assert all(row["cosine_similarity"] == "" and row["similarity_rank"] == "" for row in rows)
