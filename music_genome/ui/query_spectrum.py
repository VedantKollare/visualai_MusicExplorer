"""Prepare the query spectrogram for either Spectrogram display."""
import streamlit as st
from music_genome.dataset import file_hash
from music_genome.spectro import store, transforms
from .spectral_lens import payload


@st.cache_data(max_entries=32,show_spinner=False)
def uploaded_image(path, content_hash, transform):
    images,seconds=transforms.feature_images(path,(transform,))
    return images[transform],seconds


def query_image(explorer, query, transform):
    if query['kind']=='example':
        images=store.load_images(transform,explorer.tracks)
        if query['value'] not in images:
            raise ValueError('This query has no cached spectrogram.')
        return images[query['value']]
    if query['kind']=='audio':
        return uploaded_image(query['value'],file_hash(query['value']),transform)
    raise ValueError('Choose an audio query to view its spectrogram.')


def query_spectrum(explorer, query, model):
    if not query or query['kind']=='text' or model not in store.REPRESENTATIONS:
        return None
    transform=store.split(model)[0]
    image,seconds=query_image(explorer,query,transform)
    track_id=query['value'] if query['kind']=='example' else 'upload:'+file_hash(query['value'])
    return payload(image,seconds,transform,track_id)
