# datamap: where is the personal data

<p align="center">
  <img src="assets/banner.svg" alt="Datamap — where is the personal data? Schema-aware personal-data mapping for Postgres." width="100%">
</p>

<p align="center">
  <a href="https://github.com/aryansinghshaktawat/datamap/actions/workflows/ci.yml">
    <img alt="CI status" src="https://img.shields.io/github/actions/workflow/status/aryansinghshaktawat/datamap/ci.yml?branch=main&style=flat-square&label=CI">
  </a>
  <a href="LICENSE">
    <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square">
  </a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-14B8A6?style=flat-square&logo=python&logoColor=white">
  <img alt="Dependencies: standard library only" src="https://img.shields.io/badge/dependencies-stdlib%20only-38BDF8?style=flat-square">
  <img alt="Runtime: offline" src="https://img.shields.io/badge/runtime-offline-34D399?style=flat-square">
  <img alt="Tests: 61 passing" src="https://img.shields.io/badge/tests-61%20passing-0F766E?style=flat-square">
</p>

<p align="center">
  <strong>Schema-aware personal-data mapping for Postgres.</strong><br>
  Evidence-backed · masked by default · reviewable · offline · standard library only.
</p>

`datamap` reads a Postgres-flavoured `CREATE TABLE` schema and a folder of synthetic CSV
samples, classifies every column against a reviewable rule set, and writes a data map
(`data-map.csv`, `data-map.html`) plus an optional `review.md` for human decisions.
It reports the category, internal harm tier, notice requirement and retention rule for
each column, always with its evidence. It is offline, standard-library-only Python 3.11+,
and there are no network or model calls at runtime.

## The one command

```bash
python -m datamap run --schema fixture/schema.sql --samples fixture/samples --review --out outputs
```

Add `--as-of YYYY-MM-DD` to pin age calculations; the committed `outputs/` were generated
with `--as-of 2026-12-16`. Requirements: Python 3.11+, standard library only. For tests:
`pip install -r requirements-dev.txt` (pytest 8.3.3) and `pytest`.

`decisions.yml` in the current directory is loaded automatically if it exists; override
the path with `--decisions PATH`. `policy.yml` is read from `./policy.yml` unless
`--policy PATH` is given. `--out` defaults to `./datamap-out`.

## Inputs

1. **Schema** — a Postgres `CREATE TABLE` subset. Supported: `CREATE TABLE`, optional
   `GLOBAL/LOCAL`, `TEMP/TEMPORARY/UNLOGGED`, `IF NOT EXISTS`, schema-qualified names
   (`public.` is stripped; other schema prefixes are kept), quoted identifiers, multi-word
   types, parameterised types, arrays, inline/table-level primary keys, inline/table-level
   `REFERENCES`, `CHECK`/`UNIQUE`, and both `--` and `/* ... */` comments. `ALTER TABLE`,
   `CREATE INDEX`, `INSERT` and other statements are counted as ignored statements.
   A malformed `CREATE TABLE` is reported with its line number and skipped; if zero tables
   parse the tool exits 2.
2. **Samples** — one `<table>.csv` (or `<schema>.<table>.csv`, case-insensitive) per
   table in the `--samples` directory. UTF-8 with optional BOM, headers matched
   case-insensitively, empty cells ignored, rows capped at 1000, files over 2 MB skipped
   with a warning, and extra CSV columns warned about by column name only. A schema column
   with no CSV column has zero samples. `users.referral_code` is the fixture's zero-sample
   column.
3. **`policy.yml`** — per-category `harm_tier`, `needs_notice`, `retention_months`,
   `retention_why`, plus `children_note`, `j8_children_table` (`note_only` or `inherit`),
   and optional `column_overrides`. Values left as `?` are allowed for drafting, become
   `TBD` in outputs, and produce one console warning:
   `policy.yml has N unanswered fields`. Structural or value errors exit 2 with a line
   number.
4. **`decisions.yml`** — human review decisions; see “Review workflow” below. It persists
   between runs and is only rewritten when `--apply` is used.
5. **`--extra-csv PATH`** (repeatable, optional) — a spreadsheet-style CSV export becomes
   a pseudo-table `sheet:<stem>`; every header becomes a column typed `unknown`, and its
   rows are treated as samples (same row/size caps and UTF-8-BOM handling). This is the
   cheap path for the brief's “two spreadsheets”; a support-tool export or inbox dump
   plugs in the same way (CSV export of tickets, or sampled message bodies as free text).

## Categories and harm tiers

The eight categories are `not_personal`, `identifier`, `contact`, `financial`, `health`,
`children`, `credential`, and `free_text_pii`.

