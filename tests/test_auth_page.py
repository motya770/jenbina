"""Sign-in: the cookie key, logout and the allowed-accounts list."""

import os
import tempfile
import stat
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.interaction.usage_limits import load_limits
from core.ui import auth_page
from tests.test_greeting_generation import _FakeSessionState

LONG_KEY = "k" * 40


class _Rerun(Exception):
    pass


def _streamlit(**state):
    st = MagicMock()
    st.session_state = _FakeSessionState(**state)
    st.rerun.side_effect = _Rerun
    return st


class TestCookieKey(unittest.TestCase):
    def setUp(self):
        auth_page._process_cookie_key = None

    def tearDown(self):
        auth_page._process_cookie_key = None

    def test_a_long_enough_key_from_the_environment_is_used(self):
        with patch.dict(os.environ, {"JENBINA_COOKIE_KEY": LONG_KEY}):
            self.assertEqual(auth_page.get_cookie_key(), LONG_KEY)

    def test_without_a_usable_key_a_random_process_key_is_used_and_warned_once(self):
        for value in (None, "short-key"):
            with self.subTest(value=value):
                auth_page._process_cookie_key = None
                env = {} if value is None else {"JENBINA_COOKIE_KEY": value}
                with patch.dict(os.environ, env, clear=False):
                    if value is None:
                        os.environ.pop("JENBINA_COOKIE_KEY", None)
                    with self.assertLogs(auth_page.logger, level="WARNING") as logs:
                        first = auth_page.get_cookie_key()
                        second = auth_page.get_cookie_key()
                self.assertEqual(first, second)
                self.assertGreaterEqual(len(first), 32)
                self.assertNotEqual(first, value)
                self.assertEqual(len(logs.records), 1)
                self.assertIn("JENBINA_COOKIE_KEY", logs.output[0])

    def test_no_literal_key_is_left_in_the_code(self):
        with open(auth_page.__file__) as f:
            self.assertNotIn("jenbina_secret_key", f.read())


class TestRenderAuthPage(unittest.TestCase):
    def setUp(self):
        patches = [
            patch.object(auth_page, "_get_credentials_path", return_value="creds.json"),
            patch.object(auth_page, "get_cookie_key", return_value=LONG_KEY),
            patch.object(auth_page, "Authenticate"),
        ]
        self.authenticate = [p.start() for p in patches][-1]
        for p in patches:
            self.addCleanup(p.stop)
        self.authenticator = self.authenticate.return_value

    def test_the_cookie_is_signed_with_the_configured_key(self):
        st = _streamlit()
        with patch.object(auth_page, "st", st):
            self.assertFalse(auth_page.render_auth_page())
        self.assertEqual(self.authenticate.call_args.kwargs["cookie_key"], LONG_KEY)
        self.authenticator.logout.assert_not_called()
        self.authenticator.login.assert_called_once()

    def test_a_pending_logout_deletes_the_cookie_before_checking_it(self):
        order = []
        self.authenticator.logout.side_effect = lambda: order.append("logout")
        self.authenticator.check_authentification.side_effect = lambda: order.append("check")
        st = _streamlit(**{auth_page.LOGOUT_PENDING_KEY: True})
        with patch.object(auth_page, "st", st):
            self.assertFalse(auth_page.render_auth_page())
        self.assertEqual(order, ["logout", "check"])
        self.assertNotIn(auth_page.LOGOUT_PENDING_KEY, st.session_state)

    def test_an_account_not_on_the_allowed_list_cannot_sign_in(self):
        st = _streamlit(connected=True, user_info={"email": "Stranger@Example.com", "name": "S"})
        db = MagicMock()
        limits = load_limits({"JENBINA_ALLOWED_EMAILS": "friend@example.com"})
        with patch.object(auth_page, "st", st), \
                patch.object(auth_page, "_get_user_db", return_value=db), \
                patch("core.interaction.usage_limits.get_limits", return_value=limits):
            self.assertFalse(auth_page.render_auth_page())
        db.create_or_update_user.assert_not_called()
        self.authenticator.logout.assert_called_once()
        self.assertNotIn("authenticated", st.session_state)
        self.assertIn("Stranger@Example.com", st.error.call_args.args[0])

    def test_an_allowed_account_signs_in_whatever_its_case(self):
        st = _streamlit(connected=True, user_info={"email": "Friend@Example.com", "name": "F"})
        db = MagicMock()
        db.create_or_update_user.return_value = {"id": 1, "email": "Friend@Example.com"}
        limits = load_limits({"JENBINA_ALLOWED_EMAILS": " friend@example.com , other@example.com"})
        with patch.object(auth_page, "st", st), \
                patch.object(auth_page, "_get_user_db", return_value=db), \
                patch("core.interaction.usage_limits.get_limits", return_value=limits):
            self.assertTrue(auth_page.render_auth_page())
        self.assertTrue(st.session_state["authenticated"])
        self.authenticator.logout.assert_not_called()


class TestLogOut(unittest.TestCase):
    def test_logout_clears_the_session_and_asks_for_the_cookie_to_be_deleted(self):
        st = _streamlit(authenticated=True, current_user={"id": 1}, connected=True,
                        user_info={"email": "a@b.c"}, person=object())
        with patch.object(auth_page, "st", st), self.assertRaises(_Rerun):
            auth_page.log_out()
        self.assertEqual(dict(st.session_state), {auth_page.LOGOUT_PENDING_KEY: True})


class TestCredentialsTempFile(unittest.TestCase):
    def test_credentials_file_is_owner_only(self):
        from core.ui import auth_page

        with tempfile.TemporaryDirectory() as tmp_dir, tempfile.TemporaryDirectory() as cwd:
            stale = os.path.join(tmp_dir, "google_credentials.json")
            with open(stale, "w") as f:
                f.write("old")
            os.chmod(stale, 0o644)
            old_cwd = os.getcwd()
            os.chdir(cwd)  # no local .google_credentials.json here
            try:
                with patch.dict(os.environ, {"GOOGLE_CREDENTIALS_JSON": '{"web": {}}'}), \
                        patch.object(auth_page.tempfile, "gettempdir", return_value=tmp_dir):
                    path = auth_page._get_credentials_path()
            finally:
                os.chdir(old_cwd)
            self.assertEqual(path, stale)
            self.assertEqual(open(path).read(), '{"web": {}}')
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
