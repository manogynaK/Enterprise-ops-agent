# memory/store.py
# ============================================
# MEMORY — Remembers conversations per user
# ============================================
#
# HOW IT WORKS:
# - Each user has their own conversation history
# - We keep last 6 messages (3 back-and-forths)
# - This way the agent remembers context within a session
# - Uses simple in-memory dict (no Redis needed for MVP)
#
# ============================================

from typing import List, Dict

# Simple in-memory storage
# Key: user_id, Value: list of messages
_conversation_store: Dict[str, List[dict]] = {}

MAX_HISTORY = 6  # Keep last 6 messages (3 user + 3 assistant)


def get_history(user_id: str) -> List[dict]:
    """Get conversation history for a user"""
    return _conversation_store.get(user_id, [])


def add_message(user_id: str, role: str, content: str) -> None:
    """Add a message to user's history"""
    if user_id not in _conversation_store:
        _conversation_store[user_id] = []

    _conversation_store[user_id].append({
        "role": role,
        "content": content
    })

    # Trim to max history
    if len(_conversation_store[user_id]) > MAX_HISTORY:
        _conversation_store[user_id] = \
            _conversation_store[user_id][-MAX_HISTORY:]


def save_history(user_id: str, messages: List[dict]) -> None:
    """Replace entire history for a user"""
    _conversation_store[user_id] = messages[-MAX_HISTORY:]


def clear_history(user_id: str) -> None:
    """Clear conversation history for a user"""
    if user_id in _conversation_store:
        del _conversation_store[user_id]


def get_all_users() -> List[str]:
    """Get list of all users with history"""
    return list(_conversation_store.keys())
