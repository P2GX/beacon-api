"""Tests for JWT verification logic in beacon_api.core.auth."""

from unittest.mock import MagicMock, patch

import pytest

from beacon_api.core.auth import _jwks_client, verify_jwt
from beacon_api.core.config import Settings


@pytest.fixture
def auth_settings() -> Settings:
    return Settings(
        auth_enabled=True,
        auth_jwks_uri="https://example.com/.well-known/jwks.json",
        auth_jwt_issuer="https://example.com",
        auth_jwt_audience="beacon-api",
    )


@pytest.fixture(autouse=True)
def clear_jwks_cache() -> None:
    """Clear the lru_cache between tests to avoid stale clients."""
    _jwks_client.cache_clear()


def _make_signing_key(public_key: object) -> MagicMock:
    key = MagicMock()
    key.key = public_key
    return key


# ---------------------------------------------------------------------------
# verify_jwt
# ---------------------------------------------------------------------------


def test_verify_jwt_raises_when_jwks_uri_missing() -> None:
    settings = Settings(auth_enabled=True, auth_jwks_uri=None)
    with pytest.raises(ValueError, match="AUTH_JWKS_URI"):
        verify_jwt("any.token.here", settings)


@patch("beacon_api.core.auth._jwks_client")
@patch("beacon_api.core.auth.jwt.decode")
def test_verify_jwt_returns_claims_on_valid_token(
    mock_decode: MagicMock,
    mock_client_factory: MagicMock,
    auth_settings: Settings,
) -> None:
    expected_claims = {
        "sub": "user-1",
        "scope": "openid",
        "iss": auth_settings.auth_jwt_issuer,
    }
    mock_decode.return_value = expected_claims

    mock_client = MagicMock()
    mock_client.get_signing_key_from_jwt.return_value = _make_signing_key("fake-key")
    mock_client_factory.return_value = mock_client

    claims = verify_jwt("valid.jwt.token", auth_settings)

    assert claims == expected_claims
    mock_client.get_signing_key_from_jwt.assert_called_once_with("valid.jwt.token")
    mock_decode.assert_called_once()


@patch("beacon_api.core.auth._jwks_client")
@patch("beacon_api.core.auth.jwt.decode")
def test_verify_jwt_no_audience_check_when_audience_not_configured(
    mock_decode: MagicMock,
    mock_client_factory: MagicMock,
) -> None:
    settings = Settings(
        auth_enabled=True,
        auth_jwks_uri="https://example.com/.well-known/jwks.json",
        auth_jwt_audience=None,
    )
    mock_decode.return_value = {"sub": "user-1"}
    mock_client = MagicMock()
    mock_client.get_signing_key_from_jwt.return_value = _make_signing_key("fake-key")
    mock_client_factory.return_value = mock_client

    verify_jwt("valid.jwt.token", settings)

    _, kwargs = mock_decode.call_args
    assert kwargs["options"].get("verify_aud") is False


@patch("beacon_api.core.auth._jwks_client")
def test_verify_jwt_propagates_pyjwt_error(
    mock_client_factory: MagicMock,
    auth_settings: Settings,
) -> None:
    import jwt as pyjwt

    mock_client = MagicMock()
    mock_client.get_signing_key_from_jwt.side_effect = pyjwt.InvalidTokenError(
        "bad sig"
    )
    mock_client_factory.return_value = mock_client

    with pytest.raises(pyjwt.InvalidTokenError):
        verify_jwt("bad.jwt.token", auth_settings)
