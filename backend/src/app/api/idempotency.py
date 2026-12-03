import hashlib
import json
from typing import Annotated
from uuid import UUID

from fastapi import Header
from pydantic import StringConstraints, TypeAdapter
from pydantic.json_schema import SkipJsonSchema

from app.core.idempotency import IdempotencyKey

body_serializer = TypeAdapter(object)
UUID_PATTERN = r"^[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$"

CreateKey = Annotated[
    Annotated[str, StringConstraints(pattern=UUID_PATTERN)] | SkipJsonSchema[None],
    Header(
        alias="Idempotency-Key",
        description="Reuse this UUID when retrying the same creation request.",
    ),
]


def creation_attempt(key: str | None, body: object) -> IdempotencyKey | None:
    if key is None:
        return None
    normalized = body_serializer.dump_python(body, mode="json")
    serialized = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return IdempotencyKey(UUID(key), hashlib.sha256(serialized.encode()).hexdigest())
