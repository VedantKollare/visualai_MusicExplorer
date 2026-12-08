"""Person 3 view: spectrogram thumbnails, HOG/LBP retrieval and enlarged time-frequency plots."""
import tempfile
from pathlib import Path

import streamlit as st

from music_genome.explorer import initial_state
from music_genome.exports import collection_csv, grid_png
from music_genome.settings import LAYOUTS, ORDERS, TAG_GROUPS
from music_genome.spectro import descriptors, store, transforms
from music_genome.spectro.display import detail_figure, figure_image
from music_genome.tile_player import render_canvas, render_query_preview

PREFIX = "sp_"  # every widget key and the session view are namespaced for this prong


@st.cache_data(max_entries=64, show_spinner=False)
def detail_png(audio_path, transform, title):
    """Full-resolution plot with axes; cached per file and transform."""
    figure, valid_s = detail_figure(audio_path, transform, title)
    return figure_image(figure), valid_s


def default_view():
    return {**initial_state(), "model": "mel_hog", "show_scores": False, "tile_controls": True}


def render(explorer, dataset_status):
    """Person 3 entry point; reuses the shared Explorer, grid, playback and exports."""
    state = {**default_view(), **st.session_state.get("spectro_view", {})}
    state.update(show_scores=False, tile_controls=True)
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

    # Representation and query inputs sit above the canvas.
    with st.container(border=True, key=PREFIX + "search_bar"):
        heading, transform_column, descriptor_column, k_column = st.columns([3, 2, 1.4, 1])
        heading.markdown("### Find music by its spectrogram")
        heading.caption("Retrieval compares image descriptors of time-frequency pictures, not metadata.")
        current_t, current_d = store.split(state["model"])
        transform = transform_column.radio("Transform", transforms.TRANSFORMS, horizontal=True,
                                           index=transforms.TRANSFORMS.index(current_t),
                                           format_func=transforms.LABELS.get, key=PREFIX + "transform")
        descriptor = descriptor_column.radio("Descriptor", descriptors.DESCRIPTORS, horizontal=True,
                                             index=descriptors.DESCRIPTORS.index(current_d),
                                             format_func=descriptors.LABELS.get, key=PREFIX + "descriptor")
        state["k"] = k_column.selectbox("Matches", [8, 16, 32, 64], key=PREFIX + "k",
                                        index=[8, 16, 32, 64].index(state["k"]) if state["k"] in (8, 16, 32, 64) else 0)
        state["model"] = f"{transform}_{descriptor}"

        # Refuse to show anything from a missing or stale cache.
        try:
            matrix, config = explorer.feature_store(state["model"])
        except (ValueError, OSError) as exc:
            st.warning(f"{store.label(state['model'])} is unavailable: {exc}")
            st.code("python extract_spectrograms.py", language="bash")
            return
        missing = len(explorer.tracks) - len(config["track_ids"])
        st.caption(f"Active space: **{store.label(state['model'])}** · {matrix.shape[1]:,} dimensions · "
                   f"{len(config['track_ids']):,} tracks" + (f" · {missing} without features" if missing else ""))

        mode = st.radio("Query source", ["Library song", "Audio file"], horizontal=True, key=PREFIX + "mode",
                        label_visibility="collapsed")
        try:
            if mode == "Library song":
                with st.form(PREFIX + "library_form", border=False):
                    field, action = st.columns([5, 1], vertical_alignment="bottom")
                    labels = {track_id: label for label, track_id in explorer.song_choices()}
                    song_id = field.selectbox("Choose a library song", list(labels), index=None, format_func=labels.get,
                                              key=PREFIX + "library_song", placeholder="Search by song, artist or track ID")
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
                    for previous in folder.iterdir():
                        previous.unlink()
                    target = folder / f"query{Path(upload.name).suffix.lower()}"
                    target.write_bytes(upload.getvalue())
                    resolved = explorer.audio_query("Audio file", audio_path=str(target))
                    with st.spinner("Computing the uploaded clip's spectrogram…"):
                        set_query(resolved["kind"], resolved["value"])
        except (ValueError, OSError, RuntimeError) as exc:
            st.error(str(exc))
        try:
            render_query_preview(explorer, state, key=PREFIX + "query_preview")
        except (ValueError, OSError, RuntimeError) as exc:
            st.info(f"Query preview unavailable: {exc}")
        query = state["query"]
        if query and query["kind"] == "audio" and Path(query["value"]).is_file():
            with st.expander("Uploaded clip's spectrogram", expanded=True):
                image, valid_s = detail_png(query["value"], transform, "uploaded query")
                st.image(image, caption=f"{valid_s:.1f} s of valid audio analysed", width="stretch")

    # Collection controls follow the shared ordering and traversal functions.
    with st.sidebar:
        st.header("Spectrogram collection")
        old_filter = (state["metadata_filter"], state["tag_group"], state["tag"], state["page_size"])
        state["metadata_filter"] = st.text_input("Filter metadata", value=state["metadata_filter"],
                                                 placeholder="Artist, title or tags", key=PREFIX + "filter")
        groups = [group for group, field in TAG_GROUPS.items()
                  if any(getattr(track, field) for track in explorer.tracks)] or ["Genre"]
        state["tag_group"] = st.selectbox("Tag group", groups, key=PREFIX + "tag_group",
                                          index=groups.index(state["tag_group"]) if state["tag_group"] in groups else 0)
        tags = {value: label for label, value in explorer.tag_choices(state["tag_group"])}
        state["tag"] = st.selectbox("Tag", list(tags), format_func=tags.get, key=f"{PREFIX}tag_{state['tag_group']}",
                                    index=list(tags).index(state["tag"]) if state["tag"] in tags else 0)
        with st.expander("Grid layout", expanded=True):
            orders = ORDERS if state["query"] else [order for order in ORDERS if order != "Similarity"]
            if st.session_state[PREFIX + "order"] not in orders:
                st.session_state[PREFIX + "order"] = "Original"
            state["order"] = st.selectbox("Track ordering", orders, key=PREFIX + "order")
            state["layout"] = st.selectbox("Grid traversal", LAYOUTS, index=LAYOUTS.index(state["layout"]),
                                           key=PREFIX + "layout")
            state["columns"] = st.slider("Columns", 2, 6, int(state["columns"]), key=PREFIX + "columns")
            state["page_size"] = st.select_slider("Tracks per page", options=[8, 16, 32, 64],
                                                  value=state["page_size"], key=PREFIX + "page_size")
            st.button("Shuffle again", on_click=shuffle, width="stretch", key=PREFIX + "shuffle")
        with st.expander("Layout experiments"):
            state["compare"] = st.checkbox("Compare layouts", value=state["compare"], key=PREFIX + "compare")
            state["compare_layout"] = st.selectbox("Second traversal", LAYOUTS, key=PREFIX + "compare_layout",
                                                   index=LAYOUTS.index(state["compare_layout"]))
            state["show_path"] = st.checkbox("Show numbered scan path", value=state["show_path"], key=PREFIX + "path")
            state["seed"] = st.number_input("Random seed", value=None, step=1, key=PREFIX + "seed") or 0
        if old_filter != (state["metadata_filter"], state["tag_group"], state["tag"], state["page_size"]):
            state["page"] = 1
        st.button("Reset spectrogram view", on_click=reset, width="stretch", key=PREFIX + "reset")

    try:
        grid, _, details, _ = explorer.build(state)
        state["page"] = grid.page
        _, matches = explorer.collection(state)
    except (ValueError, OSError, RuntimeError) as exc:
        st.error(str(exc))
        return

    collection, side = st.columns([3, 1], gap="large")
    with collection:
        previous, count, following = st.columns([1, 3, 1], vertical_alignment="center")
        previous.button("← Previous", disabled=grid.page <= 1, on_click=change_page, args=(-1,),
                        width="stretch", key=PREFIX + "previous")
        count.caption(f"{grid.total:,} tracks · {len(grid.cells)} on this page · Page {grid.page} of {grid.pages} · "
                      f"thumbnails: {transforms.LABELS[transform]} (low frequencies at the bottom)")
        following.button("Next →", disabled=grid.page >= grid.pages, on_click=change_page, args=(1,),
                         width="stretch", key=PREFIX + "next")
        comparison = explorer.comparison(state)
        if comparison:
            first, second = st.columns(2)
            with first:
                st.caption(state["layout"])
                render_canvas(grid, explorer, state, PREFIX + "grid_primary", on_select=select_tile)
            with second:
                st.caption(state["compare_layout"])
                render_canvas(comparison, explorer, state, PREFIX + "grid_comparison", on_select=select_tile)
        else:
            render_canvas(grid, explorer, state, PREFIX + "grid_primary", on_select=select_tile)
        if not grid.total:
            st.info("No tracks match these filters.")

        # Enlarged spectrogram of the selected track with real axes.
        selected = explorer.lookup.get(state["selected_id"])
        if selected:
            st.markdown(f"**{selected.label}** · {selected.artist or 'Artist unavailable'}")
            try:
                image, valid_s = detail_png(selected.audio_path, transform, selected.label)
                st.image(image, width="stretch",
                         caption=f"{transforms.LABELS[transform]} · {valid_s:.1f} s valid audio · display colour map only; "
                                 "descriptors use the 128×256 grayscale feature image")
                if st.checkbox("Show STFT, Mel and CQT side by side", key=PREFIX + "all_three"):
                    for column, name in zip(st.columns(3), transforms.TRANSFORMS):
                        column.image(detail_png(selected.audio_path, name, selected.label)[0], width="stretch")
            except (ValueError, OSError, RuntimeError) as exc:
                st.info(f"Spectrogram plot unavailable: {exc}")
        with st.expander("Download this view"):
            csv_column, png_column = st.columns(2)
            csv_column.download_button("Results CSV", collection_csv(explorer, state), "spectrogram_collection.csv",
                                       mime="text/csv", width="stretch", key=PREFIX + "csv")
            png_column.download_button("Grid PNG", grid_png(grid), "spectrogram_page.png", mime="image/png",
                                       width="stretch", key=PREFIX + "png")

    # Scores stay beside the canvas, labelled with their feature space.
    with side, st.container(key=PREFIX + "similarity_panel"):
        st.subheader("Similarity")
        st.caption(f"{store.label(state['model'])} · cosine similarity, higher is closer")
        st.caption("Raw cosine is not a confidence percentage; scales differ between spaces.")
        st.caption("Order uses CSLS (k=10) to demote hub tracks, so a slightly lower cosine "
                   "can rank above a higher one.")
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
            with st.expander("About these scores"):
                baseline = explorer.score_baseline(state["model"])
                if baseline:
                    st.write(f"Different library tracks: median cosine {baseline['median']:.3f}; "
                             f"5th–95th percentile {baseline['p05']:.3f}–{baseline['p95']:.3f}.")
                st.caption("HOG compares oriented edges (onsets, held notes, glides); LBP compares local texture "
                           "in a 4×4 grid of regions. Visual similarity is not proof of musical similarity.")
        else:
            st.caption("Search above to compare spectrograms." if not query else "No matches within these filters.")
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
            with st.expander("Track details"):
                st.json({**details, "active_model": store.label(state["model"])})
        else:
            st.caption("Select a tile to inspect and listen.")
