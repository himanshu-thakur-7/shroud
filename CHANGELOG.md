# Shroud — Changelog

## 0.4.2 — 2026-06-24

* Added the OpenAI wrapper integration (`shroud.integrations.openai.wrap`).
  Transparent prompt/response redaction; drop-in compatible with the OpenAI
  SDK.
* Sentry `before_send` hook now scrubs `breadcrumbs[].message`.
* The FastAPI middleware example was rewritten to use `starlette.middleware.base`.

## 0.4.1 — 2026-05-14

* Fixed a false positive on 9-digit ABA routing numbers where the pattern
  hit any 9-digit substring. Added the mod-10 checksum validator.
* Client now retries once on 5xx with 250 ms → 500 ms backoff.

## 0.4.0 — 2026-04-30

* **Region routing.** Requests carry a `region` field (or default to the
  workspace's pinned region). Cross-region requests are rejected with a
  409 `region_mismatch`.
* Added `redact_json` for recursive JSON payload scrubbing.
* Distilbert-pii detector is on by default for Team-tier requests.

## 0.3.0 — 2026-03-18

* Added the reversible tokenization vault (see `ARCHITECTURE.md`).
* New endpoint: `POST /v1/detokenize` with separately scoped keys.
* Token format is now `tok_<type>_<6-char>[_<crc4>]` — the CRC4 suffix
  is optional and validated client-side to catch copy-paste typos.

## 0.2.0 — 2026-02-11

* First public release. Redact-only. 22 detector types.

## 0.1.0 — 2026-01-06

* Internal preview.
