"""Tests for the clear_memory.py utility at the project root."""

import contextlib
import io
import unittest
from unittest.mock import MagicMock, patch

import clear_memory


class TestClearMemory(unittest.TestCase):

    def test_deletes_every_document_by_id(self):
        manager = MagicMock()
        manager.collection.get.return_value = {"ids": ["a", "b", "c"]}

        deleted = clear_memory.clear_memory(manager)

        self.assertEqual(deleted, 3)
        manager.collection.get.assert_called_once_with(include=[])
        manager.collection.delete.assert_called_once_with(ids=["a", "b", "c"])

    def test_a_large_collection_is_deleted_in_batches(self):
        from core.memory.conversation_memory import ChromaMemoryManager
        batch = ChromaMemoryManager._DELETE_BATCH
        ids = [f"id-{n}" for n in range(2 * batch + 5)]
        manager = MagicMock()
        manager.collection.get.return_value = {"ids": ids}

        self.assertEqual(clear_memory.clear_memory(manager), len(ids))

        calls = [call.kwargs["ids"] for call in manager.collection.delete.call_args_list]
        self.assertEqual([len(c) for c in calls], [batch, batch, 5])
        self.assertEqual([i for c in calls for i in c], ids)

    def test_empty_collection_deletes_nothing(self):
        manager = MagicMock()
        manager.collection.get.return_value = {"ids": []}

        self.assertEqual(clear_memory.clear_memory(manager), 0)
        manager.collection.delete.assert_not_called()

    def test_missing_collection(self):
        manager = MagicMock()
        manager.collection = None

        self.assertEqual(clear_memory.clear_memory(manager), 0)


class TestTheScriptOpensThePersistentStore(unittest.TestCase):

    def _manager(self, status, reason="", ids=()):
        manager = MagicMock()
        manager.status, manager.status_reason = status, reason
        manager.collection.get.return_value = {"ids": list(ids)}
        return manager

    def test_a_fallback_store_is_refused_and_nothing_is_deleted(self):
        for status in ("in_memory", "unavailable"):
            with self.subTest(status=status):
                manager = self._manager(status, "the store at ./jenbina_memory could not be opened (OSError)")
                with patch.object(clear_memory, "ChromaMemoryManager", return_value=manager):
                    with self.assertRaises(clear_memory.MemoryStoreUnavailable) as raised:
                        clear_memory.clear_memory()
                self.assertIn("could not be opened (OSError)", str(raised.exception))
                self.assertIn(status, str(raised.exception))
                manager.collection.delete.assert_not_called()

    def test_main_says_why_and_exits_non_zero(self):
        manager = self._manager("in_memory", "the store at ./jenbina_memory could not be opened (OSError)")
        errors = io.StringIO()
        with patch.object(clear_memory, "ChromaMemoryManager", return_value=manager), \
                contextlib.redirect_stderr(errors), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(clear_memory.main(), 1)
        self.assertIn("could not be opened (OSError)", errors.getvalue())
        self.assertIn("Nothing was cleared", errors.getvalue())

    def test_the_persistent_store_is_cleared(self):
        manager = self._manager("persistent", ids=["a", "b"])
        with patch.object(clear_memory, "ChromaMemoryManager", return_value=manager), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(clear_memory.main(), 0)
        manager.collection.delete.assert_called_once_with(ids=["a", "b"])


if __name__ == "__main__":
    unittest.main()
