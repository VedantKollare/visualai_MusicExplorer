"""Protect query identity, bounded previews and raw score context."""
import io
import json

import numpy as np
import pytest
import soundfile as sf
from scipy.spatial.distance import cosine

from music_genome.explorer import Explorer, initial_state
from music_genome.playback import preview_wav, query_preview
from music_genome.similarity import normalise, rank, score_baseline


def test_query_reference_survives_selection_filters_and_models(tracks):
    explorer = Explorer(tracks)
    for model in ("CLAP", "MERT"):
        explorer.features[model] = normalise(np.eye(len(tracks))), {}
        state = {**initial_state(), "model": model, "order": "Similarity",
                 "selected_id": tracks[5].track_id,
                 "query": {"kind": "example", "value": tracks[0].track_id}}
        assert tracks[0].track_id not in explorer.collection(state)[0]
        original = explorer.query_preview(state["query"])
        state.update(selected_id=tracks[-1].track_id, layout="Hilbert", metadata_filter="no matching track")
        assert explorer.collection(state)[0] == []
        assert explorer.query_preview(state["query"]) == original
        assert original.track_id == tracks[0].track_id
        assert sf.info(io.BytesIO(preview_wav(original))).duration == pytest.approx(1)
    assert query_preview(None, explorer.lookup) is None
    assert query_preview({"kind": "text", "value": "piano"}, explorer.lookup) is None


def test_uploaded_preview_uses_content_identity_and_only_first_30_seconds(tmp_path):
    path = tmp_path / "long.wav"
    signal = np.sin(np.arange(40 * 8000) * 2 * np.pi * 220 / 8000) * .2
    sf.write(path, np.column_stack([signal, signal * .5]), 8000)
    preview = query_preview({"kind": "audio", "value": str(path)}, {})
    decoded, rate = sf.read(io.BytesIO(preview_wav(preview)))
    assert preview.track_id.startswith("upload:") and preview.duration == 30
    assert decoded.ndim == 1 and len(decoded) == rate * 30
    np.testing.assert_allclose(decoded, signal[:30 * 8000] * .75, atol=5e-5)
    assert query_preview({"kind": "audio", "value": str(path)}, {}).track_id == preview.track_id
    path.unlink()
    with pytest.raises(ValueError, match="Upload"):
        query_preview({"kind": "audio", "value": str(path)}, {})


def test_score_context_explains_common_direction_without_changing_ranks():
    matrix = np.array([[10., 1], [10., -1], [9., 2]])
    original = matrix.copy()
    before = rank(matrix, matrix[0], ["a", "b", "c"], 2, exclude_id="a")
    baseline = score_baseline(matrix)
    assert baseline["median"] > .9
    assert baseline == score_baseline(matrix)
    assert rank(matrix, matrix[0], ["a", "b", "c"], 2, exclude_id="a") == before
    np.testing.assert_array_equal(matrix, original)
    for track_id, score in before:
        assert score == pytest.approx(1 - cosine(matrix[0], matrix[["a", "b", "c"].index(track_id)]), abs=1e-6)
    assert score_baseline(np.array([[1., 0.]])) is None


def test_native_reference_endpoint_is_independent_of_selected_result(tracks, tmp_path):
    from app_native import make_handler
    from music_genome.simple_explorer import Explorer
    explorer = Explorer(tracks)
    explorer.features["MERT"] = normalise(np.eye(len(tracks))), {}
    handler_type = make_handler(explorer, tmp_path)
    handler = handler_type.__new__(handler_type)
    responses = []
    handler.send_json = lambda value, status=200: responses.append(value)
    query = {"kind": "example", "value": tracks[0].track_id}
    for selected in (tracks[1].track_id, tracks[-1].track_id):
        body = json.dumps({"state": {**initial_state(), "model": "MERT", "query": query,
                                     "order": "Similarity", "selected_id": selected}}).encode()
        handler.path, handler.headers, handler.rfile = "/view", {"Content-Length": str(len(body))}, io.BytesIO(body)
        handler.do_POST()
    assert responses[0]["query_preview"] == responses[1]["query_preview"]
    assert responses[1]["query_preview"]["track_id"] == tracks[0].track_id
    payloads = []
    handler.send = lambda body, mime, status=200: payloads.append((body, mime))
    handler.path = responses[-1]["query_preview"]["audio"]
    handler.do_GET()
    assert payloads[0][1] == "audio/wav"
    assert sf.info(io.BytesIO(payloads[0][0])).duration == 1
