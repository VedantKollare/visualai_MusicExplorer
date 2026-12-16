"""Smoke-test running local interfaces with real data and cached embeddings."""
import csv
import io
import json
import sys
from pathlib import Path

import requests
import soundfile as sf
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_genome.dataset import load_manifest
from music_genome.explorer import Explorer, initial_state
from music_genome.grid import GAP, PITCH
from music_genome.settings import CACHE, ROOT

NATIVE = "http://127.0.0.1:8000"


def view(state, click=None, audio_query=None, action=None, comparison_click=False):
    payload = {"state": state}
    if click:
        payload["click"] = click
    if audio_query:
        payload["audio_query"] = audio_query
    if action:
        payload["action"] = action
    if comparison_click:
        payload["comparison_click"] = True
    response = requests.post(NATIVE + "/view", json=payload, timeout=120)
    response.raise_for_status()
    return response.json()


def check():
    tracks = load_manifest()
    results = {}
    for name, url in [("native", NATIVE), ("gradio", "http://127.0.0.1:7860/config"),
                      ("streamlit", "http://127.0.0.1:8501/_stcore/health")]:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        results[name] = response.status_code
    state = initial_state()
    songs = requests.get(NATIVE + "/songs", timeout=10)
    songs.raise_for_status()
    assert len(songs.json()) == len(tracks)
    results["library_songs"] = len(songs.json())
    selected = view(state, [20, 20])
    state = selected["state"]
    assert state["selected_id"] == tracks[0].track_id
    response = requests.get(NATIVE + selected["audio"], timeout=10)
    response.raise_for_status()
    assert sf.info(io.BytesIO(response.content)).duration > 0
    for model in ("CLAP", "MERT"):
        state.update(model=model, order="Similarity", k=5,
                     query={"kind": "example", "value": tracks[0].track_id})
        assert "5 shown" in view(state)["summary"]
        state["layout"] = "Hilbert"
        assert "Similarity / Hilbert" in view(state)["summary"]
    # A library query can target an item outside the visible first grid page.
    library = view(initial_state(), audio_query={"source": "Library song", "song_id": tracks[-1].track_id})
    assert library["state"]["query"] == {"kind": "example", "value": tracks[-1].track_id}
    assert library["state"]["selected_id"] == tracks[-1].track_id
    last_page = {**initial_state(), "page": (len(tracks) + 15) // 16}
    assert f"page {last_page['page']}/{last_page['page']}" in view(last_page)["summary"]
    state.update(model="CLAP", query={"kind": "text", "value": "calm solo piano music"})
    assert "query: text" in view(state)["summary"]
    audio_bytes = Path(tracks[0].audio_path).read_bytes()
    upload = requests.post(NATIVE + "/upload", data=audio_bytes, timeout=20)
    upload.raise_for_status()
    uploaded = view(state, audio_query={"source": "Audio file", "audio_path": upload.json()["path"]})
    assert "query: audio" in uploaded["summary"]
    state = uploaded["state"]
    state["metadata_filter"] = "no such metadata match 987654321"
    assert "0 shown" in view(state)["summary"]
    reset = view(initial_state())
    assert f"{len(tracks)} shown" in reset["summary"] and reset["state"]["query"] is None
    results["native_interactions"] = ["select", "playback WAV", "CLAP example", "MERT example",
                                      "library song query", "last grid page", "Hilbert query retention",
                                      "text", "upload", "empty filter", "reset"]
    # Exercise the lecture-inspired controls with the full corpus.
    explorer = Explorer(tracks)
    experiment = {**initial_state(), "page_size": 8, "compare": True,
                  "compare_layout": "Spiral outward", "show_path": True}
    compared = view(experiment)
    assert compared["comparison_image"] and compared["visible"] == 8
    (row, col), selected_id = list(explorer.comparison(experiment).cells.items())[-1]
    selected = view(experiment, click=[GAP + col * PITCH + 10, GAP + row * PITCH + 10], comparison_click=True)
    assert selected["state"]["selected_id"] == selected_id
    assert view(experiment, action="next")["state"]["page"] == 2
    shuffled = view(experiment, action="shuffle")
    assert shuffled["state"]["seed"] == 43 and shuffled["state"]["order"] == "Random"
    tag = next(track.genre_tags[0] for track in tracks if track.genre_tags)
    filtered = {**experiment, "tag": tag}
    expected = sum(tag in track.genre_tags for track in tracks)
    assert view(filtered)["total"] == expected
    response = requests.get(NATIVE + "/tags", params={"group": "Genre"}, timeout=10)
    response.raise_for_status()
    assert [f"{tag} ({expected})", tag] in response.json()
    response = requests.post(NATIVE + "/export", json={"state": filtered, "format": "csv"}, timeout=20)
    response.raise_for_status()
    assert len(list(csv.DictReader(io.StringIO(response.content.decode("utf-8"))))) == expected
    response = requests.post(NATIVE + "/export", json={"state": experiment, "format": "png"}, timeout=20)
    response.raise_for_status()
    assert Image.open(io.BytesIO(response.content)).size == explorer.build(experiment)[0].image.size
    results["lecture_features"] = ["tag counts", "page size", "next page", "reshuffle", "scan overlay",
                                   "spiral comparison", "comparison selection", "CSV export", "PNG export"]
    # Check a real library query through Gradio's public callback API.
    from gradio_client import Client
    client = Client("http://127.0.0.1:7860", verbose=False)
    result = client.predict("Library song", tracks[-1].track_id, None, api_name="/audio_query")
    assert result[2]["track_id"] == tracks[-1].track_id
    assert "query: example" in result[1]
    result = client.predict("CLAP", "Similarity", "Hilbert", 42, 4, 1, 8, "", api_name="/controls")
    assert "Similarity / Hilbert" in result[1]
    result = client.predict(8, "Genre", "", True, True, "Spiral outward", api_name="/advanced")
    assert result[4] is not None
    csv_file, png_file = client.predict(api_name="/export")
    with Path(csv_file).open(encoding="utf-8") as stream:
        assert len(list(csv.DictReader(stream))) == 8
    assert Image.open(png_file).format == "PNG"
    results["gradio_library_query"] = tracks[-1].track_id
    # Streamlit's test runner executes the actual app against the real manifest.
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / "app_streamlit.py"))
    app.session_state["main_tab"] = "Querying / Exploring"
    app.session_state["representation_tab"] = "Foundation models"
    app.run(timeout=60)
    assert not app.exception
    app.radio[0].set_value("Library song").run()
    next(box for box in app.selectbox if box.label == "Choose a library song").select(tracks[-1].track_id)
    next(button for button in app.button if button.label == "Find similar").click().run(timeout=60)
    assert not app.exception
    assert app.session_state["view"]["query"] == {"kind": "example", "value": tracks[-1].track_id}
    next(box for box in app.checkbox if box.label == "Compare layouts").check().run()
    next(box for box in app.selectbox if box.label == "Second traversal").select("Zigzag").run()
    assert not app.exception
    assert app.session_state["view"]["query"]["value"] == tracks[-1].track_id
    results["streamlit_library_query"] = tracks[-1].track_id
    (CACHE / "interface_validation.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    check()
