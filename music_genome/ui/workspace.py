"""Shared explorer panels for every representation."""
from music_genome.ui.help import section
from contextlib import contextmanager

import streamlit as st

from ..settings import LAYOUTS, ORDERS, TAG_GROUPS


@contextmanager
def query_panel(key):
    """Hide query inputs and previews together without changing the query."""
    with st.container(key=key), section("Search & query", expanded=True, help='Library queries reuse stored vectors and exclude the query recording. Uploaded audio uses the same frozen preprocessing. CLAP also supports text queries in its aligned text space.'):
        yield


def collection_controls(explorer, state, prefix, reset, reset_label, shuffle=None, matches=False):
    """Edit collection, placement and experiments through one shared set of panels."""
    before = tuple(state[field] for field in ("metadata_filter", "tag_group", "tag", "page_size"))
    # Stack controls in the shared side rail.
    with st.container(key=prefix + "browse_controls"):
        with section("Grid layout", expanded=False, help='Ordering chooses the track sequence. Traversal maps that same sequence to grid cells. Changing traversal preserves retrieval scores.'):
            order, traversal, columns, size, action = [st.container() for _ in range(5)]
            orders = ORDERS if state["query"] else [value for value in ORDERS if value != "Similarity"]
            if st.session_state.get(prefix + "order", state["order"]) not in orders:
                st.session_state[prefix + "order"] = "Original"
            state["order"] = order.selectbox("Track ordering", orders, key=prefix + "order", help='Original follows the manifest; Random shuffles; Similarity follows query ranking.')
            state["layout"] = traversal.selectbox("Grid traversal", LAYOUTS, index=LAYOUTS.index(state["layout"]), key=prefix + "layout", help='Map the same ordered songs to a different cell-visit path.')
            state["columns"] = columns.slider("Columns", 2, 8, int(state["columns"]), key=prefix + "columns")
            default = int(state["k"] if state["query"] else state["page_size"])
            count = size.selectbox("Songs shown", [8, 16, 32, 64], index=[8,16,32,64].index(default), key=prefix + "shown", help='When querying, retrieve this many neighbours. When browsing, show this many songs per page. One control governs both.')
            state["page_size"] = state["k"] = count
            if shuffle:
                action.button("Shuffle again", on_click=shuffle, key=prefix + "shuffle", width="stretch")
        filters, experiments = st.container(), st.container()
        with filters, section("Collection", expanded=False, help='Match title, artist or supplied metadata tags before paging the ranked collection. Filters restrict eligible results without changing the representation.'):
            state["metadata_filter"] = st.text_input("Filter metadata", value=state["metadata_filter"],
                placeholder="Artist, title or tags", key=prefix + "filter")
            groups = [group for group, field in TAG_GROUPS.items()
                      if any(getattr(track, field) for track in explorer.tracks)] or ["Genre"]
            state["tag_group"] = st.selectbox("Tag group", groups, key=prefix + "tag_group",
                index=groups.index(state["tag_group"]) if state["tag_group"] in groups else 0, help='Choose a supplied metadata vocabulary. Only groups with available tags are offered; unknown instrument and mood annotations are omitted.')
            tags = {value: label for label, value in explorer.tag_choices(state["tag_group"])}
            state["tag"] = st.selectbox("Tag", list(tags), format_func=tags.get,
                key=prefix + "tag_" + state["tag_group"], index=list(tags).index(state["tag"]) if state["tag"] in tags else 0, help='Restrict the collection to songs containing this source tag. This filter uses supplied annotations rather than embedding predictions.')
            st.button(reset_label, on_click=reset, key=prefix + "reset", width="stretch")
        with experiments, section("Layout experiments", expanded=False, help='Compare two traversals of the same ordered tracks. The optional scan path labels cell-visit order; the seed controls reproducible shuffling.'):
            if "compare" in state:
                state["compare"] = st.checkbox("Compare layouts", value=state["compare"], key=prefix + "compare")
                state["compare_layout"] = st.selectbox("Second traversal", LAYOUTS,
                    index=LAYOUTS.index(state["compare_layout"]), key=prefix + "compare_layout", help='Render the same filtered sequence, page and scores through a second cell-visit path for layout comparison.')
            state["show_path"] = st.checkbox("Show numbered scan path", value=state.get("show_path", False), key=prefix + "path")
            st.session_state.setdefault(prefix + "seed", int(state["seed"]))
            state["seed"] = st.session_state[prefix + "seed"]
    if before != tuple(state[field] for field in ("metadata_filter", "tag_group", "tag", "page_size")):
        state["page"] = 1


def result_columns(prefix):
    """Keep the canvas and its inspection panel visually connected in every explorer."""
    collection=st.container(key=prefix+'results_panel')
    state_key={'sp_':'spectro_view','hc_':'hc_view','ui_':'view'}[prefix]
    with st.expander('Selected song and similarity',expanded=bool(st.session_state.get(state_key,{}).get('selected_id'))):
        side=st.container(key=prefix+'inspector_panel')
    return collection,side


def explorer_columns(prefix):
    """A dedicated control rail leaves most horizontal space for the ordered collection."""
    controls, stage = st.columns([1.3, 3.2], gap='medium')
    rail=controls.container(key=prefix+'control_rail')
    with rail:
        st.markdown('### Representation')
        st.selectbox('Representation',['Spectrogram','Handcrafted','Foundation models'],key='representation_tab',
            label_visibility='collapsed',help='Choose the representation used for querying and browsing. Each view retains its controls and query settings.')
        st.session_state._representation_picker_rendered=True
    return rail,stage.container(key=prefix+'stage')
