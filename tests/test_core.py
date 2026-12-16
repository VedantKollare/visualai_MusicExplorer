"""Protect ID alignment, feature-space boundaries and grid interactions."""
import csv
import itertools
import json
from dataclasses import asdict, replace

import numpy as np
import pytest
import soundfile as sf

from music_genome.audio import audio_windows, load_audio
from music_genome.dataset import filter_tracks, load_manifest
from music_genome.encoders import AudioEncoder
from music_genome.explorer import Explorer, initial_state
from music_genome.features import load_features, save_features
from music_genome.grid import GAP, PITCH, ordered_ids, render_grid, scanning_cells
from music_genome.settings import MODELS, REVISIONS
from music_genome.similarity import normalise, rank


def test_cosine_ranking_exclusion_and_filters():
    matrix = np.array([[1, 0], [1, 1], [0, 1], [-1, 0]], dtype=float)
    result = rank(matrix, [1, 0], ["a", "b", "c", "d"], 9, exclude_id="a", allowed_ids={"b", "d"})
    assert [track_id for track_id, _ in result] == ["b", "d"]
    assert result[0][1] == pytest.approx(2**-0.5)
    assert result[1][1] == -1
    for invalid in ([0, 0], [np.nan, 1], [np.inf, 1]):
        with pytest.raises(ValueError):
            normalise(invalid)
    with pytest.raises(ValueError):
        rank(matrix, [1, 2, 3], ["a", "b", "c", "d"], 2)


@pytest.mark.parametrize("count,columns", [(1, 4), (7, 3), (16, 4), (23, 5), (64, 8)])
@pytest.mark.parametrize("layout", ["Raster", "Hilbert"])
def test_grid_covers_tracks_once_and_maps_clicks(tracks, count, columns, layout):
    cells = scanning_cells(count, columns, layout)
    assert len(cells) == len(set(cells)) == count
    assert all(0 <= r < int(np.ceil(count / columns)) and 0 <= c < columns for r, c in cells)
    ids = [t.track_id for t in tracks[:min(count, len(tracks))]]
    page = render_grid(tracks, ids, columns, layout)
    for (row, col), track_id in page.cells.items():
        assert page.track_at(GAP + col * PITCH + 10, GAP + row * PITCH + 10) == track_id
    assert page.track_at(0, 0) is None
    assert page.track_at(-1, 50) is None
    assert page.track_at(page.image.width + 1, 50) is None


def test_hilbert_neighbours_on_complete_square():
    cells = scanning_cells(64, 8, "Hilbert")
    assert all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in itertools.pairwise(cells))


def test_orderings_share_ids_and_random_seed(tracks):
    ids = [t.track_id for t in tracks]
    assert ordered_ids(ids) == ids
    assert ordered_ids(ids, "Random", 42) == ordered_ids(ids, "Random", 42)
    assert sorted(ordered_ids(ids, "Random", 42)) == ids
    assert ordered_ids(ids, "Random", 42) != ordered_ids(ids, "Random", 43)
    assert ordered_ids(ids, "Similarity", matches=[(ids[4], .9), (ids[2], .8)]) == [ids[4], ids[2]]
    with pytest.raises(ValueError):
        ordered_ids(ids, "Similarity")


def test_pagination_empty_results_and_gaps(tracks):
    ids = [t.track_id for t in tracks]
    page = render_grid(tracks, ids, page=999)
    assert page.page == 2 and page.pages == 2
    assert set(page.cells.values()) == set(ids[16:])
    assert page.track_at(PITCH + 1, GAP + 10) is None
    assert render_grid(tracks, []).total == 0
    assert filter_tracks(tracks, "not present") == []
    assert filter_tracks(tracks, "fixture test") == tracks


def test_cache_alignment_staleness_and_model_separation(tracks, tmp_path, monkeypatch):
    from music_genome import features
    monkeypatch.setattr(features, "CACHE", tmp_path)
    matrix = normalise(np.random.default_rng(42).normal(size=(20, 8)))
    config = {"model": "CLAP", "checkpoint": MODELS["CLAP"], "revision": REVISIONS["CLAP"], "version": 1}
    save_features(tmp_path / "clap_embeddings.npz", tracks, matrix, config)
    reverse, _ = load_features("CLAP", tracks[::-1])
    np.testing.assert_allclose(reverse, matrix[::-1], atol=1e-6)
    changed = [replace(tracks[0], audio_sha256="changed"), *tracks[1:]]
    with pytest.raises(ValueError, match="changed"):
        load_features("CLAP", changed)
    with pytest.raises(ValueError, match="IDs"):
        load_features("CLAP", tracks[:-1])
    (tmp_path / "mert_embeddings.npz").write_bytes((tmp_path / "clap_embeddings.npz").read_bytes())
    with pytest.raises(ValueError, match="Wrong model"):
        load_features("MERT", tracks)


