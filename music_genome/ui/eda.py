"""Lazy analysis router; each study owns its modules and widget state."""
import streamlit as st
from .about import about_tab


def render(explorer):
    from music_genome.analysis.comparison import ui as comparison_ui
    from music_genome.analysis.handcrafted import ui as handcrafted_ui
    from music_genome.analysis.foundation import ui as foundation_ui
    from music_genome.analysis.stability import ui as stability_ui
    from music_genome.analysis.meta import ui as meta_ui
    if st.session_state.get("analysis_tab") == "Dataset EDA":
        st.session_state.analysis_tab = "Foundation models"
    tabs = st.tabs(["Foundation models", "Handcrafted ablation", "Stability", "Meta-analysis", "Representation comparison"], key="analysis_tab", on_change="rerun")
    for tab, name in zip(tabs, ["foundation", "handcrafted", "stability", "meta", "comparison"]):
        if tab.open:
            with tab:
                descriptions = {
                    'foundation': 'Frozen CLAP/MERT vectors support vector navigation and genre prediction. CLAP also tests audio–text correspondence.',
                    'handcrafted': 'Ablation switches descriptor groups on or off to measure their contribution to same-genre neighbour retrieval.',
                    'stability': 'The same 250 songs receive controlled audio edits. Edited queries search a fixed clean gallery to test identity recovery and useful neighbourhood stability.',
                    'meta': 'Agreement studies compare rankings; fusion studies test whether combining spaces improves genre retrieval. These are separate questions.',
                    'comparison': 'Use the same labelled-song sample to compare local genre retrieval and unsupervised clustering. Clustering scores are chance-adjusted agreement, not accuracy.'}
                about_tab({'foundation':'Foundation models', 'handcrafted':'Handcrafted ablation', 'stability':'Stability', 'meta':'Meta-analysis', 'comparison':'Representation comparison'}[name], descriptions[name])
                if name == "comparison": comparison_ui.render(explorer)
                elif name == "meta": meta_ui.render()
                elif name == "stability": stability_ui.render(explorer)
                elif name == "handcrafted": handcrafted_ui.render(explorer)
                else:
                    clap, mert = st.tabs(["CLAP", "MERT"], key="foundation_analysis_model", on_change="rerun")
                    for model_tab, model_name in ((clap,"CLAP"),(mert,"MERT")):
                        if model_tab.open:
                            with model_tab:
                                foundation_ui.render(explorer, model_name)
