# Shroud — Python SDK reference

```
pip install shroud
```

Requires Python 3.9+.

## `Client`

```python
from shroud import Client

shroud = Client(
    api_key=os.environ["SHROUD_API_KEY"],
    base_url="https://api.shroud.dev",   # default; override for on-prem
    region="us",                          # us | eu | ap; default per workspace
    default_mode="redact",                # redact | tokenize
    timeout=5.0,                          # seconds
)
```

### `.redact(text, *, mode=None, types=None, skip_types=None)`

Redact a plain string.

```python
clean = shroud.redact("user@acme.com paid $9,432 with card 4111 1111 1111 1111")
# → "[EMAIL] paid [AMOUNT] with card [CARD]"
```

### `.redact_json(payload, *, mode=None, types=None)`

Recursively walk a `dict`/`list` and redact every leaf string.

```python
event = {"user": {"email": "alice@acme.com"}, "amount_usd": 42.10}
shroud.redact_json(event)
# → {"user": {"email": "[EMAIL]"}, "amount_usd": 42.10}
```

Numbers, booleans, and nulls are passed through unchanged.

### `.tokenize(text)` / `.detokenize(tokens)`

Same shape as `.redact()` but returns tokens instead of placeholders.
`.detokenize()` requires a `shroud:detokenize`-scoped key; if the client was
constructed with a `redact`-only key the call raises `PermissionError`.

## `shroud.integrations.logging.ShroudFilter`

A drop-in `logging.Filter` that redacts every record's `msg` and `args`.

```python
import logging
from shroud import Client
from shroud.integrations.logging import ShroudFilter

client = Client(api_key="…")
handler = logging.StreamHandler()
handler.addFilter(ShroudFilter(client=client, mode="redact"))
logging.getLogger().addHandler(handler)
```

`ShroudFilter` batches calls in-process — a single log line does not fire
a round-trip. The default batcher flushes every 100 records or 250 ms,
whichever hits first. In-flight records are held in memory; the filter
degrades to plain regex if the network is down.

## `shroud.integrations.django.middleware.RedactRequestLogMiddleware`

Wraps Django's request logger.

```python
# settings.py
MIDDLEWARE = [
    "shroud.integrations.django.middleware.RedactRequestLogMiddleware",
    # ...
]
SHROUD = {
    "api_key": os.environ["SHROUD_API_KEY"],
    "mode": "redact",
    "skip_types": ["AMOUNT"],   # keep monetary values for audit
}
```

## `shroud.integrations.sentry.before_send`

Register with the Sentry SDK to scrub events *before* they leave the
process.

```python
import sentry_sdk
from shroud.integrations.sentry import make_before_send

sentry_sdk.init(
    dsn="…",
    before_send=make_before_send(client=Client(api_key="…")),
)
```

The before-send hook scrubs `message`, `exception.values[].value`,
`request.data`, `breadcrumbs[].message`, and `extra`.

## `shroud.integrations.openai.wrap`

Wrap an OpenAI client so prompts and responses are redacted in both
directions (prompt out, completion in).

```python
from openai import OpenAI
from shroud.integrations.openai import wrap
from shroud import Client

oai = wrap(OpenAI(api_key="…"), shroud=Client(api_key="…"))
# oai is drop-in compatible with the OpenAI SDK.
```

## Errors

* `shroud.errors.RateLimited` — 429; carries `.retry_after` (seconds)
* `shroud.errors.OverQuota` — 402; carries `.reset_at` (UTC datetime)
* `shroud.errors.InvalidKey` — 401
* `shroud.errors.RegionMismatch` — 409; carries `.allowed_regions`
* All other 4xx / 5xx → `shroud.errors.APIError` with `.status`, `.code`,
  `.request_id`.
