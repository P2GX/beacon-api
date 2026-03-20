"""Tests for access level checking logic in beacon_api.core.auth."""

import pytest
from fastapi import HTTPException

from beacon_api.core.auth import AccessLevel, check_granularity_access
from beacon_api.models.request import RequestedGranularity


@pytest.mark.parametrize(
    "granularity,access_level,expected_status",
    [
        # PUBLIC can only access boolean
        (RequestedGranularity.BOOLEAN, AccessLevel.PUBLIC, None),
        (RequestedGranularity.COUNT, AccessLevel.PUBLIC, 401),
        (RequestedGranularity.RECORD, AccessLevel.PUBLIC, 401),
        # REGISTERED can access boolean and count
        (RequestedGranularity.BOOLEAN, AccessLevel.REGISTERED, None),
        (RequestedGranularity.COUNT, AccessLevel.REGISTERED, None),
        (RequestedGranularity.RECORD, AccessLevel.REGISTERED, 403),
        # CONTROLLED can access everything
        (RequestedGranularity.BOOLEAN, AccessLevel.CONTROLLED, None),
        (RequestedGranularity.COUNT, AccessLevel.CONTROLLED, None),
        (RequestedGranularity.RECORD, AccessLevel.CONTROLLED, None),
    ],
)
def test_check_granularity_access(
    granularity: RequestedGranularity,
    access_level: AccessLevel,
    expected_status: int | None,
) -> None:
    if expected_status is None:
        check_granularity_access(granularity, access_level)  # must not raise
    else:
        with pytest.raises(HTTPException) as exc_info:
            check_granularity_access(granularity, access_level)
        assert exc_info.value.status_code == expected_status


def test_check_granularity_access_401_message_mentions_authentication() -> None:
    with pytest.raises(HTTPException) as exc_info:
        check_granularity_access(RequestedGranularity.COUNT, AccessLevel.PUBLIC)
    assert "Authentication required" in exc_info.value.detail


def test_check_granularity_access_403_message_mentions_access_level() -> None:
    with pytest.raises(HTTPException) as exc_info:
        check_granularity_access(RequestedGranularity.RECORD, AccessLevel.REGISTERED)
    assert "CONTROLLED" in exc_info.value.detail
