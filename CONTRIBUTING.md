# Contributing

Thanks for taking a look at Datamap.

## Development

Requirements: Python 3.11+ and pytest 8.3.3.

```bash
pip install -r requirements-dev.txt
pytest -q
```

Run the documented command locally:

```bash
python -m datamap run \
  --schema fixture/schema.sql \
  --samples fixture/samples \
  --review \
  --out outputs \
  --as-of 2026-12-16
```

## Ground rules

- **Standard library only** for the tool itself; no network or model calls at runtime.
- **Never add real personal data** to fixtures, tests, issues, or commits. The fixture is
  synthetic; keep it that way.
- Every regex belongs in `datamap/patterns.py` as a module-level constant ending in `_RE`.
- Use the provided `datamap/checksums.py` and `datamap/yamlmini.py` rather than duplicating
  checksum or YAML logic.
- Do not reintroduce raw sample values into outputs, evidence, notes, warnings, errors, or
  exception messages. Run the full test suite, including the leak tests.
- Legal statements belong in `DPDP-NOTES.md` and `policy.yml` only after being checked
  against the official Act/Gazette text; keep claims narrow and cite the section.
- If you change `policy.yml`, keep the values traceable to `DPDP-NOTES.md` and
  `DECISIONS-LOG.md`.

## Pull requests

- Explain the behaviour change and which tests cover it.
- Call out any change to output schemas or CLI flags explicitly.
- Keep pull requests small and focused; include a synthetic fixture/test for new rules.
