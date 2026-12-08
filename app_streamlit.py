"""Tabbed Streamlit shell; each representation owns an independent view module."""
import json
import uuid

import streamlit as st

from music_genome.dataset import load_manifest
from music_genome.explorer import Explorer
from music_genome.settings import DATA
from music_genome.tile_player import render_playback_guard
from music_genome.ui import atlas, eda, foundation, handcrafted, spectrogram

st.set_page_config(page_title="Music Genome", page_icon="♫", layout="wide")
st.markdown("""<style>
    .block-container { max-width: 1500px; padding-top: 1.5rem; }
    h1 { letter-spacing: -.04em; }
    .st-key-search_bar { background: #1c2b3d; border-radius: 12px; }
    .st-key-similarity_panel { position: sticky; top: 4rem; }
</style>""", unsafe_allow_html=True)


@st.cache_resource
def load_tracks():
    return tuple(load_manifest())


def activate(view):
    """Stop hidden playback when switching tabs, retaining the query state."""
    if st.session_state.get("_active_music_view") != view:
        st.session_state._active_music_view = view
        st.session_state._playback_epoch = uuid.uuid4().hex
    render_playback_guard()


try:
    if "explorer" not in st.session_state:
        st.session_state.explorer = Explorer(load_tracks())
    explorer = st.session_state.explorer
except ValueError as exc:
    st.info(str(exc))
    st.stop()

try:
    status = json.loads((DATA / "preparation_report.json").read_text(encoding="utf-8"))
    if status.get("dataset") != explorer.tracks[0].source_dataset:
        status = {}
except (OSError, ValueError):
    status = {}

st.title("Music Genome")
count = len(explorer.tracks)
downloaded = status.get("downloaded_tracks", count)
st.caption(f"{explorer.tracks[0].source_dataset} · {count:,} usable songs · {downloaded:,} downloaded")

# Hidden views do not run inference, projection work or their sidebar controls.
querying, embedding_map, embedding_eda = st.tabs(
    ["Querying / Exploring", "Embedding Atlas", "Embedding EDA"], key="main_tab", on_change="rerun")
if querying.open:
    with querying:
        learned, acoustic, vision = st.tabs(
            ["Foundation models", "Handcrafted", "Spectrogram"], key="representation_tab", on_change="rerun")
        if learned.open:
            with learned:
                activate("query/foundation")
                foundation.render(explorer, status)
        if acoustic.open:
            with acoustic:
                activate("query/handcrafted")
                handcrafted.render(explorer, status)
        if vision.open:
            with vision:
                activate("query/spectrogram")
                spectrogram.render(explorer, status)
if embedding_map.open:
    with embedding_map:
        activate("atlas")
        atlas.render(explorer)
if embedding_eda.open:
    with embedding_eda:
        activate("eda")
        eda.render(explorer)
