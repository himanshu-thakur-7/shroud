# Shroud — Architecture

*Last updated: 2026-06-24 · owner: `@himanshu` · status: living document*

This file is the source of truth for how Shroud actually works. When a
sub-agent (Engineer, Sales, Director) needs to describe the product to a
prospect, it should read this file rather than paraphrasing marketing copy.

## The single sentence

Shroud is a stateless HTTP service (`api.shroud.dev`) that accepts arbitrary
text or JSON payloads, runs them through a three-tier detection pipeline, and
returns the same shape with matches redacted or tokenized.

## Request lifecycle

```
POST /v1/redact                                          ~ 8–15 ms p95
──────────────────────────────────────────────────────────────────────
  1. Edge (Cloudflare Workers)  — TLS terminate, API key lookup,
                                  rate-limit token bucket, WAF.
  2. Router (Go, k3s)          — pick a redactor pool by tenant
                                  region (us-east / eu-central / ap-south).
  3. Detector fan-out          — three tiers in parallel:
                                    a. regex + checksums (Rust, PyO3)
                                    b. distilbert-pii (ONNX runtime)
                                    c. optional teacher pass (OpenAI o1-mini)
  4. Reconciler                — merge spans, resolve overlaps by
                                  detector precedence, dedupe.
  5. Renderer                  — either replace with a typed placeholder
                                  ("[EMAIL]") or with a format-preserving
                                  token from the tokenization vault.
  6. Response                  — payload + { detected: [...], latency_ms }
──────────────────────────────────────────────────────────────────────
```

## The detectors

Three tiers, run in parallel; the reconciler merges their outputs.

### Tier 1 — regex + checksums (Rust)

Hand-tuned patterns in `src/shroud/patterns.py` (reference impl) and their
Rust equivalents in the hot path. Each pattern owns:

* a compiled regex,
* an optional `validate(match: str) -> bool` hook (Luhn for credit cards,
  MRZ checksum for passports, IBAN mod-97 for European bank accounts),
* a per-type false-positive prior computed from our internal eval set,
* a canonical placeholder (`[CARD]`, `[SSN]`) and a token prefix
  (`tok_card_`, `tok_ssn_`).

Tier 1 handles ~85 % of production hits at ~2 ms per KB. It never invents
matches — no ML, no ambiguity.

### Tier 2 — distilbert-pii (ONNX)

For fuzzy categories (contextual names, free-form addresses, prescription
narratives) we run a **60 MB distilled BERT** trained on a mix of Enron mail,
i2b2 de-identification challenge data, and synthetic augmentation. It emits
BIO-tagged spans with per-token confidence. Anything above 0.72 confidence
is accepted; below that it becomes a Tier 3 candidate.

Latency: 8–14 ms per KB on a single L4 GPU (or CPU with roughly 6× penalty).

### Tier 3 — teacher pass (LLM, opt-in)

For sensitive payloads (health tier, insurance tier) the customer can opt
into a follow-up audit against a larger model. This runs asynchronously by
default and *adds* redactions the earlier tiers missed. Latency: ~180 ms.
Only Tier 3 uses an external LLM; Tiers 1–2 stay inside our VPC.

### Reconciler

Given overlapping spans from three detectors, we:

1. Prefer a longer span over a shorter one at the same start.
2. Prefer a higher-precedence detector (Tier 1 checksummed > Tier 2 model
   confidence > Tier 3 audit).
3. Reject any Tier 1 hit that fails its validator (a "credit card" that
   fails Luhn is not a credit card).
4. Emit one flat, non-overlapping span list to the renderer.

## Tokenization vault

For customers on the Startup tier and above, `mode="tokenize"` returns
format-preserving tokens (`tok_email_a3f2b1` for an email, `tok_card_9c47a2`
for a credit card) instead of typed placeholders. The token → cleartext
mapping lives in the customer's isolated vault.

* Each customer workspace has an **envelope-encrypted vault** — per-workspace
  AES-GCM data key, wrapped by AWS KMS (`aws:kms:key/…`). The unwrapped key
  never leaves the KMS-signed enclave.
* The vault stores `(token, ciphertext, algorithm, created_at,
  workspace_id)` rows in a single-tenant Postgres per region.
* Reverse lookups (`POST /v1/detokenize`) require a **separate API key
  scope** (`shroud:detokenize`) that the primary redaction key does not have
  — so a compromised logging key cannot exfiltrate raw values.

## Deployment topology

```
                          ┌────────────────────┐
                          │  Cloudflare edge   │
                          │  (WAF + auth)      │
                          └──────────┬─────────┘
             ┌───────────────────────┼──────────────────────┐
             │                       │                      │
        us-east-1              eu-central-1            ap-south-1
        ┌──────┐               ┌──────┐               ┌──────┐
        │k3s   │               │k3s   │               │k3s   │
        │pool  │               │pool  │               │pool  │
        └──┬───┘               └──┬───┘               └──┬───┘
           │                      │                      │
      ┌────▼────┐            ┌────▼────┐            ┌────▼────┐
      │Postgres │            │Postgres │            │Postgres │
      │vault-us │            │vault-eu │            │vault-ap │
      └─────────┘            └─────────┘            └─────────┘
```

Data residency is enforced at the router by inspecting the tenant's
configured region — a `X-Shroud-Region: eu` header or the customer's default.
Payloads never cross regions.

## Failure modes we designed against

* **The regex misfires on a valid credit card**: reject via Luhn before it
  reaches the renderer; log the false positive to the training set.
* **The classifier over-reaches on a fake name**: cap Tier 2 confidence at
  0.85 unless corroborated by another detector.
* **A customer's key is rotated mid-flight**: outstanding tokens are still
  reversible by the old key for 72 h grace; new tokens use the new key.
* **A tenant hits their rate limit**: we return `429` with a
  `Retry-After` header and a `X-Shroud-Backoff` hint; SDKs honour it.
* **A whole region goes down**: the router shifts traffic to the nearest
  in-jurisdiction region if the tenant allows it; otherwise it fails closed
  (rather than sending EU PII to a US pool).

## The public surface

Three endpoints, five verbs, one webhook. See [`docs/api.md`](docs/api.md)
for the full spec. Every response includes a `request_id` — reference it
when opening a support ticket.

## What's *not* in here (yet)

* Row-level policy engine for warehouse redaction (H2 2026).
* On-prem appliance (Q4). Same detectors, no egress.
* Language coverage beyond English is currently patchy for the classifier;
  we ship en/es/de/fr well, everything else is regex-only.

## Contributing

The classifier training pipeline, the eval harness, and the pattern
reference implementation are open-source under
[github.com/shroud/shroud-core](https://github.com/shroud/shroud-core). The
hosted service is not.
