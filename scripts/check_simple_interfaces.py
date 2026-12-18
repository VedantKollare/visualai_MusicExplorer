"""Live parity checks for the unified native and Gradio apps (ports 8000/7860)."""

import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import requests
from gradio_client import Client
from PIL import Image

from music_genome.simple_explorer import REPRESENTATIONS, Explorer, initial_state


def main():
    ex = Explorer()
    track = ex.tracks[min(100, len(ex.tracks) - 1)]
    client = Client("http://127.0.0.1:7860", verbose=False)
    for _, model in REPRESENTATIONS:
        state = {
            **initial_state(),
            "model": model,
            "query": {"kind": "example", "value": track.track_id},
            "order": "Similarity",
            "selected_id": track.track_id,
        }
        response = requests.post(
            "http://127.0.0.1:8000/view", json={"state": state}, timeout=120
        )
        assert response.ok, (model, response.text)
        result = response.json()
        expected = ex.collection(state)[1]
        assert [r["track_id"] for r in result["matches"]] == [i for i, _ in expected]
        assert (
            result["query_image"] and result["selected_image"]
            if model not in ("CLAP", "MERT")
            else True
        )
        if model == "Handcrafted":
            assert "cosine_similarity" not in result["details"]
            assert (
                "weighted_distance" not in result["details"]
            )  # query itself is excluded
        gr = client.predict(
            model, "Original", "Hilbert", 42, 4, 1, 8, "", api_name="/controls"
        )
        gr = client.predict(
            "Library song", track.track_id, None, api_name="/audio_query"
        )
        assert [r["track_id"] for r in gr[7]] == [i for i, _ in expected], (model, gr)
        print(model, "native + Gradio rankings agree", flush=True)
    state.update(
        model="Handcrafted",
        weights={
            "rhythm": 3,
            "harmony": 0,
            "timbre": 0,
            "dynamics": 0,
            "texture": 0,
            "repetition": 0,
        },
        attribute_ranges={"Tempo (BPM)": [80, 140]},
    )
    r = requests.post("http://127.0.0.1:8000/view", json={"state": state}, timeout=120)
    assert r.ok, r.text
    assert [r["track_id"] for r in r.json()["matches"]] == [
        i for i, _ in ex.collection(state)[1]
    ]
    for fmt in ["csv", "png"]:
        r = requests.post(
            "http://127.0.0.1:8000/export",
            json={"state": state, "format": fmt},
            timeout=120,
        )
        assert r.ok, r.text
        if fmt == "csv":
            assert "weighted_distance" in next(csv.reader(io.StringIO(r.text)))
        else:
            assert Image.open(io.BytesIO(r.content)).format == "PNG"
    print("Weighted ranges and exports passed", flush=True)


if __name__ == "__main__":
    main()
