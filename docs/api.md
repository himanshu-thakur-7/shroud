# Shroud — REST API reference

Base URL: `https://api.shroud.dev`
All endpoints return JSON. All bodies are JSON. Auth is `Authorization: Bearer sk_…`.

## `POST /v1/redact`

Redact or tokenize a text or JSON payload.

### Request

| field           | type                        | required | notes                                                    |
|-----------------|-----------------------------|----------|----------------------------------------------------------|
| `text`          | string                      | one of   | plain string to scan                                     |
| `json`          | object                      | one of   | JSON payload to scan (recursive)                         |
| `mode`          | `"redact"` \| `"tokenize"`  | yes      | see [ARCHITECTURE](../ARCHITECTURE.md)                   |
| `types`         | string[]                    | no       | restrict detectors; default = all 28                     |
| `skip_types`    | string[]                    | no       | opposite of `types` — remove some                        |
| `tier`          | 1, 2 or 3                   | no       | detector tier ceiling; default 2                         |
| `region`        | `"us"` \| `"eu"` \| `"ap"`  | no       | override tenant default                                  |
| `audit`         | bool                        | no       | copy request into per-tenant audit log                   |

Exactly one of `text` or `json` must be present.

### Response

```json
{
  "text": "…",
  "detected": [{ "type": "EMAIL", "span": [8, 21], "confidence": 1.0, "tier": 1 }],
  "latency_ms": 11,
  "request_id": "req_a3f2b1c9d1"
}
```

For `json` requests the `text` field is absent and `redacted` (same shape as
the request) is returned instead.

### Errors

| status | code                    | when                                              |
|--------|-------------------------|---------------------------------------------------|
| 400    | `payload_too_large`     | body > 256 KB                                     |
| 401    | `invalid_api_key`       | missing or malformed bearer                       |
| 402    | `over_quota`            | monthly char cap reached                          |
| 409    | `region_mismatch`       | payload sent to a region the tenant doesn't allow |
| 429    | `rate_limited`          | includes `Retry-After` seconds                    |
| 500    | `internal_error`        | logged with `request_id`                          |

---

## `POST /v1/detokenize`

Reverse tokens back to cleartext. Requires a `shroud:detokenize`-scoped key.

### Request

```json
{ "tokens": ["tok_email_a3f2b1", "tok_card_71f0eb"] }
```

### Response

```json
{
  "revealed": {
    "tok_email_a3f2b1": "priya.nair@meridianhealth.com",
    "tok_card_71f0eb":  "4111 1111 1111 1111"
  }
}
```

Unknown or expired tokens come back with `null` values, not an error.

---

## `POST /v1/keys`

Provision a new API key for a workspace. Idempotent per email + workspace
pair; the second call rotates the key.

```json
{ "email": "you@acme.com", "workspace": "acme-prod", "scopes": ["shroud:redact"] }
```

Response includes the raw key **once**. Shroud stores only its hash.

---

## Webhook: `POST <your-url>/shroud`

Fired when:

* an API key is compromised (rotation forced)
* a tenant crosses a quota threshold (80 % / 100 %)
* an audit log export finishes (Team tier)

HMAC-SHA256 signed with your workspace's `webhook_secret`. Header:
`X-Shroud-Signature: t=<unix>,v1=<hex>`.

Verify:

```python
mac = hmac.new(secret.encode(), f"{t}.{body}".encode(), hashlib.sha256)
if not hmac.compare_digest(mac.hexdigest(), signature): abort(403)
```

---

## Rate limits

| tier      | RPS  | burst | monthly chars |
|-----------|------|-------|---------------|
| Hobby     | 5    | 20    | 100 K         |
| Startup   | 30   | 100   | 5 M           |
| Team      | 150  | 500   | 50 M          |
| Enterprise| custom | custom | custom       |

The `X-Shroud-Ratelimit-Remaining` header reflects your current bucket.
