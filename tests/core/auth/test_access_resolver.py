"""Tests for access resolvers in beacon_api.core.auth."""

import pytest

from beacon_api.core.auth import (
    AccessLevel,
    AccessResolver,
    ClaimResolver,
    TokenResolver,
    get_access_resolver,
)
from beacon_api.core.config import Settings


@pytest.fixture(autouse=True)
def clear_resolver_cache() -> None:
    """Clear the factory cache between tests."""
    get_access_resolver.cache_clear()


# ---------------------------------------------------------------------------
# Protocol conformance
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("cls", [ClaimResolver, TokenResolver])
def test_resolvers_implement_protocol(cls: type) -> None:
    assert isinstance(cls(), AccessResolver)


# ---------------------------------------------------------------------------
# ClaimResolver
# ---------------------------------------------------------------------------


class TestClaimResolver:
    @pytest.fixture
    def resolver(self) -> ClaimResolver:
        return ClaimResolver()

    @pytest.fixture
    def settings(self) -> Settings:
        return Settings(
            auth_enabled=True,
            auth_jwks_uri="https://example.com/.well-known/jwks.json",
            auth_access_resolver="claim",
            auth_access_claim_path="permissions",
            auth_controlled_access_value="controlled_access",
        )

    def test_flat_claim_list_match(
        self, resolver: ClaimResolver, settings: Settings
    ) -> None:
        claims = {"permissions": ["read", "controlled_access"]}
        assert resolver.resolve(claims, settings) == AccessLevel.CONTROLLED

    def test_flat_claim_list_no_match(
        self, resolver: ClaimResolver, settings: Settings
    ) -> None:
        claims = {"permissions": ["read", "write"]}
        assert resolver.resolve(claims, settings) == AccessLevel.REGISTERED

    def test_nested_claim_path(self, resolver: ClaimResolver) -> None:
        settings = Settings(
            auth_enabled=True,
            auth_jwks_uri="https://example.com/.well-known/jwks.json",
            auth_access_resolver="claim",
            auth_access_claim_path="realm_access.roles",
            auth_controlled_access_value="beacon_controlled",
        )
        claims = {"realm_access": {"roles": ["user", "beacon_controlled"]}}
        assert resolver.resolve(claims, settings) == AccessLevel.CONTROLLED

    def test_nested_claim_path_no_match(self, resolver: ClaimResolver) -> None:
        settings = Settings(
            auth_enabled=True,
            auth_jwks_uri="https://example.com/.well-known/jwks.json",
            auth_access_resolver="claim",
            auth_access_claim_path="realm_access.roles",
            auth_controlled_access_value="beacon_controlled",
        )
        claims = {"realm_access": {"roles": ["user"]}}
        assert resolver.resolve(claims, settings) == AccessLevel.REGISTERED

    def test_string_claim_exact_match(self, resolver: ClaimResolver) -> None:
        settings = Settings(
            auth_enabled=True,
            auth_jwks_uri="https://example.com/.well-known/jwks.json",
            auth_access_resolver="claim",
            auth_access_claim_path="role",
            auth_controlled_access_value="admin",
        )
        claims = {"role": "admin"}
        assert resolver.resolve(claims, settings) == AccessLevel.CONTROLLED

    def test_string_claim_space_delimited(self, resolver: ClaimResolver) -> None:
        settings = Settings(
            auth_enabled=True,
            auth_jwks_uri="https://example.com/.well-known/jwks.json",
            auth_access_resolver="claim",
            auth_access_claim_path="role",
            auth_controlled_access_value="admin",
        )
        claims = {"role": "user admin editor"}
        assert resolver.resolve(claims, settings) == AccessLevel.CONTROLLED

    def test_missing_claim_path_returns_registered(
        self, resolver: ClaimResolver, settings: Settings
    ) -> None:
        claims = {"sub": "user-1"}
        assert resolver.resolve(claims, settings) == AccessLevel.REGISTERED

    def test_missing_intermediate_path_returns_registered(
        self, resolver: ClaimResolver
    ) -> None:
        settings = Settings(
            auth_enabled=True,
            auth_jwks_uri="https://example.com/.well-known/jwks.json",
            auth_access_resolver="claim",
            auth_access_claim_path="realm_access.roles",
            auth_controlled_access_value="admin",
        )
        claims = {"other_claim": "value"}
        assert resolver.resolve(claims, settings) == AccessLevel.REGISTERED

    def test_raises_without_claim_path_setting(self, resolver: ClaimResolver) -> None:
        settings = Settings(
            auth_enabled=True,
            auth_jwks_uri="https://example.com/.well-known/jwks.json",
            auth_access_resolver="claim",
            auth_access_claim_path=None,
            auth_controlled_access_value="controlled",
        )
        with pytest.raises(ValueError, match="AUTH_ACCESS_CLAIM_PATH"):
            resolver.resolve({"sub": "user-1"}, settings)

    def test_raises_without_controlled_access_value_setting(
        self, resolver: ClaimResolver
    ) -> None:
        settings = Settings(
            auth_enabled=True,
            auth_jwks_uri="https://example.com/.well-known/jwks.json",
            auth_access_resolver="claim",
            auth_access_claim_path="permissions",
            auth_controlled_access_value=None,
        )
        with pytest.raises(ValueError, match="AUTH_CONTROLLED_ACCESS_VALUE"):
            resolver.resolve({"sub": "user-1"}, settings)


# ---------------------------------------------------------------------------
# TokenResolver
# ---------------------------------------------------------------------------


class TestTokenResolver:
    @pytest.fixture
    def settings(self) -> Settings:
        return Settings(
            auth_enabled=True,
            auth_jwks_uri="https://example.com/.well-known/jwks.json",
            auth_access_resolver="token",
        )

    @pytest.fixture
    def resolver(self) -> TokenResolver:
        return TokenResolver()

    def test_always_returns_registered(
        self, resolver: TokenResolver, settings: Settings
    ) -> None:
        assert resolver.resolve({"sub": "user-1"}, settings) == AccessLevel.REGISTERED

    def test_ignores_scope_claim(
        self, resolver: TokenResolver, settings: Settings
    ) -> None:
        claims = {"sub": "user-1", "scope": "controlled_access"}
        assert resolver.resolve(claims, settings) == AccessLevel.REGISTERED


# ---------------------------------------------------------------------------
# get_access_resolver factory
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "name,expected_type",
    [
        ("claim", ClaimResolver),
        ("token", TokenResolver),
    ],
)
def test_factory_returns_correct_resolver(name: str, expected_type: type) -> None:
    get_access_resolver.cache_clear()
    resolver = get_access_resolver(name)
    assert isinstance(resolver, expected_type)


def test_factory_raises_on_unknown_name() -> None:
    with pytest.raises(ValueError, match="Unknown access resolver 'bogus'"):
        get_access_resolver("bogus")


def test_factory_reads_from_settings_when_no_override() -> None:
    """Factory uses settings.auth_access_resolver when called with None."""
    resolver = get_access_resolver(None)
    # Default setting is "claim"
    assert isinstance(resolver, ClaimResolver)
