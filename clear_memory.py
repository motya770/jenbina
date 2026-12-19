#!/usr/bin/env python3
"""Clear Jenbina's conversation memory collection in ChromaDB.

Run from the project root: ``python clear_memory.py``.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.memory.conversation_memory import ChromaMemoryManager


def clear_memory(memory_manager=None):
    """Delete every document in the conversation memory collection.

    Returns the number of documents deleted.
    """
    print("Clearing memory collection...")

    if memory_manager is None:
        # Deleting needs no embeddings, so no API key is required.
        memory_manager = ChromaMemoryManager(embeddings_provider="simple")

    collection = memory_manager.collection
    if collection is None:
        print("No memory collection found; nothing to clear.")
        return 0

    # ChromaDB refuses delete(where={}), so delete by id instead.
    ids = collection.get(include=[])["ids"]
    if ids:
        collection.delete(ids=ids)

    print(f"Memory cleared: {len(ids)} documents deleted.")
    return len(ids)


if __name__ == "__main__":
    clear_memory()
