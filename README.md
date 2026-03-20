# Beacon API

A production-ready implementation of the [GA4GH Beacon v2 API](https://github.com/ga4gh-beacon/beacon-v2) using FastAPI. This project provides a complete, idiomatic FastAPI structure with abstract service interfaces, making it easy to implement your own database backend.

## Features

- ✅ **Complete Beacon v2 API implementation** with all standard endpoints
- ✅ **Clean architecture** with separation of concerns (models, services, API)
- ✅ **Abstract service interfaces** - plug in your own database implementation
- ✅ **Type-safe** with full Pydantic models and type hints
- ✅ **Production-ready** with Docker support and health checks
- ✅ **CI/CD** with GitHub Actions (linting, testing, Docker builds)
- ✅ **Configuration** using Pydantic Settings with environment variables
- ✅ **Modern tooling** - uv, ruff, mypy

## Architecture

```
beacon-api/
├── src/beacon_api/
│   ├── api/                    # FastAPI routers and endpoints
│   │   ├── individuals.py      # Individuals endpoint
│   │   ├── biosamples.py       # Biosamples endpoint
│   │   ├── genomic_variations.py
│   │   ├── analyses.py
│   │   ├── cohorts.py
│   │   ├── datasets.py
│   │   ├── runs.py
│   │   ├── info.py             # Beacon info endpoint
│   │   └── dependencies.py     # Dependency injection
│   ├── models/                 # Pydantic models
│   │   ├── common.py           # Shared models
│   │   ├── request.py          # Request models
│   │   ├── response.py         # Response models
│   │   └── entities.py         # Entity models
│   ├── services/               # Service layer (interfaces)
│   │   └── base.py             # Abstract base classes
│   ├── core/                   # Core application logic
│   │   └── config.py           # Configuration management
│   └── main.py                 # FastAPI application
├── tests/                      # Test suite
├── Dockerfile                  # Docker configuration
├── pyproject.toml              # Project metadata and dependencies
└── .github/workflows/          # CI/CD pipelines
```

## Quick Start

### Prerequisites

- Python 3.11 or 3.12
- [uv](https://github.com/astral-sh/uv) (recommended) or pip

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/beacon-api.git
cd beacon-api
```

2. Create a virtual environment and install dependencies:
```bash
# Using uv (recommended)
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -e ".[dev]"

# Or using pip
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

3. Copy the example environment file and customize:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Run the development server:
```bash
uvicorn beacon_api.main:app --reload
```

The API will be available at:
- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Implementing Your Database

The skeleton provides abstract service interfaces that you need to implement for your database backend. Here's how:

### 1. Create Your Service Implementation

Create a new file `src/beacon_api/services/implementations.py`:

```python
from typing import Optional
from beacon_api.services.base import IndividualService
from beacon_api.models.entities import Individual
from beacon_api.models.request import BeaconRequestBody, FilteringTerm

class MyIndividualService(IndividualService):
    def __init__(self, db_connection):
        self.db = db_connection

    async def get_by_id(self, individual_id: str) -> Optional[Individual]:
        # Query your database
        result = await self.db.query(
            "SELECT * FROM individuals WHERE id = ?", individual_id
        )
        if result:
            return Individual(**result)
        return None

    async def list(
        self,
        skip: int = 0,
        limit: int = 10,
        filters: Optional[list[FilteringTerm]] = None,
    ) -> list[Individual]:
        # Implement your pagination and filtering logic
        results = await self.db.query(
            "SELECT * FROM individuals LIMIT ? OFFSET ?", limit, skip
        )
        return [Individual(**r) for r in results]

    async def query(self, request_body: BeaconRequestBody) -> list[Individual]:
        # Implement complex query logic based on request_body
        pass

# Implement similar classes for other entities:
# - MyBiosampleService
# - MyGenomicVariationService
# - MyAnalysisService
# - MyCohortService
# - MyDatasetService
# - MyRunService
```

### 2. Override Dependencies

Update `src/beacon_api/api/dependencies.py`:

```python
from beacon_api.services.implementations import MyIndividualService
from your_database import get_db_connection

def get_individual_service() -> IndividualService:
    db = get_db_connection()
    return MyIndividualService(db)

# Override other service dependencies similarly
```

### 3. Initialize Database in Lifespan

Update `src/beacon_api/main.py`:

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # Startup: Initialize your database
    await database.connect()
    yield
    # Shutdown: Cleanup
    await database.disconnect()
```

## Configuration

All configuration is managed through environment variables using Pydantic Settings. See `.env.example` for available options.

Key configuration categories:
- **API Configuration**: Version, environment
- **Beacon Information**: ID, name, description, URLs
- **Organization Information**: Name, contact details
- **Server Configuration**: Host, port, logging
- **CORS Configuration**: Allowed origins, methods, headers

## Authentication & Access Control

The Beacon API implements the GA4GH three-tier access model. Authentication is **disabled by default** — enable it by setting `AUTH_ENABLED=true`.

### Access Levels and Granularity

When authentication is **disabled**, all requests receive full (CONTROLLED) access — every granularity is available to everyone.

When authentication is **enabled**, the access level determines which response granularities a caller can use:

| Caller | Access Level | boolean | count | record |
|--------|-------------|---------|-------|--------|
| No token | PUBLIC | ✅ | ❌ 401 | ❌ 401 |
| Valid JWT, no matching claim | REGISTERED | ✅ | ✅ | ❌ 403 |
| Valid JWT, matching claim | CONTROLLED | ✅ | ✅ | ✅ |

### Access Resolvers

The mapping from JWT claims to access level is **pluggable**. Set `AUTH_ACCESS_RESOLVER` to choose a strategy:

| Resolver | Behavior | Use Case |
|----------|----------|----------|
| `claim` (default) | Traverses a configurable dot-path claim and checks for a target value | Auth0 RBAC (`permissions`), Keycloak (`realm_access.roles`), custom claims |
| `token` | Any valid token → REGISTERED, no claim inspection | Simple "authenticated vs anonymous" deployments |

For external policy engines (e.g. OpenFGA), implement the `AccessResolver` protocol and register it or override the FastAPI dependency.

### Configuration

```env
AUTH_ENABLED=true
AUTH_JWKS_URI=https://your-tenant.auth0.com/.well-known/jwks.json
AUTH_JWT_ISSUER=https://your-tenant.auth0.com/
AUTH_JWT_AUDIENCE=https://your-beacon-api

# Claim resolver settings
AUTH_ACCESS_RESOLVER=claim
AUTH_ACCESS_CLAIM_PATH=permissions
AUTH_CONTROLLED_ACCESS_VALUE=beacon:controlled
```

### Example: Auth0

1. Create an API in Auth0, enable RBAC, and toggle "Add Permissions in the Access Token"
2. Define a permission on the API (e.g. `beacon:controlled`)
3. Create a role with that permission and assign it to users who need record-level access
4. Configure the Beacon with the settings above

Auth0 will include a `permissions` array in the access token:

```json
{
  "sub": "auth0|abc123",
  "permissions": ["beacon:controlled"]
}
```

Users with the permission get CONTROLLED access (all granularities). Users without it get REGISTERED (boolean + count only). Unauthenticated callers get PUBLIC (boolean only).

## Docker Deployment

### Build the Docker image:
```bash
docker build -t beacon-api:latest .
```

### Run the container:
```bash
docker run -p 8000:8000 \
  -e BEACON_ID=my.beacon \
  -e BEACON_NAME="My Beacon" \
  beacon-api:latest
```

### Using Docker Compose:
```yaml
version: '3.8'
services:
  beacon:
    build: .
    ports:
      - "8000:8000"
    environment:
      - BEACON_ID=my.beacon
      - BEACON_NAME=My Beacon
      - ENVIRONMENT=production
    env_file:
      - .env
```

## Development

### Code Quality

Format code with ruff:
```bash
ruff format src/ tests/
```

Lint with ruff:
```bash
ruff check src/ tests/
```

Type check with mypy:
```bash
mypy src/
```

### Testing

Run tests:
```bash
pytest
```

With coverage:
```bash
pytest --cov=src/beacon_api --cov-report=html
```

### Pre-commit Hooks

Install pre-commit hooks:
```bash
pip install pre-commit
pre-commit install
```

### Schema Synchronization

This project includes tooling to detect drift between your Pydantic models and the official [Beacon v2 JSON schemas](https://github.com/ga4gh-beacon/beacon-v2).

#### Prerequisites

```bash
npm install @apidevtools/json-schema-ref-parser
```

#### Sync and Compare

Run the sync script to download schemas and compare against your models:

```bash
# Download latest release and compare
./scripts/sync_beacon_schemas.sh

# Use a specific version
./scripts/sync_beacon_schemas.sh --version v2.1.0

# Clean cached schemas and re-download
./scripts/sync_beacon_schemas.sh --clean
```

Or run just the comparison (if schemas are already downloaded):

```bash
uv run python scripts/compare_models.py
```

#### What It Does

1. **Downloads** Beacon v2 release artifacts from GitHub
2. **Bundles** JSON schemas (resolves all `$ref` references)
3. **Compares** schema fields against `src/beacon_api/models/`
4. **Reports** missing fields, extra fields, and coverage

#### Output

The comparison script reports:
- **Missing fields** - Fields in the schema but not in your model
- **Extra fields** - Custom fields you've added (not in schema)
- **Field counts** - Coverage summary per model

Downloaded schemas are cached in `tmp/` (gitignored):

```
tmp/
├── beacon-v2-schemas/     # Downloaded release artifacts
└── bundled_schemas/       # Resolved JSON schemas
```

#### Workflow for Updating Models

1. Run `./scripts/sync_beacon_schemas.sh`
2. Review the comparison report for missing fields
3. Add missing fields to `src/beacon_api/models/` as needed
4. Re-run to verify coverage

This approach keeps you in control while ensuring your models stay aligned with the upstream specification.

## API Endpoints

### Info
- `GET /api/info` - Get Beacon information

### Individuals
- `GET /api/individuals` - List all individuals
- `GET /api/individuals/{id}` - Get individual by ID
- `POST /api/individuals` - Query individuals with filters

### Biosamples
- `GET /api/biosamples` - List all biosamples
- `GET /api/biosamples/{id}` - Get biosample by ID
- `POST /api/biosamples` - Query biosamples with filters

### Genomic Variations
- `GET /api/g_variants` - List all genomic variations
- `GET /api/g_variants/{id}` - Get genomic variation by ID
- `POST /api/g_variants` - Query genomic variations

### Other Entities
- Analyses: `/api/analyses`
- Cohorts: `/api/cohorts`
- Datasets: `/api/datasets`
- Runs: `/api/runs`

### Query Granularity

All POST endpoints support different response granularities:
- `boolean`: Returns only whether matches exist
- `count`: Returns count of matches
- `record`: Returns full matching records

Example query:
```json
{
  "meta": {
    "requested_granularity": "count"
  },
  "query": {
    "assembly_id": "GRCh38",
    "reference_name": "1",
    "start": [100000],
    "end": [200000]
  },
  "filters": [
    {
      "type": "ontology",
      "id": "HP:0001250",
      "scope": "individuals"
    }
  ]
}
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

Apache License 2.0

## Resources

- [GA4GH Beacon v2 Specification](https://docs.genomebeacons.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)

## Support

For questions or issues, please open an issue on GitHub.

---

**Note**: This is a skeleton implementation with abstract service interfaces. You must implement the service layer for your specific database backend before deploying to production.
