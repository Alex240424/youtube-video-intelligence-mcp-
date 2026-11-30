import logging

import pytest

from yt_mcp.auth.token_store import RedactingFilter


@pytest.mark.parametrize(
    "secret",
    [
        "ya" + "29.accessToken123",
        "1/" + "/refreshToken_ABC-123",
        "AI" + "zaApiKey_123",
    ],
)
def test_redacts_secrets_from_log_message(secret):
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="test.py",
        lineno=1,
        msg=f"Credential received: {secret}",
        args=(),
        exc_info=None,
    )

    RedactingFilter().filter(record)

    assert secret not in record.getMessage()
    assert "[REDACTED_SECRET]" in record.getMessage()


def test_redacts_secrets_from_tuple_arguments():
    secret = "ya" + "29.accessToken123"

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="test.py",
        lineno=1,
        msg="Authentication failed: %s",
        args=(secret,),
        exc_info=None,
    )

    RedactingFilter().filter(record)

    assert secret not in record.getMessage()
    assert "[REDACTED_SECRET]" in record.getMessage()


def test_redacts_secrets_from_dictionary_arguments():
    secret = "1/" + "/refreshToken_ABC-123"

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="test.py",
        lineno=1,
        msg="Authentication failed: %(credential)s",
        args=({"credential": secret},),
        exc_info=None,
    )

    RedactingFilter().filter(record)

    assert secret not in record.getMessage()
    assert "[REDACTED_SECRET]" in record.getMessage()


def test_redacts_multiple_secret_types_in_one_message():
    secrets = [
        "ya" + "29.accessToken123",
        "1/" + "/refreshToken_ABC-123",
        "AI" + "zaApiKey_123",
    ]

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="test.py",
        lineno=1,
        msg=" ".join(secrets),
        args=(),
        exc_info=None,
    )

    RedactingFilter().filter(record)

    message = record.getMessage()

    for secret in secrets:
        assert secret not in message

    assert message.count("[REDACTED_SECRET]") == 3


def test_preserves_messages_without_secrets():
    message = "Authentication completed successfully."

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="test.py",
        lineno=1,
        msg=message,
        args=(),
        exc_info=None,
    )

    RedactingFilter().filter(record)

    assert record.getMessage() == message
