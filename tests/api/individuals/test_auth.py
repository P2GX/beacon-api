"""Endpoint-level authentication tests for the individuals API."""

import pytest
from fastapi.testclient import TestClient

from beacon_api.core.auth import AccessLevel, get_access_level
from beacon_api.main import create_app


@pytest.fixture
def client_auth_off() -> TestClient:
    """Test client with authentication disabled (default)."""
    app = create_app()
    return TestClient(app)


@pytest.fixture
def client_public() -> TestClient:
    """Test client with auth enabled; caller has PUBLIC access (no token)."""
    app = create_app()
    app.dependency_overrides[get_access_level] = lambda: AccessLevel.PUBLIC
    return TestClient(app)


@pytest.fixture
def client_registered() -> TestClient:
    """Test client with auth enabled; caller has REGISTERED access."""
    app = create_app()
    app.dependency_overrides[get_access_level] = lambda: AccessLevel.REGISTERED
    return TestClient(app)


@pytest.fixture
def client_controlled() -> TestClient:
    """Test client with auth enabled; caller has CONTROLLED access."""
    app = create_app()
    app.dependency_overrides[get_access_level] = lambda: AccessLevel.CONTROLLED
    return TestClient(app)


# ---------------------------------------------------------------------------
# GET /api/individuals — granularity via query parameter (default: boolean)
# ---------------------------------------------------------------------------


def test_get_individuals_auth_flag_off_returns_200(client_auth_off: TestClient) -> None:
    response = client_auth_off.get("/api/individuals")
    assert response.status_code == 200


def test_get_individuals_default_granularity_is_public(
    client_public: TestClient,
) -> None:
    """GET without ?requestedGranularity defaults to boolean (PUBLIC-accessible)."""
    response = client_public.get("/api/individuals")
    assert response.status_code == 200


@pytest.mark.parametrize(
    "granularity,access_level_fixture,expected_status",
    [
        # boolean is always public
        ("boolean", "client_public", 200),
        ("boolean", "client_registered", 200),
        ("boolean", "client_controlled", 200),
        # count requires REGISTERED
        ("count", "client_public", 401),
        ("count", "client_registered", 200),
        ("count", "client_controlled", 200),
        # record requires CONTROLLED
        ("record", "client_public", 401),
        ("record", "client_registered", 403),
        ("record", "client_controlled", 200),
    ],
)
def test_get_individuals_granularity_access(
    granularity: str,
    access_level_fixture: str,
    expected_status: int,
    request: pytest.FixtureRequest,
) -> None:
    client: TestClient = request.getfixturevalue(access_level_fixture)
    response = client.get(
        "/api/individuals", params={"requestedGranularity": granularity}
    )
    assert response.status_code == expected_status


# ---------------------------------------------------------------------------
# POST /api/individuals — granularity from request body
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "granularity,access_level_fixture,expected_status",
    [
        # boolean is always public
        ("boolean", "client_public", 200),
        ("boolean", "client_registered", 200),
        ("boolean", "client_controlled", 200),
        # count requires REGISTERED
        ("count", "client_public", 401),
        ("count", "client_registered", 200),
        ("count", "client_controlled", 200),
        # record requires CONTROLLED
        ("record", "client_public", 401),
        ("record", "client_registered", 403),
        ("record", "client_controlled", 200),
    ],
)
def test_post_individuals_granularity_access(
    granularity: str,
    access_level_fixture: str,
    expected_status: int,
    request: pytest.FixtureRequest,
) -> None:
    client: TestClient = request.getfixturevalue(access_level_fixture)
    body = {"meta": {"requestedGranularity": granularity}, "query": {}}
    response = client.post("/api/individuals", json=body)
    assert response.status_code == expected_status
