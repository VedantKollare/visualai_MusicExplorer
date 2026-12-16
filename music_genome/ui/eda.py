"""Lazy analysis router; each study owns its modules and widget state."""
import streamlit as st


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
