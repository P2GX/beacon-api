# Beacon API Implementation Plan

> A detailed roadmap for enhancing beacon-api with production features from beacon2-pi-api

## Overview

This document outlines the specific implementation steps to transform `beacon-api` from a skeleton into a production-ready Beacon v2 API while maintaining its clean architecture and database-agnostic design.

---

## Phase 1: Beacon v2 Spec Compliance

**Goal:** Achieve full Beacon v2 specification compliance with discovery endpoints, cross-queries, and privacy features

### 1.1 Discovery Endpoints

**Current status note:** `/api/info` is already implemented in `src/beacon_api/api/info.py`.

**Checklist (files):**
- [ ] `src/beacon_api/api/service_info.py` - missing
- [x] `src/beacon_api/api/configuration.py` - implemented endpoint
- [x] `src/beacon_api/api/entry_types.py` - implemented endpoint
- [ ] `src/beacon_api/api/filtering_terms.py` - missing
- [x] `src/beacon_api/api/map.py` - implemented endpoint
- [ ] `src/beacon_api/models/service_info.py` - missing
- [ ] `src/beacon_api/models/configuration.py` - missing
- [ ] `src/beacon_api/models/entry_types.py` - missing

**Checklist (implementation steps):**

- [ ] **Service Info Endpoint** (`api/service_info.py`) - not implemented
   ```python
   # GET /api/service-info
   # Returns GA4GH Service Info format
   class ServiceInfo(BaseModel):
       id: str
       name: str
       type: ServiceType
       organization: Organization
       version: str
       environment: str
       # ... per GA4GH spec
   ```
- [x] **Configuration Endpoint** (`api/configuration.py`) - implemented, models TODO
   ```python
   # GET /api/configuration
   # Returns beacon configuration
   class BeaconConfiguration(BaseModel):
       entry_types: dict[str, EntryTypeDefinition]
       mat_index: Optional[dict]
       security_levels: list[str]
   ```
- [x] **Entry Types Endpoint** (`api/entry_types.py`) - implemented, models TODO
   ```python
   # GET /api/entry_types
   # Returns available entry types with schemas
   class EntryTypeDefinition(BaseModel):
       id: str
       name: str
       ontology_term_for_this_type: OntologyTerm
       part_of_specification: str
       default_schema: SchemaReference
   ```
- [ ] **Filtering Terms Endpoint** (`api/filtering_terms.py`) - not implemented
   ```python
   # GET /api/filtering_terms
   # Returns available filtering terms
   class FilteringTerm(BaseModel):
       type: str  # "ontology" | "alphanumeric" | "custom"
       id: str
       label: Optional[str]
       scopes: list[str]  # Which entry types this applies to

   # Add abstract service for filtering terms
   class FilteringTermsService(ABC):
       @abstractmethod
       async def get_filtering_terms(
           self, scope: Optional[str] = None
       ) -> list[FilteringTerm]:
           pass
   ```

- [x] **Map Endpoint** (`api/map.py`) - implemented
   ```python
   # GET /api/map
   # Returns endpoint map
   class BeaconMap(BaseModel):
       endpoints: dict[str, EndpointDefinition]
   ```
- [x] **Update router registration** (`api/__init__.py`) - routers registered

---

### 1.2 Privacy Features

**Checklist (files):**
- [ ] `src/beacon_api/privacy/__init__.py` - missing
- [ ] `src/beacon_api/privacy/rounding.py` - missing
- [ ] `src/beacon_api/privacy/middleware.py` - missing

**Checklist (implementation steps):**

- [ ] **Create rounding utilities** (`privacy/rounding.py`) - not implemented
   ```python
   class RoundingStrategy(StrEnum):
       NONE = "none"
       TENS = "tens"
       HUNDREDS = "hundreds"
       IMPRECISE = "imprecise"

   def round_count(count: int, strategy: RoundingStrategy, threshold: int = 10) -> int:
       """Round count based on privacy strategy."""
       match strategy:
           case RoundingStrategy.NONE:
               return count
           case RoundingStrategy.TENS:
               return (count // 10) * 10
           case RoundingStrategy.HUNDREDS:
               return (count // 100) * 100
           case RoundingStrategy.IMPRECISE:
               if count < threshold:
                   return 0  # Below threshold, report as 0
               return count
   ```

- [ ] **Create privacy middleware** (`privacy/middleware.py`) - not implemented
    - Intercept responses
    - Apply rounding to count values
    - Respect granularity settings

- [ ] **Add configuration** (`core/config.py`) - not implemented
   ```python
   class PrivacySettings(BaseSettings):
       rounding_strategy: RoundingStrategy = RoundingStrategy.NONE
       imprecise_threshold: int = 10
   ```

