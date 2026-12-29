"""Jenbina — Friends page."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
from core.ui.friends import render_friends
from core.ui.pixel_theme import inject_pixel_css
from core.ui.shared_init import get_host, require_auth

st.set_page_config(page_title="Jenbina — Friends", page_icon="💌", layout="wide")
inject_pixel_css()

if not require_auth():
    st.stop()

st.title("💌 Friends")
render_friends(get_host().friends)
