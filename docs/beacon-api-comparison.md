# Beacon API vs Beacon2-PI-API: Feature Comparison

> Generated: 2026-01-09

## Executive Summary

| Aspect | beacon-api | beacon2-pi-api |
|--------|------------|----------------|
| **Purpose** | Clean skeleton/template for implementing Beacon v2 | Full production implementation |
| **Complexity** | ~2,500 LOC | ~21,000+ LOC |
| **Database** | Abstract (plug any backend) | MongoDB hardcoded |
| **Framework** | FastAPI (modern, async) | aiohttp (async, older patterns) |
| **Auth** | JWT/OIDC with pluggable resolvers | Full OIDC/OAuth2, Keycloak, GA4GH Visas |
| **Ready to Deploy** | Needs backend implementation | Production-ready |

---

## Core Architecture

| Feature | beacon-api | beacon2-pi-api |
|---------|------------|----------------|
| Web Framework | FastAPI | aiohttp |
| Python Version | 3.11-3.12 | 3.10 |
| Data Validation | Pydantic v2 | Pydantic v2 + jsonschema |
| Config Management | Pydantic Settings (.env) | YAML + Python conf files |
| Package Manager | uv (modern) | pip |
| Code Organization | Clean src/ layout | Flat beacon/ layout |

---

## API Endpoints

| Endpoint | beacon-api | beacon2-pi-api | Notes |
|----------|:----------:|:--------------:|-------|
| `/api/info` | ✅ | ✅ | |
| `/api/service-info` | ❌ | ✅ | GA4GH standard |
| `/api/configuration` | ❌ | ✅ | |
| `/api/map` | ❌ | ✅ | |
| `/api/entry_types` | ❌ | ✅ | |
| `/api/filtering_terms` | ❌ | ✅ | |
| `/api/individuals` | ✅ | ✅ | |
| `/api/biosamples` | ✅ | ✅ | |
| `/api/g_variants` | ✅ | ✅ | |
| `/api/analyses` | ✅ | ✅ | |
| `/api/cohorts` | ✅ | ✅ | |
| `/api/datasets` | ✅ | ✅ | |
| `/api/runs` | ✅ | ✅ | |
| Health check | ✅ | ❌ | |

---

## Query Features

| Feature | beacon-api | beacon2-pi-api |
|---------|:----------:|:--------------:|
| Filter parsing (JSON) | ✅ | ✅ |
| Filter parsing (comma-separated) | ✅ | ✅ |
| Ontology filtering | ✅ | ✅ (+ descendant expansion) |
| Alphanumeric filtering | ✅ | ✅ |
| Granularity (boolean/count/record) | ✅ | ✅ |
| Pagination (skip/limit) | ✅ | ✅ |
| OR filters | ❌ | ✅ |
| Query rounding (privacy) | ❌ | ✅ |

---

## Authentication & Authorization

| Feature | beacon-api | beacon2-pi-api |
|---------|:----------:|:--------------:|
| OIDC/OAuth2 | ✅ | ✅ |
| JWT validation | ✅ | ✅ |
| Multiple IDP providers | ❌ | ✅ |
| Keycloak integration | ✅ (via JWKS) | ✅ (native) |
| GA4GH Visas | ❌ | ✅ |
| Dataset-level permissions | ❌ | ✅ |
| Per-user granularity control | ❌ | ✅ |
| Public/Registered/Controlled access | ✅ | ✅ |
| Pluggable access resolvers | ✅ | ❌ |
| Rate limiting (budget) | ❌ | ✅ |

---

## Database & Storage

| Feature | beacon-api | beacon2-pi-api |
|---------|------------|----------------|
| Database Backend | Abstract interfaces | MongoDB (hardcoded) |
| Connection Pooling | User implements | ✅ |
| Index Management | User implements | ✅ |
| Data Import Tools | ❌ | ✅ (mongoimport scripts) |
| Ontology Extraction | ❌ | ✅ (OBO parsing) |
| Descendant Term Computation | ❌ | ✅ |

---

## Multi-Model Support

| Feature | beacon-api | beacon2-pi-api |
|---------|:----------:|:--------------:|
| GA4GH Beacon v2 default model | ✅ | ✅ |
| EUCAIM model | ❌ | ✅ |
| Custom model support | Via code | Via YAML config |
| Hot-reload models | ❌ | ✅ |

---

## Testing & Quality

