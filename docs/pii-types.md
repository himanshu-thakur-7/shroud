# Shroud — Detector types

The 28 categories Shroud detects, with their canonical placeholder, token
prefix, detector tier, and false-positive rate on our internal eval set
(6.1 M labelled spans, refreshed 2026-05).

| Category        | Placeholder     | Token prefix    | Tier | FP rate |
|-----------------|-----------------|-----------------|------|---------|
| EMAIL           | `[EMAIL]`       | `tok_email_`    | 1    | 0.001 % |
| PHONE           | `[PHONE]`       | `tok_phone_`    | 1    | 0.04 %  |
| IP_ADDRESS      | `[IP]`          | `tok_ip_`       | 1    | 0.02 %  |
| MAC_ADDRESS     | `[MAC]`         | `tok_mac_`      | 1    | 0.00 %  |
| URL_WITH_TOKEN  | `[URL_TOKEN]`   | `tok_url_`      | 1    | 0.11 %  |
| ADDRESS         | `[ADDRESS]`     | `tok_addr_`     | 2    | 1.6 %   |
| NAME            | `[NAME]`        | `tok_name_`     | 2    | 3.4 %   |
| DOB             | `[DOB]`         | `tok_dob_`      | 1    | 0.05 %  |
| DATE            | `[DATE]`        | `tok_date_`     | 1    | 0.90 %  |
| SSN             | `[SSN]`         | `tok_ssn_`      | 1    | 0.001 % |
| ITIN            | `[ITIN]`        | `tok_itin_`     | 1    | 0.001 % |
| EIN             | `[EIN]`         | `tok_ein_`      | 1    | 0.01 %  |
| DL_NUMBER       | `[DL]`          | `tok_dl_`       | 1    | 0.20 %  |
| PASSPORT        | `[PASSPORT]`    | `tok_pass_`     | 1    | 0.03 %  |
| CARD            | `[CARD]`        | `tok_card_`     | 1    | 0.00 %  |
| CARD_CVV        | `[CVV]`         | `tok_cvv_`      | 1    | 0.30 %  |
| IBAN            | `[IBAN]`        | `tok_iban_`     | 1    | 0.00 %  |
| ABA_ROUTING     | `[ABA]`         | `tok_aba_`      | 1    | 0.02 %  |
| SWIFT           | `[SWIFT]`       | `tok_swift_`    | 1    | 0.01 %  |
| CRYPTO_ADDR     | `[CRYPTO]`      | `tok_crypto_`   | 1    | 0.00 %  |
| MRN             | `[MRN]`         | `tok_mrn_`      | 1    | 0.90 %  |
| NPI             | `[NPI]`         | `tok_npi_`      | 1    | 0.001 % |
| ICD10           | `[ICD10]`       | `tok_icd_`      | 1    | 0.60 %  |
| RX_ID           | `[RX]`          | `tok_rx_`       | 1    | 0.40 %  |
| API_KEY_AWS     | `[AWS_KEY]`     | `tok_awskey_`   | 1    | 0.00 %  |
| API_KEY_STRIPE  | `[STRIPE_KEY]`  | `tok_stripe_`   | 1    | 0.00 %  |
| API_KEY_OPENAI  | `[OPENAI_KEY]`  | `tok_oai_`      | 1    | 0.00 %  |
| JWT             | `[JWT]`         | `tok_jwt_`      | 1    | 0.05 %  |

**Amounts** (currency values) are detected as `[AMOUNT]` in `redact` mode but
never tokenized — you can restore precision from your own ledger.

**Trailing name detection** is the largest source of FPs on Tier 2. Teams
with strong name coverage requirements should either whitelist known
non-names in their workspace, or opt in to Tier 3 for name spans specifically:

```json
{ "text": "…", "mode": "redact", "tier_by_type": { "NAME": 3 } }
```

## What we deliberately do NOT detect

* Free-form dates that aren't paired with a name or medical context (too
  noisy — customers redact everything).
* Race, ethnicity, gender, religion (semantic PII) — these are policy calls,
  not detection calls, and belong in your app layer.
* Passwords (they should never be in a log line to begin with; redacting them
  hides a bug we want you to fix).

## Custom detectors (Team tier+)

Upload a YAML file with named regex patterns and (optional) validator hooks:

```yaml
name: acme-order-id
pattern: 'ORD-\d{8}-[A-Z]{2}'
placeholder: '[ORDER]'
token_prefix: 'tok_order_'
tier: 1
```

`POST /v1/detectors` with the YAML. Detectors are workspace-scoped and hot-
reloaded within 30 s.