DPDP does **not** define a special or sensitive category of personal data: s.2(t) defines
personal data broadly as “any data about an individual who is identifiable by or in
relation to such data”; the specific additional regime for children is in s.9 (and
Significant Data Fiduciaries in s.10), not a sensitivity label. “High harm” in this tool
is therefore an **internal** tier, not a legal category. The current internal policy gives
high harm to `identifier`, `financial`, `health`, `children` and `credential`; standard
to `contact` and `free_text_pii`; and none to `not_personal`. A stored full card number is
a finding in its own right beyond classification: card-network / PCI DSS rules prohibit
retaining full primary account numbers and sensitive authentication data in the ordinary
course, so `payments.card_number` (a legacy pre-tokenisation column) should be tokenised
or purged.

## How a column is classified

Evidence is collected, then a deterministic decision is made:

1. **Type evidence** — `inet`/`cidr` is strong evidence for `identifier` (IP address);
   boolean, numeric and timestamp types are evidence *against* contact/free-text/name
   shapes unless the name says `dob` or `birth`; `text`, `varchar(>100)`, `json` and
   `jsonb` make a column a free-text candidate.
2. **Name evidence** — column names are split on `_`, `-`, spaces, camelCase and
   digit/letter boundaries, then matched phrases-first (longest first), then single
   tokens, against the dictionary in `config.py`. `name` with an entity qualifier (event
   name, product name, file name, company name) is not personal. `*_id` follows the
   foreign-key/people-link decision: `users` links (`user_id`, `actor_user_id`) are
   treated as personal identifier links in review; `order_id` to `orders` is not personal.
3. **Value evidence** — patterns are checked on non-empty samples (and unanchored
   versions scan free text):
   - **Email** — local part, `@`, dot-separated domain labels and a 2–24 letter TLD
     (case-insensitive).
   - **Indian mobile** — after removing spaces, dashes and dots, optional `+91`/`91`/`0`
     then 10 digits starting 6–9; all-same digits rejected. In text, a space/dash is
     allowed between two five-digit halves.
   - **PAN** — `[A-Z]{5}[0-9]{4}[A-Z]` (case-insensitive); 4th letter `P` is recorded as
     an individual PAN.
   - **Aadhaar** — 12 digits starting 2–9 with a valid Verhoeff checksum. Verhoeff is a
     dihedral-group checksum: digits are processed right-to-left through tables `D` and
     `P`; a valid number reduces to 0. It catches every single-digit error and adjacent
     transposition. In text, groups of four with optional space/dash are accepted.
   - **Card** — after normalising separators, 13–19 digits passing Luhn. Luhn doubles
     every second digit from the right, subtracts 9 if over 9, and sums to a multiple of
     10; all-same digits are rejected. In text, spaces/dashes are allowed.
   - **GSTIN** — 2-digit state code, PAN, entity digit, `Z` and a mod-36 check character
     computed with the `0-9A-Z` alphabet and weights 1/2 alternating. A GSTIN embeds a
     PAN, so it is masked like a PAN. **J3 rule:** if the embedded PAN's 4th letter is
     `P` (individual/proprietorship), the GSTIN is personal `financial`; otherwise it is
     reported `not_personal` as a business identifier with masked valid-GSTIN evidence.
     The fixture's `payments.billing_gstin` embeds a business PAN (4th letter not `P`), so
     it lands as `not_personal` high with `V-GSTIN-BUSINESS` evidence.
   - **PIN code** — `[1-9][0-9]{5}`; weak alone and only counted with a name token such as
     `pincode`.
   - **IP** — `ipaddress.ip_address()` (IPv4 and IPv6); also strong with an `inet` column.
   - **Date** — ISO or day-first, parsed with `datetime.date`, between 1900-01-01 and the
     `--as-of` date.
   - **bcrypt / argon2** — the standard encoded hash prefixes and lengths.
   - Weak heuristics in `shapes.py`: person-name shape (2–4 words, capitalised or
     non-Latin script, no digits; combining marks are allowed in Indic scripts), address
     shape (digit + comma, or words such as road/street/sector/flat/apts/lane/cross/house),
     health words (allergy, wheelchair, diabetic, asthma, epilepsy, medication, pregnant),
     and under-18 dates.
4. **Free-text scan** — for free-text candidates, unanchored phone, Aadhaar, PAN, card,
   GSTIN and email scans record counts and masked last-four values only.
