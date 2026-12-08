"""Check projection provenance and lazy, ID-bound Atlas media."""
import io
from dataclasses import replace

import numpy as np
import pytest
from PIL import Image

from music_genome.atlas_media import media_handler
from music_genome.projections import compute_projection, load_projection, projection_path, projection_spec
from music_genome.similarity import normalise
from music_genome.ui.atlas import atlas_frame


def test_projection_uses_vectors_preserves_ids_and_rejects_stale_settings(tracks, tmp_path):
    matrix = normalise(np.random.default_rng(42).normal(size=(len(tracks), 8)))
    original = matrix.copy()
    config = {"model": "CLAP", "checkpoint": "test fixture", "revision": "test fixture"}
    spec = projection_spec(tracks, matrix, config, "t-SNE")
    xy = compute_projection(tracks, matrix, spec, tmp_path)
    assert xy.shape == (20, 2) and np.isfinite(xy).all()
    np.testing.assert_array_equal(matrix, original)
    path = projection_path(spec, tmp_path)
    np.testing.assert_array_equal(load_projection(path, tracks[::-1], spec), xy[::-1])
    np.testing.assert_array_equal(compute_projection(tracks, matrix, spec, tmp_path), xy)
    with pytest.raises(ValueError, match="settings changed"):
        load_projection(path, tracks, {**spec, "seed": 7})
    changed = [replace(tracks[0], audio_sha256="changed"), *tracks[1:]]
    assert projection_spec(changed, matrix, config, "t-SNE") != spec
    frame = atlas_frame(tracks, xy, "http://127.0.0.1:1234")
    assert frame.track_id.tolist() == [track.track_id for track in tracks]
    assert frame.iloc[-1].audio.endswith("/audio/" + tracks[-1].track_id)
    assert frame.iloc[-1].thumbnail.endswith("/thumbnail/" + tracks[-1].track_id)


def test_lazy_media_is_bounded_and_cannot_read_outside_catalog(tracks):
    handler_type = media_handler(tracks)
    handler = handler_type.__new__(handler_type)
    statuses, headers = [], {}
    handler.send_response = statuses.append
    handler.send_header = lambda name, value: headers.update({name: value})
    handler.end_headers = lambda: None
    handler.send_error = statuses.append
    handler.path = "/audio/" + tracks[0].track_id
    handler.headers = {"Range": "bytes=2-5"}
    handler.wfile = io.BytesIO()
    handler.do_GET()
    assert statuses == [206]
    assert headers["Content-Length"] == "4"
    assert handler.wfile.getvalue() == open(tracks[0].audio_path, "rb").read()[2:6]
    handler.path, handler.headers, handler.wfile = "/thumbnail/" + tracks[-1].track_id, {}, io.BytesIO()
    handler.do_GET()
    assert Image.open(io.BytesIO(handler.wfile.getvalue())).size == (208, 208)
    handler.path = "/audio/not_in_the_catalog"
    handler.do_GET()
    assert statuses[-1] == 404
    handler.path = "/audio/../../private"
    handler.do_GET()
    assert statuses[-1] == 404
