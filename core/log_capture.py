"""Capture stdout/stderr to session state while preserving console output."""
import sys
import io
from collections import deque
from datetime import datetime

# How many lines the process keeps; older ones are dropped.
MAX_LOG_ENTRIES = 2000

# Module-level buffer shared across all sessions in this process (the Console
# page is admin-only). StreamCapture always writes here; install_capture()
# copies it into session state.
_global_logs: deque = deque(maxlen=MAX_LOG_ENTRIES)


class StreamCapture(io.TextIOBase):
    """Tee-style stream wrapper that captures output and forwards to original stream."""

    def __init__(self, original_stream, stream_name: str = "stdout"):
        super().__init__()
        self._original = original_stream
        self._stream_name = stream_name

    def write(self, text):
        if text and text.strip():
            _global_logs.append({
                "timestamp": datetime.now().strftime("%H:%M:%S.%f")[:-3],
                "stream": self._stream_name,
                "message": text.rstrip("\n"),
            })
        return self._original.write(text)

    def flush(self):
        self._original.flush()

    def fileno(self):
        return self._original.fileno()

    def isatty(self):
        return self._original.isatty()


# Only wrap streams once per process
if not isinstance(sys.stdout, StreamCapture):
    sys.stdout = StreamCapture(sys.stdout, "stdout")
if not isinstance(sys.stderr, StreamCapture):
    sys.stderr = StreamCapture(sys.stderr, "stderr")


def install_capture():
    """Copy the global log buffer into session state. Call on every page load."""
    import streamlit as st
    # A list snapshot: other threads keep appending to the deque while the
    # Console page iterates over it.
    st.session_state.console_logs = snapshot()


def snapshot() -> list:
    """The captured lines, oldest first, as a list."""
    for _ in range(3):
        try:
            return list(_global_logs)
        except RuntimeError:  # appended to while being copied
            continue
    return []
