import re
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import pytest

from app.modules.auth.application.errors import InvalidCredentials
from app.modules.auth.infrastructure.telegram_verifier import TelegramInitDataVerifier

BOT_TOKEN = "123456:example-test-token"
NOW = datetime(2026, 12, 2, 12, tzinfo=UTC)
PAYLOAD = {
    "user": '{"id":4294967297,"first_name":"Ada","last_name":"Lovelace","username":"ada"}',
    "signature": "example-base64url-signature",
    "auth_date": str(int(NOW.timestamp())),
    "query_id": "AAExample",
    "hash": "82f38bae6cdd70abe310354dbaa93644414e53397ecdee74ce6dcdcde0fa3087",
}


def test_verifies_signed_fields_and_retains_only_profile_attributes() -> None:
    verifier = TelegramInitDataVerifier(BOT_TOKEN, max_age_seconds=300)

    identity = verifier.verify(urlencode(PAYLOAD), NOW)

    assert identity.subject == "4294967297"
    assert identity.display_name == "Ada Lovelace"
    assert identity.profile_data == {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "username": "ada",
    }


@pytest.mark.parametrize(
    ("signed_input", "clock_offset"),
    [
        (urlencode({**PAYLOAD, "user": PAYLOAD["user"].replace("4294967297", "7654")}), 0),
        (urlencode({**PAYLOAD, "signature": "altered-signature"}), 0),
        (urlencode(PAYLOAD) + "&auth_date=" + PAYLOAD["auth_date"], 0),
        (urlencode(PAYLOAD) + "&broken=%ff", 0),
        (urlencode(PAYLOAD), 301),
        (urlencode(PAYLOAD), -31),
    ],
)
def test_rejects_tampered_duplicate_malformed_and_stale_payloads(
    signed_input: str, clock_offset: int
) -> None:
    verifier = TelegramInitDataVerifier(BOT_TOKEN, max_age_seconds=300)

    with pytest.raises(InvalidCredentials) as error:
        verifier.verify(signed_input, NOW + timedelta(seconds=clock_offset))

    assert not re.search("example|Lovelace", str(error.value))
