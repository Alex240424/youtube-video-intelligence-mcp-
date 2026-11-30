"""Unit tests for Auth and Token Manager (Task T-18, NFR-SEC-1, IF-10..12, TQ-4)."""

import unittest
from youtube_mcp.auth import TokenManager, READ_SCOPES, WRITE_SCOPES
from youtube_mcp.models import DomainError, ErrorCode


class TestAuthTokenManager(unittest.TestCase):
    """Test suite for OAuth scope validation, injected clock expiry, and secret shielding."""

    def test_scope_definitions_conform_to_least_privilege(self):
        # Must request only youtube.readonly for read
        self.assertIn("https://www.googleapis.com/auth/youtube.readonly", READ_SCOPES)
        self.assertNotIn("https://www.googleapis.com/auth/youtube", READ_SCOPES)

        # Write scope has full youtube scope
        self.assertIn("https://www.googleapis.com/auth/youtube", WRITE_SCOPES)

    def test_injected_clock_detects_token_expiry(self):
        current_time = 1000.0

        def fake_clock():
            return current_time

        manager = TokenManager(
            access_token="mock_access_token_123",
            refresh_token="mock_refresh_token_456",
            expires_at=1050.0,  # Valid for 50 seconds
            clock=fake_clock,
        )

        # Token is currently valid
        token = manager.get_access_token(required_scope="read")
        self.assertEqual(token, "mock_access_token_123")

        # Advance clock past expiry
        current_time = 1100.0

        # Without mock refresh capability, must return REAUTH_REQUIRED (IF-12, TQ-4)
        with self.assertRaises(DomainError) as ctx:
            manager.get_access_token(required_scope="read")
        self.assertEqual(ctx.exception.code, ErrorCode.REAUTH_REQUIRED.value)

    def test_tokens_never_leaked_in_str_or_repr(self):
        secret_token = "secret_bearer_token_xyz_987"
        manager = TokenManager(
            access_token=secret_token,
            refresh_token="secret_refresh_abc_123",
            expires_at=2000.0,
        )

        # String representations must redact secrets
        repr_str = repr(manager)
        str_str = str(manager)

        self.assertNotIn(secret_token, repr_str)
        self.assertNotIn(secret_token, str_str)
        self.assertIn("[REDACTED]", repr_str)


if __name__ == "__main__":
    unittest.main()
