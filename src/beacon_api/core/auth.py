"""GA4GH Beacon v2 JWT authentication and access level enforcement."""

from __future__ import annotations

import logging
from enum import IntEnum
from functools import lru_cache
from typing import Annotated, Any, Protocol, runtime_checkable

import jwt
from fastapi import Depends, HTTPException, Request
from jwt import PyJWKClient, PyJWTError

from beacon_api.core.config import Settings, get_settings
from beacon_api.models.request import RequestedGranularity

logger = logging.getLogger(__name__)


class AccessLevel(IntEnum):
    """GA4GH Beacon v2 access levels.

    Levels are ordered so that ``>=`` comparisons work naturally:
    CONTROLLED > REGISTERED > PUBLIC.
    """

    PUBLIC = 0
    REGISTERED = 1
    CONTROLLED = 2


GRANULARITY_REQUIREMENTS: dict[RequestedGranularity, AccessLevel] = {
    RequestedGranularity.BOOLEAN: AccessLevel.PUBLIC,
    RequestedGranularity.COUNT: AccessLevel.REGISTERED,
    RequestedGranularity.RECORD: AccessLevel.CONTROLLED,
}


# ---------------------------------------------------------------------------
# Access resolver protocol and built-in implementations
# ---------------------------------------------------------------------------


@runtime_checkable
class AccessResolver(Protocol):
    """Contract for mapping JWT claims to a Beacon access level.

    Implementations inspect decoded JWT claims and return the appropriate
    ``AccessLevel``.  The ``settings`` parameter is provided so resolvers
    can read any configuration they need without hard-coding values.
    """

    def resolve(self, claims: dict[str, Any], settings: Settings) -> AccessLevel: ...


class ClaimResolver:
    """Resolve access level by traversing a configurable dot-path claim.

    Walks the claim hierarchy specified by ``auth_access_claim_path``
    (e.g. ``realm_access.roles``) and checks whether the leaf value or
    list contains ``auth_controlled_access_value``.  Grants CONTROLLED
    on match, REGISTERED otherwise.

    Raises:
        ValueError: If required settings are missing.
    """

    def resolve(self, claims: dict[str, Any], settings: Settings) -> AccessLevel:
        if not settings.auth_access_claim_path:
            raise ValueError(
                "AUTH_ACCESS_CLAIM_PATH must be configured "
                "when using the 'claim' resolver"
            )
        if not settings.auth_controlled_access_value:
            raise ValueError(
                "AUTH_CONTROLLED_ACCESS_VALUE must be configured "
                "when using the 'claim' resolver"
            )

        value = _traverse_claims(claims, settings.auth_access_claim_path)
        target = settings.auth_controlled_access_value

        if isinstance(value, list):
            if target in value:
                return AccessLevel.CONTROLLED
        elif isinstance(value, str):
            if value == target or target in value.split():
                return AccessLevel.CONTROLLED

        return AccessLevel.REGISTERED


class TokenResolver:
    """Grant REGISTERED access for any valid token.

    The simplest strategy: a valid JWT means the caller is authenticated
    (REGISTERED), no claim inspection needed.  CONTROLLED is never granted.
    """

    def resolve(self, claims: dict[str, Any], settings: Settings) -> AccessLevel:
        return AccessLevel.REGISTERED


def _traverse_claims(claims: dict[str, Any], path: str) -> Any:
    """Walk a dot-delimited path through a nested claims dict.

    Args:
        claims: Decoded JWT claims.
        path: Dot-delimited path (e.g. ``realm_access.roles``).

    Returns:
        The value at the path, or ``None`` if any segment is missing.
    """
    current: Any = claims
    for segment in path.split("."):
        if isinstance(current, dict):
            current = current.get(segment)
        else:
            return None
    return current


# ---------------------------------------------------------------------------
# Resolver registry and factory
# ---------------------------------------------------------------------------

_RESOLVER_REGISTRY: dict[str, type[AccessResolver]] = {
    "claim": ClaimResolver,
    "token": TokenResolver,
}


@lru_cache(maxsize=1)
def get_access_resolver(resolver_name: str | None = None) -> AccessResolver:
    """Return the configured access resolver instance.

    Args:
        resolver_name: Override for the resolver name.  When ``None``
            the value is read from settings.

    Returns:
        An ``AccessResolver`` instance.

    Raises:
        ValueError: If the resolver name is not in the registry.
    """
    name = resolver_name or get_settings().auth_access_resolver
    resolver_cls = _RESOLVER_REGISTRY.get(name)
    if resolver_cls is None:
        available = ", ".join(sorted(_RESOLVER_REGISTRY))
        raise ValueError(
            f"Unknown access resolver '{name}'. Available resolvers: {available}"
        )
    return resolver_cls()


