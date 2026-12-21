"""Login / signup UI for Jenbina (Streamlit) — Google SSO only."""

import logging
import os
import secrets
import tempfile
import threading

import streamlit as st
from streamlit_google_auth import Authenticate
from oauthlib.oauth2.rfc6749.errors import InvalidGrantError

from core.auth.user_db import UserDatabase
from core.interaction.usage_limits import email_allowed

logger = logging.getLogger(__name__)

COOKIE_NAME = "jenbina_auth"
COOKIE_KEY_MIN_LENGTH = 32
LOGOUT_PENDING_KEY = "_jenbina_logout_pending"
NOT_ALLOWED_MESSAGE = (
    "This Jenbina is invite-only, and **{email}** is not on the list of accounts "
    "that may sign in. Sign in with another Google account, or ask the owner to add yours."
)

_process_cookie_key: str | None = None
_process_cookie_key_lock = threading.Lock()


def get_cookie_key() -> str:
    """The key that signs the login cookie.

    ``JENBINA_COOKIE_KEY`` when it is set and at least 32 characters long.
    Otherwise a random key made once for this process (with one warning):
    sign-ins then stop working at the next restart, but nobody can forge a
    cookie from a key published in the repository.
    """
    global _process_cookie_key
    key = os.environ.get("JENBINA_COOKIE_KEY", "")
    if len(key) >= COOKIE_KEY_MIN_LENGTH:
        return key
    with _process_cookie_key_lock:
        if _process_cookie_key is None:
            _process_cookie_key = secrets.token_urlsafe(48)
            logger.warning(
                "JENBINA_COOKIE_KEY is unset or shorter than %d characters: using a random "
                "key for this process. Sign-ins will not survive a restart until "
                "JENBINA_COOKIE_KEY is set.", COOKIE_KEY_MIN_LENGTH,
            )
        return _process_cookie_key


def _get_credentials_path() -> str:
    """Return path to Google credentials file.

    Locally, reads ``.google_credentials.json`` from the project root.
    On Railway (or any host), reads the ``GOOGLE_CREDENTIALS_JSON`` env var
    and writes it to a temp file so the library can load it.
    """
    local_path = ".google_credentials.json"
    if os.path.exists(local_path):
        return local_path

    creds_json = os.environ.get("GOOGLE_CREDENTIALS_JSON")
    if creds_json:
        tmp = os.path.join(tempfile.gettempdir(), "google_credentials.json")
        # The file holds the OAuth client secret: owner-only, even if it already exists.
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(creds_json)
        os.chmod(tmp, 0o600)
        return tmp

    raise FileNotFoundError(
        "No Google credentials found. Set GOOGLE_CREDENTIALS_JSON env var "
        "or provide .google_credentials.json file."
    )


def _get_redirect_uri() -> str:
    """Return the OAuth redirect URI.

    Uses the ``REDIRECT_URI`` env var if set (required in production).
    Defaults to localhost only for local development.

    In production you must:
    1. Set REDIRECT_URI to your app's public URL (e.g. https://your-app.up.railway.app)
       with no trailing slash.
    2. Add that exact URL to Google Cloud Console → APIs & Services → Credentials
       → your OAuth 2.0 Client → Authorized redirect URIs.
    Otherwise you will get InvalidGrantError (invalid_grant) when signing in.
    """
    return os.environ.get("REDIRECT_URI", "http://localhost:8501")


def _get_user_db() -> UserDatabase:
    """Return a shared UserDatabase instance via session state."""
    if "user_db" not in st.session_state:
        st.session_state.user_db = UserDatabase()
    return st.session_state.user_db


def render_auth_page():
    """Show Google sign-in. Returns True once authenticated."""
    if st.session_state.get("authenticated"):
        return True

    st.title("Welcome to Jenbina")
    st.write("Sign in with Google to start chatting.")

    authenticator = Authenticate(
        secret_credentials_path=_get_credentials_path(),
        cookie_name=COOKIE_NAME,
        cookie_key=get_cookie_key(),
        redirect_uri=_get_redirect_uri(),
    )
    if st.session_state.pop(LOGOUT_PENDING_KEY, False):
        # Delete the login cookie in this run, which renders the sign-in
        # button and does not rerun, so the browser receives the deletion.
        # The library also ignores the cookie for the rest of this session.
        authenticator.logout()
    try:
        authenticator.check_authentification()
    except InvalidGrantError:
        redirect_uri = _get_redirect_uri()
        st.error(
            "**Sign-in failed (invalid_grant).** In production, set the **REDIRECT_URI** "
            "environment variable to this app's full URL (e.g. `https://your-app.up.railway.app`) "
            "and add that exact URL under **Authorized redirect URIs** in Google Cloud Console "
            "→ APIs & Services → Credentials → your OAuth 2.0 Client."
        )
        st.code(f"REDIRECT_URI={redirect_uri}", language="text")
        st.stop()

    if st.session_state.get("connected"):
        user_info = st.session_state.get("user_info", {})
        email = user_info.get("email", "")
        name = user_info.get("name", email)
        photo = user_info.get("picture", "")

        if not email_allowed(email):
            # Forget this account in the browser too, so another one can sign in.
            authenticator.logout()
            for key in ("user_info", "oauth_id"):
                st.session_state.pop(key, None)
            st.error(NOT_ALLOWED_MESSAGE.format(email=email or "this account"))
            authenticator.login()
            return False

        user_db = _get_user_db()
        user = user_db.create_or_update_user(
            firebase_uid=f"google:{email}",
            email=email,
            display_name=name,
            photo_url=photo,
            provider="google",
        )
        st.session_state.authenticated = True
        st.session_state.current_user = user
        return True

    authenticator.login()
    return False


def render_user_header(user: dict):
    """Show logged-in user info and a logout button in the sidebar."""
    with st.sidebar:
        col1, col2 = st.columns([3, 1])
        with col1:
            name = user.get("display_name") or user.get("email", "User")
            st.write(f"**{name}**")
        with col2:
            if st.button("Logout"):
                log_out()


def log_out() -> None:
    """Forget this session's sign-in and have the next run delete the cookie.

    Clearing the session alone is not enough: the 30-day cookie would sign the
    visitor straight back in on the rerun.
    """
    st.session_state.clear()
    st.session_state[LOGOUT_PENDING_KEY] = True
    st.rerun()
