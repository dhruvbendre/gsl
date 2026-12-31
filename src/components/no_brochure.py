import streamlit as st
from src.ui.base_layout import style_base_layout

@st.dialog("Ooops!")
def no_brochure_dialog():
    style_base_layout()
    st.header("brochure is not available yet")