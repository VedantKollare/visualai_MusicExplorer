"""Read already-extracted audio descriptors through the shared cache contract."""
import pandas as pd
import streamlit as st

from music_genome.settings import CACHE

# Labels include the units used by the existing handcrafted extractor.
FEATURES = {
    'Tempo (BPM)': ('rhythm.tempo_bpm', 'Beat-rate estimate from onset autocorrelation; half/double-tempo errors are possible.'),
    'Onset rate (events/s)': ('rhythm.onset_rate', 'Detected onset events divided by excerpt duration. This measures event density, not beats per minute.'),
    'Brightness (Hz)': ('timbre.centroid_hz_mean', 'Mean magnitude-weighted spectral centroid. Higher values indicate more high-frequency energy.'),
    'RMS amplitude': ('dynamics.rms_mean', 'Mean frame RMS of the stored waveform. This is recording-level amplitude, not calibrated perceptual loudness.'),
    'Dynamic range (dB)': ('dynamics.rms_db_range_p05_p95', '95th minus 5th percentile of frame RMS in decibels. It describes within-excerpt amplitude variation, not mastering quality.'),
    'Local repetition (cosine)': ('repetition.lag_profile_mean', 'Mean lag-profile cosine between short chroma summaries over the extractor’s local lag range. This is a local harmonic repetition measure, not a full-song structure score.'),
}


def cache_signature():
    """Refresh the small summary if any part of the descriptor cache changes."""
    root = CACHE / 'handcrafted_v1'
    files = ['spec.json', 'track_ids.json', 'feature_names.json', 'features_raw.npy',
             'features.npy', 'missing_mask.npy', 'preprocessing.json']
    return tuple((name, (root / name).stat().st_mtime_ns) for name in files)


@st.cache_data(show_spinner=False)
def load(tracks, signature):
    """Validate with the existing loader and return raw values aligned by stable track ID."""
    from music_genome.handcrafted import HandcraftedStore, FEATURE_NAMES
    store = HandcraftedStore(tracks)
    values = {'Track ID': store.ids}
    values.update({label: store.raw[:, FEATURE_NAMES.index(column)] for label, (column, _) in FEATURES.items()})
    return pd.DataFrame(values)
