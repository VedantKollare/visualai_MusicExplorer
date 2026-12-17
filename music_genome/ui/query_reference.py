"""One compact surface for query representation, playback and source metadata."""
from contextlib import contextmanager
import streamlit as st
from music_genome.tile_player import render_query_preview
from .help import section
from music_genome.canvas_controls import similarity_description


@contextmanager
def query_reference(explorer, state, key, has_visual=True):
    with section('Query reference', expanded=True, help='The representation, playback and metadata all refer to the active query, independently of the selected result.'):
        visual, details = st.columns([1.15, 1], gap='medium') if has_visual else (st.container(), st.container())
        with details:
            render_query_preview(explorer, state, key=key+'_player', compact=True)
            method=similarity_description(state)
            st.caption(method['label'],help=method['help'])
            query = state['query']
            if query['kind'] == 'example':
                track = explorer.lookup[query['value']]
                st.markdown('**' + track.label + '**')
                st.caption(f"{track.artist or 'Unknown artist'} · {track.album or 'Unknown album'}")
                st.caption('Genres: ' + ', '.join(track.genre_tags or ('Unknown',)))
                st.caption(f'{track.excerpt_duration_s:.1f} s excerpt · {track.track_id}')
                with st.expander('Licence'):
                    st.write(track.licence)
            elif query['kind'] == 'audio':
                st.caption('Uploaded audio · first up to 30 seconds · library preprocessing')
            else:
                st.write(query['value'])
        with visual:
            yield
