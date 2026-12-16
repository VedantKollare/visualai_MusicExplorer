"""Tabbed Streamlit shell; each representation owns an independent view module."""
import json
import uuid
from pathlib import Path

import streamlit as st

from music_genome.dataset import load_manifest
from music_genome.explorer import Explorer
from music_genome.settings import DATA, AUDIO_ENABLED
from music_genome.tile_player import render_playback_guard
from music_genome.ui.about import about_tab
from music_genome.ui import atlas, eda, foundation, handcrafted, spectrogram, dataset

st.set_page_config(page_title="Sound Atlas", page_icon="♫", layout="wide", initial_sidebar_state="collapsed")
st.markdown("<style>" + (Path(__file__).parent / "music_genome/ui/theme.css").read_text() + "</style>",
            unsafe_allow_html=True)


@st.cache_resource
def load_tracks():
    return tuple(load_manifest() if AUDIO_ENABLED else load_manifest(verify_audio=False))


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

st.title("Sound Atlas")
if not AUDIO_ENABLED:
    st.info("Representations-only mode supports library queries, saved CLAP descriptions, vector labs and analysis. Audio playback and uploads require the full setup.")

# Hidden views do not run inference, projection work or their sidebar controls.
dataset_tab, querying, embedding_map, embedding_eda = st.tabs(
    ["Dataset", "Querying / Exploring", "Embedding Atlas", "Analysis"], key="main_tab", on_change="rerun")
if querying.open:
    with querying, st.container(key="explorer_workspace"):
        about_tab('Querying / Exploring', 'Browse the same library through three representations. Choose a query, inspect its neighbours and listen from the tiles. Ordering ranks songs; traversal only places that sequence on the grid.')
        vision, learned, acoustic = st.tabs(
            ["Spectrogram", "Foundation models", "Handcrafted"], key="representation_tab", on_change="rerun")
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
        about_tab('Embedding Atlas', 'Inspect two-dimensional projections of the cached representations, coloured by primary genre. Select a point for metadata and playback. Projection distances approximate, but do not replace, distances in the original feature space.')
        activate("atlas")
        atlas.render(explorer)
if embedding_eda.open:
    with embedding_eda:
        about_tab('Analysis', 'Compare retrieval, genre prediction, clustering and sensitivity to audio edits. Each study declares its own sample, exclusions and metric; scores from different protocols should not be treated as interchangeable.')
        activate("eda")
        eda.render(explorer)

if dataset_tab.open:
    with dataset_tab:
        about_tab('Dataset', 'FMA Small excerpts and supplied metadata form the shared catalogue. Explore creator coverage, genre annotations and cached acoustic measurements before interpreting representation scores.')
        activate("dataset")
        dataset.render(explorer)
