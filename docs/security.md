# Shroud — Security posture

*Owner: `@himanshu` · last review: 2026-06-24 · next review: 2026-09-24*

Everything on this page is intended for prospective customer security teams
and auditors. If you need a signed copy for procurement, email
`security@shroud.dev`.

## Data handling

* **In transit** — TLS 1.3 only. HSTS `max-age=31536000; includeSubDomains`.
  Certificate pinning available for Enterprise customers.
* **At rest** — payload text is *not* persisted by default. If `audit=true`
  is passed on the request, the raw request + response is written to the
  tenant's audit log bucket (S3, per-region), encrypted with a per-tenant
  KMS-wrapped key. Audit logs expire per the tenant's retention policy
  (default 30 days).
* **In-memory** — payloads live in a request-scoped arena that is zeroed
  before the goroutine returns. No process-wide buffers.
* **Tokenization vault** — see `ARCHITECTURE.md#tokenization-vault`.
  Envelope encryption; per-workspace data keys; separate scope for reversal.

## Access control

* **API keys** — SHA-256 hashed at rest. Displayed exactly once at creation.
  Scoped: `shroud:redact`, `shroud:tokenize`, `shroud:detokenize`,
  `shroud:admin`. The default key on a new workspace has `redact` only.
* **SSO** — SAML 2.0 + SCIM (Okta, Azure AD, JumpCloud) on Team tier and
  above. IdP-initiated only.
* **Audit** — every admin action (key rotation, member add, policy change)
  is written to the tenant's audit log. Exports available on Team tier.

## Compliance

| Framework | Status                                             |
|-----------|----------------------------------------------------|
| SOC 2 Type II | Type I complete 2026-03; Type II audit in flight, expected Q4 2026 |
| HIPAA     | BAA available on Team tier                         |
| GDPR / UK-DPA | Sub-processor list below; DPA available on request |
| PCI DSS   | Level 4 self-attested; PAN never persisted in cleartext |
| CCPA / DPDP | Delete-my-data endpoint (`DELETE /v1/workspace/data`) |

### Sub-processors

* Cloudflare (edge, WAF)
* AWS (compute, KMS, S3) — us-east-1, eu-central-1, ap-south-1
* Postgres (self-managed on AWS RDS, single-tenant per region)
* Datadog (metrics & operational logs — never customer payloads)
* Vanta (continuous compliance monitoring)

## Incident response

* On-call rotation covers 24×7×365 (2 engineers, weekly rotation).
* Sev-1 SLO: 15 min ack, 4 h mitigation.
* Customer notification within 72 h of confirmed incident (contractual for
  Team and Enterprise; best-effort for Startup).
* Post-mortems published at `status.shroud.dev` within 10 business days.

## Vulnerability program

* Bug bounty via HackerOne (private, invite-only). Payouts up to $10 K for
  RCE, $5 K for auth bypass, $2 K for information disclosure.
* SBOM published quarterly for the SDK repos.
* Dependency updates via Dependabot; critical CVEs patched within 24 h.

## Frequently-asked security questions

**Where is our data processed?**
Whichever region your workspace is pinned to. Payloads never cross regions
without an explicit consent flag.

**Do you train models on our data?**
No. The Tier-2 classifier is trained on public and synthetic data only. We
do not use customer payloads for model training under any tier.

**Can we self-host?**
Coming Q4 2026. On-prem appliance runs the same three tiers, no egress.

**Who has production access?**
Two engineers. Access is behind Tailscale + hardware key. Every session is
recorded. Read-only access can be broken-glass granted for support with the
customer's explicit approval.
