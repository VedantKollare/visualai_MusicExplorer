"""Verify canvas/control alignment without requiring a browser runtime."""
import pytest

from music_genome.grid import GAP, PITCH, TILE, render_grid, relayout_grid
from music_genome.settings import LAYOUTS
from music_genome.tile_player import canvas_data


@pytest.mark.parametrize("layout", LAYOUTS)
def test_tile_controls_use_the_shared_canvas_map(tracks, layout):
    grid = render_grid(tracks, [t.track_id for t in tracks], layout=layout, page_size=8, page=2,
                       show_scores=False, tile_controls=True)
    lookup = {t.track_id: t for t in tracks}
    requested = []

    def resolve(track):
        requested.append(track.track_id)
        return f"/media/{track.track_id}.wav"

    data = canvas_data(grid, lookup, tracks[10].track_id, resolve)
    assert len(data["tiles"]) == len(requested) == 8
    assert data["selected_id"] == tracks[10].track_id
    assert data["image"].startswith("data:image/png;base64,")
    for tile, ((row, col), track_id) in zip(data["tiles"], grid.cells.items()):
        assert tile["track_id"] == track_id
        assert tile["left"] * grid.image.width / 100 == pytest.approx(GAP + col * PITCH)
        assert tile["top"] * grid.image.height / 100 == pytest.approx(GAP + row * PITCH)
        assert tile["width"] * grid.image.width / 100 == pytest.approx(TILE)
        assert tile["audio_url"] == f"/media/{track_id}.wav"


def test_playback_layout_preserves_ids_and_ranked_scores(tracks):
    ids = [t.track_id for t in tracks[:8]]
    matches = [(track_id, 1 - i / 10) for i, track_id in enumerate(ids)]
    standard = render_grid(tracks, ids, matches=matches)
    controls = render_grid(tracks, ids, matches=matches, show_scores=False, tile_controls=True)
    assert controls.cells == standard.cells
    assert controls.image.size == standard.image.size
    assert controls.image.tobytes() != standard.image.tobytes()


@pytest.mark.parametrize('show_path', [False, True])
def test_comparison_reuses_exact_tiles_and_redraws_its_own_path(tracks, show_path):
    ids = [t.track_id for t in tracks]
    options = dict(columns=4, page_size=8, page=2, render_scale=2,
                   show_path=show_path, show_scores=False, tile_controls=True)
    original = render_grid(tracks, ids, layout='Raster', **options)
    comparison = relayout_grid(original, 4, 'Hilbert', show_path)
    expected = render_grid(tracks, ids, layout='Hilbert', **options)
    assert list(comparison.cells.values()) == list(original.cells.values())
    assert comparison.cells == expected.cells
    assert (comparison.page, comparison.pages, comparison.total) == (original.page, original.pages, original.total)
    assert comparison.cards is original.cards
    assert comparison.image.tobytes() == expected.image.tobytes()