---

## Phase 2: Authentication & Authorization

**Goal:** Add security layer without coupling to a specific database

### 2.1 JWT Authentication & Access Levels -- COMPLETE

Implemented in `src/beacon_api/core/auth.py`. See [docs/authentication.md](authentication.md) for full details.

**What was implemented:**
- [x] JWT validation via JWKS (provider-agnostic, works with Auth0, Keycloak, Okta, etc.)
- [x] GA4GH three-tier access model (PUBLIC / REGISTERED / CONTROLLED)
- [x] Pluggable access resolvers (`claim` and `token` built-in, custom via `AccessResolver` protocol)
- [x] Configurable claim path traversal for role/permission mapping
- [x] Granularity enforcement per access level
- [x] FastAPI dependency injection (`AccessLevelDep`)
- [x] Configuration via environment variables

### 2.2 Future: Dataset-Level Permissions

Not yet implemented. Would add per-dataset, per-user access control beyond the current global access level model.

Potential scope:
- Dataset-level permission assignments
- Per-user granularity overrides
- GA4GH Visa support for federated authorization

---

### 2.3 Rate Limiting / Budget System

**Checklist (files):**
- [ ] `src/beacon_api/budget/__init__.py` - missing
- [ ] `src/beacon_api/budget/models.py` - missing
- [ ] `src/beacon_api/budget/tracker.py` - missing
- [ ] `src/beacon_api/budget/memory.py` - missing
- [ ] `src/beacon_api/budget/middleware.py` - missing

**Checklist (implementation steps):**

- [ ] **Define budget models** (`budget/models.py`) - not implemented
   ```python
   class BudgetConfig(BaseModel):
       enabled: bool = False
       per_user: bool = True
       per_ip: bool = False
       max_requests: int = 100
       time_window_seconds: int = 60

   class BudgetStatus(BaseModel):
       identifier: str  # user_id or IP
       requests_made: int
       requests_remaining: int
       reset_at: datetime
   ```

- [ ] **Create abstract budget tracker** (`budget/tracker.py`) - not implemented
   ```python
   class BudgetTracker(ABC):
       @abstractmethod
       async def check_budget(self, identifier: str) -> BudgetStatus:
           """Check remaining budget for identifier."""
           pass

       @abstractmethod
       async def consume_budget(self, identifier: str, amount: int = 1) -> BudgetStatus:
           """Consume budget and return updated status."""
           pass

       @abstractmethod
       async def reset_budget(self, identifier: str) -> None:
           """Reset budget for identifier."""
           pass
   ```

- [ ] **Create in-memory implementation** (`budget/memory.py`) - not implemented
   ```python
   class InMemoryBudgetTracker(BudgetTracker):
       """Simple in-memory budget tracker for development."""
       def __init__(self, config: BudgetConfig):
           self._budgets: dict[str, BudgetStatus] = {}
           self._config = config
   ```

- [ ] **Create rate limiting middleware** (`budget/middleware.py`) - not implemented
    - Check budget before processing request
    - Return 429 Too Many Requests when exceeded
    - Add `X-RateLimit-*` headers to responses

- [ ] **Add configuration** (`core/config.py`) - not implemented
   ```python
   class BudgetSettings(BaseSettings):
       budget_enabled: bool = False
       budget_per_user: bool = True
       budget_per_ip: bool = False
       budget_max_requests: int = 100
       budget_time_window_seconds: int = 60
   ```

---

## Phase 3: Ontology & Tooling

**Goal:** Add ontology processing and convenience features

### 3.1 Ontology Processing

**Checklist (files):**
- [ ] `src/beacon_api/ontology/__init__.py` - missing
- [ ] `src/beacon_api/ontology/parser.py` - missing
- [ ] `src/beacon_api/ontology/descendants.py` - missing
- [ ] `src/beacon_api/ontology/models.py` - missing

**Checklist (implementation steps):**

- [ ] **Create OBO parser** (`ontology/parser.py`) - not implemented
   ```python
   class OntologyParser:
       """Parse OBO format ontology files."""

       def __init__(self, obo_path: Path):
           self._graph = obonet.read_obo(str(obo_path))

       def get_term(self, term_id: str) -> Optional[OntologyTerm]:
           """Get term by ID."""
           pass

       def get_descendants(self, term_id: str, max_depth: int = -1) -> set[str]:
           """Get all descendant term IDs."""
           pass

       def get_ancestors(self, term_id: str, max_depth: int = -1) -> set[str]:
           """Get all ancestor term IDs."""
           pass
   ```