5. **Children rule** — a date-of-birth column with at least one sample whose age is under
   18 at `--as-of` becomes `children` (high) with the parental-consent note and the
   children retention rule. `event_attendees.attendee_dob` has 2 of 3 samples under 18 at
   2026-12-16. If a date-of-birth column has no samples but the table has samples and a
   children-context column (such as `guardian_email`), it becomes `children` at medium
   confidence, needs review.
6. **J8 children-table note** — when a table contains a `children` column, every other
   personal column in that table gets the note “Table holds data about under-18s; see
   children note”. With `j8_children_table: "note_only"` (chosen here) those columns keep
   their own category's harm/notice/retention values; `"inherit"` would make them inherit
   the children values.

Decision rules: a human decision wins (high, `human_decision`); no samples is a low
best guess in review; a validated pattern on >=2/3 samples is high; strong name + value
agreement >=2/3 is high; strong name only is medium review; weak name + value agreement
>=2/3 is high; value only >=1/3 is medium review; free text with PII is medium review
(no PII: low review); strong not-personal token with clean samples is high (PII in samples
is a conflict, medium review at the value category); name/value disagreement goes to the
value category with a conflict note; a location token with no PII is `not_personal`
medium auto; and nothing firing is `not_personal` low review. `city`, `district` and
`country` are location tokens resolving to `not_personal` medium (not reviewed) with the
note “location: personal only in combination; see README”. `state` alone is ambiguous
(address state vs workflow state) and the samples decide: known state names become
location `not_personal` medium, otherwise workflow states become `not_personal` high.

**No model in the loop.** Rules carrying their own evidence beat a model that cannot
explain itself; where the rules are silent the column goes to review at low confidence.
The full evidence string in outputs is `rule_id: detail` entries joined with `; `.

## Obligations the map supports (read from the Act, see `DPDP-NOTES.md`)

- **L1 — personal data / Data Principal (s.2(t), s.2(j)):** data about an identifiable
  individual, including a child/guardian; the map separates personal from non-personal.
- **L2 — notice (s.5(1)–(3)):** notice at or before consent/processing, covering the data
  and purpose, rights under s.6(4)/s.13 and how to complain to the Board, in English or an
  Eighth Schedule language; hence `needs_notice` is `yes` for personal categories.
- **L3 — children (s.2(f), s.9(1)–(3)):** under 18; verifiable parental/lawful-guardian
  consent before processing; no likely detrimental processing; no tracking, behavioural
  monitoring or targeted advertising directed at children.
- **L4 — erasure/retention (s.8(7), s.12(3)):** unless retention is required by law, erase
  on withdrawal of consent or when the purpose is no longer served, whichever is earlier;
  processors must erase too; erasure requests under s.12(3) have a parallel rule.
- **L5 — what a Data Principal can ask for (ss.11–14):** a summary of personal data and
  processing activities, identities of other fiduciaries/processors it was shared with and
  prescribed information (s.11); correction, completion, updating and erasure (s.12);
  grievance redressal (s.13); nomination for death/incapacity (s.14).
- **L6 — breach (s.8(6)):** intimation of a personal data breach to the Board and each
  affected Data Principal in the prescribed form and manner; high-harm tagging helps
  prioritise incident response.
- **L8 — legitimate uses (s.7):** closed list (voluntary provision, State benefits/
  functions, legal disclosure, court orders, medical emergency, public health, disaster,
  employment). None is shown for these fixture columns, so notice/consent is the default.
- **L9 — dated caveat:** the Act and Rules are notified in phases. As of **16 December
  2026**, Act provisions in phase (a) and (b) (s.1(2), s.2, ss.18–26, ss.35, 38–43,
  s.44(1)&(3), s.6(9), s.27(1)(d)) and Rules 1, 2, 4 and 17–21 are in force; the
  substantive provisions including ss.3–17 and ss.28–34 and Rules 3, 5–16, 22–23 commence
  on **13 May 2027**. This map is a readiness exercise against the notified text; re-check
  the Gazette on the day you rely on it.

## Children

`attendee_dob` is a `DATE` column whose `dob` token plus date matches would otherwise be
`identifier`. At `--as-of 2026-12-16`, two of three samples (born 2011 and 2010) belong to
under-18s, so the children rule overrides the category to `children` with high confidence.
Its notes carry “Can hold under-18s: verifiable parental consent required” and the
`children_note` from `policy.yml` citing s.9; its retention rule also cites verifiable
parental consent under s.9 and erasure under s.8(7). Under J8 (`note_only`),
`attendee_name`, `guardian_email` and `medical_notes` keep their own categories and get
the note “Table holds data about under-18s; see children note”; `users.dob` is not
`children` and gets no such note.

## City and other location fields

