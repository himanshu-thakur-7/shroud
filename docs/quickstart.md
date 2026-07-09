# Shroud — Quickstart

Sixty seconds to your first redaction.

## 1. Get an API key

```bash
curl -X POST https://api.shroud.dev/v1/keys \
  -H "Content-Type: application/json" \
  -d '{"email":"you@yourdomain.com","workspace":"acme-prod"}'
```

You will receive an `sk_live_…` key. Store it in `SHROUD_API_KEY`. The
Hobby tier is free and needs no card.

## 2. Redact one line

```bash
curl -X POST https://api.shroud.dev/v1/redact \
  -H "Authorization: Bearer $SHROUD_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Patient Priya Nair (DOB 1988-04-11, MRN 8471293) called from +91 98450 12233 about her prescription.",
    "mode": "redact"
  }'
```

Response:

```json
{
  "text": "Patient [NAME] (DOB [DATE], MRN [MRN]) called from [PHONE] about her prescription.",
  "detected": [
    {"type": "NAME",  "span": [8, 18], "confidence": 0.82, "tier": 2},
    {"type": "DATE",  "span": [24, 34], "confidence": 1.00, "tier": 1},
    {"type": "MRN",   "span": [40, 47], "confidence": 1.00, "tier": 1},
    {"type": "PHONE", "span": [61, 75], "confidence": 1.00, "tier": 1}
  ],
  "latency_ms": 11,
  "request_id": "req_a3f2b1c9d1"
}
```

## 3. Drop it into your logger (Python)

```python
# pip install shroud
import logging
from shroud import Client
from shroud.integrations.logging import ShroudFilter

shroud = Client(api_key=os.environ["SHROUD_API_KEY"])

handler = logging.StreamHandler()
handler.addFilter(ShroudFilter(client=shroud, mode="redact"))

logger = logging.getLogger("app")
logger.addHandler(handler)

logger.info("user@acme.com paid $9,432 with card 4111 1111 1111 1111")
# stdout: user [EMAIL] paid [AMOUNT] with card [CARD]
```

## 4. Do the same in Node

```javascript
// npm install @shroud/sdk
import { Shroud } from "@shroud/sdk";
import { shroudFormat } from "@shroud/sdk/pino";
import pino from "pino";

const shroud = new Shroud({ apiKey: process.env.SHROUD_KEY });
const log = pino({ formatters: { log: shroudFormat(shroud) } });

log.info({ user: "alice@acme.com" }, "signup complete");
// {"user":"[EMAIL]","msg":"signup complete","level":30}
```

## 5. Reversible tokens (if you need them)

Same endpoint, `mode: "tokenize"`. The response comes back with tokens
whose type is preserved:

```json
{
  "text": "tok_email_a3f2b1 paid tok_amount_9c47a2 with card tok_card_71f0eb",
  "detected": [
    {"type": "EMAIL",  "token": "tok_email_a3f2b1"},
    {"type": "AMOUNT", "token": "tok_amount_9c47a2"},
    {"type": "CARD",   "token": "tok_card_71f0eb"}
  ]
}
```

Reverse it with a **separately scoped** key:

```bash
curl -X POST https://api.shroud.dev/v1/detokenize \
  -H "Authorization: Bearer $SHROUD_DETOKENIZE_KEY" \
  -d '{"tokens":["tok_email_a3f2b1"]}'
```

The redaction key on your logging pipeline **cannot** reverse tokens. Only a
`shroud:detokenize`-scoped key can. Keep those keys off long-running
services and behind an internal proxy.

## Next steps

* [SDK reference — Python](sdk-python.md)
* [SDK reference — Node](sdk-node.md)
* [API reference](api.md)
* [All 28 detector types](pii-types.md)
* [Security posture](security.md)
