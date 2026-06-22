"""
Minimal isolation test — zero custom CSS, zero custom logic.
Run this alone: streamlit run test_app.py
If the sidebar collapse arrow is STILL missing here, the cause
is NOT our app's code — it's environment/browser/Streamlit version.
"""
import streamlit as st

st.set_page_config(
    page_title="Sidebar Test",
    layout="wide",
    initial_sidebar_state="expanded",
)

with st.sidebar:
    st.write("If you can see this AND collapse/expand it using the arrow")
    st.write("at the top-left, the sidebar mechanism itself works fine.")

st.title("Sidebar isolation test")
st.write("Try collapsing the sidebar using the << arrow, then reopening it.")
