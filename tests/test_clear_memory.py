"""Tests for the clear_memory.py utility at the project root."""

import unittest
from unittest.mock import MagicMock

import clear_memory


class TestClearMemory(unittest.TestCase):

    def test_deletes_every_document_by_id(self):
        manager = MagicMock()
        manager.collection.get.return_value = {"ids": ["a", "b", "c"]}

        deleted = clear_memory.clear_memory(manager)

        self.assertEqual(deleted, 3)
        manager.collection.get.assert_called_once_with(include=[])
        manager.collection.delete.assert_called_once_with(ids=["a", "b", "c"])

    def test_empty_collection_deletes_nothing(self):
        manager = MagicMock()
        manager.collection.get.return_value = {"ids": []}

        self.assertEqual(clear_memory.clear_memory(manager), 0)
        manager.collection.delete.assert_not_called()

    def test_missing_collection(self):
        manager = MagicMock()
        manager.collection = None

        self.assertEqual(clear_memory.clear_memory(manager), 0)


if __name__ == "__main__":
    unittest.main()
