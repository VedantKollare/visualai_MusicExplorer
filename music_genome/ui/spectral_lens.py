"""Interactive display of the canonical spectrogram; never changes retrieval features."""
import base64
import io
from pathlib import Path
import numpy as np
import streamlit as st
from music_genome.spectro.display import colourise
from music_genome.spectro import transforms

ASSETS = Path(__file__).with_name('spectral_lens_assets')


@st.cache_resource
def component():
    return st.components.v2.component('sound_atlas.spectral_lens',
        html='<div class="spectral-lens"></div>', css=(ASSETS/'lens.css').read_text(),
        js=(ASSETS/'lens_core.js').read_text()+(ASSETS/'lens.js').read_text())


def payload(image, valid_s, transform, track_id):
    """Hover values come from the numerical tensor, not the colourized image."""
    buffer = io.BytesIO()
    colourise(image).save(buffer, format='PNG')
    return {
        'image':'data:image/png;base64,'+base64.b64encode(buffer.getvalue()).decode(),
        'values':np.asarray(image).tolist(), 'duration':transforms.DURATION_S,
        'valid':valid_s, 'top_db':transforms.TOP_DB, 'track_id':track_id,
        'transform':transforms.LABELS[transform]}


def render(image, valid_s, transform, track_id, key):
    component()(key=key,height='content',data=payload(image,valid_s,transform,track_id))
    st.caption('Hover for time, frequency band and approximate peak-relative dB. Click to seek the active recording. The cursor follows playback; bands summarize pooled frequencies, not exact frequency bins.')
