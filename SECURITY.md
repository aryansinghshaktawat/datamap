# Security policy

## Reporting

Please report suspected vulnerabilities privately through
[GitHub Security Advisories](https://github.com/aryansinghshaktawat/datamap/security/advisories/new).
Do not open a public issue for a leak, bypassed leak gate, or unsafe exception path.

## Data safety in reports

- **Never include real personal data** in an issue, advisory, log, or reproduction.
- Use the synthetic fixture in `fixture/` or sanitised placeholders.
- If you are reporting a leak, describe the class of value and the code path; do not
  paste the raw value.

## Scope

Datamap is an offline, standard-library-only tool. Its security-relevant guarantees are:

- no network or model calls at runtime;
- sample values are never quoted in outputs or console logs;
- evidence shows masked last-four values or counts only;
- `redact_text()` covers console output, notes, warnings, errors, and internal exceptions;
- `leak_gate()` deletes all outputs and exits 3 if an unmasked identifier slips through.

See `README.md` and `PLAN.md` for the full contract.
