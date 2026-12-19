from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from datetime import datetime
import json
import hashlib
import logging
import os
import chromadb
from chromadb.config import Settings
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter

# Try to import OpenAI embeddings, fallback to a simple hash-based approach
try:
    from langchain_openai import OpenAIEmbeddings

    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("Warning: langchain_openai not installed, using simple embeddings")

logger = logging.getLogger(__name__)

COLLECTION_NAME = "jenbina_conversations_v2"

# What ``ChromaMemoryManager.status`` can be.
STATUS_PERSISTENT = "persistent"   # memories are on disk and survive a restart
STATUS_IN_MEMORY = "in_memory"     # the disk store failed: memories last until the process ends
STATUS_UNAVAILABLE = "unavailable" # no store at all: nothing is remembered or recalled

# Message types never recalled into a prompt. The value is
# ``core.interaction.guardrails.BLOCKED_MESSAGE_TYPE`` (not imported here: the
# interaction package imports this module).
EXCLUDED_MESSAGE_TYPES = ("blocked_message",)


def parse_basic_needs_from_json(needs_json_str):
    """Parse BasicNeeds from JSON string stored in metadata"""
    if not needs_json_str:
        return None

    try:
        needs_data = json.loads(needs_json_str)
        return needs_data
    except (json.JSONDecodeError, TypeError):
        print(f"Error parsing BasicNeeds JSON: {needs_json_str}")
        return None


@dataclass
class ConversationMemory:
    """Represents a conversation memory entry"""
    person_name: str
    message_content: str
    message_type: str  # "user_message", "jenbina_response", "context"
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding_id: Optional[str] = None


