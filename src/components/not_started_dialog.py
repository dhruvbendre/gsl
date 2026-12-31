import streamlit as st
from src.ui.base_layout import style_base_layout

@st.dialog("Ooops!")
def not_dialog():
    style_base_layout()
    st.header("registrations have not started yet")