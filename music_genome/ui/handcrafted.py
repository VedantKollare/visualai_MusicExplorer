"""Aryan (Aryan): handcrafted-descriptor querying view.

Owns its own state ("hc_" prefix) and calls only music_genome.handcrafted plus the shared, unmodified
helpers: filter_tracks/ordered_ids (via handcrafted.collection), render_grid, render_canvas,
render_query_preview, Explorer.song_choices/audio_query/tag_choices and grid_png.
"""
from music_genome.ui.help import section
import math
import tempfile
import uuid
from pathlib import Path

import numpy as np
import streamlit as st
from .about import about_tab

from music_genome import handcrafted as hc
from music_genome.exports import grid_png
from music_genome.grid import render_grid, relayout_grid
from music_genome.tile_player import render_canvas, render_query_preview
from .song_picker import pick_song
from .query_reference import query_reference
from .workspace import collection_controls, query_panel, result_columns, explorer_columns
from .handcrafted_representation import explanation, render_fingerprint
from .handcrafted_visuals import contribution_chart

GROUP_HELP = {"rhythm": "tempo, onsets, tempogram", "harmony": "chroma, tonnetz", "timbre": "MFCCs, spectral shape",
              "dynamics": "RMS level", "texture": "spectral contrast, zero crossings", "repetition": "chroma lag similarity"}
GROUP_EXPLANATION = {
    "rhythm": "Match estimated tempo and the frequency/strength of note attacks.",
    "harmony": "Match pitch-class energy and tonal balance; these are not chord labels.",
    "timbre": "Match tone colour and spectral brightness, such as dark versus bright sound.",
    "dynamics": "Match recording level and its variation; RMS is not calibrated loudness.",
    "texture": "Match spectral contrast and zero crossings, which describe noisiness and spectral texture.",
    "repetition": "Match short repeating pitch patterns within the excerpt.",
}
DEFAULTS = {"order": "Original", "layout": "Raster", "seed": 42, "columns": 4, "page": 1, "page_size": 16, "k": 8,
            "metadata_filter": "", "tag_group": "Genre", "tag": "", "selected_id": None, "query": None,
            "weights": {g: 1.0 for g in hc.GROUPS}, "attribute_ranges": {},
            "compare": False, "compare_layout": "Hilbert"}


