"""Short, keyboard-accessible introductions for the active tab."""
import streamlit as st


def about_tab(name, text):
    with st.popover('About ' + name, icon=':material/info:'):
        st.write(text)
