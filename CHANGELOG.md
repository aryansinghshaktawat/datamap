# Changelog

All notable changes to Datamap are documented here.

## [0.1.0] — 2026-12-16

Initial release.

- Offline, standard-library-only Python 3.11+ CLI for mapping personal data in a
  Postgres-flavoured schema using synthetic CSV samples.
- Rule-based classification with explicit evidence across eight categories:
  `not_personal`, `identifier`, `contact`, `financial`, `health`, `children`,
  `credential`, `free_text_pii`.
- Masked last-four evidence, process-global sample registry, redaction order
  (card → Aadhaar → GSTIN → PAN → phone → email → registry), and a leak gate that
  deletes outputs and exits 3 on an unmasked identifier.
- Review workflow: `review.md` with ready-to-edit decision YAML, `--apply`, persistent
  `decisions.yml`, stale decisions, and type-change notes.
- Outputs: Excel-safe `data-map.csv`, self-contained `data-map.html`, and `review.md`.
- Policy-driven notice, harm-tier, retention, and children-table rules in `policy.yml`.
- Extra spreadsheet-style CSV inputs via `--extra-csv`.
- Synthetic fixture with computed Verhoeff/Luhn/GSTIN checksums and 61 tests.