A city on its own is not personal data: many people share a city and the value does not
identify an individual. A city **plus a full name (or another identifier) in the same
row/table** can identify a person, because the combination singles them out. That is why
this tool does **not** flag `users.city` or `event_attendees.city` as personal; both are
`not_personal` with a medium-confidence `N-LOCATION` evidence note saying location is
personal only in combination. Because the same table has an identifier-category name
column (`full_name` in `users`, `attendee_name` in `event_attendees`), each city row also
gets the combination note “Not personal alone; combined with <name> in this table it forms
part of a personal record.”, and the HTML shows a one-line table note under that table's
heading. `district` and `country` follow the same location rule. `state` alone is
ambiguous (address state or workflow state): known Indian state names make it a location
`not_personal` medium, while other sample values are treated as workflow states
`not_personal` high.

## Masking and data handling

- **Last-four rule:** no full PAN, Aadhaar, card number, phone number or GSTIN is ever
  shown. `mask_last4()` returns `…` plus the last four alphanumeric characters (or
  `…***` for very short values). The mask is used for pattern evidence and `redact_text()`.
- **Samples are never quoted:** evidence shows counts, pattern names, and masked last-four
  values only for phone/Aadhaar/PAN/card/GSTIN; everything else (emails, names, addresses,
  IPs, dates, free text) is counts and pattern names only. A GSTIN is masked like a PAN
  because it contains a PAN.
- **`redact_text()`** scans strings in this order: (1) Luhn-valid card numbers in text,
  (2) Verhoeff-valid Aadhaar in text, (3) GSTIN in text, (4) PAN in text, (5) Indian
  mobile in text, (6) email in text → `[email]`, (7) any registered sample value of 6+
  characters → `[redacted]`. GSTIN comes before PAN so the PAN embedded in an unmasked
  GSTIN cannot leak. It runs on every evidence detail, note, console line, warning, error
  and internal-exception message. `sys.excepthook`/the CLI prints
  `datamap: internal error <ExceptionName>: <redacted message>` and exits 4; `--debug`
  shows line-by-line redacted traceback only when requested.
- **Registry and leak gate:** `SampleRegistry` is a process-global in-memory set of raw
  sample cells that matched a PII pattern/heuristic plus long cells from personal
  columns. After outputs are written, `leak_gate()` scans every output file and all
  console text for a registered value (6+ chars), an unmasked Indian mobile, a 12-digit
  Verhoeff-valid run, a 13–19 digit Luhn-valid run, or a PAN/GSTIN pattern. On failure it
  deletes all output files, prints
  `LEAK GATE: unmasked identifier in <filename>; outputs removed` to stderr (without the
  value), and exits 3.
- **Offline:** all processing is local; there are no network calls and no model calls.

## If someone runs it on real data

It reads the schema and sample CSVs locally and sends nothing anywhere: no model, no
network, no telemetry. Outputs contain no sample values — only counts, pattern names and
masked last-four characters — and the leak gate deletes outputs and exits 3 if anything
slips through. Even so: **do not commit real samples, do not paste them into prompts or
issues, and delete the samples folder after the run.** The fixture in this repository is
synthetic; never replace it with real data.

## Review workflow

Run with `--review` to get `review.md`. It lists every medium/low-confidence
(`needs_review`) column with the current call, masked evidence, why it is in review
(no samples, name only, conflict, free text, or value evidence only) and a checkbox, then
ends with a ready-to-edit YAML block containing one entry per reviewed column
(`personal: "?"`, blank note/decided_by/decided_on). Fill it in, save it as a file, and
run:

```bash
python -m datamap run --schema fixture/schema.sql --samples fixture/samples \
  --decisions decisions.yml --apply filled-in.yml --review --out outputs
```

`--apply` validates the file (any error exits 2 listing `table.column` and the problem,
without echoing sample values), merges it into `decisions.yml` keyed by
`(table, column)` (later entries win), fills `sql_type` from the schema, writes
`decisions.yml` sorted by table/column, and reclassifies. Every later run loads
`decisions.yml` automatically, so the decision survives without `--apply`. A decision for
a column no longer in the schema is listed under **Stale decisions** in `review.md` and
the summary and is not applied. If `sql_type` changed since the decision, the decision is
still applied but gets the note
`type changed since decision (was X, now Y); re-check`. A `personal: "no"` decision gives
`not_personal`, high confidence, `review_status = human_decision`.

## Outputs