- [ ] **Create descendant computation** (`ontology/descendants.py`) - not implemented
   ```python
   class DescendantCache:
       """Cache descendant terms for faster queries."""

       def __init__(self, parsers: dict[str, OntologyParser]):
           self._parsers = parsers
           self._cache: dict[str, set[str]] = {}

       async def get_descendants(self, term_id: str) -> set[str]:
           """Get cached descendants, computing if needed."""
           if term_id not in self._cache:
               prefix = term_id.split(":")[0]
               if prefix in self._parsers:
                   self._cache[term_id] = self._parsers[prefix].get_descendants(term_id)
           return self._cache.get(term_id, set())

       def expand_filter(self, filter_term: FilteringTerm) -> list[str]:
           """Expand filter to include descendants if requested."""
           if filter_term.includeDescendantTerms:
               descendants = self.get_descendants(filter_term.id)
               return [filter_term.id] + list(descendants)
           return [filter_term.id]
   ```

- [ ] **Add configuration** (`core/config.py`) - not implemented
   ```python
   class OntologySettings(BaseSettings):
       ontology_dir: Path = Path("data/ontologies")
       supported_ontologies: list[str] = ["HP", "NCIT", "UBERON", "MONDO"]
       cache_descendants: bool = True
   ```

**Dependencies to Add:**
```toml
obonet = ">=1.0.0"
networkx = ">=3.0"  # Required by obonet
```

---

### 3.2 Filtering Terms Extraction

**Checklist (files):**
- [ ] `src/beacon_api/tools/__init__.py` - missing
- [ ] `src/beacon_api/tools/extract_terms.py` - missing
- [ ] `src/beacon_api/tools/index_data.py` - missing

**Checklist (implementation steps):**

- [ ] **Create extraction CLI** (`tools/extract_terms.py`) - not implemented
   ```python
   """
   CLI tool to extract filtering terms from data.

   Usage:
       python -m beacon_api.tools.extract_terms --output filtering_terms.json
   """

   @click.command()
   @click.option("--output", "-o", default="filtering_terms.json")
   @click.option("--ontologies", "-ont", multiple=True, default=["HP", "NCIT"])
   def extract_filtering_terms(output: str, ontologies: tuple[str]):
       """Extract filtering terms from ontologies and data."""
       pass
   ```

- [ ] **Create index CLI** (`tools/index_data.py`) - not implemented
   ```python
   """
   CLI tool to create recommended database indexes.

   Usage:
       python -m beacon_api.tools.index_data --backend mongodb
   """

   @click.command()
   @click.option("--backend", type=click.Choice(["mongodb", "postgresql"]))
   def create_indexes(backend: str):
       """Output recommended index creation commands."""
       pass
   ```

**Dependencies to Add:**
```toml
click = ">=8.0.0"
```

---

## File Structure Summary

After all phases, the project structure will be:

```
src/beacon_api/
├── __init__.py
├── main.py
├── api/
│   ├── __init__.py
│   ├── dependencies.py
│   ├── query_params.py
│   ├── info.py
│   ├── service_info.py        # NEW
│   ├── configuration.py       # NEW
│   ├── entry_types.py         # NEW
│   ├── filtering_terms.py     # NEW
│   ├── map.py                 # NEW
│   ├── monitor.py
│   ├── individuals.py
│   ├── biosamples.py
│   ├── genomic_variations.py
│   ├── analyses.py
│   ├── cohorts.py
│   ├── datasets.py
│   └── runs.py
├── core/
│   ├── config.py              # Settings incl. auth config
│   └── auth.py                # IMPLEMENTED: JWT validation, access resolvers, granularity enforcement
├── budget/                    # NEW
│   ├── __init__.py
│   ├── models.py
│   ├── tracker.py
│   ├── memory.py
│   └── middleware.py
├── privacy/                   # NEW
│   ├── __init__.py
│   ├── rounding.py
│   └── middleware.py
├── ontology/                  # NEW
│   ├── __init__.py
│   ├── parser.py
│   ├── descendants.py
│   └── models.py
├── tools/                     # NEW
│   ├── __init__.py
│   ├── extract_terms.py
│   └── index_data.py
├── models/
│   ├── __init__.py
│   ├── common.py
│   ├── entities.py
│   ├── request.py
│   ├── response.py
│   ├── service_info.py        # NEW
│   ├── configuration.py       # NEW
│   └── entry_types.py         # NEW
├── services/
│   ├── __init__.py
│   ├── base.py
│   └── stubs.py
└── core/
    ├── __init__.py
    └── config.py              # MODIFIED (new settings sections)
```

---

## Configuration Summary

Final `core/config.py` settings structure:

