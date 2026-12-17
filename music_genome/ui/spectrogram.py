"""Vedant view: spectrogram descriptors, query pictures and shared grid playback."""
from music_genome.ui.help import section
from contextlib import nullcontext
import tempfile
import uuid
from pathlib import Path

import streamlit as st
from .about import about_tab

from music_genome.explorer import initial_state
from music_genome.dataset import file_hash
from music_genome.exports import collection_csv, grid_png
from music_genome.spectro import descriptors, store, transforms
from music_genome.spectro.display import colourise, detail_figure, figure_image
from music_genome.tile_player import render_canvas, render_query_preview
from .song_picker import pick_song
from .query_reference import query_reference
from .spectral_lens import render as render_lens
from .query_spectrum import query_image
from .workspace import collection_controls, query_panel, result_columns, explorer_columns

PREFIX = "sp_"  # every widget key and the session view are namespaced for this prong


@st.cache_data(max_entries=64, show_spinner=False)
def detail_png(audio_path, transform, title):
    """Full-resolution plot with axes; cached per file and transform."""
    figure, valid_s = detail_figure(audio_path, transform, title)
    return figure_image(figure), valid_s


def default_view():
    return {**initial_state(), "model": "stft_pca", "show_scores": False, "tile_controls": True}



def selected_image(explorer, track, transform):
    """Use the cached tensor when the recording is unavailable."""
    from music_genome.settings import AUDIO_ENABLED
    if AUDIO_ENABLED:
        return detail_png(track.audio_path, transform, track.label)
    images = store.load_images(transform, explorer.tracks)
    if track.track_id not in images:
        raise ValueError("This song has no cached spectrogram.")
    image, seconds = images[track.track_id]
    return colourise(image), seconds


def render_query_spectrogram(explorer, query, transform, embedded=False):
    """Show the active query's numerical spectrogram independently of result selection."""
    if not query:
        return
    image, seconds = query_image(explorer,query,transform)
    title = explorer.lookup[query['value']].label if query['kind']=='example' else 'Uploaded query audio'
    with (nullcontext() if embedded else section("Query representation", expanded=True, help='Inspect the active query independently of the selected result. Cached library features and uploaded features use the same reference preprocessing.')), st.container(key=PREFIX + "query_spectrogram"):
        st.markdown("**Query spectrogram**")
        track_id = query['value'] if query['kind']=='example' else 'upload:' + file_hash(query['value'])
        render_lens(image, seconds, transform, track_id, key=PREFIX+'spectral_lens')
        st.caption(f"{title} · {transforms.LABELS[transform]} · {seconds:.1f} s")


