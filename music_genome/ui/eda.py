"""Question-led studies, with comparison questions on one scrollable page."""
import streamlit as st


def render(explorer):
    from music_genome.analysis.comparison import ui as comparison
    from music_genome.analysis.handcrafted import ui as handcrafted
    from music_genome.analysis.foundation import ui as foundation
    from music_genome.analysis.stability import ui as stability
    from music_genome.analysis.meta import ui as meta
    labels = ['Which representations work best?', 'Does text match the audio?', 'What survives audio edits?', 'Do representations complement each other?']
    previous = st.session_state.get('analysis_tab')
    if previous not in labels:
        old_views = {'Compare representations':0, 'Language correspondence':1, 'Stability under edits':2, 'Agreement and fusion':3, 'Stability':2, 'Meta-analysis':3}
        st.session_state.analysis_tab = labels[old_views.get(previous,0)]
    tabs = st.tabs(labels, key='analysis_tab', on_change='rerun')
    for tab, label in zip(tabs, labels):
        if not tab.open:
            continue
        with tab:
            if label == labels[0]:
                # Keep all three questions visible; each study keeps its own methods drawer.
                with st.container(key='analysis_grouping_question'):
                    comparison.render(explorer)
                st.divider()
                with st.container(key='analysis_prediction_question'):
                    foundation.render(explorer, study='prediction')
                st.divider()
                with st.container(key='analysis_descriptors_question'):
                    handcrafted.render(explorer)
            elif label == labels[1]:
                foundation.render(explorer, 'CLAP', study='language')
            elif label == labels[2]:
                stability.render(explorer)
            else:
                meta.render()