# ---------------------------------------------------------------------------
# JWT verification (unchanged)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=4)
def _jwks_client(jwks_uri: str) -> PyJWKClient:
    """Return a cached JWKS client for the given URI.

    Args:
        jwks_uri: The JWKS endpoint URL.

    Returns:
        A PyJWKClient instance that caches public keys.
    """
    return PyJWKClient(jwks_uri)


def verify_jwt(token: str, settings: Settings) -> dict[str, Any]:
    """Verify a JWT Bearer token and return its decoded claims.

    Args:
        token: The raw JWT string (without the ``Bearer `` prefix).
        settings: Application settings.

    Returns:
        Decoded JWT claims as a dictionary.

    Raises:
        ValueError: If ``auth_jwks_uri`` is not configured.
        jwt.exceptions.PyJWTError: If the token is invalid, expired, or
            fails signature verification.
    """
    if not settings.auth_jwks_uri:
        raise ValueError(
            "AUTH_JWKS_URI must be configured when authentication is enabled"
        )

    client = _jwks_client(settings.auth_jwks_uri)
    signing_key = client.get_signing_key_from_jwt(token)

    options: dict[str, Any] = {}
    if not settings.auth_jwt_audience:
        options["verify_aud"] = False

    return jwt.decode(
        token,
        signing_key.key,
        algorithms=["RS256", "ES256"],
        issuer=settings.auth_jwt_issuer,
        audience=settings.auth_jwt_audience,
        options=options,
    )


# ---------------------------------------------------------------------------
# FastAPI dependencies
# ---------------------------------------------------------------------------


async def get_access_level(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
) -> AccessLevel:
    """FastAPI dependency that resolves the caller's GA4GH access level.

    When authentication is disabled (``auth.enabled=False``) every caller
    receives CONTROLLED access so all endpoints behave as today.

    When enabled:
    - No ``Authorization`` header → PUBLIC
    - Valid JWT → resolver determines REGISTERED or CONTROLLED
    - Invalid / expired JWT → 401

    Args:
        request: The incoming FastAPI request.
        settings: Application settings.

    Returns:
        The resolved AccessLevel for this request.

    Raises:
        HTTPException: 401 for malformed or invalid tokens.
    """
    if not settings.auth_enabled:
        logger.debug("Auth disabled, granting CONTROLLED")
        return AccessLevel.CONTROLLED

    header = request.headers.get("Authorization", "")
    if not header:
        logger.debug("No Authorization header, granting PUBLIC")
        return AccessLevel.PUBLIC

    if not header.startswith("Bearer "):
        logger.info("Malformed Authorization header: %s", header[:20])
        raise HTTPException(
            status_code=401,
            detail="Invalid Authorization header format — expected 'Bearer <token>'",
        )

    token = header.removeprefix("Bearer ")
    try:
        claims = verify_jwt(token, settings)
        logger.info("Decoded JWT claims: %s", claims)
        resolver = get_access_resolver(settings.auth_access_resolver)
        level = resolver.resolve(claims, settings)
        logger.info(
            "Resolved access level %s for %s", level.name, request.url.path
        )
        return level
    except PyJWTError as exc:
        logger.info("JWT verification failed: %s", exc)
        raise HTTPException(status_code=401, detail=f"Invalid token: {exc}") from exc


def check_granularity_access(
    granularity: RequestedGranularity,
    access_level: AccessLevel,
) -> None:
    """Raise an HTTP error if the access level does not permit the granularity.

    Args:
        granularity: The requested response granularity.
        access_level: The caller's resolved access level.

    Raises:
        HTTPException: 401 when the caller is unauthenticated and the
            granularity requires authentication.  403 when the caller is
            authenticated but does not have a sufficient access level.
    """
    required = GRANULARITY_REQUIREMENTS[granularity]
    if access_level >= required:
        return
    if access_level == AccessLevel.PUBLIC:
        raise HTTPException(
            status_code=401,
            detail=(
                f"Authentication required: '{granularity.value}' granularity "
                f"requires at least {required.name} access"
            ),
        )
    raise HTTPException(
        status_code=403,
        detail=(
            f"Insufficient access level: '{granularity.value}' granularity "
            f"requires {required.name} access, but caller has {access_level.name}"
        ),
    )


# Typed dependency alias for clean endpoint signatures
AccessLevelDep = Annotated[AccessLevel, Depends(get_access_level)]
