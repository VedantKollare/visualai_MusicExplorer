"""Dataset introduction, composition and cached acoustic exploration in one tab."""
import streamlit as st

from music_genome.settings import DATA
from music_genome.analysis.dataset.metrics import inventory
from music_genome.analysis.dataset import ui as dataset_eda


def render(explorer):
    st.subheader('FMA Small')
    st.write('FMA Small is a collection of independent music from the Free Music Archive. '
             'It spans eight broad genres and provides excerpts of up to 30 seconds, '
             'with source titles, artists, albums, genre tags and track-specific licence metadata.')
    source = inventory(DATA / 'inventory.csv')
    if not source.empty:
        st.write(f'The source subset contains {len(source):,} recordings. '
                 f'The prepared library contains {len(explorer.tracks):,} usable recordings after '
                 'licence, decoding and silence checks. The inventory retains the excluded source rows.')
    st.write('CLAP and MERT provide learned audio representations. Handcrafted descriptors measure '
             'musical and acoustic properties. STFT, Mel and CQT describe time-frequency structure. '
             'The same stable track IDs align these representations.')
    st.write('Genre labels are broad categories. Instrument and mood annotations are unavailable in '
             'this catalog. Repeated artist names and track-specific licences are useful context '
             'when interpreting retrieval and evaluation.')
    st.markdown('[FMA source project](https://github.com/mdeff/fma)')
    st.divider()
    dataset_eda.render(explorer)