```python
class Settings(BaseSettings):
    # API
    api_version: str = "v2.0"
    environment: str = "dev"

    # Beacon Identity
    beacon_id: str
    beacon_name: str
    beacon_description: str = ""
    beacon_version: str = "1.0.0"

    # Organization
    organization_id: str
    organization_name: str

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "info"

    # CORS
    cors_origins: list[str] = ["*"]

    # Privacy (Phase 1.3)
    rounding_strategy: RoundingStrategy = RoundingStrategy.NONE
    imprecise_threshold: int = 10

    # Authentication (Phase 2.1)
    auth_enabled: bool = False
    idp_providers: list[IDPProvider] = []
    public_endpoints: list[str] = ["/api/info", "/api/service-info"]

    # Permissions (Phase 2.2)
    default_access_level: AccessLevel = AccessLevel.PUBLIC
    default_granularity: RequestedGranularity = RequestedGranularity.RECORD

    # Budget/Rate Limiting (Phase 2.3)
    budget_enabled: bool = False
    budget_per_user: bool = True
    budget_per_ip: bool = False
    budget_max_requests: int = 100
    budget_time_window_seconds: int = 60

    # Ontology (Phase 3.1)
    ontology_dir: Path = Path("data/ontologies")
    supported_ontologies: list[str] = ["HP", "NCIT", "UBERON", "MONDO"]
    cache_descendants: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        case_sensitive=False,
    )
```

---

## Dependencies Summary

Add to `pyproject.toml`:

```toml
[project]
dependencies = [
    # Existing
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.32.0",
    "pydantic>=2.9.0",
    "pydantic-settings>=2.5.0",
    "python-dotenv>=1.0.0",

    # Phase 1: Auth
    "PyJWT>=2.8.0",
    "cryptography>=41.0.0",
    "httpx>=0.27.0",

    # Phase 3: Ontology
    "obonet>=1.0.0",
    "networkx>=3.0",
    "click>=8.0.0",
]
```

---

## Testing Strategy

Each phase should include tests:

### Phase 1 Tests (Spec Compliance)
```
tests/
├── api/
│   ├── test_service_info.py
│   ├── test_configuration.py
│   ├── test_entry_types.py
│   ├── test_filtering_terms.py
│   └── test_map.py
└── privacy/
    └── test_rounding.py
```

### Phase 2 Tests (Auth & Authorization)
```
tests/
├── auth/
│   ├── test_jwt.py
│   ├── test_middleware.py
│   └── test_providers.py
├── permissions/
│   ├── test_checker.py
│   └── test_decorators.py
└── budget/
    ├── test_tracker.py
    └── test_middleware.py
```

### Phase 3 Tests
```
tests/
└── ontology/
    ├── test_parser.py
    └── test_descendants.py
```

---

## Timeline Checklist

### Phase 1: Beacon v2 Spec Compliance
- [ ] 1.1 Service info endpoint + models (missing)
- [ ] 1.1 Configuration endpoint + models (endpoint done, models missing)
- [ ] 1.1 Entry types endpoint + models (endpoint done, models missing)
- [ ] 1.1 Filtering terms endpoint + models (missing)
- [ ] 1.1 Map endpoint + models (endpoint done, models missing)
- [ ] 1.1 Discovery endpoint tests (missing)
- [ ] 1.2 Count rounding utilities (missing)
- [ ] 1.2 Privacy middleware (missing)
- [ ] 1.2 Privacy tests (missing)

### Phase 2: Authentication & Authorization
- [x] 2.1 JWT validation via JWKS (implemented in `core/auth.py`)
- [x] 2.1 GA4GH three-tier access model (PUBLIC/REGISTERED/CONTROLLED)
- [x] 2.1 Pluggable access resolvers (claim, token, custom)
- [x] 2.1 Granularity enforcement per access level
- [x] 2.1 Auth configuration settings (environment variables)
- [ ] 2.2 Dataset-level permissions (not started)
- [ ] 2.2 GA4GH Visa support (not started)
- [ ] 2.3 Budget/rate limiting (not started)

### Phase 3: Ontology & Tooling
- [ ] 3.1 OBO parser (missing)
- [ ] 3.1 Descendant computation + caching (missing)
- [ ] 3.1 Ontology configuration (missing)
- [ ] 3.1 Ontology tests (missing)
- [ ] 3.2 Filtering terms extraction CLI (missing)
- [ ] 3.2 Index creation CLI (missing)
- [ ] 3.2 CLI tests (missing)

---

## Notes for Implementers

1. **All new features should remain database-agnostic** - use abstract base classes
2. **Maintain 100% type hint coverage** - run mypy before committing
3. **Follow existing code patterns** - especially dependency injection
4. **Write tests first** - target >80% coverage for new code
5. **Update documentation** - add docstrings and update README
6. **Keep stubs working** - API should run without a database backend