def test_manifest_rejects_duplicates_and_changed_audio(tracks, tmp_path):
    path = tmp_path / "metadata.csv"

    def write(rows):
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(Track.__dataclass_fields__))
            writer.writeheader()
            for track in rows:
                row = asdict(track)
                for field in ("genre_tags", "instrument_tags", "mood_tags"):
                    row[field] = json.dumps(row[field])
                writer.writerow(row)

    from music_genome.dataset import Track
    write([replace(tracks[0], title="Rock &amp; Roll", artist="Artist &#38; Band"), tracks[1]])
    assert [t.track_id for t in load_manifest(path)] == [t.track_id for t in tracks[:2]]
    assert load_manifest(path)[0].title == "Rock & Roll"
    assert load_manifest(path)[0].artist == "Artist & Band"
    write([tracks[0], tracks[0]])
    with pytest.raises(ValueError, match="duplicate"):
        load_manifest(path)
    write(tracks[:1])
    sf.write(tracks[0].audio_path, np.ones(8000), 8000)
    with pytest.raises(ValueError, match="changed"):
        load_manifest(path)


def test_audio_preprocessing_short_invalid_and_resampling(tracks, tmp_path):
    audio, rate = load_audio(tracks[0].audio_path, 24000)
    assert rate == 24000 and len(audio) == 24000
    assert [len(window) for window in audio_windows(np.ones(250), 10)] == [100, 100, 50]
    silent = tmp_path / "silent.wav"
    sf.write(silent, np.zeros(8000), 8000)
    with pytest.raises(ValueError, match="silent"):
        load_audio(silent)
    invalid = tmp_path / "invalid.wav"
    invalid.write_text("not audio")
    with pytest.raises(ValueError, match="decode"):
        load_audio(invalid)


def test_mert_text_search_is_disabled_without_loading_weights():
    encoder = AudioEncoder.__new__(AudioEncoder)
    encoder.name = "MERT"
    with pytest.raises(ValueError, match="requires CLAP"):
        encoder.encode_text("jazz")


def test_query_survives_layout_and_metadata_filter_changes(tracks):
    explorer = Explorer(tracks)
    matrix = normalise(np.random.default_rng(42).normal(size=(20, 8)))
    explorer.features["CLAP"] = matrix, {}
    state = initial_state()
    state.update(query={"kind": "example", "value": tracks[0].track_id},
                 selected_id=tracks[0].track_id, order="Similarity")
    raster = explorer.build(state)[0]
    state["layout"] = "Hilbert"
    hilbert = explorer.build(state)[0]
    assert set(raster.cells.values()) == set(hilbert.cells.values())
    assert state["query"]["value"] == tracks[0].track_id
    assert tracks[0].track_id not in hilbert.cells.values()
    state["metadata_filter"] = "not present"
    assert explorer.build(state)[0].total == 0



def test_high_resolution_grid_preserves_layout_and_hit_mapping(tracks):
    from music_genome.grid import render_grid, GAP, PITCH, TILE
    from music_genome.tile_player import canvas_data
    for layout in ['Raster', 'Hilbert', 'Spiral outward']:
        normal = render_grid(tracks, [t.track_id for t in tracks], columns=4, layout=layout)
        sharp = render_grid(tracks, [t.track_id for t in tracks], columns=4, layout=layout, render_scale=3)
        assert sharp.cells == normal.cells
        assert sharp.image.size == tuple(3*v for v in normal.image.size)
        for (row, col), track_id in sharp.cells.items():
            assert sharp.track_at(3*(GAP+col*PITCH+TILE/2), 3*(GAP+row*PITCH+TILE/2)) == track_id
        a=canvas_data(normal,{t.track_id:t for t in tracks},None,resolve_audio=lambda t:None)
        b=canvas_data(sharp,{t.track_id:t for t in tracks},None,resolve_audio=lambda t:None)
        assert a['tiles']==b['tiles']