- **`data-map.csv`** — columns: `table,column,sql_type,category,harm_tier,evidence,
  confidence,needs_notice,retention_months,retention_why,review_status,notes`. One row per
  schema column in schema order. Written UTF-8 with BOM (`utf-8-sig`), CRLF line endings
  and minimal quoting so Excel shows Devanagari and `…` correctly; cells starting with
  `=`, `+`, `-`, `@`, tab or carriage return get a leading `'` formula-injection guard;
  evidence/notes are joined with `; ` and contain no newlines.
- **`data-map.html`** — one self-contained file with inline CSS, no JavaScript and no
  external assets. It has title/run date/input file names, count cards (personal columns
  out of total, needs notice, high harm, awaiting review), a legend (category colours,
  harm badges, confidence and “high harm is an internal tier, not a legal category”),
  one section per table in schema order (with any table notes such as the location/name
  combination), high-harm rows highlighted with a “sensitive” badge, children rows with
  an “under-18s: verifiable parental consent” badge, review rows with a “needs review”
  badge, per-column notes in the status cell, stale decisions if any, and a footer with
  the same “What this map does not cover” list plus the reminder that samples are never
  shown. Every dynamic string is masked and HTML-escaped after masking.
- **`review.md`** — the review packet described above.

---

## Brand and repository

- **Name / tagline:** Datamap — *Where is the personal data?*
- **Brand assets:** [`assets/banner.svg`](assets/banner.svg),
  [`assets/logo.svg`](assets/logo.svg), [`assets/mark.svg`](assets/mark.svg)
- **Palette and voice:** [`assets/brand-guidelines.md`](assets/brand-guidelines.md)
- **License:** [MIT](LICENSE) · **Changelog:** [CHANGELOG.md](CHANGELOG.md) ·
  **Contributing:** [CONTRIBUTING.md](CONTRIBUTING.md) ·
  **Security:** [SECURITY.md](SECURITY.md)
- **Plan and decisions:** [PLAN.md](PLAN.md) (build plan),
  [DPDP-NOTES.md](DPDP-NOTES.md), [DECISIONS-LOG.md](DECISIONS-LOG.md),
  [AI.md](AI.md), [ai-log.txt](ai-log.txt)

```
datamap/
├── datamap/          # CLI, parser, rules, masking/leak gate, reports
├── fixture/          # synthetic schema + six CSV samples
├── outputs/          # committed data-map.csv, data-map.html, review.md
├── tests/            # 61 tests (pytest)
├── assets/           # logo, banner, mark, brand guidelines
└── policy.yml        # notice, harm, retention rules (from DPDP-NOTES.md)
```

### Disclaimer

Datamap is a screening and review aid, not legal advice. The legal notes in
[`DPDP-NOTES.md`](DPDP-NOTES.md) are a dated reading of the official Act/Gazette text and
must be verified and owned by the user; the fixture is synthetic and must never be
replaced with real personal data in prompts, commits, or issues.

---

## What I cut

- **No model in the loop** — rule-based evidence only; silent cases go to review instead
  of an unexplainable guess (rules that carry their evidence beat a model that cannot
  explain itself).
- **Inputs other than Postgres `CREATE TABLE` and CSV** — `--extra-csv` covers spreadsheet
  exports as `sheet:<stem>` pseudo-tables; a support tool would plug in via its CSV
  export (ticket columns as columns, free text as free-text candidates) and an inbox via a
  sampled CSV export of message bodies treated as free text. No live connectors.
- **`ALTER TABLE`, schema history and other SQL dialects** — schema changes over time are
  not diffed; only the supplied `CREATE TABLE` statements (other statements are counted
  and ignored).
- **Table-level combination analysis beyond the note** — the map does not turn a
  `city` + `full_name` combination into a new personal category; it keeps both columns
  honest and records the combination note in CSV and HTML.
- **Multi-column consent tracking** — no consent record join or purpose-level consent
  ledger.

## Known limits

- Three samples per table is thin; evidence is a screening aid, not proof of population
  coverage.
- Free text can only be reported as “possibly personal” (`free_text_pii`), with masked
  counts of what the patterns found.
- Randomly generated Aadhaar, PAN and phone values can in principle collide with real
  identifiers because there are no reserved test ranges for them; the fixture's values
  were generated with computed Verhoeff/Luhn/GSTIN check digits, the outputs mask them
  anyway, and the fixture is synthetic.
- The GSTIN check-character algorithm is verified in the tests against a published GSTIN
  example; the Aadhaar/PAN/phone values in the fixture are synthetic.
- Name/address/health heuristics are intentionally weak and only raise confidence when
  the column name agrees (or give medium review when value-only).
- The legal notes are a dated reading of the Gazette text as at 16 December 2026; the
  substantive obligations are not yet in force until 13 May 2027, and the candidate must
  verify and own the legal reading before using this on real data.