class SimpleEmbeddings:
    """Simple hash-based embeddings for when OpenAI is not available"""

    def __init__(self):
        self.model = "simple-hash"
        self.dimension = 384

    def embed_query(self, text: str) -> List[float]:
        """Generate a simple hash-based embedding"""
        import hashlib
        # Create a deterministic embedding from hash
        hash_bytes = hashlib.sha384(text.encode()).digest()
        # Convert to floats between -1 and 1
        embedding = [(b - 128) / 128.0 for b in hash_bytes]
        return embedding

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple documents"""
        return [self.embed_query(text) for text in texts]


class ChromaMemoryManager:
    # Defaults until ``_initialize_vector_store`` decides.
    _status = STATUS_UNAVAILABLE
    _status_reason = "the vector store has not been opened"
    _failed_writes = 0
    # (text, embedding) of the last text embedded, so the message stored for a
    # turn is not embedded a second time when it is used to recall memories.
    _last_embedding = None

    def __init__(self, embeddings_provider: str = "openai"):
        """
        Initialize Chroma-based memory manager

        Args:
            embeddings_provider: Which embeddings to use ("openai", "simple")
        """
        # Initialize embeddings based on provider
        if embeddings_provider == "openai" and OPENAI_AVAILABLE:
            try:
                self.embeddings = OpenAIEmbeddings(
                    model="text-embedding-3-small",
                    api_key=os.getenv('OPENAI_API_KEY')
                )
                print("Using OpenAI embeddings")
            except Exception as e:
                print(f"Failed to initialize OpenAI embeddings: {e}")
                print("Falling back to simple embeddings")
                self.embeddings = SimpleEmbeddings()
        else:
            print("Using simple hash-based embeddings (no API required)")
            self.embeddings = SimpleEmbeddings()

        self.vector_store_path = os.environ.get("JENBINA_DATA_DIR", "./jenbina_memory")
        self.client = None
        self.collection = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""]
        )
        self._initialize_vector_store()

    @property
    def status(self) -> str:
        """``persistent``, ``in_memory`` or ``unavailable``."""
        return self._status

    @property
    def status_reason(self) -> str:
        """Why the store is in its current state (never message content)."""
        return self._status_reason

    def _degrade(self, status: str, reason: str) -> None:
        """Record a degraded store and say so once, loudly, without content."""
        self._status = status
        self._status_reason = reason
        logger.warning("Conversation memory is %s: %s", status, reason)

    def _initialize_vector_store(self):
        """Open the Chroma store on disk; fall back to memory, then to none.

        A fallback is never silent: ``status`` and ``status_reason`` say what
        happened and one warning is logged. Nothing here raises, so the chat
        keeps working without recalled memories.
        """
        self.client = None
        self.collection = None
        try:
            client = chromadb.PersistentClient(
                path=self.vector_store_path,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            # The first collection used embeddings of another dimension.
            try:
                client.delete_collection("jenbina_conversations")
                print("Deleted old collection with incompatible embedding dimensions")
            except Exception:
                pass  # Old collection doesn't exist, that's fine
            self.collection = client.get_or_create_collection(COLLECTION_NAME)
            self.client = client
            self._status = STATUS_PERSISTENT
            self._status_reason = f"stored on disk at {self.vector_store_path}"
            print(f"Opened conversation memory at {self.vector_store_path}")
            return
        except Exception as e:
            persistent_error = type(e).__name__

        try:
            client = chromadb.Client()
            self.collection = client.get_or_create_collection(COLLECTION_NAME)
            self.client = client
            self._degrade(
                STATUS_IN_MEMORY,
                f"the store at {self.vector_store_path} could not be opened "
                f"({persistent_error}); memories will be lost when the process stops",
            )
        except Exception as e:
            self.client = None
            self.collection = None
            self._degrade(
                STATUS_UNAVAILABLE,
                f"the store at {self.vector_store_path} could not be opened "
                f"({persistent_error}) and no in-memory store either "
                f"({type(e).__name__}); nothing is remembered",
            )

    def _embed(self, text: str) -> List[float]:
        """Embed ``text``, reusing the last result when the text is the same."""
        last = self._last_embedding
        if last is not None and last[0] == text:
            return last[1]
        embedding = self.embeddings.embed_query(text)
        self._last_embedding = (text, embedding)
        return embedding

    def _generate_embedding_id(self, person_name: str, content: str, timestamp: datetime) -> str:
        """Generate a unique ID for the embedding"""
        unique_string = f"{person_name}_{content}_{timestamp.isoformat()}"
        return hashlib.md5(unique_string.encode()).hexdigest()

    def store_conversation(self, person_name: str, message_content: str,
                           message_type: str, sender_name: str = None,
                           receiver_name: str = None, metadata: Dict[str, Any] = None) -> str:
        """
        Store a conversation message in Chroma

        Args:
            person_name: Name of the person
            message_content: Content of the message
            message_type: Type of message (user_message, jenbina_response, etc.)
            sender_name: Name of the sender (defaults to person_name if None)
            receiver_name: Name of the receiver (defaults to "Jenbina" if None)
            metadata: Additional metadata

        Returns:
            embedding_id: Unique ID of the stored embedding
        """
        if self.collection is None:
            return None
        try:
            timestamp = datetime.now()
            embedding_id = self._generate_embedding_id(person_name, message_content, timestamp)

            # Generate embedding
            embedding = self._embed(message_content)

            # Set default sender and receiver names
            if sender_name is None:
                sender_name = person_name
            if receiver_name is None:
                receiver_name = "Jenbina"

            # Validate that sender_name is not None
            if not sender_name:
                raise ValueError("Sender name is required")

            doc_metadata = {}
            # Add metadata with type checking
            if metadata:
                for key, value in metadata.items():
                    if isinstance(value, (str, int, float, bool)) or value is None:
                        doc_metadata[key] = value
                    else:
                        # Convert complex objects to strings
                        doc_metadata[key] = str(value)[:500]  # Truncate if too long

            # The keys recall filters on are set last, so caller metadata can
            # never file a message under another person.
            doc_metadata.update({
                "sender_name": sender_name,
                "receiver_name": receiver_name,
                "message_type": message_type,
                "timestamp": timestamp.isoformat(),
                "embedding_id": embedding_id,
            })

            # Add to Chroma collection
            self.collection.add(
                embeddings=[embedding],
                documents=[message_content],
                metadatas=[doc_metadata],
                ids=[embedding_id]
            )

            print(f"Stored {message_type} ({len(message_content)} chars) as {embedding_id}")
            return embedding_id

        except Exception as e:
            self._failed_writes += 1
            if self._failed_writes == 1:
                logger.warning(
                    "Storing a conversation memory failed (%s); this message will not be "
                    "recalled later. Further failures are counted in get_memory_stats().",
                    type(e).__name__,
                )
            return None

    def debug_collection_contents(self, person_name: str = None):
        """Print document counts (never content, senders or receivers)."""
        try:
            all_results = self.collection.get()
            print(f"Memory collection holds {len(all_results['documents'])} documents")

            # If person_name specified, count that person's documents too
            if person_name:
                # Filter by sender_name or receiver_name containing the person_name
                filtered_results = self.collection.get(
                    where={
                        "$or": [
                            {"sender_name": person_name},
                            {"receiver_name": person_name}
                        ]
                    }
                )
                print(f"Of which {len(filtered_results['documents'])} involve the given person")

        except Exception as e:
            print(f"Error debugging collection: {e}")
            import traceback
            traceback.print_exc()

    @staticmethod
    def _person_filter(person_name: str) -> Dict[str, Any]:
        """Chroma ``where`` for the documents that involve ``person_name``."""
        return {
            "$or": [
                {"sender_name": person_name},
                {"receiver_name": person_name}
            ]
        }

    def retrieve_relevant_context(self, person_name: str, current_message: str,
                                  top_k: int = 5,
                                  exclude_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Recall the stored messages with this person most similar to ``current_message``

        Only documents whose sender or receiver is exactly ``person_name`` are
        searched (and every result is checked again), so one person's messages
        are never recalled for another. Blocked messages are never recalled.

        Args:
            person_name: The person's memory key (``user_<id>``)
            current_message: The message to find related memories for
            top_k: How many memories to return at most
            exclude_ids: Embedding ids to leave out, such as the message just
                stored for this turn

        Returns:
            Up to ``top_k`` dicts, most similar first, each with ``id``,
            ``content``, ``metadata`` (including ``timestamp``) and
            ``relevance_score`` (``1 / (1 + distance)``, higher is closer).
        """
        if self.collection is None or top_k <= 0 or not current_message:
            return []
        excluded = set(exclude_ids or ())
        try:
            results = self.collection.query(
                query_embeddings=[self._embed(current_message)],
                n_results=top_k + len(excluded),
                where={
                    "$and": [
                        self._person_filter(person_name),
                        {"message_type": {"$nin": list(EXCLUDED_MESSAGE_TYPES)}},
                    ]
                },
                include=["documents", "metadatas", "distances"],
            )
        except Exception as e:
            logger.warning("Recalling conversation memories failed (%s)", type(e).__name__)
            return []

        def first(key):
            rows = results.get(key) or [[]]
            return rows[0] if rows else []

        recalled = []
        for doc_id, doc, metadata, distance in zip(
                first("ids"), first("documents"), first("metadatas"), first("distances")):
            if doc_id in excluded or not metadata or doc is None:
                continue
            # Defence in depth: the filter above already decided this.
            if person_name not in (metadata.get("sender_name"), metadata.get("receiver_name")):
                continue
            if metadata.get("message_type") in EXCLUDED_MESSAGE_TYPES:
                continue
            if "basic_needs_json" in metadata:
                metadata["basic_needs"] = parse_basic_needs_from_json(metadata["basic_needs_json"])
            recalled.append({
                "id": doc_id,
                "content": doc,
                "metadata": metadata,
                "relevance_score": 1.0 / (1.0 + max(float(distance or 0.0), 0.0)),
            })
            if len(recalled) == top_k:
                break

        print(f"Recalled {len(recalled)} related memories")
        return recalled

    def get_person_conversation_history(self, person_name: str,
                                        limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get recent conversation history for a specific person

        Args:
            person_name: Name of the person
            limit: Maximum number of messages to retrieve

        Returns:
            List of conversation messages with parsed BasicNeeds
        """
        try:
            # Get all documents for this person (as sender or receiver)
            results = self.collection.get(
                where={
                    "$or": [
                        {"sender_name": person_name},
                        {"receiver_name": person_name}
                    ]
                },
                limit=limit
            )

            # Format and sort by timestamp
            person_history = []
            for i, (doc, metadata) in enumerate(zip(results['documents'], results['metadatas'])):
                # Parse BasicNeeds JSON if present
                if metadata and "basic_needs_json" in metadata:
                    metadata["basic_needs"] = parse_basic_needs_from_json(metadata["basic_needs_json"])

                person_history.append({
                    "content": doc,
                    "metadata": metadata
                })

            # Sort by timestamp (most recent first)
            person_history.sort(
                key=lambda x: x["metadata"]["timestamp"],
                reverse=True
            )

            return person_history[:limit]

        except Exception as e:
            print(f"Error getting conversation history: {e}")
            return []

    def get_conversation_between(self, sender_name: str, receiver_name: str,
                                 limit: int = 20) -> List[Dict[str, Any]]:
        """
        Get conversation history between specific sender and receiver

        Args:
            sender_name: Name of the sender
            receiver_name: Name of the receiver
            limit: Maximum number of messages to retrieve

        Returns:
            List of conversation messages between the specified parties
        """
        try:
            # Get documents where sender and receiver match
            # ChromaDB requires using $and operator for multiple conditions
            results = self.collection.get(
                where={
                    "$and": [
                        {"sender_name": sender_name},
                        {"receiver_name": receiver_name}
                    ]
                },
                limit=limit
            )

            # Also get reverse direction (receiver to sender)
            reverse_results = self.collection.get(
                where={
                    "$and": [
                        {"sender_name": receiver_name},
                        {"receiver_name": sender_name}
                    ]
                },
                limit=limit
            )

            # Combine and format results
            all_messages = []

            # Process forward direction
            for i, (doc, metadata) in enumerate(zip(results['documents'], results['metadatas'])):
                if metadata and "basic_needs_json" in metadata:
                    metadata["basic_needs"] = parse_basic_needs_from_json(metadata["basic_needs_json"])

                all_messages.append({
                    "content": doc,
                    "metadata": metadata,
                    "direction": "forward"
                })

            # Process reverse direction
            for i, (doc, metadata) in enumerate(zip(reverse_results['documents'], reverse_results['metadatas'])):
                if metadata and "basic_needs_json" in metadata:
                    metadata["basic_needs"] = parse_basic_needs_from_json(metadata["basic_needs_json"])

                all_messages.append({
                    "content": doc,
                    "metadata": metadata,
                    "direction": "reverse"
                })

            # Sort by timestamp (most recent first) and take limit
            all_messages.sort(
                key=lambda x: x["metadata"]["timestamp"],
                reverse=True
            )

            return all_messages[:limit]

        except Exception as e:
            print(f"Error getting conversation between {sender_name} and {receiver_name}: {e}")
            return []

    def get_person_summary(self, person_name: str) -> Dict[str, Any]:
        """
        Get a summary of interactions with a specific person

        Args:
            person_name: Name of the person

        Returns:
            Summary dictionary
        """
        try:
            history = self.get_person_conversation_history(person_name, limit=50)

            if not history:
                return {
                    "person_name": person_name,
                    "total_interactions": 0,
                    "first_interaction": None,
                    "last_interaction": None,
                    "common_topics": [],
                    "interaction_patterns": {}
                }

            # Analyze interaction patterns
            message_types = [h["metadata"]["message_type"] for h in history]
            timestamps = [h["metadata"]["timestamp"] for h in history]

            # Extract common topics (simple keyword extraction)
            all_content = " ".join([h["content"] for h in history])
            common_words = self._extract_common_words(all_content)

            return {
                "person_name": person_name,
                "total_interactions": len(history),
                "first_interaction": min(timestamps) if timestamps else None,
                "last_interaction": max(timestamps) if timestamps else None,
                "common_topics": common_words[:10],
                "interaction_patterns": {
                    "user_messages": message_types.count("user_message"),
                    "jenbina_responses": message_types.count("jenbina_response"),
                    "context_entries": message_types.count("context")
                }
            }

        except Exception as e:
            print(f"Error getting person summary: {e}")
            return {"person_name": person_name, "error": str(e)}

    def _extract_common_words(self, text: str) -> List[str]:
        """Extract common words from text"""
        import re
        from collections import Counter

        # Remove punctuation and convert to lowercase
        words = re.findall(r'\b\w+\b', text.lower())

        # Remove common stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should',
            'may', 'might', 'must', 'can', 'i', 'you', 'he', 'she', 'it', 'we',
            'they', 'me', 'him', 'her', 'us', 'them', 'this', 'that', 'these',
            'those', 'my', 'your', 'his', 'her', 'its', 'our', 'their'
        }

        words = [word for word in words if word not in stop_words and len(word) > 3]

        # Count and return most common words
        word_counts = Counter(words)
        return [word for word, count in word_counts.most_common(20)]

    def search_similar_conversations(self, query: str, person_name: str = None,
                                     top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar conversations

        Args:
            query: Search query
            person_name: Optional person name to filter by
            top_k: Number of results to return

        Returns:
            List of similar conversations
        """
        try:
            # Generate embedding for query
            query_embedding = self.embeddings.embed_query(query)

            # Search
            if person_name:
                results = self.collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k,
                    where={"person_name": person_name}
                )
            else:
                results = self.collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k
                )

            # Format results
            formatted_results = []
            for i, (doc, metadata, distance) in enumerate(zip(
                    results['documents'][0],
                    results['metadatas'][0],
                    results['distances'][0]
            )):
                similarity_score = 1.0 / (1.0 + distance)
                formatted_results.append({
                    "content": doc,
                    "metadata": metadata,
                    "relevance_score": similarity_score
                })

            return formatted_results

        except Exception as e:
            print(f"Error searching conversations: {e}")
            return []

    def get_memory_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the memory system

        Returns:
            Dictionary with memory statistics
        """
        health = {
            "status": self.status,
            "status_reason": self.status_reason,
            "failed_writes": self._failed_writes,
        }
        if self.collection is None:
            return {"total_conversations": 0, "unique_people": 0,
                    "total_messages": 0, "memory_size_mb": 0, **health}
        try:
            # Get collection count
            count = self.collection.count()

            if count == 0:
                return {
                    "total_conversations": 0,
                    "unique_people": 0,
                    "total_messages": 0,
                    "memory_size_mb": 0,
                    **health,
                }

            # Get all documents to analyze
            all_results = self.collection.get(limit=count)

            # Count unique people (from both sender and receiver)
            unique_people = set()
            message_types = {}

            for metadata in all_results['metadatas']:
                if metadata:
                    sender_name = metadata.get("sender_name", "unknown")
                    receiver_name = metadata.get("receiver_name", "unknown")
                    unique_people.add(sender_name)
                    unique_people.add(receiver_name)

                    message_type = metadata.get("message_type", "unknown")
                    message_types[message_type] = message_types.get(message_type, 0) + 1

            # Calculate memory size
            memory_size_mb = 0
            if os.path.exists(self.vector_store_path):
                for root, dirs, files in os.walk(self.vector_store_path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        memory_size_mb += os.path.getsize(file_path) / (1024 * 1024)

            return {
                "total_conversations": count,
                "unique_people": len(unique_people),
                "total_messages": count,
                "message_types": message_types,
                "people": list(unique_people),
                "memory_size_mb": round(memory_size_mb, 2),
                **health,
            }

        except Exception as e:
            print(f"Error getting memory stats: {type(e).__name__}")
            return {"error": type(e).__name__, **health}

    # Chroma refuses very large delete batches; stay well under its limit.
    _DELETE_BATCH = 1000

    def clear_memory(self, person_name: str = None) -> bool:
        """
        Clear memory for a specific person or all memory

        Args:
            person_name: If provided, clear only this person's memory

        Returns:
            True when every matching document was deleted, False on failure.
        """
        try:
            if person_name:
                # Get all documents involving this person (as sender or receiver)
                results = self.collection.get(
                    where={
                        "$or": [
                            {"sender_name": person_name},
                            {"receiver_name": person_name}
                        ]
                    }
                )
            else:
                results = self.collection.get()
            ids = list(results.get("ids") or [])

            # Delete by IDs (an empty ``where`` is rejected by Chroma)
            for start in range(0, len(ids), self._DELETE_BATCH):
                self.collection.delete(ids=ids[start:start + self._DELETE_BATCH])
            print(f"Cleared {len(ids)} memory documents")
            return True

        except Exception as e:
            print(f"Error clearing memory: {type(e).__name__}: {e}")
            return False
