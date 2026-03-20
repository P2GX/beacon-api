"""Application configuration using Pydantic Settings."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # API Configuration
    api_version: str = Field(default="v2.0", description="Beacon API version")
    environment: str = Field(
        default="dev",
        description="Environment: prod, test, dev, or staging",
    )

    # Beacon Information
    beacon_id: str = Field(
        default="org.example.beacon",
        description="Unique identifier for this Beacon",
    )
    beacon_name: str = Field(
        default="Beacon Skeleton",
        description="Human-readable name for this Beacon",
    )
    beacon_description: str | None = Field(
        default="A skeleton implementation of the GA4GH Beacon v2 API",
        description="Description of this Beacon",
    )
    beacon_version: str | None = Field(
        default="0.1.0",
        description="Version of this Beacon implementation",
    )
    beacon_welcome_url: str | None = Field(
        default=None,
        description="Welcome page URL",
    )
    beacon_alternative_url: str | None = Field(
        default=None,
        description="Alternative URL for this Beacon",
    )
    beacon_create_date_time: str | None = Field(
        default=None,
        description="Beacon creation date and time (ISO 8601 format)",
    )
    beacon_update_date_time: str | None = Field(
        default=None,
        description="Beacon last update date and time (ISO 8601 format)",
    )

    # Organization Information
    organization_id: str = Field(
        default="org.example",
        description="Organization identifier",
    )
    organization_name: str = Field(
        default="Example Organization",
        description="Organization name",
    )
    organization_description: str | None = Field(
        default="An example organization running a Beacon",
        description="Organization description",
    )
    organization_address: str | None = Field(
        default=None,
        description="Organization address",
    )
    organization_welcome_url: str | None = Field(
        default=None,
        description="Organization welcome page URL",
    )
    organization_contact_url: str | None = Field(
        default=None,
        description="Organization contact information URL",
    )
    organization_logo_url: str | None = Field(
        default=None,
        description="Organization logo URL",
    )

    # Server Configuration
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, ge=1, le=65535, description="Server port")
    reload: bool = Field(
        default=False,
        description="Enable auto-reload for development",
    )
    log_level: str = Field(
        default="info",
        description="Logging level",
    )

    # CORS Configuration
    cors_origins: list[str] = Field(
        default=["*"],
        description="List of allowed CORS origins",
    )
    cors_allow_credentials: bool = Field(
        default=True,
        description="Allow credentials in CORS requests",
    )
    cors_allow_methods: list[str] = Field(
        default=["*"],
        description="Allowed HTTP methods for CORS",
    )
    cors_allow_headers: list[str] = Field(
        default=["*"],
        description="Allowed headers for CORS",
    )

    # Authentication Configuration
    auth_enabled: bool = Field(
        default=False,
        description="Enable JWT authentication enforcement",
    )
    auth_jwks_uri: str | None = Field(
        default=None,
        description="JWKS endpoint URI for JWT public key fetching",
    )
    auth_jwt_issuer: str | None = Field(
        default=None,
        description="Expected JWT issuer claim (iss)",
    )
    auth_jwt_audience: str | None = Field(
        default=None,
        description="Expected JWT audience claim (aud)",
    )
    auth_access_resolver: str = Field(
        default="claim",
        description=(
            "Strategy for resolving JWT claims to an access level. "
            "Built-in: 'claim', 'token'"
        ),
    )
    auth_access_claim_path: str | None = Field(
        default=None,
        description=(
            "Dot-delimited claim path for the 'claim' resolver "
            "(e.g. 'permissions', 'realm_access.roles')"
        ),
    )
    auth_controlled_access_value: str | None = Field(
        default=None,
        description=(
            "Claim value that grants CONTROLLED access when using the 'claim' resolver"
        ),
    )


@lru_cache
def get_settings() -> Settings:
    """
    Get application settings (cached).

    Returns:
        Settings instance
    """
    return Settings()
