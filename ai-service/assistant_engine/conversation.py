"""Bounded, session-isolated multi-turn state manager for BasketIQ Assistant."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from threading import Lock
from typing import Dict, List, Optional, Set

from .config import MAX_ACTIVE_SESSIONS, MAX_HISTORY_TURNS, SESSION_TTL_SECONDS
from .schemas import IngredientDemand, ShoppingProposal


@dataclass
class ConversationSession:
    session_id: str
    customer_scope: str  # server-verified scope e.g. 'app_user:42' or 'guest:<token>'
    history: List[Dict[str, str]] = field(default_factory=list)
    active_dishes: List[str] = field(default_factory=list)
    active_ingredients: List[IngredientDemand] = field(default_factory=list)
    servings: int = 3
    budget: Optional[float] = None
    budget_mode: str = "strict"
    dietary_preferences: List[str] = field(default_factory=list)
    excluded_concepts: Set[str] = field(default_factory=set)
    prune_optional: bool = False
    active_proposal: Optional[ShoppingProposal] = None
    last_products_skus: List[str] = field(default_factory=list)
    updated_at: float = field(default_factory=time.time)

    def append_turn(self, role: str, content: str) -> None:
        self.history.append({"role": role, "content": content[:800]})
        if len(self.history) > MAX_HISTORY_TURNS * 2:
            self.history = self.history[-(MAX_HISTORY_TURNS * 2) :]
        self.updated_at = time.time()


class ConversationSessionStore:
    """Thread-safe TTL-evicting session store enforcing strict cross-user scope isolation."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._sessions: Dict[str, ConversationSession] = {}

    def _evict_expired(self, now: float) -> None:
        expired = [k for k, s in self._sessions.items() if now - s.updated_at > SESSION_TTL_SECONDS]
        for k in expired:
            del self._sessions[k]
        while len(self._sessions) >= MAX_ACTIVE_SESSIONS:
            oldest_key = min(self._sessions, key=lambda k: self._sessions[k].updated_at)
            del self._sessions[oldest_key]

    def get_or_create(
        self,
        session_id: Optional[str],
        customer_scope: str,
    ) -> ConversationSession:
        now = time.time()
        clean_scope = (customer_scope or "guest:anon").strip()
        with self._lock:
            self._evict_expired(now)
            if session_id and session_id in self._sessions:
                existing = self._sessions[session_id]
                # Strict isolation: if caller scope does not own session_id, allocate fresh isolated session
                if existing.customer_scope == clean_scope:
                    existing.updated_at = now
                    return existing
            new_id = session_id if (session_id and session_id not in self._sessions) else f"sess_{uuid.uuid4().hex[:12]}"
            session = ConversationSession(session_id=new_id, customer_scope=clean_scope, updated_at=now)
            self._sessions[new_id] = session
            return session

    def reset(self, session_id: Optional[str], customer_scope: str) -> ConversationSession:
        now = time.time()
        clean_scope = (customer_scope or "guest:anon").strip()
        with self._lock:
            if session_id and session_id in self._sessions and self._sessions[session_id].customer_scope == clean_scope:
                del self._sessions[session_id]
            new_id = f"sess_{uuid.uuid4().hex[:12]}"
            session = ConversationSession(session_id=new_id, customer_scope=clean_scope, updated_at=now)
            self._sessions[new_id] = session
            return session


session_store = ConversationSessionStore()
