"""
Conversation Context Manager
Stores short-term conversation history per session to enable multi-turn dialogue.
Uses an in-memory store (no Redis needed — small footprint, suitable for the app).
"""

import time
import logging
from typing import List, Dict, Any, Optional
from collections import OrderedDict

logger = logging.getLogger(__name__)

# Max turns to keep per session (memory efficiency)
MAX_TURNS_PER_SESSION = 6
# How long (seconds) a session stays alive without new messages
SESSION_TTL = 300  # 5 minutes
# Max number of concurrent sessions
MAX_SESSIONS = 100


class ConversationTurn:
    def __init__(self, role: str, content: str, intent: str = "", entities: dict = None):
        self.role = role          # "user" or "assistant"
        self.content = content
        self.intent = intent
        self.entities = entities or {}
        self.timestamp = time.time()

    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "content": self.content,
            "intent": self.intent,
            "entities": self.entities,
        }


class SessionContext:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.turns: List[ConversationTurn] = []
        self.last_active = time.time()
        
        # Extracted slot values that persist across turns
        self.remembered_entities: Dict[str, str] = {}

    def add_turn(self, role: str, content: str, intent: str = "", entities: dict = None):
        """Add a new conversation turn, merging entities into memory."""
        turn = ConversationTurn(role, content, intent, entities or {})
        self.turns.append(turn)
        self.last_active = time.time()

        # Persist non-empty entities (slot filling)
        if entities:
            for k, v in entities.items():
                if v:
                    self.remembered_entities[k] = v

        # Keep only last N turns
        if len(self.turns) > MAX_TURNS_PER_SESSION:
            self.turns = self.turns[-MAX_TURNS_PER_SESSION:]

    def get_context_for_llm(self) -> List[Dict[str, str]]:
        """Return recent turns formatted for the LLM's messages list."""
        return [{"role": t.role, "content": t.content} for t in self.turns]

    def get_last_intent(self) -> str:
        """Return the intent from the most recent user turn."""
        for turn in reversed(self.turns):
            if turn.role == "user" and turn.intent:
                return turn.intent
        return ""

    def resolve_entities(self, new_entities: dict) -> dict:
        """
        Merge new entities with remembered ones.
        New entities take priority; remembered ones fill in gaps.
        """
        resolved = dict(self.remembered_entities)
        resolved.update({k: v for k, v in new_entities.items() if v})
        return resolved

    def is_follow_up(self, new_intent: str, new_entities: dict) -> bool:
        """Detect if this is a follow-up question that needs context."""
        last_intent = self.get_last_intent()
        # If user asks same intent type without specifying entities, it's a follow-up
        if last_intent == new_intent and not any(new_entities.values()):
            return True
        return False


class ConversationContextManager:
    """Manages conversation sessions across all users."""

    def __init__(self):
        # Use OrderedDict for LRU-like eviction
        self._sessions: OrderedDict[str, SessionContext] = OrderedDict()

    def _evict_expired(self):
        """Remove stale sessions."""
        now = time.time()
        to_remove = [
            sid for sid, s in self._sessions.items()
            if now - s.last_active > SESSION_TTL
        ]
        for sid in to_remove:
            del self._sessions[sid]
            logger.debug(f"Evicted session {sid}")

        # Also enforce max session count
        while len(self._sessions) > MAX_SESSIONS:
            self._sessions.popitem(last=False)

    def get_or_create(self, session_id: str) -> SessionContext:
        """Get existing session or create a new one."""
        self._evict_expired()
        if session_id not in self._sessions:
            self._sessions[session_id] = SessionContext(session_id)
            self._sessions.move_to_end(session_id)
            logger.info(f"New session created: {session_id}")
        return self._sessions[session_id]

    def clear(self, session_id: str):
        """Manually clear a session (e.g., on logout)."""
        self._sessions.pop(session_id, None)

    @property
    def active_sessions(self) -> int:
        return len(self._sessions)


# Singleton
context_manager = ConversationContextManager()
