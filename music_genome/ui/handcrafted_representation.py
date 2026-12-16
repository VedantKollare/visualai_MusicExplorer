"""Explain the handcrafted vector and render its query/result fingerprints."""
from contextlib import nullcontext
import streamlit as st
from music_genome import handcrafted as hc
from .help import section
from .handcrafted_visuals import fingerprint_chart, fingerprint_rows

GROUPS = {
    'rhythm': ('Rhythm', 'Tempo, onset rate/strength and tempogram summaries.'),
    'harmony': ('Harmony', 'Pitch-class energy (chroma) and tonal centroids (Tonnetz), summarized over time.'),
    'timbre': ('Timbre', 'MFCC means/spreads and spectral centroid, bandwidth and rolloff.'),
    'dynamics': ('Dynamics', 'Mean/spread of frame RMS and its 5th–95th percentile dB range.'),
    'texture': ('Texture', 'Spectral contrast by frequency band and zero-crossing rate.'),
    'repetition': ('Local repetition', 'Mean/max chroma-block cosine over short time lags.'),
}


def explanation():
    """Keep the full representation and distance recipe available without crowding search."""
    with section('How the handcrafted representation works', help='Understand the measured features, frozen preprocessing and weighted distance used by this explorer.'):
        st.markdown('**115 measurements → six musical feature groups → one weighted distance**')
        st.write('These descriptors measure the audio excerpt directly. They do not predict genre, instruments or mood.')
        counts = hc.group_indices()
        for column, (title, text) in zip(st.columns(3), [
            ('1 · Measure', 'Decode up to 30 seconds at 22,050 Hz, mono. Summarize time-varying descriptors into a fixed vector.'),
            ('2 · Scale', 'Fill missing values with reference medians, apply log1p to selected skewed features, then use frozen reference means and standard deviations.'),
            ('3 · Compare', 'Measure RMS difference within each group, calibrate by typical reference-pair distance, then average with your normalized weights.')]):
            with column.container(border=True):
                st.markdown('**' + title + '**')
                st.caption(text)
        st.dataframe([{'Group': label, 'Dimensions': len(counts[name]), 'What it measures': text}
                      for name, (label, text) in GROUPS.items()], hide_index=True, width='stretch')
        st.latex(r'd(q,x)=\sum_g \frac{w_g}{\sum_h w_h}\,\frac{\sqrt{\operatorname{mean}_{j\in g}(z_{qj}-z_{xj})^2}}{s_g}')
        st.caption('z is a frozen, standardized feature vector. s_g is the median nonzero RMS distance of sampled reference pairs for that group. Lower distance means closer measurements. Averaging within each group prevents its dimension count from setting its importance.')
        st.write('**Matching weights** change which groups matter. **Attribute ranges** filter candidates using raw units before ranking. At least one weight must be positive. Library queries and uploads reuse the same preprocessing and calibration.')
        st.write('**Reading the fingerprint:** each band is one group; each cell is one descriptor. Blue is below the transformed corpus mean, coral above it; grey is median-imputed. Hover for the raw units and actual standardized value. Only colour is clipped to ±3; retrieval uses the complete values. Horizontal positions are local to each group, not a common measurement axis.')


def render_fingerprint(heading, label, values, raw, missing, key, embedded=False):
    """Use the same interactive scale and source values for queries and selected results."""
    with (nullcontext() if embedded else section('Query representation' if heading == 'Query fingerprint' else heading,
                 expanded=heading == 'Query fingerprint',
                 help='Each cell is one handcrafted descriptor. Query and selected result use the same frozen corpus scale. Hover shows raw measurements, standardized values and imputation status.')), st.container(key=key):
        st.markdown('**' + heading + '**')
        st.caption(label)
        st.altair_chart(fingerprint_chart(fingerprint_rows(values, raw, missing)), width='stretch')
        st.caption('Hover a cell to inspect it · blue: below reference mean · coral: above · grey: imputed. Values are clipped only for colour.')