def render(explorer, dataset_status):
    """Aryan entry point."""
    about_tab('Handcrafted', 'Compare 115 measured descriptors in six groups. Weights change calibrated group distances; raw attribute ranges restrict candidates before ranking.')
    st.subheader("Handcrafted representations")
    try:
        if st.session_state.get("hc_store_for") is not explorer:
            st.session_state.hc_store, st.session_state.hc_store_for = hc.HandcraftedStore(explorer.tracks), explorer
        store = st.session_state.hc_store
    except ValueError as exc:
        st.info(f"{exc}\n\nThen restart the app.")
        return
    explanation()
    state = {**DEFAULTS, **st.session_state.get("hc_view", {})}
    st.session_state.hc_view = state
    st.session_state.setdefault("hc_order", state["order"])
    if store.spec["failed_tracks"]:
        st.info(f"{store.spec['failed_tracks']} catalog songs have no handcrafted features; extraction reasons are recorded locally.")

    def set_query(kind, value):
        """Run the weighted search now so errors surface at the input, then switch to similarity order."""
        view = st.session_state.hc_view
        query = {"kind": kind, "value": value}
        store.cached_search(query, view["weights"])
        view.update(query=query, order="Similarity", page=1)
        if kind == "example":
            view["selected_id"] = value
            if "_hc_uploads" in st.session_state:
                st.session_state.pop("_hc_uploads").cleanup()
        st.session_state.hc_order = "Similarity"

    def select_tile(track_id):
        st.session_state.hc_view["selected_id"] = track_id

    def reset_controls():
        """Reset this prong's query and widgets together, retaining its feature store."""
        folder = st.session_state.pop("_hc_uploads", None)
        if folder:
            folder.cleanup()
        for key in list(st.session_state):
            if key.startswith("hc_") and key not in ("hc_store", "hc_store_for"):
                del st.session_state[key]
        st.session_state._playback_epoch = uuid.uuid4().hex

    # Query inputs above the grid: library song or uploaded audio.
    controls, stage = explorer_columns("hc_")
    with controls, query_panel("hc_search_bar"):
        st.markdown("#### Find music")
        from music_genome.settings import AUDIO_ENABLED
        mode = st.radio("Search method", ["Library song", "Audio file"] if AUDIO_ENABLED else ["Library song"], horizontal=True, key="hc_mode",
                        label_visibility="collapsed")
        try:
            if mode == "Library song":
                with st.form("hc_library", border=False):
                    field, action = st.container(), st.container()
                    song_id = pick_song(explorer,"Choose a library song","hc_song",container=field,in_form=True)
                    if action.form_submit_button("Find similar", type="primary", width="stretch"):
                        resolved = explorer.audio_query("Library song", song_id=song_id)
                        set_query(resolved["kind"], resolved["value"])
            else:
                with st.form("hc_audio", border=False):
                    upload = st.file_uploader("Upload an audio clip (first 30 s analysed)",
                                              type=["wav", "mp3", "flac", "ogg"], key="hc_upload")
                    if st.form_submit_button("Find similar", type="primary"):
                        if upload is None or upload.size > 50 * 1024**2:
                            raise ValueError("Choose an audio file under 50 MB.")
                        if "_hc_uploads" not in st.session_state:
                            st.session_state._hc_uploads = tempfile.TemporaryDirectory(prefix="hc-query-")
                        folder = Path(st.session_state._hc_uploads.name)
                        with tempfile.NamedTemporaryFile(dir=folder, suffix=Path(upload.name).suffix, delete=False) as target:
                            target.write(upload.getvalue())
                        try:
                            with st.spinner("Measuring the uploaded audio…"):
                                set_query("audio", target.name)
                        except (ValueError, OSError, RuntimeError):
                            Path(target.name).unlink(missing_ok=True)
                            raise
                        for old in folder.iterdir():
                            if str(old) != target.name:
                                old.unlink()
        except (ValueError, OSError, RuntimeError) as exc:
            st.error(str(exc))
        try:
            with stage:
                if state["query"]:
                    values, raw, _ = store.query_vector(state["query"]["kind"], state["query"]["value"])
                    missing = ~np.isfinite(raw)
                    query = state["query"]
                    label = explorer.lookup[query["value"]].label if query["kind"] == "example" else "Uploaded query audio"
                    with query_reference(explorer, state, "hc_query"):
                        render_fingerprint("Query fingerprint", label, values, raw, missing, "hc_query_fingerprint", embedded=True)
                else:
                    render_query_preview(explorer, state, key="hc_query_preview")
        except (ValueError, OSError, RuntimeError) as exc:
            st.info(f"Query preview unavailable: {exc}")

    with controls:
        collection_controls(explorer, state, "hc_", reset_controls, "Reset query and filters", matches=True)
        weights_panel, ranges_panel = st.container(), st.container()
        with weights_panel, section("Matching weights", expanded=False, help='The query distance is the weighted mean of six calibrated group RMS distances. Weights are nonnegative and normalized to sum to one.'):
            with st.form("hc_weights_form"):
                proposed = {g: st.slider(f"{g.title()} — {GROUP_HELP[g]}", 0.0, 3.0, float(state["weights"][g]), 0.25,
                                         key=f"hc_w_{g}", help=GROUP_EXPLANATION[g]) for g in hc.GROUPS}
                if st.form_submit_button("Apply weights", width="stretch"):
                    if sum(proposed.values()) <= 0:
                        st.error("At least one weight must be above zero.")
                    else:
                        state["weights"] = proposed
            total = sum(state["weights"].values())
            st.caption("Effective: " + ", ".join(f"{g} {w / total:.0%}" for g, w in state["weights"].items()))
        with ranges_panel:
            with section("Attribute ranges (raw values)", expanded=bool(state["attribute_ranges"]), help='Restrict tracks using original measured attributes before ranking. Missing estimates fail the relevant range filter.'):
                ranges = {}
                for label, name in hc.ATTRIBUTES.items():
                    column = store.raw[:, hc.FEATURE_NAMES.index(name)]
                    valid = column[~(column != column)]
                    low, high = float(valid.min()), float(valid.max())
                    if st.checkbox(label, value=label in state["attribute_ranges"], key=f"hc_use_{name}") and high > low:
                        current = state["attribute_ranges"].get(label, (low, high))
                        ranges[label] = st.slider(f"{label} range", low, high, tuple(map(float, current)), key=f"hc_r_{name}")
                if ranges != state["attribute_ranges"]:
                    state["attribute_ranges"], state["page"] = ranges, 1

    # One ordering + one shared renderer for every layout.
    try:
        ids, matches, parts = hc.collection(explorer.tracks, store, state)
        pages = max(1, math.ceil(len(ids) / state["page_size"]))
        state["page"] = max(1, min(int(state["page"]), pages))
        grid = render_grid(explorer.tracks, ids, int(state["columns"]), state["layout"], state["page"],
                           page_size=int(state["page_size"]), selected_id=state["selected_id"], matches=matches,
                           show_scores=False, tile_controls=True, render_scale=3, show_path=state.get("show_path", False))
    except (ValueError, OSError, RuntimeError) as exc:
        st.error(str(exc))
        return

    def change_page(step):
        view = st.session_state.hc_view
        view["page"] = max(1, min(int(view["page"]) + step, pages))

    canvas_options = dict(matches=matches, control_prefix="hc_", state_key="hc_view",
                          on_query=lambda track_id: set_query("example", track_id))
    with stage:
        collection, side = result_columns("hc_")
    with collection:
        previous, count, following = st.columns([1, 3, 1], vertical_alignment="center")
        previous.button("← Previous", disabled=grid.page <= 1, on_click=change_page, args=(-1,), key="hc_prev", width="stretch")
        count.caption(f"{grid.total:,} tracks · page {grid.page} of {grid.pages}")
        following.button("Next →", disabled=grid.page >= grid.pages, on_click=change_page, args=(1,), key="hc_next", width="stretch")
        if state["compare"]:
            comparison = relayout_grid(grid, state["columns"], state["compare_layout"], state.get("show_path", False))
            first, second = st.columns(2)
            with first:
                st.caption(state["layout"])
                render_canvas(grid, explorer, state, "hc_grid", on_select=select_tile, **canvas_options)
            with second:
                st.caption(state["compare_layout"])
                render_canvas(comparison, explorer, state, "hc_grid_comparison", on_select=select_tile,
                              fullscreen_slot="comparison", **canvas_options)
        else:
            render_canvas(grid, explorer, state, "hc_grid", on_select=select_tile, **canvas_options)
        if not grid.total:
            st.info("No tracks match these filters or ranges.")
        selected = state["selected_id"]
        if selected in store.row:
            _, raw, missing = store.fingerprint(selected)
            render_fingerprint("Selected song fingerprint", explorer.lookup[selected].label,
                               store.z[store.row[selected]], raw, missing, "hc_selected_fingerprint")
        with section("Download this view", help='CSV exports track metadata and available retrieval scores. PNG exports the currently rendered grid with the same cell ordering.'):
            a, b = st.columns(2)
            a.download_button("Results CSV", hc.results_csv(explorer.lookup, ids, matches, state),
                              "handcrafted_results.csv", mime="text/csv", key="hc_csv")
            b.download_button("Grid PNG", grid_png(grid), "handcrafted_page.png", mime="image/png", key="hc_png")

    with side:
        st.subheader("Similarity")
        st.caption("Weighted distance ↓", help="Lower = more similar. These are not probabilities.")
        if matches:
            st.dataframe([{"Song": explorer.lookup[i].label, "Distance": d} for i, d in matches], hide_index=True,
                         height=min(350, 36 * (len(matches) + 1)),
                         column_config={"Distance": st.column_config.NumberColumn(format="%.3f")})
        st.divider()
        if selected in explorer.lookup:
            track = explorer.lookup[selected]
            st.markdown(f"**{track.label}**")
            st.caption(f"{track.artist or 'Artist unavailable'} · {', '.join(track.genre_tags or ()) or 'no genre'}")
            # Callback runs before widgets are drawn, so it may change the hc_order dropdown's value.
            st.button("Find similar to this", key="hc_find_selected", width="stretch",
                      on_click=set_query, args=("example", selected))
            if selected in parts:
                st.caption("Distance by group", help="Weighted contributions sum to the total distance. A larger bar identifies a group in which this result differs more from the query.")
                st.altair_chart(contribution_chart(parts[selected]), width="stretch")
                with section("Numeric contributions", help='Exact additive terms in the weighted group distance.'):
                    st.dataframe([{"Group": g, "Contribution": parts[selected][g]} for g in hc.GROUPS], hide_index=True,
                                 column_config={"Contribution": st.column_config.NumberColumn(format="%.3f")})
            if selected in store.row:
                _, raw, missing = store.fingerprint(selected)
                with section("Measured values", help='Inspect the raw descriptor values and units before imputation and frozen reference scaling.'):
                    shown = [n for n in hc.FEATURE_NAMES if not any(s in n for s in ("mfcc", "chroma", "tonnetz", "contrast", "tempogram"))]
                    st.dataframe([{"Descriptor": n, "Value": None if missing[hc.FEATURE_NAMES.index(n)] else
                                   float(raw[hc.FEATURE_NAMES.index(n)]), "Unit": hc.unit_of(n)} for n in shown], hide_index=True)
        else:
            st.caption("Select a tile to inspect its feature fingerprint, measurements and metadata.")
