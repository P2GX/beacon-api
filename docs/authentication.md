# Authentication & Access Control

This guide covers how to set up authentication for the Beacon API using any OIDC-compliant identity provider.

## Overview

The Beacon API implements the [GA4GH three-tier access model](https://www.ga4gh.org/product/beacon-api/):

| Access Level | Who | Available Granularities |
|-------------|-----|------------------------|
| **PUBLIC** | No token / anonymous | `boolean` |
| **REGISTERED** | Valid JWT, no matching claim | `boolean`, `count` |
| **CONTROLLED** | Valid JWT, matching claim | `boolean`, `count`, `record` |

Authentication is **disabled by default**. When disabled, all requests receive CONTROLLED access.

## Quick Start

### 1. Configure Your Identity Provider

You need two things from your OIDC provider:

- **An API / Resource Server** that defines the audience and permissions for your Beacon
- **A Client Application** that authenticates users and requests tokens on their behalf

This two-part setup is standard OAuth2. Every provider has these concepts, just named differently:

| Concept | Auth0 | Keycloak | Okta | Azure AD |
|---------|-------|----------|------|----------|
| API / Resource | API | Client Scope | Authorization Server | App Registration (API) |
| Client App | Application | Client | Application | App Registration (Client) |

### 2. Set Environment Variables

```env
AUTH_ENABLED=true
AUTH_JWKS_URI=https://your-provider/.well-known/jwks.json
AUTH_JWT_ISSUER=https://your-provider/
AUTH_JWT_AUDIENCE=your-beacon-api
AUTH_ACCESS_RESOLVER=claim
AUTH_ACCESS_CLAIM_PATH=permissions
AUTH_CONTROLLED_ACCESS_VALUE=beacon:controlled
```

| Variable | Description |
|----------|-------------|
| `AUTH_ENABLED` | Enable/disable authentication (`true`/`false`) |
| `AUTH_JWKS_URI` | JWKS endpoint for verifying JWT signatures |
| `AUTH_JWT_ISSUER` | Expected token issuer (validated on every request) |
| `AUTH_JWT_AUDIENCE` | Expected audience claim (leave empty to skip validation) |
| `AUTH_ACCESS_RESOLVER` | Strategy for mapping JWT claims to access levels (`claim` or `token`) |
| `AUTH_ACCESS_CLAIM_PATH` | Dot-delimited path to the claim containing access info |
| `AUTH_CONTROLLED_ACCESS_VALUE` | Value that grants CONTROLLED access |

### 3. Assign Permissions to Users

In your identity provider, create a permission or role (e.g., `beacon:controlled`) and assign it to users who need record-level access. Users without it still get REGISTERED access (boolean + count).

## Access Resolvers

The mapping from JWT claims to access level is pluggable. Set `AUTH_ACCESS_RESOLVER` to choose a strategy.

### `claim` (default)

Traverses a configurable dot-path in the JWT claims and checks whether the value (or list) contains the target value.

**When to use:** Your provider includes permissions, roles, or scopes in the access token.

```env
AUTH_ACCESS_RESOLVER=claim
AUTH_ACCESS_CLAIM_PATH=permissions
AUTH_CONTROLLED_ACCESS_VALUE=beacon:controlled
```

The resolver supports:

- **Lists:** `{"permissions": ["beacon:controlled", "other"]}` -- checks if target is in the list
- **Strings:** `{"scope": "beacon:controlled other"}` -- checks for exact match or space-delimited membership
- **Nested paths:** `AUTH_ACCESS_CLAIM_PATH=realm_access.roles` traverses `{"realm_access": {"roles": ["beacon:controlled"]}}`

### `token`

Any valid JWT grants REGISTERED access. No claim inspection. CONTROLLED is never granted.

**When to use:** Simple "authenticated vs anonymous" deployments where you don't need record-level access control.

```env
AUTH_ACCESS_RESOLVER=token
```

### Custom Resolvers

For external policy engines (e.g., OpenFGA, OPA, Cedar), implement the `AccessResolver` protocol:

```python
from beacon_api.core.auth import AccessResolver, AccessLevel, _RESOLVER_REGISTRY
from beacon_api.core.config import Settings

class MyResolver:
    def resolve(self, claims: dict, settings: Settings) -> AccessLevel:
        # Your logic here
        ...

# Register it
_RESOLVER_REGISTRY["my_resolver"] = MyResolver
```

Then set `AUTH_ACCESS_RESOLVER=my_resolver`.

## Provider Setup Guides

### Auth0

#### 1. Create an API

1. **Auth0 Dashboard** > APIs > Create API
2. Set a name and identifier (the identifier becomes your `AUTH_JWT_AUDIENCE`)
3. Go to the **Permissions** tab and add `beacon:controlled`
4. Under **RBAC Settings**, enable both:
   - "Enable RBAC"
   - "Add Permissions in the Access Token"

#### 2. Create a Client Application

For CLI or programmatic access, create a **Native** application:

1. **Auth0 Dashboard** > Applications > Create Application > Native
2. Under **Advanced Settings** > **Grant Types**, enable **Device Code**
3. Under the **APIs** tab, authorize your Beacon API

#### 3. Assign Permissions to Users

1. **Auth0 Dashboard** > User Management > Users > select a user
2. Go to the **Permissions** tab
3. Add `beacon:controlled` for the Beacon API

Or create a role with the permission and assign the role to users.

#### 4. Configuration

```env
AUTH_ENABLED=true
AUTH_JWKS_URI=https://your-tenant.auth0.com/.well-known/jwks.json
AUTH_JWT_ISSUER=https://your-tenant.auth0.com/
AUTH_JWT_AUDIENCE=your-api-identifier
AUTH_ACCESS_RESOLVER=claim
AUTH_ACCESS_CLAIM_PATH=permissions
AUTH_CONTROLLED_ACCESS_VALUE=beacon:controlled
```

#### 5. Token Structure

Auth0 access tokens with RBAC enabled include a `permissions` array:

```json
{
  "sub": "auth0|abc123",
  "aud": "your-api-identifier",
  "iss": "https://your-tenant.auth0.com/",
  "permissions": ["beacon:controlled"]
}
```

### Keycloak

#### 1. Create a Realm and Client

1. Create a realm (or use an existing one)
2. Create a client with **Client authentication** enabled
3. Set a valid redirect URI

#### 2. Create Roles

1. Go to **Realm roles** (or client roles) and create `beacon:controlled`
2. Assign the role to users who need record-level access

#### 3. Configuration

Keycloak puts realm roles under `realm_access.roles`:

```env
AUTH_ENABLED=true
AUTH_JWKS_URI=https://your-keycloak/realms/your-realm/protocol/openid-connect/certs
AUTH_JWT_ISSUER=https://your-keycloak/realms/your-realm
AUTH_JWT_AUDIENCE=your-client-id
AUTH_ACCESS_RESOLVER=claim
AUTH_ACCESS_CLAIM_PATH=realm_access.roles
AUTH_CONTROLLED_ACCESS_VALUE=beacon:controlled
```

#### 4. Token Structure

```json
{
  "sub": "user-uuid",
  "realm_access": {
    "roles": ["beacon:controlled", "default-roles-realm"]
  }
}
```

### Okta

#### 1. Create an Authorization Server

1. **Okta Admin** > Security > API > Add Authorization Server
2. Note the issuer URI and audience

#### 2. Create a Scope or Claim

1. Under **Claims**, add a custom claim (e.g., `beacon_access`) or use the `groups` claim
2. Assign the claim to the appropriate users/groups

#### 3. Configuration

```env
AUTH_ENABLED=true
AUTH_JWKS_URI=https://your-org.okta.com/oauth2/your-auth-server/v1/keys
AUTH_JWT_ISSUER=https://your-org.okta.com/oauth2/your-auth-server
AUTH_JWT_AUDIENCE=your-audience
AUTH_ACCESS_RESOLVER=claim
AUTH_ACCESS_CLAIM_PATH=beacon_access
AUTH_CONTROLLED_ACCESS_VALUE=beacon:controlled
```

## Obtaining Tokens for Testing

### Device Code Flow (recommended for CLI)

The Device Authorization Grant is the standard way to get user tokens from a CLI, used by tools like `gh auth login` and `az login`.

**Step 1:** Request a device code.

```bash
curl -X POST https://your-provider/oauth/device/code \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "YOUR_CLIENT_ID",
    "audience": "your-beacon-api",
    "scope": "openid profile email"
  }'
```

This returns a `verification_uri_complete` and a `device_code`.

**Step 2:** Open the `verification_uri_complete` URL in a browser and log in.

**Step 3:** After logging in, poll for the token.

```bash
curl -X POST https://your-provider/oauth/token \
  -H "Content-Type: application/json" \
  -d '{
    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
    "client_id": "YOUR_CLIENT_ID",
    "device_code": "DEVICE_CODE_FROM_STEP_1"
  }'
```

### Authorization Code Flow (browser-based)

Open this URL in a browser (replace values):

```
https://your-provider/authorize?
  response_type=code&
  client_id=YOUR_CLIENT_ID&
  redirect_uri=http://localhost:3000/callback&
  audience=your-beacon-api&
  scope=openid profile email
```

After login, extract the `code` parameter from the redirect URL and exchange it:

```bash
curl -X POST https://your-provider/oauth/token \
  -H "Content-Type: application/json" \
  -d '{
    "grant_type": "authorization_code",
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET",
    "code": "AUTHORIZATION_CODE",
    "redirect_uri": "http://localhost:3000/callback"
  }'
```

### Verifying Your Token

Decode a token to inspect its claims:

```bash
# Using jq (requires jq installed)
echo "YOUR_TOKEN" | cut -d. -f2 | base64 -d 2>/dev/null | jq .
```

Or paste it into [jwt.io](https://jwt.io).

Check that:

- `iss` matches your `AUTH_JWT_ISSUER`
- `aud` matches your `AUTH_JWT_AUDIENCE`
- The claim at `AUTH_ACCESS_CLAIM_PATH` contains `AUTH_CONTROLLED_ACCESS_VALUE`

## Using Tokens with the API

Pass the token as a Bearer token in the `Authorization` header:

```bash
# Boolean granularity (no token needed)
curl http://localhost:8000/api/individuals?requestedGranularity=boolean

# Count granularity (requires REGISTERED or higher)
curl -H "Authorization: Bearer YOUR_TOKEN" \
  "http://localhost:8000/api/individuals?requestedGranularity=count"

# Record granularity (requires CONTROLLED)
curl -H "Authorization: Bearer YOUR_TOKEN" \
  "http://localhost:8000/api/individuals?requestedGranularity=record"
```

## Common Issues

### "permissions" claim missing from token

Your identity provider may not include permissions in access tokens by default. Check:

- **Auth0:** API > RBAC Settings > "Add Permissions in the Access Token" must be enabled
- **Keycloak:** Client > Mappers > verify role mapper is configured
- **Okta:** Authorization Server > Claims > verify your custom claim is active

### Getting `unauthorized_client` when requesting tokens

You're likely using the wrong application type. For the device code flow, you need a **Native** application (not Machine-to-Machine).

### Token `sub` looks like `client_id@clients`

You're using a machine-to-machine token (Client Credentials grant) instead of a user token. M2M tokens authenticate the application itself, not a user. Use the Device Code or Authorization Code flow to get a user token.

### Getting `boolean` when expecting `record`

The default granularity for GET requests is `boolean`. Pass it explicitly:

```
GET /api/individuals?requestedGranularity=record
```

For POST requests, include it in the body:

```json
{
  "meta": {
    "requestedGranularity": "record"
  }
}
```

Note: the query parameter uses **camelCase** (`requestedGranularity`), not snake_case.
