"""Private content stays out of the shared console log, and the pages and
controls that reveal or wipe shared state are for the admin only."""

import ast
import glob
import io
import os
import sqlite3
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.environment.minecraft.conversation import Voice
from core.insights.insight_system import InsightSystem
from core.memory.conversation_memory import ChromaMemoryManager
from core.person.person import Person
from core.research import user_research
from core.simulation_runner import BeatFailed, _keeping_friends
from core.ui import sidebar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECRET = "PRIVATE-TEXT-42"


def _manager(collection):
    manager = ChromaMemoryManager.__new__(ChromaMemoryManager)
    manager.collection = collection
    manager.embeddings = MagicMock()
    manager.embeddings.embed_query.return_value = [0.0]
    return manager


def _collection_with(doc):
    collection = MagicMock()
    collection.get.return_value = {
        "ids": ["a", "b"],
        "documents": [doc, doc],
        "metadatas": [{"sender_name": "user_1", "receiver_name": "Jenbina",
                       "message_type": "user_message", "timestamp": "2026-01-01T00:00:00"}] * 2,
    }
    collection.query.return_value = {
        key: [value] for key, value in collection.get.return_value.items()
    }
    collection.query.return_value["distances"] = [[0.1, 0.2]]
    return collection


class TestMemoryPrintsNoContent(unittest.TestCase):
    def test_store_retrieve_and_debug_print_no_content_or_names(self):
        manager = _manager(_collection_with(SECRET))
        out = io.StringIO()
        with redirect_stdout(out):
            manager.store_conversation("user_1", SECRET, "user_message")
            docs = manager.retrieve_relevant_context("user_1", "hi", top_k=2)
            manager.debug_collection_contents("user_1")
        self.assertEqual([d["content"] for d in docs], [SECRET, SECRET])
        self.assertNotIn(SECRET, out.getvalue())
        self.assertNotIn("user_1", out.getvalue())


class TestClearMemory(unittest.TestCase):
    def test_clear_all_deletes_by_ids_and_reports_success(self):
        collection = _collection_with("x")
        self.assertTrue(_manager(collection).clear_memory())
        collection.delete.assert_called_once_with(ids=["a", "b"])

    def test_large_collections_are_deleted_in_batches(self):
        collection = MagicMock()
        collection.get.return_value = {"ids": [str(i) for i in range(2500)]}
        self.assertTrue(_manager(collection).clear_memory())
        self.assertEqual([len(c.kwargs["ids"]) for c in collection.delete.call_args_list],
                         [1000, 1000, 500])

    def test_a_failure_is_reported(self):
        collection = _collection_with("x")
        collection.delete.side_effect = ValueError("nope")
        with redirect_stdout(io.StringIO()):
            self.assertFalse(_manager(collection).clear_memory())


class TestDebugControls(unittest.TestCase):
    def test_non_admins_get_no_controls(self):
        st = MagicMock()
        with patch.object(sidebar, "st", st), patch.object(sidebar, "is_admin", return_value=False):
            sidebar.render_debug_controls(MagicMock())
        st.button.assert_not_called()

    def test_admin_sees_honest_result(self):
        for cleared, shown in ((True, "success"), (False, "error")):
            with self.subTest(cleared=cleared):
                st = MagicMock()
                st.button.side_effect = lambda label: label.endswith("Clear All Memory")
                memory = MagicMock()
                memory.clear_memory.return_value = cleared
                with patch.object(sidebar, "st", st), patch.object(sidebar, "is_admin", return_value=True):
                    sidebar.render_debug_controls(memory)
                getattr(st, shown).assert_called_once()
                getattr(st, "error" if cleared else "success").assert_not_called()


class TestInsightAndResearchPrints(unittest.TestCase):
    def test_insight_prints_no_dossier_or_conversation(self):
        llm = MagicMock()
        llm.invoke.return_value = MagicMock(content="An insight " + SECRET)
        system = InsightSystem(llm)
        out = io.StringIO()
        with redirect_stdout(out):
            system.generate_first_impression({"job": SECRET}, SECRET, person_key="Bob")
            system.generate_insight({"job": SECRET}, [{"sender": "user", "content": SECRET}],
                                    {"joy": 1}, "", person_key="Bob")
        self.assertNotIn(SECRET, out.getvalue())

    def test_research_prints_no_results_and_no_error_text(self):
        llm = MagicMock()
        llm.invoke.return_value = MagicMock(content='{"interests": ["%s"]}' % SECRET)
        out = io.StringIO()
        with redirect_stdout(out), patch.object(
                user_research, "search_web",
                return_value={"organic_results": [{"title": SECRET, "snippet": SECRET}]}):
            self.assertTrue(user_research.research_user(llm, SECRET, "a@b.c"))
        with redirect_stdout(out), patch.object(
                user_research, "search_web",
                side_effect=RuntimeError("https://serpapi.com/search.json?api_key=" + SECRET)):
            self.assertEqual(user_research.research_user(llm, "A", "a@b.c"), {})
        self.assertNotIn(SECRET, out.getvalue())
        self.assertIn("RuntimeError", out.getvalue())


class TestAFriendsWordsAreNeverPrinted(unittest.TestCase):
    """An error raised where a friend's words are handled may carry them."""

    def test_a_voice_that_fails_logs_only_the_kind_of_error(self):
        llm = MagicMock()
        llm.invoke.side_effect = RuntimeError(SECRET)
        out = io.StringIO()
        with redirect_stdout(out), self.assertLogs(level="WARNING") as logs:
            self.assertEqual(Voice(Person(), llm)("Mira", [], None, [("Mira", SECRET)]), ("", True))
        self.assertNotIn(SECRET, out.getvalue() + "\n".join(logs.output))
        self.assertIn("RuntimeError", "\n".join(logs.output))

    def test_a_database_error_over_what_was_said_names_only_its_kind(self):
        with self.assertRaises(BeatFailed) as raised:
            with _keeping_friends():
                raise sqlite3.OperationalError(SECRET)
        self.assertNotIn(SECRET, str(raised.exception))
        self.assertIn("OperationalError", str(raised.exception))
        self.assertIsNone(raised.exception.__cause__)
        self.assertTrue(raised.exception.__suppress_context__)


class TestAdminOnlyPages(unittest.TestCase):
    def _gate_line(self, path):
        """Line of the module-level ``if not is_admin(): ... st.stop()`` gate."""
        tree = ast.parse(open(path, encoding="utf-8").read())
        for node in tree.body:
            if (isinstance(node, ast.If) and isinstance(node.test, ast.UnaryOp)
                    and isinstance(node.test.operand, ast.Call)
                    and getattr(node.test.operand.func, "id", "") == "is_admin"
                    and "st.stop()" in ast.unparse(node)):
                return node.lineno
        return None

    def test_console_and_debug_pages_are_gated_before_any_content(self):
        for pattern in ("4_*Console.py", "5_*Debug_Info.py"):
            with self.subTest(page=pattern):
                path = glob.glob(os.path.join(ROOT, "core", "pages", pattern))[0]
                gate = self._gate_line(path)
                self.assertIsNotNone(gate)
                source = open(path, encoding="utf-8").read().splitlines()
                title = next(i for i, line in enumerate(source, 1) if line.startswith("st.title("))
                self.assertLess(gate, title)


if __name__ == "__main__":
    unittest.main()
