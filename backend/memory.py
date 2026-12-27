from collections import defaultdict

Message = dict[str, str]
_sessions: dict[str, list[Message]] = defaultdict(list)
_paused_sessions: set[str] = set()


def get(session_id: str) -> list[Message]:
    """Return the message history for a session."""
    return _sessions[session_id]


def append(session_id: str, message: Message) -> None:
    """Add one message to a session's full history."""
    _sessions[session_id].append(message)


def exists(session_id: str) -> bool:
    return session_id in _sessions


def pause(session_id: str) -> None:
    _paused_sessions.add(session_id)


def is_paused(session_id: str) -> bool:
    return session_id in _paused_sessions
