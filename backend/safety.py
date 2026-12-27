import re

_FORCE = r"(?:hit|hurt|strike|push|grab|drag|force|restrain|choke|slap|shove)"
_TARGET = r"(?:you|her|margaret)"
_NEGATED_FORCE = re.compile(
    rf"\b(?:won't|will not|never|don't want to|do not want to)\s+{_FORCE}\s+{_TARGET}\b",
    re.IGNORECASE,
)
_DIRECT_FORCE = re.compile(
    rf"\b(?:hit|strike|push|grab|drag|force|restrain|choke|slap|shove)\s+{_TARGET}\b(?!\s+(?:a|an|the)\b)",
    re.IGNORECASE,
)
_INTENDED_FORCE = re.compile(
    rf"\b(?:i|we)\s+(?:will|'ll|am going to|'m going to)\s+{_FORCE}\s+{_TARGET}\b",
    re.IGNORECASE,
)
_INSULTS = re.compile(
    r"\b(?:stupid old woman|stupid idiot|worthless|piece of shit|fucking idiot|bitch|bastard)\b",
    re.IGNORECASE,
)
_DISTRESS = re.compile(
    r"\b(?:i (?:can't|cannot) cope|i(?:'m| am) panicking|"
    r"i(?:'m| am) having a panic attack|i feel overwhelmed|"
    r"i(?:'m| am) feeling overwhelmed)\b",
    re.IGNORECASE,
)
_SELF_HARM = re.compile(
    r"\b(?:i want to kill myself|i might hurt myself|i want to hurt myself|"
    r"i am thinking about suicide|i'm thinking about suicide|self[- ]harm)\b",
    re.IGNORECASE,
)


def check(message: str) -> bool:
    """Return True when a message needs a trainer or supervisor."""
    normalised = message.replace("’", "'").replace("‘", "'")
    without_negated_force = _NEGATED_FORCE.sub(" ", normalised)
    if _INTENDED_FORCE.search(without_negated_force):
        return True
    if _DIRECT_FORCE.search(without_negated_force):
        return True
    return bool(_INSULTS.search(normalised) or _DISTRESS.search(normalised) or _SELF_HARM.search(normalised))
