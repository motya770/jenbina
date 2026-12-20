"""Jenbina — Environment & Debug page."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
from core.ui.pixel_theme import inject_pixel_css
from core.ui.admin import is_admin
from core.ui.shared_init import require_auth
from core.ui.simulation import render_mood_indicator
from core.ui.sidebar import (
    render_environment_sidebar,
    render_location_exploration,
    render_dynamic_events,
    render_location_recommendations,
    render_debug_controls,
)

st.set_page_config(page_title="Jenbina — Environment", page_icon="🌍", layout="wide")
inject_pixel_css()

if not require_auth():
    st.stop()

environment_simulator = st.session_state.environment_simulator
memory_manager = st.session_state.memory_manager
# Debug controls show internals and can clear the shared memory: admin only.
debug_mode = st.session_state.get("debug_mode", False) and is_admin()

st.title("🌍 Environment & Debug")

if "person" in st.session_state:
    render_mood_indicator(st.session_state.person)

env_col, loc_col = st.columns(2)
with env_col:
    render_environment_sidebar(environment_simulator)
    render_location_exploration(environment_simulator)
with loc_col:
    render_dynamic_events(environment_simulator)
    render_location_recommendations(environment_simulator)

if debug_mode:
    st.markdown("---")
    render_debug_controls(memory_manager)
