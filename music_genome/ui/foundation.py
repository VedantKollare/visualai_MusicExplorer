"""Foundation-model querying view."""
from music_genome.ui.help import section, METRICS
import tempfile
import uuid
from pathlib import Path

import streamlit as st
from .about import about_tab

from music_genome.explorer import initial_state
from music_genome.exports import collection_csv, grid_png
from music_genome.settings import MODELS, AUDIO_ENABLED
from music_genome.tile_player import render_canvas, render_query_preview
from .song_picker import pick_song
from .query_reference import query_reference
from .workspace import collection_controls, query_panel, result_columns, explorer_columns


def render(explorer, dataset_status):
    """Tejas entry point; preserve shared query, grid and playback adapters."""
    about_tab('Foundation models', 'CLAP supports text/audio matching; MERT supports audio matching. Queries use the same frozen features as the library. Scores are cosine similarities, not confidence probabilities.')
    # Retain query state, including when upgrading an already-open session.
    state = {**initial_state(), **st.session_state.get("view", {})}
    state.update(show_scores=False, tile_controls=True, render_scale=3)
    st.session_state.view = state
    for key, field in [("ui_model", "model"), ("ui_order", "order"), ("ui_seed", "seed")]:
        st.session_state.setdefault(key, state[field])


    def set_query(kind, value):
        """Search actions share the same controller and reference feature caches."""
        if not value:
            raise ValueError("Enter a description, choose a song or upload an audio file.")
        view = st.session_state.view
        query = {"kind": kind, "value": value}
        explorer.retrieve(view["model"], query)
        view.update(query=query, order="Similarity", page=1)
        if kind != "audio" and "_query_uploads" in st.session_state:
            st.session_state.pop("_query_uploads").cleanup()
        if kind == "example":
            view["selected_id"] = value
        st.session_state.ui_order = "Similarity"


    def select_tile(track_id):
        """Inspect a result while retaining the active query reference."""
        st.session_state.view["selected_id"] = track_id


    def change_model():
        view = st.session_state.view
        view["model"] = st.session_state.ui_model
        if view["model"] == "MERT" and (view["query"] or {}).get("kind") == "text":
            view.update(query=None, order="Original", page=1)
            st.session_state.ui_order = "Original"


    def change_page(step):
        st.session_state.view = explorer.move_page(st.session_state.view, step)


    def shuffle():
        view = explorer.reshuffle(st.session_state.view)
        st.session_state.view = view
        st.session_state.ui_order, st.session_state.ui_seed = view["order"], view["seed"]


    def query_selected():
        set_query("example", st.session_state.view["selected_id"])


    # Restore the active query input after returning from another tab.
    query = state.get("query") or {}
    if query.get("kind") == "example":
        st.session_state.setdefault("library_song", query["value"])
    elif query.get("kind") == "text":
        st.session_state.setdefault("description_input", query["value"])

    def reset():
        for key in [key for key in st.session_state if str(key).startswith("ui_")]:
            del st.session_state[key]
        st.session_state.view = initial_state()
        st.session_state._playback_epoch = uuid.uuid4().hex

    # Query inputs and reference playback can collapse together.
    controls, stage = explorer_columns("ui_")
    with controls, query_panel("search_bar"):
        heading, model_column = st.container(), st.container()
        heading.markdown("#### Find music")
        with model_column:
            state["model"] = st.selectbox("Embedding model", list(MODELS), index=0,
                                           key="ui_model", on_change=change_model, help='CLAP provides aligned 512-dimensional audio/text vectors. MERT provides 768-dimensional audio vectors from duration-weighted pooling of last-layer frame means.')
        modes = ["Description", "Library song", "Audio file"] if state["model"] == "CLAP" else ["Library song", "Audio file"]
        if not AUDIO_ENABLED:
            modes = ["Library song", "Saved description"] if state["model"] == "CLAP" else ["Library song"]
        if st.session_state.get("search_mode") not in modes:
            st.session_state.search_mode = state.get("search_mode", modes[0]) if state.get("search_mode") in modes else modes[0]
        mode = st.radio("Search method", modes, index=None, horizontal=True, key="search_mode",
                        label_visibility="collapsed")
        state["search_mode"] = mode
        try:
            if mode == "Description":
                with st.form("description_search", border=False):
                    field, action = st.container(), st.container()
                    description = field.text_input("Describe the music", placeholder="Slow instrumental jazz with piano",
                                                    key="description_input")
                    submitted = action.form_submit_button("Search music", type="primary", width="stretch")
                if submitted:
                    with st.spinner("Finding music…"):
                        set_query("text", description.strip())
            elif mode == "Saved description":
                from music_genome.portable.prompts import text_bank
                with st.form("saved_description_search", border=False):
                    description = st.selectbox("Saved CLAP prompt", sorted(text_bank(tuple(explorer.tracks))), help='Reuse a stored text vector from the same CLAP checkpoint and audio space. This supports fixed-prompt retrieval without loading model weights.')
                    if st.form_submit_button("Search music", type="primary"):
                        set_query("text", description)
            elif mode == "Library song":
                with st.form("library_search", border=False):
                    field, action = st.container(), st.container()
                    song_id = pick_song(explorer,"Choose a library song","library_song",container=field,in_form=True)
                    submitted = action.form_submit_button("Find similar", type="primary", width="stretch")
                if submitted:
                    resolved = explorer.audio_query("Library song", song_id=song_id)
                    set_query(resolved["kind"], resolved["value"])
            else:
                with st.form("audio_search", border=False):
                    upload = st.file_uploader("Upload an audio clip", type=["wav", "mp3", "flac", "ogg"])
                    submitted = st.form_submit_button("Find similar", type="primary")
                if submitted:
                    if upload is None or upload.size > 25 * 1024**2:
                        raise ValueError("Choose an audio file under 25 MB.")
                    if "_query_uploads" not in st.session_state:
                        st.session_state._query_uploads = tempfile.TemporaryDirectory(prefix="music-query-")
                    with tempfile.NamedTemporaryFile(suffix=Path(upload.name).suffix, delete=False,
                                                     dir=st.session_state._query_uploads.name) as target:
                        target.write(upload.getvalue())
                        resolved = explorer.audio_query("Audio file", audio_path=target.name)
                    try:
                        with st.spinner("Finding similar music…"):
                            set_query(resolved["kind"], resolved["value"])
                    except (ValueError, OSError, RuntimeError):
                        Path(target.name).unlink(missing_ok=True)
                        raise
                    for previous in Path(st.session_state._query_uploads.name).iterdir():
                        if str(previous) != target.name:
                            previous.unlink()
        except (ValueError, OSError, RuntimeError) as exc:
            st.error(str(exc))
        try:
            with stage:
                if state["query"]:
                    with query_reference(explorer, state, "foundation_query", has_visual=False):
                        pass
                else:
                    render_query_preview(explorer, state)
        except (ValueError, OSError, RuntimeError) as exc:
            st.info(f"Query preview unavailable: {exc}")

    with controls:
        collection_controls(explorer, state, "ui_", reset, "Reset collection", shuffle=shuffle)

    try:
        grid, _, details, _ = explorer.build(state)
        state["page"] = grid.page
        _, matches = explorer.collection(state)
    except (ValueError, OSError, RuntimeError) as exc:
        st.error(str(exc))
        st.stop()

    canvas_options = dict(matches=matches, control_prefix="ui_", state_key="view",
                          on_query=lambda track_id: set_query("example", track_id))
    with stage:
        collection, side = result_columns("ui_")
    with collection:
        previous, count, following = st.columns([1, 3, 1], vertical_alignment="center")
        previous.button("← Previous", disabled=grid.page <= 1, on_click=change_page, args=(-1,), width="stretch")
        count.caption(f"{grid.total:,} tracks · {len(grid.cells)} on this page · Page {grid.page} of {grid.pages}")
        following.button("Next →", disabled=grid.page >= grid.pages, on_click=change_page, args=(1,), width="stretch")
        comparison = explorer.comparison(state)
        if comparison:
            first, second = st.columns(2)
            with first:
                st.caption(state["layout"])
                render_canvas(grid, explorer, state, "music_grid_primary", on_select=select_tile, **canvas_options)
            with second:
                st.caption(state["compare_layout"])
                render_canvas(comparison, explorer, state, "music_grid_comparison", on_select=select_tile, fullscreen_slot="comparison", **canvas_options)
        else:
            render_canvas(grid, explorer, state, "music_grid_primary", on_select=select_tile, **canvas_options)
        if not grid.total:
            st.info("No tracks match these filters.")
        with section("Download this view", help='CSV exports track metadata and available retrieval scores. PNG exports the currently rendered grid with the same cell ordering.'):
            csv_column, png_column = st.columns(2)
            csv_column.download_button("Results CSV", collection_csv(explorer, state), "music_genome_collection.csv",
                                        mime="text/csv", width="stretch")
            png_column.download_button("Grid PNG", grid_png(grid), "music_genome_page.png", mime="image/png", width="stretch")

    # Keep scores beside the canvas and reference controls beside the query inputs.
    with side, st.container(key="similarity_panel"):
        st.subheader("Similarity")
        st.caption(f"{state['model']} · cosine similarity")
        query = state["query"]
        if query:
            reference = explorer.lookup[query["value"]].label if query["kind"] == "example" else (
                query["value"] if query["kind"] == "text" else "Uploaded audio")
            st.caption(f"Query: {reference}")
        if matches:
            rows = [{"Song": explorer.lookup[track_id].label, "Cosine": score}
                    for track_id, score in matches]
            st.dataframe(rows, hide_index=True, width="stretch", height=min(350, 36 * (len(rows) + 1)),
                         column_config={"Song": st.column_config.TextColumn(width=115),
                                        "Cosine": st.column_config.NumberColumn(width=75, format="%.3f")})
            with section("About these scores", help='Cosine is the dot product of L2-normalized vectors. Baseline cosines differ across models. Spectrogram CSLS changes ranking by subtracting neighbourhood-density offsets.'):
                st.caption("Raw cosine scores are not confidence percentages; scales differ by model.")
                baseline = explorer.score_baseline(state["model"])
                if baseline:
                    st.write(f"Different library tracks: median cosine {baseline['median']:.3f}; "
                             f"5th–95th percentile {baseline['p05']:.3f}–{baseline['p95']:.3f}.")
                    st.caption(f"{baseline['sampled_pairs']:,} seeded pairs, across the full reference library. "
                               "This describes the embedding baseline, not semantic accuracy. Rankings use raw cosine.")
                if state["model"] == "MERT":
                    st.caption("These mean-pooled MERT features share a strong common direction, "
                               "which raises cosines even for different recordings.")
        elif query:
            st.caption("No matches within these filters.")
        st.divider()
        st.markdown("**Selected song**")
        if state["selected_id"] in explorer.lookup:
            track = explorer.lookup[state["selected_id"]]
            st.write(track.label)
            st.caption(track.artist or "Artist unavailable")
            if "cosine_similarity" in details:
                st.metric("Similarity", f"{details['cosine_similarity']:.3f}", help=METRICS["Cosine similarity"])
            st.button("Find neighbours", on_click=query_selected, width="stretch")
            with section("Track details", help='Source identifiers, metadata, licence, excerpt boundaries and content hashes come from the shared manifest.'):
                st.json(details)
        else:
            st.caption("Select a tile to inspect its metadata and use it as a query.")
