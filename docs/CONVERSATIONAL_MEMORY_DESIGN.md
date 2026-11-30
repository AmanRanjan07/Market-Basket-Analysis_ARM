# BasketIQ Phase 8 — Conversational Memory Design (`docs/CONVERSATIONAL_MEMORY_DESIGN.md`)

**Module:** `ai-service/assistant_engine/conversation.py`

1. **Bounded Session Storage:** `ConversationSessionStore` uses an in-memory bounded table (`MAX_ACTIVE_SESSIONS = 500`, `SESSION_TTL_SECONDS = 1800`) storing up to `MAX_HISTORY_TURNS = 8` message pairs (16 messages, truncated cleanly to 800 chars per turn).
2. **Server-Derived Scope Isolation:** Every session binds to a server-verified `customer_scope` (`app_user:<id>` derived from verified JWT principal, or `guest:<sha256>` hash in `AiController.java`). Requests presenting a `sessionId` owned by another user receive a newly allocated clean session (`get_or_create`), blocking cross-user history leakage.
3. **Structured Planning Carry-Forward:** Sessions retain `active_dishes`, `active_ingredients`, `servings`, `budget`, `budget_mode`, `dietary_preferences`, `excluded_concepts`, and `prune_optional` so natural follow-ups (`"I already have salt..."`, `"Make it for 5 people"`, `"Remove optional items"`, `"Keep it under ₹400"`) refine the working proposal coherently.
4. **Reset:** `POST /api/ai/assistant/reset` deletes only sessions belonging to the verified `customer_scope` and mints a fresh session ID.
