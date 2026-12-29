"""Her friendships, for the Friends page and the timeline: how close they are,
in words, and what was said.

A friend's words are untrusted text. They are escaped here and put on one line
of HTML, so Markdown never reads them either.
"""

from __future__ import annotations

import html
from typing import Sequence

import streamlit as st

from core.friends.closeness import closeness_word
from core.friends.store import FriendStore, FriendView, Message
from core.ui.pixel_theme import marker_html

PAGE_SIZE = 30
NOBODY_TEXT = "She has no friends to show yet."
HER_NAME = "Jenbina"


def _one_line(text: str) -> str:
    """Escaped, with every kind of line break as ``<br>``: a blank line would
    end the HTML block and leave the rest to Markdown."""
    return "<br>".join(html.escape(text).splitlines())


def _message_html(message: Message, name: str) -> str:
    by = "her" if message.by == "her" else "friend"
    who = HER_NAME if by == "her" else name
    if message.form == "overheard":
        who += ", overheard"
    when = message.at.strftime("%d %b %H:%M") if message.at else ""
    return (f'<div class="px-line px-line-{by}"><span class="px-line-who">{_one_line(who)}</span>'
            f'<span class="px-line-text">{_one_line(message.text)}</span>'
            f'<span class="px-line-when">{when}</span></div>')


def exchange_html(messages: Sequence[Message], name: str) -> str:
    """The messages between her and the friend ``name`` as one line of HTML."""
    if not messages:
        return ""
    lines = "".join(_message_html(message, name) for message in messages)
    return f'<div class="px-exchange">{lines}</div>'


def _older(key: str, before: int) -> None:
    st.session_state[key] = st.session_state.get(key, []) + [before]


def _newer(key: str) -> None:
    st.session_state[key] = st.session_state.get(key, [])[:-1]


def _render_friend(store: FriendStore, friend: FriendView) -> None:
    st.markdown(
        f'<div class="px-friend"><span class="px-friend-name">{html.escape(friend.name)}</span>'
        f'<span class="px-friend-close">{closeness_word(friend.closeness)}</span></div>',
        unsafe_allow_html=True,
    )
    key = f"friends_pages_{friend.friend_id}"      # where each older page starts
    pages = st.session_state.get(key, [])
    shown = store.messages(friend.friend_id, before=pages[-1] if pages else None, limit=PAGE_SIZE)
    older = bool(shown) and bool(store.messages(friend.friend_id, before=shown[0].id, limit=1))
    if older or pages:
        left, right = st.columns(2)
        if older:
            left.button("Older", key=f"friends_older_{friend.friend_id}",
                        on_click=_older, args=(key, shown[0].id))
        if pages:
            right.button("Newer", key=f"friends_newer_{friend.friend_id}",
                         on_click=_newer, args=(key,))
    if shown:
        st.markdown(exchange_html(shown, friend.name), unsafe_allow_html=True)


def render_friends(store: FriendStore) -> None:
    """Every friend with how close they are and the whole exchange, a page of
    messages at a time."""
    friends = store.friends()
    if not friends:
        st.markdown(marker_html(NOBODY_TEXT), unsafe_allow_html=True)
        return
    for friend in friends:
        _render_friend(store, friend)
