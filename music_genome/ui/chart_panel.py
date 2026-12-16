"""Keep each graph, scope and definitions together in one surface."""
from contextlib import contextmanager
import streamlit as st
from .help import METRICS, metric_help


@contextmanager
def chart_panel(title, scope, purpose, metrics=(), methods=()):
    """Show a compact chart header, optional method popover and metric hover notes."""
    with st.container(border=True):
        heading, notes = st.columns([5, 1], vertical_alignment='center')
        heading.markdown('#### ' + title, help=purpose)
        if methods:
            with notes.popover('Methods', icon=':material/info:', width='stretch'):
                st.markdown('**Purpose**')
                st.write(purpose)
                for name in methods:
                    st.markdown('**' + name + '**')
                    st.write(METRICS[name])
        st.caption(scope)
        yield
        if metrics:
            metric_help(*metrics)
