# Shroud — Node SDK reference

```
npm install @shroud/sdk
```

Requires Node 18+. Works in ESM and CJS.

## `Shroud`

```javascript
import { Shroud } from "@shroud/sdk";

const shroud = new Shroud({
  apiKey: process.env.SHROUD_KEY,
  baseUrl: "https://api.shroud.dev",
  region: "us",
  defaultMode: "redact",
  timeoutMs: 5_000,
});
```

### `.redact(text, opts?)`

```javascript
const clean = await shroud.redact("alice@acme.com paid $200");
// "[EMAIL] paid [AMOUNT]"
```

### `.redactJson(payload, opts?)`

Recursively walks the payload; every string leaf is redacted.

```javascript
const event = { user: { email: "alice@acme.com" }, amount: 42 };
const clean = await shroud.redactJson(event);
// { user: { email: "[EMAIL]" }, amount: 42 }
```

### `.tokenize(text)` / `.detokenize(tokens)`

Same as redact / redactJson but returns tokens. Detokenize requires a
separately scoped key or throws.

## Pino integration

```javascript
import pino from "pino";
import { Shroud } from "@shroud/sdk";
import { shroudFormat } from "@shroud/sdk/pino";

const shroud = new Shroud({ apiKey: process.env.SHROUD_KEY });
const log = pino({ formatters: { log: shroudFormat(shroud) } });

log.info({ user: "alice@acme.com" }, "signup complete");
// {"user":"[EMAIL]","msg":"signup complete","level":30}
```

The formatter batches log lines (100 records / 250 ms). If the network is
down, it degrades to the local regex fallback and marks the record with
`shroud_offline: true`.

## Express middleware

```javascript
import express from "express";
import { Shroud, redactMiddleware } from "@shroud/sdk";

const shroud = new Shroud({ apiKey: process.env.SHROUD_KEY });
const app = express();
app.use(redactMiddleware({ shroud, fields: ["body", "query"] }));
```

Runs before your logger. Scrubs `req.body`, `req.query`, and (optionally)
`req.headers`.

## OpenAI wrapper

```javascript
import OpenAI from "openai";
import { wrap } from "@shroud/sdk/openai";
import { Shroud } from "@shroud/sdk";

const oai = wrap(new OpenAI({ apiKey: "…" }), {
  shroud: new Shroud({ apiKey: process.env.SHROUD_KEY }),
  scrub: ["prompt", "completion"],
});
```

## Errors

All errors extend `ShroudError`:

* `RateLimited` — `.retryAfterMs`
* `OverQuota` — `.resetAt`
* `InvalidKey`
* `RegionMismatch` — `.allowedRegions`
* `APIError` — everything else; `.status`, `.code`, `.requestId`