def render(explorer, dataset_status):
    """Vedant entry point; reuses the shared Explorer, grid, playback and exports."""
    about_tab('Spectrogram', 'STFT, Mel and CQT provide different time-frequency views. Descriptors compare numerical tensors, not the display colours; ranking uses the declared spectrogram search policy.')
    state = {**default_view(), **st.session_state.get("spectro_view", {})}
    state.update(show_scores=False, tile_controls=True, render_scale=3)
    st.session_state.spectro_view = state
    st.session_state.setdefault(PREFIX + "order", state["order"])
    st.session_state.setdefault(PREFIX + "seed", state["seed"])

    def set_query(kind, value):
        """One retrieval path for library songs and uploads, in the active space."""
        view = st.session_state.spectro_view
        query = {"kind": kind, "value": value}
        explorer.retrieve(view["model"], query)
        view.update(query=query, order="Similarity", page=1)
        if kind == "example":
            view["selected_id"] = value
            if PREFIX + "uploads" in st.session_state:
                st.session_state.pop(PREFIX + "uploads").cleanup()
        st.session_state[PREFIX + "order"] = "Similarity"

    def select_tile(track_id):
        st.session_state.spectro_view["selected_id"] = track_id

    def change_page(step):
        st.session_state.spectro_view = explorer.move_page(st.session_state.spectro_view, step)

    def shuffle():
        view = explorer.reshuffle(st.session_state.spectro_view)
        st.session_state.spectro_view = view
        st.session_state[PREFIX + "order"], st.session_state[PREFIX + "seed"] = view["order"], view["seed"]

    def query_selected():
        set_query("example", st.session_state.spectro_view["selected_id"])

    def reset():
        for key in [key for key in st.session_state if str(key).startswith(PREFIX)]:
            del st.session_state[key]
        st.session_state.spectro_view = default_view()
        st.session_state._playback_epoch = uuid.uuid4().hex

    # Representation and query inputs sit above the canvas.
    controls, stage = explorer_columns("sp_")
    with controls, query_panel(PREFIX + "search_bar"):
        heading, transform_column, descriptor_column = st.container(), st.container(), st.container()
        heading.markdown("#### Find music")
        current_t, current_d = store.split(state["model"])
        transform = transform_column.radio("Transform", transforms.TRANSFORMS, horizontal=True,
                                           index=transforms.TRANSFORMS.index(current_t),
                                           format_func=transforms.LABELS.get, key=PREFIX + "transform",
                                           help="Spectrogram used for both the thumbnails and matching features.")
        descriptor = descriptor_column.selectbox("Descriptor", descriptors.DESCRIPTORS,
                                             index=descriptors.DESCRIPTORS.index(current_d),
                                             format_func=descriptors.LABELS.get, key=PREFIX + "descriptor",
                                             help="HOG pools oriented gradients; LBP pools local binary-pattern histograms. Pixels flattens pooled 32×64 intensities. PCA projects the full 128×256 tensor with a frozen reference model retaining at least 95% variance.")
        state["model"] = f"{transform}_{descriptor}"

        # Refuse to show anything from a missing or stale cache.
        try:
            matrix, config = explorer.feature_store(state["model"])
        except (ValueError, OSError) as exc:
            st.warning(f"{store.label(state['model'])} is unavailable: {exc}")
            st.code("python extract_spectrograms.py", language="bash")
            return
        missing = len(explorer.tracks) - len(config["track_ids"])
        if missing:
            st.caption("Recordings with failed feature extraction are unavailable in this space.")

        from music_genome.settings import AUDIO_ENABLED
        mode = st.radio("Query source", ["Library song", "Audio file"] if AUDIO_ENABLED else ["Library song"], horizontal=True, key=PREFIX + "mode",
                        label_visibility="collapsed")
        try:
            if mode == "Library song":
                with st.form(PREFIX + "library_form", border=False):
                    field, action = st.container(), st.container()
                    song_id = pick_song(explorer,"Choose a library song",PREFIX + "library_song",container=field,in_form=True)
                    submitted = action.form_submit_button("Find similar", type="primary", width="stretch")
                if submitted:
                    resolved = explorer.audio_query("Library song", song_id=song_id)
                    set_query(resolved["kind"], resolved["value"])
            else:
                with st.form(PREFIX + "audio_form", border=False):
                    upload = st.file_uploader("Upload an audio clip (first 30 s are analysed)",
                                              type=["wav", "mp3", "flac", "ogg"], key=PREFIX + "upload")
                    submitted = st.form_submit_button("Find similar", type="primary")
                if submitted:
                    if upload is None or upload.size > 25 * 1024**2:
                        raise ValueError("Choose an audio file under 25 MB.")
                    if PREFIX + "uploads" not in st.session_state:
                        st.session_state[PREFIX + "uploads"] = tempfile.TemporaryDirectory(prefix="spectro-query-")
                    folder = Path(st.session_state[PREFIX + "uploads"].name)
                    # Keep the active reference until its replacement has been validated.
                    with tempfile.NamedTemporaryFile(dir=folder, suffix=Path(upload.name).suffix.lower(), delete=False) as target:
                        target.write(upload.getvalue())
                    try:
                        resolved = explorer.audio_query("Audio file", audio_path=target.name)
                        with st.spinner("Computing the uploaded clip's spectrogram…"):
                            set_query(resolved["kind"], resolved["value"])
                    except (ValueError, OSError, RuntimeError):
                        Path(target.name).unlink(missing_ok=True)
                        raise
                    for previous in folder.iterdir():
                        if str(previous) != target.name:
                            previous.unlink()
        except (ValueError, OSError, RuntimeError) as exc:
            st.error(str(exc))
        try:
            with stage:
                if state["query"]:
                    with query_reference(explorer, state, "sp_query"):
                        render_query_spectrogram(explorer, state["query"], transform, embedded=True)
                else:
                    render_query_preview(explorer, state, key=PREFIX + "query_preview")
        except (ValueError, OSError, RuntimeError) as exc:
            st.info(f"Query preview unavailable: {exc}")
        query = state["query"]

    with controls:
        collection_controls(explorer, state, PREFIX, reset, "Reset spectrogram view", shuffle=shuffle)

    try:
        grid, _, details, _ = explorer.build(state)
        state["page"] = grid.page
        _, matches = explorer.collection(state)
    except (ValueError, OSError, RuntimeError) as exc:
        st.error(str(exc))
        return

    canvas_options = dict(matches=matches, control_prefix="sp_", state_key="spectro_view",
                          on_query=lambda track_id: set_query("example", track_id))
    with stage:
        collection, side = result_columns("sp_")
    with collection:
        previous, count, following = st.columns([1, 3, 1], vertical_alignment="center")
        previous.button("← Previous", disabled=grid.page <= 1, on_click=change_page, args=(-1,),
                        width="stretch", key=PREFIX + "previous")
        count.caption(f"{grid.total:,} tracks · {len(grid.cells)} on this page · Page {grid.page} of {grid.pages}")
        following.button("Next →", disabled=grid.page >= grid.pages, on_click=change_page, args=(1,),
                         width="stretch", key=PREFIX + "next")
        comparison = explorer.comparison(state)
        if comparison:
            first, second = st.columns(2)
            with first:
                st.caption(state["layout"])
                render_canvas(grid, explorer, state, PREFIX + "grid_primary", on_select=select_tile, hover_overlay=True, **canvas_options)
            with second:
                st.caption(state["compare_layout"])
                render_canvas(comparison, explorer, state, PREFIX + "grid_comparison", on_select=select_tile, hover_overlay=True, fullscreen_slot="comparison", **canvas_options)
        else:
            render_canvas(grid, explorer, state, PREFIX + "grid_primary", on_select=select_tile, hover_overlay=True, **canvas_options)
        if not grid.total:
            st.info("No tracks match these filters.")

        # Enlarged spectrogram of the selected track with real axes.
        selected = explorer.lookup.get(state["selected_id"])
        with section("Selected song spectrogram", expanded=False, help='Display the selected recording’s time-frequency representation. Cached canonical tensors are used when audio is unavailable.'):
            if selected:
                st.markdown(f"**{selected.label}** · {selected.artist or 'Artist unavailable'}")
                try:
                    images = store.load_images(transform, explorer.tracks)
                    if selected.track_id not in images:
                        raise ValueError('No cached spectrogram for this recording.')
                    image, valid_s = images[selected.track_id]
                    render_lens(image, valid_s, transform, selected.track_id, key=PREFIX+'selected_spectral_lens')
                    if st.checkbox("Show STFT, Mel and CQT side by side", key=PREFIX + "all_three"):
                        for column, name in zip(st.columns(3), transforms.TRANSFORMS):
                            column.image(selected_image(explorer, selected, name)[0], width="stretch")
                except (ValueError, OSError, RuntimeError) as exc:
                    st.info(f"Spectrogram plot unavailable: {exc}")
        with section("Download this view", help='CSV exports track metadata and available retrieval scores. PNG exports the currently rendered grid with the same cell ordering.'):
            csv_column, png_column = st.columns(2)
            csv_column.download_button("Results CSV", collection_csv(explorer, state), "spectrogram_collection.csv",
                                       mime="text/csv", width="stretch", key=PREFIX + "csv")
            png_column.download_button("Grid PNG", grid_png(grid), "spectrogram_page.png", mime="image/png",
                                       width="stretch", key=PREFIX + "png")

    # Scores stay beside the canvas, labelled with their feature space.
    with side, st.container(key=PREFIX + "similarity_panel"):
        st.subheader("Similarity")
        st.caption(f"{store.label(state['model'])} · cosine similarity", help="Ranking uses CSLS (k=10); scores show raw cosine.")
        if query:
            reference = explorer.lookup[query["value"]].label if query["kind"] == "example" else "Uploaded audio"
            st.caption(f"Query: {reference}")
        if matches:
            rows = [{"Rank": i + 1, "Song": explorer.lookup[track_id].label, "Cosine": score}
                    for i, (track_id, score) in enumerate(matches)]
            st.dataframe(rows, hide_index=True, width="stretch", height=min(350, 36 * (len(rows) + 1)),
                         column_config={"Rank": st.column_config.NumberColumn(width=40),
                                        "Song": st.column_config.TextColumn(width=110),
                                        "Cosine": st.column_config.NumberColumn(width=65, format="%.3f")})
            with section("About these scores", help='Cosine is the dot product of L2-normalized vectors. Baseline cosines differ across models. Spectrogram CSLS changes ranking by subtracting neighbourhood-density offsets.'):
                st.caption("Raw cosine is not a confidence percentage. CSLS (k=10) demotes hub tracks, "
                           "so ranking can differ from raw-cosine order.")
                baseline = explorer.score_baseline(state["model"])
                if baseline:
                    st.write(f"Different library tracks: median cosine {baseline['median']:.3f}; "
                             f"5th–95th percentile {baseline['p05']:.3f}–{baseline['p95']:.3f}.")
                st.caption("HOG compares oriented edges (onsets, held notes, glides); LBP compares local texture "
                           "in a 4×4 grid of regions. Visual similarity is not proof of musical similarity.")
        elif query:
            st.caption("No matches within these filters.")
        st.divider()
        st.markdown("**Selected song**")
        if state["selected_id"] in explorer.lookup:
            track = explorer.lookup[state["selected_id"]]
            st.write(track.label)
            st.caption(track.artist or "Artist unavailable")
            if "cosine_similarity" in details:
                st.metric("Similarity", f"{details['cosine_similarity']:.3f}",
                          help=f"Rank {details['similarity_rank']} in {store.label(state['model'])}")
            st.button("Find similar spectrograms", on_click=query_selected, width="stretch", key=PREFIX + "find")
            with section("Track details", help='Source identifiers, metadata, licence, excerpt boundaries and content hashes come from the shared manifest.'):
                st.json({**details, "active_model": store.label(state["model"])})
        else:
            st.caption("Select a tile to inspect its metadata and use it as a query.")
