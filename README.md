<div align="center">

# Shroud

**PII redaction & tokenization API for developer teams.**
Ship faster. Log everything. Leak nothing.

[**live site**](https://shroud-site.pages.dev) · [docs](docs/quickstart.md) · [api reference](docs/api.md) · [security](docs/security.md)

</div>

---

## What is Shroud?

Shroud is a **drop-in HTTP API** (with thin Python / Node / Go SDKs) that
detects and redacts **28 categories of PII, PHI and PCI data** from arbitrary
strings, JSON payloads, and log streams — before they hit your logs, your
data warehouse, or your LLM prompts.

Two modes on the same request:

* **`redact`** — replace matches with typed placeholders (`[EMAIL]`, `[CARD]`,
  `[SSN]`). One-way, irreversible. Cheap. What most teams want in a log line.
* **`tokenize`** — replace matches with format-preserving tokens
  (`tok_email_a3f2b1`) that a key-holder can reverse. Useful for analytics
  pipelines where you want joins to still work but the raw value must never
  leave your vault.

You call one endpoint. Shroud returns the same structure with the sensitive
values swapped out. Latency budget under 15 ms for payloads under 4 KB (p95).

## The one-liner integration

```python
# pip install shroud
from shroud import Client

shroud = Client(api_key="sk_live_…")
clean = shroud.redact("user@acme.com paid $9,432 with card 4111 1111 1111 1111")
# → "[EMAIL] paid [AMOUNT] with card [CARD]"
```

```javascript
// npm install @shroud/sdk
import { Shroud } from "@shroud/sdk";

const s = new Shroud({ apiKey: process.env.SHROUD_KEY });
const clean = await s.redact("Patient SSN 123-45-6789, MRN 8471293");
// → "Patient SSN [SSN], MRN [MRN]"
```

## Who is this for?

Any B2B software team that logs, stores, ships to Sentry / Datadog, feeds an
LLM prompt, or replicates data into a warehouse — and has one of:

* a SOC 2 auditor asking hard questions about `debug.log`
* a HIPAA covered entity relationship you cannot afford to break
* a GDPR / DPDP incident on record
* an AI-native product where user prompts leak PII into training data

Shroud is built for developer teams that want to be **done thinking about PII
by the end of the standup**. No consultant call. No governance workshop.
A `pip install` and a wrapped logger.

## Why we exist

Existing options:

| | Enterprise DLP (Nightfall, Symantec) | Vault SDKs (Skyflow, Piiano) | Roll your own regex |
|---|---|---|---|
| Time to first redaction | 6-week sales cycle | 2-week setup | 3 days & counting |
| Line-of-code impact | invisible, opaque | schema up front | brittle, drifts |
| Pricing model | enterprise-only | contact us | free-until-outage |

We think there's room for a **developer-first, usage-priced, low-ceremony**
option that a solo engineer can drop into a Django logging config on Friday
afternoon and be done by 5 PM. That is Shroud.

## What we detect

28 categories today, grouped:

* **Contact** — email, phone, IP, MAC, physical address, URL with tokens
* **Government IDs** — SSN, ITIN, EIN, driver's license, passport
* **Financial (PCI)** — credit card (Luhn-verified), IBAN, ABA routing, SWIFT, crypto addresses
* **Health (PHI)** — medical record number, NPI, ICD-10, dates paired with names, prescription IDs
* **AuthN/AuthZ secrets** — API keys (AWS, GCP, Stripe, GitHub, OpenAI patterns), JWTs, private keys, `.env` shapes
* **Free-text tail** — names, DOBs, plate numbers, tracking numbers

See [`docs/pii-types.md`](docs/pii-types.md) for the full list plus per-type
false-positive rates from our own eval set.

## How it works — 90-second version

1. **Fast pattern layer** — hand-tuned regex + Luhn / MRZ / IBAN checksum
   validation. Handles ~85 % of hits deterministically at ~2 ms per KB.
2. **Small classifier fallback** — a 60 MB distilled transformer catches the
   fuzzy stuff (contextual names, free-form addresses) at ~8 ms per KB.
3. **Optional teacher pass** — for high-stakes payloads, send a follow-up
   audit to a larger model. Off by default. Adds ~180 ms.
4. **Tokenization vault** — for reversible tokens, the mapping lives in
   your isolated vault (per-tenant AES-GCM key wrapped by AWS KMS). Shroud
   never sees the raw values after tokenization.

Full details in [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Compliance posture

* SOC 2 Type II — audit in flight, expected Q4 2026
* HIPAA — BAAs available on the Team tier and above
* GDPR / UK-DPA — sub-processor list at [shroud.dev/legal/subprocessors](docs/security.md)
* PCI DSS — Level 4 self-attested; scope-limited by design (we never store PAN in cleartext)
* SOC 2 audit sample logs in [`docs/security.md`](docs/security.md)

## Pricing

* **Hobby** — 100 K chars/mo scanned, free forever, redact-only
* **Startup** — $49/mo, 5 M chars, tokenize + vault, one workspace
* **Team** — $299/mo, 50 M chars, HIPAA BAA, SSO, audit export
* **Enterprise** — usage-priced from $2 K/mo, VPC deploy, custom detectors

## Roadmap

* [x] REST API, Python + Node SDKs
* [x] 28 detector types, Luhn / MRZ / IBAN validators
* [x] Reversible tokenization with format-preserving tokens
* [x] Sentry beforeSend / Datadog log processor plugins
* [ ] **Structured JSON schema mode** (Q3) — declare which fields carry PII, skip regex on the rest
* [ ] **LLM prompt/response middleware** (Q3) — wrap `openai.chat.completions.create`
* [ ] **Self-hosted appliance** (Q4) — for teams that cannot let text egress
* [ ] Custom detector uploads
* [ ] Row-level policy engine for warehouse redaction

## Who's behind this

Founded in early 2026 by two engineers who spent too much of their previous
lives writing `re.sub(r'\d{3}-\d{2}-\d{4}', '[SSN]', line)` for the fifth
time. We are a team of two, based in Bengaluru and Berlin. `hi@shroud.dev`.

## License

Client SDKs are MIT. The service is proprietary; on-prem appliance sold under
a source-available BSL 1.1.
