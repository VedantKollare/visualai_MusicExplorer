"""Direct access to vector routes and text steering, outside evaluation studies."""
import streamlit as st
from music_genome.analysis.foundation.ui import model_result
from music_genome.analysis.foundation.lab_ui import listening


def render(explorer):
    st.caption('Navigate between library songs in embedding space, compare a random route, or steer CLAP retrieval with a text contrast.')
    name = st.selectbox('Representation', ['CLAP', 'MERT'], key='navigation_model', help='CLAP also supports text directions. Both models retrieve existing library recordings.')
    result = model_result(explorer, name)
    if result is not None:
        listening(explorer, name, result)