| Feature | beacon-api | beacon2-pi-api |
|---------|------------|----------------|
| Test Framework | pytest | unittest |
| Test Count | ~10 tests | 313+ tests |
| Test LOC | ~350 lines | 4,000+ lines |
| Type Checking | mypy (strict) | None |
| Linting | ruff | None |
| Code Coverage | pytest-cov | coverage |

---

## Deployment

| Feature | beacon-api | beacon2-pi-api |
|---------|:----------:|:--------------:|
| Docker | ✅ (multi-stage) | ✅ |
| Docker Compose | ❌ | ✅ (full stack) |
| GitHub Actions CI | ✅ | ✅ |
| Admin UI | ❌ | ✅ (Django) |
| Keycloak IDP | ❌ | ✅ (included) |
| MongoDB Express | ❌ | ✅ (included) |
| RI-Tools | ❌ | ✅ |

---

## Documentation

| Feature | beacon-api | beacon2-pi-api |
|---------|------------|----------------|
| README | Excellent | Good |
| Implementation Guide | Detailed | ❌ |
| API docs (Swagger/ReDoc) | ✅ | ❌ (manual testing) |
| Inline docstrings | Complete | Partial |
| Type hints | 100% | Partial |

---

## What's Missing from beacon-api

### Priority 1: Beacon v2 Spec Compliance

| Feature | Description |
|---------|-------------|
| Discovery Endpoints | `/service-info`, `/configuration`, `/map`, `/entry_types`, `/filtering_terms` |
| Privacy Features | Query result rounding, imprecise counts |

### Priority 2: Authentication & Authorization (partially complete)

| Feature | Status | Description |
|---------|--------|-------------|
| JWT/OIDC Authentication | **Done** | Provider-agnostic JWT validation, pluggable access resolvers |
| GA4GH Three-Tier Access | **Done** | PUBLIC / REGISTERED / CONTROLLED with granularity enforcement |
| Dataset-level permissions | Not started | Per-dataset, per-user access control |
| GA4GH Visa support | Not started | Federated authorization via GA4GH Passports |
| Rate Limiting/Budget | Not started | Per-user/per-IP query budgets, time-based limiting |

### Priority 3: Ontology & Tooling

| Feature | Description | Source in beacon2-pi-api |
|---------|-------------|--------------------------|
| Ontology Processing | OBO file parsing, descendant term computation, filtering terms extraction | `beacon/connections/mongo/` |
| Admin Interface | Django-based admin UI | `adminui/` |
| Multi-Model Architecture | YAML-driven model configuration, hot-reload capability | `beacon/models/` |

---

## What's Better in beacon-api

### Code Quality
- Modern Python (3.11-3.12)
- 100% type hints with strict mypy
- Clean src/ package layout
- ruff linting/formatting

### Framework
- FastAPI (automatic OpenAPI docs, better DX)
- Pydantic Settings for configuration
- Cleaner dependency injection

### Flexibility
- Abstract service interfaces (any database)
- Clear implementation guide
- Easier to understand (~2,500 vs ~21,000 LOC)

### Documentation
- Interactive Swagger/ReDoc
- Detailed implementation guide
- Better inline documentation

### Developer Experience
- Built-in API documentation
- Type checking catches errors early
- Modern tooling (uv, ruff, pytest)

---

## Recommendation

**Use beacon-api as the base, then selectively port features from beacon2-pi-api.**

### Implementation Roadmap

#### Phase 1: Beacon v2 Spec Compliance
- [ ] Add discovery endpoints (`/service-info`, `/configuration`, `/map`, `/entry_types`, `/filtering_terms`)
- [ ] Add privacy features (count rounding)

#### Phase 2: Authentication & Authorization
- [x] JWT authentication with pluggable access resolvers
- [x] GA4GH three-tier access model with granularity enforcement
- [ ] Dataset-level permissions
- [ ] GA4GH Visa support
- [ ] Rate limiting/budget system

#### Phase 3: Ontology & Tooling
- [ ] Port ontology processing tools
- [ ] Port filtering terms extraction

### Keep from beacon-api
- FastAPI framework
- Pydantic Settings configuration
- Abstract service interfaces
- Clean project structure
- Type hints and mypy
- pytest test suite

### Benefits of This Approach
- **Modern, maintainable codebase** from beacon-api
- **Production-hardened features** from beacon2-pi-api
- **Flexibility** for implementers to choose their database
