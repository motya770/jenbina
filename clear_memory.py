#!/usr/bin/env python3
"""Clear Jenbina's conversation memory collection in ChromaDB.

Run from the project root: ``python clear_memory.py``.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.memory.conversation_memory import STATUS_PERSISTENT, ChromaMemoryManager

# Chroma refuses very large delete batches: the manager's own batch size.
DELETE_BATCH = ChromaMemoryManager._DELETE_BATCH


class MemoryStoreUnavailable(RuntimeError):
    """The persistent conversation store could not be opened; nothing was cleared."""


def clear_memory(memory_manager=None):
    """Delete every document in the conversation memory collection.

    Returns the number of documents deleted. When this function opens the
    store itself, it must be the persistent one on disk: if the manager fell
    back to an in-memory store or to none, clearing it would leave the stored
    conversations untouched, so ``MemoryStoreUnavailable`` is raised with the
    reason instead.
    """
    print("Clearing memory collection...")

    if memory_manager is None:
        # Deleting needs no embeddings, so no API key is required.
        memory_manager = ChromaMemoryManager(embeddings_provider="simple")
        if memory_manager.status != STATUS_PERSISTENT:
            raise MemoryStoreUnavailable(
                f"The conversation store could not be opened ({memory_manager.status}): "
                f"{memory_manager.status_reason}. Nothing was cleared."
            )

    collection = memory_manager.collection
    if collection is None:
        print("No memory collection found; nothing to clear.")
        return 0

    # ChromaDB refuses delete(where={}) and very large batches, so delete by
    # id in batches of the manager's size.
    ids = list(collection.get(include=[])["ids"] or [])
    for start in range(0, len(ids), DELETE_BATCH):
        collection.delete(ids=ids[start:start + DELETE_BATCH])

    print(f"Memory cleared: {len(ids)} documents deleted.")
    return len(ids)


def main() -> int:
    try:
        clear_memory()
    except MemoryStoreUnavailable as err:
        print(err, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
