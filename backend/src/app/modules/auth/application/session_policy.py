from dataclasses import dataclass
from hashlib import sha256


@dataclass(frozen=True, slots=True)
class SessionPolicy:
    cookie_ttl_seconds: int
    bearer_ttl_seconds: int


def session_token_hash(token: str) -> str:
    return sha256(token.encode()).hexdigest()
