"""Readable, explicitly labelled conclusions, distinct from scope and methods."""
import html
import streamlit as st


def takeaway(text):
    st.markdown('<div class="analysis-takeaway"><strong>Takeaway</strong><p>'+html.escape(str(text))+'</p></div>', unsafe_allow_html=True)
