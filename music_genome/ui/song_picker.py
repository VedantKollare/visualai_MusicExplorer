"""Shared song search and random selection for every library input."""
import random
import streamlit as st


def pick_song(explorer, label, key, ids=None, index=None, container=None, multiple=False, default=None, in_form=False):
    """Keep IDs stable and constrain random choices to the same eligible options."""
    widget = container if container is not None else st
    options = list(ids if ids is not None else explorer.ids)
    labels = {i: f'{explorer.lookup[i].label} — {explorer.lookup[i].artist or "Artist unavailable"}' + ("" if multiple else f" [{i}]") for i in options}
    def choose_random():
        if options:
            count = min(4, max(2, len(st.session_state.get(key, []))), len(options)) if multiple else 1
            chosen = random.sample(options, count)
            st.session_state[key] = chosen if multiple else chosen[0]
    # Keep a readable action width even inside the narrow explorer rail.
    row = widget.container(horizontal=True, wrap=False, vertical_alignment='bottom')
    field, action = row.container(), row.container(width=82)
    kwargs = dict(label=label, options=options, format_func=labels.get, key=key, filter_mode='contains',
                  placeholder='Type a song name, artist or track ID…',
                  help='Search by title or artist, or choose Random. Multiple waypoints: select 2–4 songs in the order you want to visit them.' if multiple else 'Search by title, artist or ID. Random chooses one eligible library song; submit the query to search with it.')
    value = field.multiselect(**kwargs, default=default, max_selections=4) if multiple else field.selectbox(**kwargs, index=index)
    button = action.form_submit_button if in_form else action.button
    button('Random', key=key+'_random', on_click=choose_random, disabled=not options,
           help='Random: choose fresh eligible songs for this input.', width='stretch')
    if multiple:
        widget.caption('Choose 2–4 songs. You can add more than two waypoints; selection order defines the route.')
    return value
