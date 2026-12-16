# Datamap: build plan for "Where is the personal data" (Assignment 02)

Complete build plan, written to be handed to DeepSeek one phase at a time. Every file, contract, rule, fixture, test and acceptance check is here, and the gaps from the first review are closed. Appendix A is a script that builds the folder, the schema, the synthetic samples (with checksums computed, not hand-typed), two provided modules and the config templates, then zips it.

**Three warnings before you start:**

1. **The brief forbids using AI to decide what the law requires.** This plan contains no DPDP obligations or section numbers. Read the Act, answer §1.1 in `DPDP-NOTES.md`, and copy your answers into `policy.yml`. The tool reads notice and retention rules from that file, so the legal claims in the output are yours and traceable.
2. **Never put real personal data into DeepSeek or any other model.** The fixture is synthetic. The README must say what the tool does if someone feeds it real data (§16).
3. **Nothing in this plan has been executed.** Run the scaffold script first and fix any error before giving DeepSeek anything (§0).

---

## 0. How to use this plan

1. **Run the scaffold** (Appendix A): `python make_scaffold.py`. Confirm it prints its summary and creates `datamap.zip`. Then run `pytest`: the checksum tests (with published examples) and the regex-compile test should pass, and the GSTIN test is skipped until you add an official example (§7.3).
2. **Paste §0–§12 into DeepSeek** once as the "master spec". Tell it: *"This is the spec. Don't write code yet. Confirm you understand and list any ambiguities."*
3. **Read the Act and fill in** `DPDP-NOTES.md`, `DECISIONS-LOG.md` and `policy.yml` (§1.1, §1.2, §10). You can do this while DeepSeek works on Phases 1–2.
4. **Paste the phase prompts in §15** one at a time. Run each phase's acceptance check before moving on.
5. **Keep `ai-log.txt` open the whole time.** Every time you reject or change DeepSeek's output, write one line: what it suggested, why it was wrong, what you did. AI.md is written from this log at the end.
6. **Rules to give DeepSeek every time:**
   - Output complete files with no `...` and no `TODO`.
   - Python 3.11, standard library only. No network, no model calls.
   - Never print, log or raise with a sample value unless it has passed through `mask_last4()` or `redact_text()`.
   - Every regex is a module-level constant in `datamap/patterns.py` whose name ends in `_RE`. A test compiles all of them.
   - `datamap/checksums.py` and `datamap/yamlmini.py` already exist. Use them; don't rewrite them.

---

## 1. Decisions you make yourself (before coding)

### 1.1 Legal questions: answer from the Act's text, in `DPDP-NOTES.md`

| # | Question | Drives |
|---|---|---|
| L1 | How does the Act define "personal data" and "data principal"? | What counts as `not_personal` |
| L2 | When must a notice be given, and what must it contain? | `needs_notice` per category |
| L3 | Who is a "child", what consent is required, and what processing is prohibited for children? | The children note and retention text |
| L4 | When must personal data be erased, or stop being retained? | `retention_why` lines |
| L5 | What can a data principal ask for about their own data? | Why the map exists (README intro) |
| L6 | What must happen after a personal data breach? | Why high harm tier matters |
| L7 | Does the Act create a special or sensitive category of personal data? Confirm from the definitions, not from memory. | The README's "high harm is internal, not legal" statement |
| L8 | Are there uses that don't need consent (legitimate uses)? Do any apply to this company's columns? | `needs_notice` exceptions |
| L9 | Are the DPDP Rules notified, and which provisions are in force today? | A dated caveat in the README |

**Method (about 60 minutes, by you):**
1. **Get the text from an official source:** the Gazette notification (egazette.gov.in), MeitY's website, or India Code. Note the URL and the date you accessed it at the top of `DPDP-NOTES.md`.
2. **Read in this order:** the definitions section first, then the chapter on the obligations of a data fiduciary, then the provisions on children, then the chapter on the rights of data principals. Skim the rest.
3. **For each question,** write one or two sentences in plain words, the section (and sub-section) number, and a short quote of the operative words.
4. **For L9,** search the Gazette and MeitY for the DPDP Rules. Write down what is notified and which commencement dates apply. If you can't confirm something, write "not confirmed as of <date>" rather than guessing.
5. **Test a model against the Act.** Ask DeepSeek two or three DPDP questions (for example: special categories, the age of a child, what a notice must contain). Compare each answer with your notes. Any difference is your AI.md "one thing the model got wrong", with the section that proves it. Only record an error that actually happened.
6. **In the README,** keep each claim narrow: state what the section says, not what you think it implies.

### 1.2 Judgment calls: answer in `DECISIONS-LOG.md`

These aren't legal questions, but you need to own and defend each one in the call. For each, write the decision, one line of reasoning, and the effect on the map.

| # | Question | Options | Trade-off to weigh | Fixture case |
|---|---|---|---|---|
| J1 | Foreign keys to people | (a) Personal: a pseudonymous link to a person. (b) Not personal, but noted. (c) Always sent to review. | (a) is safer for a data map; (b) keeps the map readable. Apply the same answer to every such column. | `orders.user_id`, `support_tickets.user_id`, `audit_log.actor_user_id` |
| J2 | PIN code on its own | (a) Like city: not personal alone, explained in the README. (b) Contact, because it narrows an address to a small area. | Consistency with your `city` reasoning matters most. | `users.pincode` |
| J3 | Business GSTIN | (a) Not personal (a business identifier). (b) Personal when the entity is a proprietorship, since it contains the owner's PAN. | The PAN's 4th letter inside the GSTIN is `P` for an individual, so (b) can be a rule with evidence, not a guess. | `payments.billing_gstin` |
| J4 | Harm tiers per category | High for health and financial (from the brief). You decide on credentials, Aadhaar, PAN and children. | Ask: which columns would a breach notice and a board question centre on? | `policy.yml` |
| J5 | Retention months per category | Your numbers, each with a purpose and a trigger. | Don't present business choices as legal requirements. | `policy.yml` |
| J6 | Confidence thresholds | Keep the 2/3 rule in §9, or tighten it. | With 3 samples per table, 2/3 is the practical maximum. | All columns |
| J7 | Stored full card numbers | (a) Classify only. (b) Also add the note "full card number stored; should be tokenised". | (b) shows judgment. Keep it a note, not a legal claim. | `payments.card_number` |
| J8 | Other columns in a table that holds children's data | (a) They keep their own category's notice and harm values, plus a note. (b) They inherit the children values. | (b) is stricter; (a) keeps categories honest. Either way, every personal column in that table gets the note. | `event_attendees.attendee_name`, `guardian_email`, `medical_notes` |

### 1.3 Cut list (decide now, cut in this order if time runs out)

1. `--extra-csv` (§4)
2. The "city plus name" table note (§9.4)
3. `column_overrides` in `policy.yml`
4. Stale-decision "type changed" detection (keep "column removed")
5. HTML legend and polish

**Never cut:** masking, the leak gate, the must-catch and must-not-flag checks, the review list, and decision persistence.

---

## 2. Repository layout

```
datamap/                              # submission root
├── pyproject.toml
├── requirements-dev.txt              # pytest==8.3.3
├── .gitattributes                    # * text eol=lf
├── README.md
├── AI.md
├── PLAN.md                           # this document
├── ai-log.txt                        # running log of what you kept and rejected from DeepSeek
├── DPDP-NOTES.md                     # your answers to L1–L9, with section numbers (written by you)
├── DECISIONS-LOG.md                  # your answers to J1–J8 (written by you)
├── policy.yml                        # harm tier, needs_notice, retention per category (from your notes)
├── decisions.yml                     # human review decisions; persists between runs
├── datamap/
│   ├── __init__.py                   # __version__ = "0.1.0"
│   ├── __main__.py                   # from datamap.cli import main; raise SystemExit(main())
│   ├── checksums.py                  # PROVIDED (Appendix A): Verhoeff, Luhn, GSTIN
│   ├── yamlmini.py                   # PROVIDED (Appendix A): YAML subset parser and writer
│   ├── cli.py                        # argparse, orchestration, exit codes
│   ├── config.py                     # constants: limits, keyword dictionary (§8)
│   ├── model.py                      # Column, Evidence, Classification dataclasses
│   ├── safety.py                     # mask_last4(), redact_text(), registry, leak gate, excepthook
│   ├── sqlschema.py                  # CREATE TABLE parser
│   ├── samples.py                    # CSV sample loader
│   ├── patterns.py                   # ALL regexes (*_RE) + match functions using checksums.py
│   ├── shapes.py                     # weak value heuristics: person-name, address, health words, dates
│   ├── tokens.py                     # column-name tokenizer
│   ├── classify.py                   # rule engine, evidence, confidence
│   ├── policy.py                     # loads and validates policy.yml
│   ├── decisions.py                  # load, validate, merge (--apply), apply, stale detection
│   └── report/
│       ├── __init__.py               # write_all(result, out_dir) -> list[Path]
│       ├── csv_out.py                # data-map.csv
│       ├── html_out.py               # data-map.html
│       └── review_md.py              # review.md
├── fixture/
│   ├── schema.sql
│   └── samples/                      # users.csv, orders.csv, payments.csv, support_tickets.csv,
│                                     # event_attendees.csv, audit_log.csv
├── outputs/                          # generated, committed: data-map.csv, data-map.html, review.md
└── tests/
    ├── test_checksums.py             # PROVIDED (Appendix A): published test vectors
    └── test_regexes_compile.py       # PROVIDED (Appendix A)
```

**The one command:**
```
python -m datamap run --schema fixture/schema.sql --samples fixture/samples --review --out outputs
```

`decisions.yml` in the current directory is loaded automatically if it exists (override with `--decisions PATH`).

---

## 3. Core contracts

### 3.1 Data model (`model.py`)

```python
Category = Literal["not_personal", "identifier", "contact", "financial", "health",
                   "children", "credential", "free_text_pii"]
Confidence = Literal["high", "medium", "low"]

@dataclass(frozen=True)
class Column:
    table: str            # unqualified, as written (quotes stripped)
    name: str             # as written (quotes stripped)
    sql_type: str         # normalised, e.g. "varchar(20)", "timestamptz", "numeric(10,2)"
    nullable: bool
    is_pk: bool
    fk_target: str | None # "users.id" or None
    position: int

@dataclass(frozen=True)
class Evidence:
    rule_id: str          # e.g. "N-PHONE", "V-PHONE-IN", "V-AADHAAR-VERHOEFF", "T-INET", "H-DECISION"
    kind: Literal["name", "value", "type", "context", "human"]
    category: Category
    strength: Literal["strong", "weak", "against"]
    detail: str           # human-readable, already masked, e.g. "3/3 samples are Indian mobiles (…2345, …1234, …7654)"

@dataclass
class Classification:
    column: Column
    category: Category
    confidence: Confidence
    evidence: list[Evidence]
    harm_tier: str        # from policy.yml
    needs_notice: str     # "yes" / "no" / "TBD"
    retention_months: str # number or "TBD"
    retention_why: str
    review_status: Literal["auto", "needs_review", "human_decision"]
    notes: list[str]      # e.g. children consent note, conflict notes, stale decision note
    samples_seen: int     # non-empty sample cells for this column
```

### 3.2 Masking (`safety.py`)

The rule from the brief: no full PAN, Aadhaar, card or phone number anywhere. Show the last four only.

```python
def mask_last4(value: str) -> str:
    chars = [c for c in value if c.isalnum()]
    if len(chars) <= 4:
        return "…" + "*" * len(chars)       # too short to show anything safely
    return "…" + "".join(chars[-4:])
```

**Policy for evidence (stricter than the brief, and simpler to guarantee):**
- Sample values are **never** quoted in any output.
- For phone, Aadhaar, PAN, card and GSTIN matches, evidence shows `mask_last4` of each match.
- For everything else (emails, names, addresses, IPs, dates, free text), evidence shows **counts and pattern names only**, e.g. `3/3 samples match email`, `2/3 samples look like person names`, `1/3 samples contain an Indian mobile (…5678)`.
- A GSTIN contains a full PAN, so it is masked like a PAN.

**`redact_text(text: str) -> str`** scans any string with the find-in-text patterns (§7.2), **in this order**, replacing each match:

| Order | Pattern | Replacement |
|---|---|---|
| 1 | Card in text (Luhn-valid) | `mask_last4(match)` |
| 2 | Aadhaar in text (Verhoeff-valid) | `mask_last4(match)` |
| 3 | GSTIN in text | `mask_last4(match)` |
| 4 | PAN in text | `mask_last4(match)` |
| 5 | Indian mobile in text | `mask_last4(match)` |
| 6 | Email in text | `[email]` |
| 7 | Any registry value (6+ characters) | `[redacted]` |

GSTIN must come before PAN. The PAN pattern's lookbehind stops it matching inside an unmasked GSTIN, so if GSTINs weren't masked first, the PAN inside them would slip through. The masked form `…1234` can't re-trigger any pattern.

`redact_text` runs on:
- every evidence detail and note
- every console line
- every warning and error message
- every exception message, via the excepthook

`SampleRegistry` is a process-global `set[str]` holding every raw sample cell value that matched any PII pattern or heuristic, plus every non-empty cell of length 6 or more from columns that ended up classified as personal. It lives in memory only and is used by `redact_text` and the leak gate.

### 3.3 Leak gate

`leak_gate(paths: list[Path], console_text: str) -> None` runs after the outputs are written, over each file and over everything printed to the console.

It fails if any of these is found:
- a registry value of 6 or more characters, verbatim
- an Indian mobile (§7) that is not in masked form
- a 12-digit run that passes Verhoeff
- a 13–19-digit run (spaces or dashes allowed) that passes Luhn
- a PAN or GSTIN pattern match

On failure: delete all output files, print `LEAK GATE: unmasked identifier in <filename>; outputs removed` to stderr (no value), and exit 3.

### 3.4 Errors and logging

- No logging of sample values. All console output goes through one `say()` function that applies `redact_text`.
- CSV and SQL parse errors report the file name and line number only. **Never use `str(e)` on a parsing exception without `redact_text`.**
- `sys.excepthook` prints `datamap: internal error <ExceptionName>: <redact_text(str(e))>` and exits 4. A full traceback is shown only with `--debug`, and each line is redacted.
- Test this deliberately: a detector monkeypatched to raise `ValueError(<an aadhaar>)` must not leak (§14).

---

## 4. CLI (`cli.py`)

```
datamap run --schema PATH [--samples DIR] [--decisions PATH=./decisions.yml]
            [--apply PATH] [--review] [--out DIR=./datamap-out]
            [--policy PATH=./policy.yml] [--as-of YYYY-MM-DD]
            [--extra-csv PATH ...] [--debug]
```

- `--samples` is optional. If missing or not a directory, print one warning and run at lower confidence (§9).
- `--apply PATH`: validate PATH, merge it into the decisions file (§11), write the merged file back, then classify.
- `--review`: also write `review.md`. The one command passes it, so all three outputs come from one run.
- `--as-of`: the reference date for age calculations. Defaults to today. Tests pass `2026-12-16` so results don't change as time passes.
- `--extra-csv PATH` (optional, cut item 1, repeatable): each file becomes a pseudo-table named after the file (e.g. `sheet:customers`). Every column is typed `unknown`, and its rows are the samples. This covers the brief's "two spreadsheets" cheaply.

**Exit codes:**

| Code | Meaning |
|---|---|
| 0 | Run completed |
| 2 | Usage or input error: bad schema path, unparseable schema, invalid `policy.yml`, invalid decisions file |
| 3 | Leak gate tripped |
| 4 | Internal error |

Console summary, 5 to 10 lines: tables and columns parsed, personal columns, needs notice, high harm, needs review, decisions applied, output paths.

---

## 5. Schema parser (`sqlschema.py`)

Postgres-flavoured `CREATE TABLE` only. Other statements (indexes, `ALTER`, `INSERT`) are counted in stats and ignored. State that cut in the README.

**Steps:**
1. **Strip comments** outside quoted strings and identifiers: `--` to end of line, and `/* ... */` (not nested).
2. **Split statements** on `;` at paren depth 0, outside `'...'` and `"..."`.
3. **Match the header** with `CREATE_TABLE_RE`:
   ```
   (?is)^\s*CREATE\s+(?:(?:GLOBAL|LOCAL)\s+)?(?:(?:TEMP|TEMPORARY|UNLOGGED)\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(?P<name>(?:"[^"]{1,128}"|[A-Za-z_][\w$]{0,62})(?:\.(?:"[^"]{1,128}"|[A-Za-z_][\w$]{0,62}))?)\s*\(
   ```
   This matches `CREATE`, optional temp or unlogged modifiers, `TABLE`, optional `IF NOT EXISTS`, then a table name that may be quoted and may have a schema prefix like `public.`, then the opening paren.
4. **Find the body:** from the opening paren, walk characters counting depth (ignoring parens inside quotes) to the matching close.
5. **Split the body** on commas at depth 0 outside quotes, so `NUMERIC(10, 2)` and `CHECK (status IN ('a', 'b'))` stay whole.
6. **Each item:**
   - If it starts (case-insensitively) with `CONSTRAINT`, `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `CHECK`, `EXCLUDE` or `LIKE`, it is a table constraint. Record `PRIMARY KEY (cols)` and `FOREIGN KEY (col) REFERENCES t(col)` on the columns.
   - Otherwise it is a column:
     - The name is the first token (quoted or bare). Strip the quotes and keep the case as written.
     - The type is every token after it up to the first constraint keyword: `NOT`, `NULL`, `DEFAULT`, `PRIMARY`, `REFERENCES`, `UNIQUE`, `CHECK`, `CONSTRAINT`, `GENERATED`, `COLLATE`.
     - This handles multi-word types (`double precision`, `character varying(20)`, `timestamp with time zone`) and arrays (`text[]`).
     - Normalise the type to lower case with spaces collapsed.
     - Record inline `PRIMARY KEY`, `NOT NULL` and `REFERENCES t(col)`.
7. **Table names:** strip a `public.` prefix. Keep other schema prefixes in the name.
8. **Errors:** a `CREATE TABLE` that can't be parsed is reported as `schema.sql line N: could not parse CREATE TABLE` and skipped. If zero tables parse, exit 2.

---

## 6. Sample loader (`samples.py`)

- For each table, look for `<table>.csv` in the samples folder, matching case-insensitively. Also accept `<schema>.<table>.csv`.
- Read with `encoding="utf-8-sig"` (strips an Excel BOM) and `csv.DictReader`.
- Normalise headers: strip whitespace and quotes, and match columns case-insensitively.
- A cell is a sample only if it is non-empty after stripping. Rows are capped at 1000 and files at 2 MB; anything larger is skipped with a warning.
- A CSV column that isn't in the schema produces a warning with the column name only.
- A schema column that isn't in the CSV has zero samples (the fixture includes one: `users.referral_code`).
- Per-row CSV errors report `file:line`; that row is skipped.

---

## 7. Value patterns and validators (`patterns.py`, `checksums.py`)

Every check is a function `match(value: str) -> Match | None` that returns the masked display form. Whole-cell checks use the anchored patterns (§7.1). Free-text scanning and `redact_text` use the find-in-text patterns (§7.2).

Normalisation before whole-cell digit checks: remove spaces, `-` and `.`.

### 7.1 Whole-cell patterns

| Constant | Regex | Explanation | Extra validation |
|---|---|---|---|
| `EMAIL_RE` | `^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){0,8}\.[A-Za-z]{2,24}$` | Local part, `@`, one or more dot-separated domain labels, then a 2–24-letter top-level domain | Case-insensitive |
| `PHONE_IN_RE` | `^(?:\+?91\|0)?[6-9]\d{9}$` (after normalising) | Optional `+91`, `91` or `0` prefix, then 10 digits starting with 6, 7, 8 or 9 | Reject if all ten digits are identical |
| `PAN_RE` | `^[A-Z]{5}[0-9]{4}[A-Z]$` | 5 letters, 4 digits, 1 letter (case-insensitive after `upper()`) | 4th letter `P` means an individual: record it in the evidence ("individual PAN") |
| `AADHAAR_RE` | `^[2-9]\d{11}$` (after normalising) | 12 digits; the first digit is never 0 or 1 | `checksums.verhoeff_valid` must pass |
| `CARD_RE` | `^\d{13,19}$` (after normalising) | 13 to 19 digits | `checksums.luhn_valid` must pass. Reject all-same digits. |
| `GSTIN_RE` | `^[0-3][0-9][A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$` | 2-digit state code, a PAN, an entity number, the letter `Z`, then a check character | `checksums.gstin_valid` must pass |
| `PINCODE_RE` | `^[1-9][0-9]{5}$` | 6 digits, not starting with 0 | **Weak alone.** Counts only together with a name token (§8); otherwise every 6-digit number would match. |
| (no regex) | `ipaddress.ip_address(value)` | Parses IPv4 and IPv6 properly | Also strong evidence when the SQL type is `inet` |
| `DATE_ISO_RE`, `DATE_DMY_RE` | `^\d{4}-\d{2}-\d{2}$`, `^\d{2}[/\-]\d{2}[/\-]\d{4}$` | ISO or day-first dates | Must parse with `datetime.date` and fall between 1900-01-01 and the as-of date |
| `BCRYPT_RE` | `^\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}$` | `$2a$`, `$2b$` or `$2y$`, a 2-digit cost, then 22 salt and 31 hash characters | — |
| `ARGON2_RE` | `^\$argon2(?:id\|i\|d)\$v=\d{1,3}\$m=\d{1,10},t=\d{1,3},p=\d{1,3}\$[A-Za-z0-9+/.]{8,128}\$[A-Za-z0-9+/.]{16,256}$` | The argon2 encoded format: variant, version, parameters, salt, hash | — |

### 7.2 Find-in-text patterns

These have lookarounds instead of `^` and `$`, so they find a value inside longer text without matching part of a longer word or number.

| Constant | Regex | Explanation | Then validate |
|---|---|---|---|
| `PHONE_IN_TEXT_RE` | `(?<!\d)(?:\+?91[\s\-]?\|0)?[6-9]\d{4}[\s\-]?\d{5}(?!\d)` | Optional prefix, then 10 digits starting 6–9, allowing a space or dash between the two 5-digit halves, with no digit directly before or after | Not all-same digits |
| `AADHAAR_IN_TEXT_RE` | `(?<!\d)[2-9]\d{3}[\s\-]?\d{4}[\s\-]?\d{4}(?!\d)` | 12 digits in groups of 4 with optional separators | Verhoeff |
| `CARD_IN_TEXT_RE` | `(?<!\d)(?:\d[\s\-]?){12,18}\d(?!\d)` | 13 to 19 digits with optional single separators | Luhn |
| `GSTIN_IN_TEXT_RE` | `(?<![A-Za-z0-9])[0-3][0-9][A-Za-z]{5}[0-9]{4}[A-Za-z][1-9A-Za-z][Zz][0-9A-Za-z](?![A-Za-z0-9])` | The GSTIN shape, not touching other letters or digits | GSTIN check character |
| `PAN_IN_TEXT_RE` | `(?<![A-Za-z0-9])[A-Za-z]{5}[0-9]{4}[A-Za-z](?![A-Za-z0-9])` | The PAN shape, not touching other letters or digits | — |
| `EMAIL_IN_TEXT_RE` | `(?<![A-Za-z0-9._%+\-])[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){0,8}\.[A-Za-z]{2,24}(?![A-Za-z0-9\-])` | The whole-cell email pattern, with lookarounds so it can't start or end mid-word | — |

### 7.3 Checksums (`checksums.py`, provided)

- **Verhoeff** (Aadhaar): uses the dihedral group D5 multiplication table, a position-dependent permutation table and an inverse table. A valid number reduces to 0. It catches every single-digit error and every swap of adjacent digits.
- **Luhn** (cards): from the right, double every second digit, subtract 9 from any result over 9, and sum everything. The number is valid if the sum is divisible by 10.
- **GSTIN check character:** with the alphabet `0-9A-Z` (values 0–35), for each of the first 14 characters at position `i` (from 0), compute `p = value × (1 if i is even else 2)` and add `p // 36 + p % 36` to a running total. The check character is `alphabet[(36 - total % 36) % 36]`.

**Why published test vectors matter:** the scaffold generates the fixture's Aadhaar numbers with the same tables the tool validates with. If a table were wrong, the two would agree and still be wrong. `tests/test_checksums.py` checks against examples that don't depend on the tables:
- Verhoeff: `2363` is valid and `2364` is not (the worked example on the Verhoeff algorithm's Wikipedia page: the check digit for 236 is 3).
- Luhn: `79927398713` is valid and `79927398710` is not (the worked example on the Luhn algorithm's Wikipedia page).
- GSTIN: **you add one** from an official GST document or a published government invoice, in `OFFICIAL_GSTIN`. Until then that test is skipped. If it fails once added, the GSTIN algorithm is wrong: fix it before relying on the leak gate.

Open both Wikipedia pages and confirm the worked examples before trusting them.

**Unit tests must include near-misses:** a 12-digit number failing Verhoeff, a 16-digit number failing Luhn, a 10-digit number starting with 5, and a GSTIN with a wrong check character. None of these should match.

---

## 8. Column-name tokens (`tokens.py`, dictionary in `config.py`)

**Tokenizer:** split on `_`, `-`, spaces, and camelCase boundaries; separate digits; lower-case everything. Examples:
- `contact_no` → `[contact, no]`
- `attendeeDOB` → `[attendee, dob]`
- `"Action"` → `[action]`

Match **phrases first** (longest first), then single tokens. The dictionary lives in `config.py` as data, so you can edit it without touching logic.

| Category | Strong phrases and tokens | Weak tokens |
|---|---|---|
| identifier | `full name`, `first name`, `last name`, `middle name`, `attendee name`, `customer name`, `holder name`, `guardian name`, `display name`, `date of birth`, `dob`, `birthdate`, `birth date`, `pan`, `pan no`, `aadhaar`, `aadhar`, `uid`, `passport`, `voter id`, `ip address`, `ip` | `name` (alone), `user` |
| contact | `email`, `e mail`, `mail`, `phone`, `mobile`, `mob`, `msisdn`, `whatsapp`, `address line`, `address`, `addr`, `street`, `pincode`, `pin code`, `postal code`, `zip` | `contact` (ambiguous by itself, as in `contact_no`) |
| financial | `card number`, `card no`, `card`, `cvv`, `iban`, `ifsc`, `bank account`, `account number`, `upi`, `vpa`, `salary`, `income` | `gstin` (see J3) |
| health | `medical`, `health`, `diagnosis`, `allergy`, `allergies`, `disability`, `blood group`, `prescription`, `medication` | — |
| credential | `password`, `passwd`, `pwd`, `password hash`, `secret`, `api key`, `token`, `otp`, `salt` | `hash` (alone) |
| free text | `remarks`, `notes`, `note`, `comment`, `comments`, `description`, `message`, `body`, `details`, `feedback`, `reason`, `metadata`, `payload` | `subject` |
| children context | `guardian`, `parent`, `child`, `minor`, `student`, `attendee` | — |
| location (§9.4) | `city`, `country`, `district` | `state` (ambiguous) |
| **not personal** (strong) | exactly `id`; `created at`, `updated at`, `deleted at`, `timestamp`, `status`, `currency`, `total`, `order total`, `amount`, `price`, `qty`, `quantity`, `stock`, `count`, `code` (when not `pin code` or `postal code`), `type`, `kind`, `action`, `version`, `sku`, `is *`, `has *` | — |

**Special cases:**
- `name` with an entity qualifier (`event name`, `product name`, `file name`, `company name`) is not personal.
- `pin` alone is ambiguous (a card PIN or a PIN code). It goes to review unless the samples decide it.
- `*_id` columns with a foreign key to a people table (`users`) follow your J1 decision. Columns with a foreign key to a non-people table (`orders`) are not personal.
- `state` alone is ambiguous (address state or workflow state). The samples decide.

---

## 9. Classification engine (`classify.py`)

### 9.1 Evidence collection, in order

1. **Type evidence**
   - `inet` or `cidr` → identifier (IP), strong.
   - `boolean`, numeric types and timestamps are evidence *against* the contact, free text and name shapes, unless a name token says `dob` or `birth`.
   - `text`, `varchar(>100)`, `json` and `jsonb` make the column a free-text candidate.
2. **Name evidence** from §8.
3. **Value evidence** from the samples. For each whole-cell pattern in §7.1 and each heuristic in `shapes.py`, count how many of the non-empty samples match. Heuristics (each is weak evidence):
   - **Person name:** 2–4 words, each either starting with a capital letter or written in a non-Latin script, and no digits.
   - **Address:** contains a digit and a comma, or a word like `road`, `street`, `nagar`, `sector`, `flat`, `apts`, `lane`, `cross`, `house`.
   - **Health words:** `allergy`, `wheelchair`, `diabetic`, `asthma`, `epilepsy`, `medication`, `pregnant`.
   - **Age under 18:** for date columns, the age at `--as-of` is below 18.
4. **Free-text scan:** for free-text candidates, run every find-in-text pattern (§7.2) over each sample and record what was found, with masked values.

### 9.2 Decision rules

"Samples present" means at least one non-empty sample for the column.

| Situation | Category | Confidence |
|---|---|---|
| A human decision exists (§11) | the decision | high, `review_status = human_decision` |
| No samples, for any reason | best guess from name and type | **low**, needs review (the brief's checklist requires this) |
| A validated pattern (Verhoeff, Luhn, GSTIN, PAN, phone, email, IP, hash) matches at least 2/3 of the samples | that pattern's category | high |
| A strong name token agrees with value evidence (a pattern or heuristic) on at least 2/3 of the samples | that category | high |
| A strong name token, samples present, no value evidence either way | name category | medium, needs review |
| A weak name token plus value evidence on at least 2/3 of the samples | value category | high (e.g. `contact_no` with phones) |
| Value evidence only, on 1/3 of the samples | value category | medium, needs review |
| Free-text candidate where any sample contains PII | `free_text_pii` | medium, needs review, with a note listing what was found (masked) |
| Free-text candidate with no PII found | `free_text_pii` | low, needs review ("may contain personal data") |
| A location token (§9.4) and no PII in the samples | `not_personal` | medium, `auto` (not reviewed), with the location note |
| A strong not-personal token, samples present, no PII in the samples | `not_personal` | high |
| A strong not-personal token, but the samples contain PII | the PII category | medium, needs review, with a conflict note |
| Name and value evidence point at different categories | the value category | medium, needs review, with both pieces of evidence |
| Nothing fires | `not_personal` | low, needs review |

**No model in the loop.** Where the rules are silent, the column goes to review at low confidence. State this as a deliberate cut in the README, using the brief's own line that rules carrying their evidence beat a model that can't explain itself.

### 9.3 Children

- **Date-of-birth rule:** a date-of-birth column where at least one sample gives an age under 18 at `--as-of` becomes category `children`, with the notes "Can hold under-18s: verifiable parental consent required" and your `children_note` from `policy.yml`. Its `retention_why` must also mention parental consent (the brief asks for this).
- **No samples:** if the table has a children-context column (such as `guardian_email`), a date-of-birth column becomes `children` at medium confidence, needs review.
- **Table rule (J8):** when a table contains a `children` column, every other personal column in that table gets the note "Table holds data about under-18s; see children note". Its `needs_notice` and harm tier follow your J8 decision: either keep their own category's values, or inherit the children values.

### 9.4 Location fields and the "city plus name" case

- `city`, `country` and `district` resolve to `not_personal`, medium confidence, not reviewed, with the evidence note "location: personal only in combination; see README".
- **Optional (cut item 2):** when the same table also has an identifier-category name column, add a note to the location column's row: "Not personal alone; combined with <name column> in this table it forms part of a personal record." Show a one-line note under that table's heading in the HTML too. The column stays unflagged, exactly as the brief asks, but the map shows the reasoning.
- The README explains the combination point in its own section (§16).

### 9.5 Evidence text

In the outputs, evidence is all the evidence entries joined with `; `, each written as `rule_id: detail`. For example:
`N-CONTACT-WEAK: name token 'contact'; V-PHONE-IN: 3/3 samples are Indian mobiles (…2345, …1234, …7654)`

---

## 10. `policy.yml` (`policy.py`)

You fill this in from `DPDP-NOTES.md` and `DECISIONS-LOG.md`. The tool doesn't hard-code any legal statement. The scaffold writes this template:

```yaml
# Every needs_notice and retention_why must trace to DPDP-NOTES.md (cite the section).
categories:
  not_personal:
    harm_tier: none
    needs_notice: "no"
    retention_months: ""
    retention_why: "Not personal data."
  identifier:
    harm_tier: "?"
    needs_notice: "?"
    retention_months: "?"
    retention_why: "?"
  # ... the same four fields for contact, financial, health, children, credential, free_text_pii
children_note: "?"
j8_children_table: "?"   # "note_only" or "inherit" (your J8 decision)
column_overrides: []
```

**How to fill it in (about 20 minutes, after §1.1):**
1. **`needs_notice`:** set it per category from your L2 and L8 answers. Put the section in a YAML comment on that line.
2. **`harm_tier`:** set it from J4. Remember it's an internal tier; the README says so.
3. **`retention_months` and `retention_why`:** one line each. A good line names the purpose and the trigger, e.g. "Held while the account is active plus N months for disputes, then erased (s.X)". Use your L4 answer for the erasure part and your own business reasoning for N.
4. **`children_note`:** your L3 answer in one line, with the section.
5. **`j8_children_table`:** your J8 decision.
6. Run the tool and confirm the console shows no "unanswered fields" warning.

**Validation:**
- `harm_tier` must be `high`, `standard` or `none`.
- `needs_notice` must be `yes` or `no`.
- `retention_months` must be an integer, or empty for `not_personal`.
- A value still set to `?` is allowed but becomes `TBD` in the outputs, and the console prints one warning: `policy.yml has N unanswered fields`.
- A structural error exits 2 with the line number. (Parsing uses the provided `yamlmini.py`.)

---

## 11. Review and decisions (`decisions.py`, `report/review_md.py`)

### 11.1 `decisions.yml` format

```yaml
decisions:
  - table: "support_tickets"
    column: "remarks"
    personal: "yes"
    category: "free_text_pii"
    note: "Agents paste customer phone numbers into remarks; treat the column as personal."
    decided_by: "aryan"
    decided_on: "2026-12-17"
    sql_type: "text"
```

| Field | Rule |
|---|---|
| `table`, `column` | Required. Matched case-insensitively. |
| `personal` | Required: `yes` or `no`. Anything else (including empty or `?`) is an error. |
| `category` | Required if `personal` is yes. Must be one of the 7 personal categories. |
| `note` | Required, at least 10 characters. Shown as evidence. |
| `decided_by`, `decided_on` | Required. `decided_on` is ISO. |
| `sql_type` | Written by the tool when merging, used for stale detection. |
| `retention_months`, `retention_why` | Optional per-column overrides. |

### 11.2 The YAML subset (`yamlmini.py`, provided)

The only constructs supported:
- Indentation is spaces only (a tab is an error with its line number).
- `key: value`, and `key:` followed by an indented block.
- List items `- value` and `- key: value`, with the item's other keys indented 2 more than the dash.
- Scalars: `"double quoted"` (JSON escapes), `'single quoted'` (`''` for a literal quote), or bare. Bare scalars are always strings; the caller converts yes/no, dates and integers. This avoids YAML's habit of turning `no` into a boolean.
- `[]` and `{}` as empty literals.
- `#` comments at line start or after whitespace, outside quotes.
- No anchors, tags, multi-line strings or flow collections with content.

`yamlmini.dump_decisions(list)` writes `decisions.yml` with every string double-quoted, so it always re-parses.

### 11.3 Behaviour

- **`--apply NEW.yml`:**
  - Validate `NEW.yml`; any error exits 2, listing `table.column` and the problem (no values).
  - Merge it into the decisions file, keyed by `(table, column)`; later entries win.
  - Fill in `sql_type` from the current schema.
  - Write the decisions file back, sorted by table then column, then classify.
- **Every run** loads the decisions file automatically. This is how a decision survives the next run without `--apply`.
- **Stale decisions:**
  - If the column no longer exists, the decision is listed under "Stale decisions" in `review.md` and the console, and not applied.
  - If `sql_type` changed, the decision is applied with the note "type changed since decision (was X, now Y); re-check".
- A decision `personal: "no"` gives category `not_personal`, confidence high, `review_status = human_decision`.

### 11.4 `review.md` (written with `--review`)

1. A header with the run date, counts, and how to use the file.
2. One section per medium- or low-confidence column (`review_status == needs_review`), sorted by table then column. Each section shows:
   - `table.column` (type)
   - the current call: category and confidence
   - the evidence (masked)
   - why it's in review: no samples, name only, conflict, or free text
   - `Is this column personal data?  [ ] yes   [ ] no`
3. A **ready-to-edit YAML block** at the end with one entry per reviewed column. `personal` is left as `"?"`, and `note`, `decided_by` and `decided_on` are blank. The reviewer fills these in, saves the block as a file, and runs `--apply` on it.
4. Stale decisions.

---

## 12. Outputs (`report/`)

### `data-map.csv`

**Columns:**
`table,column,sql_type,category,harm_tier,evidence,confidence,needs_notice,retention_months,retention_why,review_status,notes`

The brief's required columns are all there; the rest help review. There is one row per column in the schema, in schema order (extra-CSV pseudo-tables last).

**Excel-safe:**
- Write with `encoding="utf-8-sig"` (a BOM, so Excel shows Devanagari and `…` correctly).
- Use `csv.writer` with `lineterminator="\r\n"` and `QUOTE_MINIMAL`.
- **Formula-injection guard:** if a cell starts with `=`, `+`, `-`, `@`, a tab or a carriage return, prefix it with `'`.
- Evidence and notes are joined with `; ` (no newlines inside cells).

### `data-map.html`

One self-contained file: inline CSS, no JS, no external assets. Every dynamic string goes through `html.escape` **after** masking.

**Layout:**
1. Title, run date, and the inputs (file names only).
2. **Count cards at the top:**
   - columns holding personal data (category ≠ `not_personal`) out of the total
   - columns needing notice
   - high harm columns
   - columns awaiting review
3. A legend: category colours, harm badges, confidence, and "high harm is an internal tier, not a legal category".
4. **One section per table**, in schema order. Each has a heading with the table name, its personal column count, and any table notes (children, city plus name). Then a table of columns with: column, type, category, harm, confidence, notice, retention (months and why), evidence, and status.
   - High-harm rows are highlighted with a "sensitive" badge.
   - Children rows get a "under-18s: verifiable parental consent" badge.
   - Rows needing review get a "needs review" badge.
5. Stale decisions, if any.
6. A footer: "What this map does not cover" (same list as the README) and a reminder that samples are never shown.

### `review.md`

As in §11.4.

---

## 13. Fixture

Appendix A writes all of it, computing the Aadhaar check digits (Verhoeff) and the GSTIN check character; card numbers are widely published test numbers that pass Luhn. Nothing is hand-typed.

| Table | Columns | Awkward on purpose |
|---|---|---|
| `users` | id, full_name, email, contact_no, dob, address_line, city, pincode, pan_no, aadhaar_no, password_hash, referral_code, status, created_at, updated_at | A Devanagari name; an upper-case email; phones in three formats (`+91 98450 12345`, `09876501234`, `7021987654`); Aadhaar spaced, plain and dashed; bcrypt and argon2 hashes (the argon2 one contains commas, so it is quoted in the CSV); addresses with commas; **`referral_code` is in the schema but not in the CSV** (the no-samples case) |
| `orders` | id, user_id, order_total, currency, stock_qty, status, created_at, updated_at | `public.` schema prefix and `IF NOT EXISTS`; a table-level `PRIMARY KEY` and a `CHECK` constraint; one empty `updated_at` |
| `payments` | id, order_id, card_number, amount, currency, billing_gstin, status, created_at | Cards written with spaces, with dashes, and plain; one valid GSTIN; two empty GSTINs |
| `support_tickets` | id, user_id, subject, remarks, status, created_at, updated_at | Two remarks contain phone numbers in different formats; one contains an order number and an amount, which must not be mistaken for PII |
| `event_attendees` | id, event_code, attendee_name, attendee_dob, guardian_email, city, medical_notes, created_at | Two attendees under 18 (born 2011 and 2010, so both stay minors until at least February 2028); a `guardian_email`; health information in free text |
| `audit_log` | id, actor_user_id, "Action", ip_address, details, created_at | A quoted mixed-case column name; an `INET` type; IPv4 and IPv6 documentation addresses; a `jsonb` details value containing an email |

Every email uses a reserved example domain (`example.com`, `example.in`, `example.org`). IPs come from documentation ranges (`203.0.113.0/24`, `198.51.100.0/24`, `2001:db8::/32`). Card numbers are widely published test numbers.

**Collisions with real people:** randomly generated Aadhaar, PAN and phone numbers can in principle coincide with real ones, because there are no reserved test ranges for them. Say this in the README. The outputs never show more than the last four anyway.

**Expected results** (`--as-of 2026-12-16`). Rows marked "yours" depend on your J decisions.

| Column | Expected |
|---|---|
| users.full_name | identifier, high |
| users.email | contact, high |
| users.contact_no | contact, high (weak name + 3/3 phones) |
| users.dob | identifier, high (no sample under 18) |
| users.address_line | contact, high |
| users.pan_no | identifier, high (individual PAN) |
| users.aadhaar_no | identifier, high (Verhoeff 3/3) |
| users.password_hash | credential, high |
| users.referral_code | low, needs review (no samples) |
| users.pincode | yours (J2) |
| users.city, event_attendees.city | not_personal, medium, location note (plus the combination note if built) |
| payments.card_number | financial, high (Luhn 3/3), plus the J7 note if you chose it |
| payments.billing_gstin | yours (J3) |
| support_tickets.remarks | free_text_pii, medium, needs review, note lists 2 phones (masked) |
| support_tickets.subject | free_text_pii, low, needs review |
| event_attendees.attendee_name | identifier, high, children table note (J8) |
| event_attendees.attendee_dob | children, high, with the parental-consent note in the notes and the retention why |
| event_attendees.guardian_email | contact, children table note (J8) |
| event_attendees.medical_notes | health, high (strong name + health words 2/2), children table note (J8) |
| audit_log.ip_address | identifier, high |
| audit_log.details | free_text_pii, medium, needs review (contains an email) |
| id, created_at, updated_at, order_total, currency, status, stock_qty, event_code, Action, amount | not_personal |
| user_id, actor_user_id | yours (J1) |
| order_id | not_personal (foreign key to a non-people table) |

---

## 14. Tests (`tests/`, pytest)

| File | Asserts |
|---|---|
| `test_checksums.py` | PROVIDED. Verhoeff and Luhn against published examples; GSTIN once you add an official example. |
| `test_regexes_compile.py` | PROVIDED. Every `*_RE` constant in `patterns.py` compiles. |
| `conftest.py` | `run(args, tmp_out)` calls `cli.main([...])` with `--as-of 2026-12-16` and returns the parsed CSV rows keyed by `(table, column)`, plus captured stdout and stderr. `RAW_IDENTIFIERS` reads every phone, Aadhaar, PAN, card and GSTIN value directly from the fixture CSVs. |
| `test_must_catch.py` | Each of the 10 must-catch columns has a personal category. `remarks` is `free_text_pii` with `needs_review`. `attendee_dob` is `children` and its notes and retention why mention parental consent. |
| `test_must_not_flag.py` | `id`, `created_at`, `updated_at`, `order_total`, `currency`, `status`, `stock_qty` (in every table that has them) and both `city` columns are `not_personal`. |
| `test_no_leak.py` | No `RAW_IDENTIFIERS` value, digit-normalised or not, appears in any output file, in stdout or in stderr. Repeat with a detector monkeypatched to raise `ValueError(<aadhaar>)`, and with a corrupt CSV row containing a phone number. |
| `test_leak_gate.py` | Monkeypatch the HTML writer to inject a raw phone. Expect exit 3 and the outputs deleted. |
| `test_patterns.py` | Phones in 6 formats; PAN; the near-misses from §7.3; `mask_last4`; and `redact_text("call 98201 55678 or mail a.b@example.com; GSTIN <fixture gstin>")` contains none of the raw values (read the GSTIN from the fixture). |
| `test_yamlmini.py` | Parse the `policy.yml` template and the `decisions.yml` example; round-trip `dump_decisions` → `parse`; values with `: ` and `#` inside quotes; a tab in indentation errors with its line number; a duplicate key errors; `no` stays the string `"no"`. |
| `test_sqlschema.py` | Quoted identifiers, a schema prefix, `IF NOT EXISTS`, `NUMERIC(10, 2)`, a `CHECK` with commas, table-level PK and FK, both comment styles, a multi-word type, an unparseable table (warning, continue), and zero tables (exit 2). |
| `test_no_samples.py` | With `--samples` pointing at a missing folder: exit 0, every column low confidence and listed in `review.md`. `users.referral_code` in the normal run is low and in `review.md`. |
| `test_decisions.py` | Run 1: `remarks` needs review. `--apply` with `personal: "yes"` makes the map show `human_decision`, and `decisions.yml` is written. Run 2 without `--apply` keeps the decision. A decision for a removed column is listed as stale. A missing note or `personal: "?"` exits 2 naming `table.column`. |
| `test_children.py` | `attendee_dob` is `children`; the J8 note appears on `attendee_name`, `guardian_email` and `medical_notes`; `users.dob` is not `children`. |
| `test_csv_excel.py` | The file starts with a UTF-8 BOM, lines end in CRLF, every row has 12 fields, no cell starts with `=`, `+`, `-` or `@` without a leading `'`, and Devanagari survives a round trip. |
| `test_html.py` | The counts at the top match the CSV, there is one section per table, high-harm rows have the badge, and no unescaped `<` comes from the data. |
| `test_cli.py` | The one command exits 0 and writes all three files. Rerunning gives identical CSV output (deterministic). |

---

## 15. Build phases and DeepSeek prompts

Each prompt starts with: *"Using the master spec, implement Phase N only. Output every file in full. Standard library only. Do not change the contracts in §3. Every regex goes in patterns.py with a _RE suffix. checksums.py and yamlmini.py already exist; use them."*

| Phase | Time | Prompt focus | Acceptance check before moving on |
|---|---|---|---|
| 0 | 10m | You: run Appendix A; confirm the published checksum tests pass | Script prints its summary; `pytest` passes (GSTIN skipped) |
| 1 | 25m | `config.py`, `model.py`, `safety.py`, `patterns.py` + `test_patterns.py`, `test_yamlmini.py` | Those tests pass, including all near-misses and the redaction order |
| 2 | 25m | `sqlschema.py`, `samples.py` + `test_sqlschema.py` | All 6 tables parse with the right columns and types; `referral_code` shows 0 samples |
| 3 | 20m | You fill in `DPDP-NOTES.md`, `DECISIONS-LOG.md` and `policy.yml`. Then: `policy.py` | `policy.yml` loads; no "unanswered fields" warning |
| 4 | 50m | `tokens.py`, `shapes.py`, `classify.py` | Print the classification table for the fixture and compare it with §13 row by row |
| 5 | 35m | `decisions.py`, `report/*`, `cli.py`, leak gate | The one command writes all three outputs and exits 0 |
| 6 | 35m | The remaining tests from §14. Fix whatever fails. | Full `pytest` green; then open the CSV in Excel or LibreOffice and the HTML in a browser |
| 7 | 20m | You: write the README and AI.md (from `ai-log.txt`); regenerate `outputs/` | Final checklist (§18) |

Phases 1–7 add up to about 4 hours. If you fall behind, use the cut list in §1.3.

**Review prompt to run after phases 4 and 5 (on the code, not the law):** *"Review these files only for: any path where a raw sample value could reach print, an exception message, the CSV, the HTML or review.md without mask_last4 or redact_text; any regex with nested or unbounded quantifiers; any place the tool writes outside the output folder and the decisions file. List line numbers."*

---

## 16. README outline

1. **What it does** (3 lines), **the one command**, and requirements (Python 3.11+, standard library, offline).
2. **Inputs:** the schema (Postgres `CREATE TABLE` subset), the samples folder layout, `policy.yml`, `decisions.yml`, and `--extra-csv` if built.
3. **Categories and harm tiers:** the 8 categories. State plainly that DPDP has no special-category tier (cite your L7 answer), and that "high harm" is this company's internal tier for health, financial and the other categories you chose.
4. **How a column is classified:** the evidence order and the §9.2 confidence table, with the regex explanations from §7.
5. **Obligations the map supports:** your L1–L6 and L9 answers, each with its section number. Keep them narrow; claim only what you checked.
6. **Children:** your L3 answer with sections, how `attendee_dob` is handled, and your J8 rule.
7. **City and other location fields:** a city alone isn't personal data; a city plus a full name in the same table is, because together they identify a person. That is why the map doesn't flag the column itself but this README says so (the brief asks for exactly this).
8. **Masking and data handling:** the last-four rule, "samples are never quoted", the redaction order, the leak gate, error handling, and the fact that the tool runs offline with no network calls.
9. **If someone runs it on real data:** it reads the files locally and sends nothing anywhere (no model, no network). Outputs contain no sample values, only masked last-four digits and counts, and the leak gate refuses to write anything that slips through. Still: don't commit real samples, don't paste them into prompts, and delete the samples folder after the run.
10. **Review workflow:** `--review`, editing the YAML block, `--apply`, persistence, and stale decisions.
11. **Outputs:** the CSV columns and Excel notes (BOM, formula guard), the HTML layout, `review.md`.
12. **What I cut:** the model in the loop (quote the brief: rules that carry their evidence beat a model that can't explain itself), inputs other than Postgres and CSV (support tool, inbox), `ALTER TABLE` and other SQL dialects, and anything else from §1.3 you cut. For each source you didn't build, one line on how it would plug in: a support tool via its CSV export, an inbox via a sampled export of message bodies treated as free text.
13. **Known limits:** three samples per table is thin; free text can only be "possibly personal"; heuristics for names and addresses are weak by design and only raise confidence when the column name agrees; the GSTIN check-character algorithm is verified only against the official example in the tests; synthetic Aadhaar, PAN and phone values could coincide with real numbers, which is one more reason the tool never prints them in full.

---

## 17. AI.md skeleton (fill in from `ai-log.txt`, about 10 lines)

```
- Planning: used Claude to turn the brief into a build spec. It deliberately left the law to me.
- Code: used DeepSeek v4.1 phase by phase for <what you kept>.
- Threw away: <what you rejected and why, from ai-log.txt>.
- Not AI: every DPDP obligation and section number (DPDP-NOTES.md, read from the Act),
  and the judgment calls in DECISIONS-LOG.md.
- One thing the model got wrong about DPDP: <a real claim from your session, and what the Act actually says, with the section>.
- No real personal data was pasted into any prompt; the fixture is synthetic.
```

---

## 18. Final checklist and call prep

**Before you zip it up:**
- [ ] One command produces all three outputs and exits 0; `outputs/` is committed.
- [ ] Every must-catch column is caught; every must-not-flag column (and `city`) is left alone.
- [ ] Searching the outputs and console logs for every raw phone, Aadhaar, PAN, card and GSTIN in the fixture finds nothing.
- [ ] The no-samples column is in `review.md` at low confidence, not in the map as fact.
- [ ] `--apply` changes the map, and a second run without `--apply` keeps the decision.
- [ ] The CSV opens cleanly in Excel; a missing samples folder still runs.
- [ ] The checksum tests pass, including the GSTIN test with an official example.
- [ ] Every legal claim in the README has a section number you read yourself.
- [ ] `DPDP-NOTES.md`, `DECISIONS-LOG.md`, `policy.yml` and `AI.md` are written by you.

**For the 15-minute call** (run it, then explain three classifications, including one you got wrong):
- **A clear one:** `aadhaar_no`, high confidence from the name plus Verhoeff on 3/3 samples.
- **An awkward one:** `contact_no` (the name is weak, the values decide) or `remarks` (free text with masked phones, sent to review).
- **One you got wrong:** keep a real one from development in `ai-log.txt`, such as an early version flagging `order_total` as a PIN code, or the first `--apply` run losing a decision. Explain the fix.
- Be ready to explain any regex in §7, the Verhoeff and Luhn logic, why `city` isn't flagged, your J8 rule, and every section number in your README.

---

## Appendix A: `make_scaffold.py`

Save as `make_scaffold.py` and run `python make_scaffold.py`. It creates a `datamap/` folder with the layout from §2: the schema, six sample CSVs (with checksums computed), `checksums.py` and `yamlmini.py` in full, the checksum and regex-compile tests, config templates and empty module stubs. Then it zips everything as `datamap.zip`. Afterwards, copy this document into `datamap/PLAN.md`.

```python
"""Builds the datamap scaffold: schema, synthetic samples, provided modules, templates, stubs.
Run: python make_scaffold.py  ->  ./datamap/ and ./datamap.zip
Everything is synthetic. Aadhaar check digits (Verhoeff) and the GSTIN check character are computed
by the same checksums.py the tool uses; card numbers are widely published test numbers.
Never replace any value with real data."""
import csv
import random
import shutil
from pathlib import Path

ROOT = Path("datamap")
RNG = random.Random(20261216)  # fixed seed: the same fixture on every run

CHECKSUMS = r'''"""Checksums for identifier validation: Verhoeff (Aadhaar), Luhn (cards), GSTIN check character.
Verified against published examples in tests/test_checksums.py."""

_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9), (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6), (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8), (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2), (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4), (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9), (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2), (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0), (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5), (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)
_INV = (0, 4, 3, 2, 1, 5, 6, 7, 8, 9)

GSTIN_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _digits_only(number: str) -> bool:
    return number.isascii() and number.isdigit()


def verhoeff_valid(number: str) -> bool:
    if not _digits_only(number):
        return False
    c = 0
    for i, ch in enumerate(reversed(number)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


def verhoeff_digit(base: str) -> str:
    if not _digits_only(base):
        raise ValueError("base must be ASCII digits")
    c = 0
    for i, ch in enumerate(reversed(base)):
        c = _D[c][_P[(i + 1) % 8][int(ch)]]
    return str(_INV[c])


def luhn_valid(number: str) -> bool:
    digits = [int(ch) for ch in number if ch.isascii() and ch.isdigit()]
    if len(digits) < 2:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def gstin_check_char(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14.upper()):
        product = GSTIN_ALPHABET.index(ch) * (1 if i % 2 == 0 else 2)
        total += product // 36 + product % 36
    return GSTIN_ALPHABET[(36 - total % 36) % 36]


def gstin_valid(gstin: str) -> bool:
    g = gstin.upper()
    if len(g) != 15 or any(ch not in GSTIN_ALPHABET for ch in g):
        return False
    return gstin_check_char(g[:14]) == g[14]
'''

YAMLMINI = r'''"""YAML subset: block maps, block lists, quoted/bare scalars, [] and {}, comments.
Bare scalars are always strings. Errors carry a line number and never echo values."""
import json
import re


class YamlError(ValueError):
    def __init__(self, line: int, message: str) -> None:
        super().__init__(f"line {line}: {message}")


_PAIR_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_\-]{0,63}\s{0,4}:(\s|$)")


def _strip_comment(line: str) -> str:
    quote, k = None, 0
    while k < len(line):
        ch = line[k]
        if quote:
            if quote == '"' and ch == "\\":
                k += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (k == 0 or line[k - 1] in " \t"):
            return line[:k]
        k += 1
    return line


def _scalar(s: str, n: int):
    if s == "[]":
        return []
    if s == "{}":
        return {}
    if s[0] == '"':
        if len(s) < 2 or s[-1] != '"':
            raise YamlError(n, "unterminated double-quoted string")
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            raise YamlError(n, "invalid double-quoted string") from None
    if s[0] == "'":
        if len(s) < 2 or s[-1] != "'":
            raise YamlError(n, "unterminated single-quoted string")
        return s[1:-1].replace("''", "'")
    return s


def _is_item(text: str) -> bool:
    return text == "-" or text.startswith("- ")


def _block(lines, i):
    if _is_item(lines[i][2]):
        return _list(lines, i, lines[i][1])
    return _map(lines, i, lines[i][1])


def _map(lines, i, indent):
    out = {}
    while i < len(lines) and lines[i][1] == indent and not _is_item(lines[i][2]):
        n, _, text = lines[i]
        if not _PAIR_RE.match(text):
            raise YamlError(n, "expected 'key: value'")
        key, _, rest = text.partition(":")
        key, rest = key.strip(), rest.strip()
        if key in out:
            raise YamlError(n, f"duplicate key '{key}'")
        i += 1
        if rest:
            out[key] = _scalar(rest, n)
        elif i < len(lines) and lines[i][1] > indent:
            out[key], i = _block(lines, i)
        elif i < len(lines) and lines[i][1] == indent and _is_item(lines[i][2]):
            out[key], i = _list(lines, i, indent)
        else:
            out[key] = None
    if i < len(lines) and lines[i][1] > indent:
        raise YamlError(lines[i][0], "unexpected indentation")
    return out, i


def _list(lines, i, indent):
    out = []
    while i < len(lines) and lines[i][1] == indent and _is_item(lines[i][2]):
        n, _, text = lines[i]
        rest = text[1:].strip()
        if not rest:
            i += 1
            if i < len(lines) and lines[i][1] > indent:
                item, i = _block(lines, i)
            else:
                item = None
        elif _PAIR_RE.match(rest):
            lines[i] = (n, indent + 2, rest)
            item, i = _map(lines, i, indent + 2)
        else:
            item = _scalar(rest, n)
            i += 1
        out.append(item)
    return out, i


def parse(text: str):
    lines = []
    for n, raw in enumerate(text.splitlines(), 1):
        body = _strip_comment(raw).rstrip()
        if not body.strip():
            continue
        lead = body[: len(body) - len(body.lstrip(" \t"))]
        if "\t" in lead:
            raise YamlError(n, "tabs are not allowed for indentation")
        lines.append((n, len(lead), body.strip()))
    if not lines:
        return {}
    value, i = _block(lines, 0)
    if i != len(lines):
        raise YamlError(lines[i][0], "unexpected content")
    return value


def dump_decisions(decisions: list[dict]) -> str:
    """Writes decisions.yml with every string double-quoted, so it always re-parses."""
    out = ["decisions:"] if decisions else ["decisions: []"]
    order = ["table", "column", "personal", "category", "note", "decided_by",
             "decided_on", "sql_type", "retention_months", "retention_why"]
    for d in decisions:
        first = True
        for key in order:
            if d.get(key) in (None, ""):
                continue
            prefix = "  - " if first else "    "
            out.append(f"{prefix}{key}: {json.dumps(str(d[key]), ensure_ascii=False)}")
            first = False
    return "\n".join(out) + "\n"
'''

CHECKSUM_TESTS = '''import pytest

from datamap.checksums import gstin_valid, luhn_valid, verhoeff_valid


def test_verhoeff_published_vector():
    # Worked example on the Verhoeff algorithm's Wikipedia page: the check digit for 236 is 3.
    assert verhoeff_valid("2363")
    assert not verhoeff_valid("2364")


def test_luhn_published_vector():
    # Worked example on the Luhn algorithm's Wikipedia page.
    assert luhn_valid("79927398713")
    assert not luhn_valid("79927398710")


OFFICIAL_GSTIN = ""  # paste a GSTIN printed in an official GST document or a government invoice


@pytest.mark.skipif(not OFFICIAL_GSTIN, reason="add a GSTIN from an official source")
def test_gstin_published_vector():
    assert gstin_valid(OFFICIAL_GSTIN)
'''

REGEX_TEST = '''import re

import pytest

from datamap import patterns

PATTERNS = [(name, value) for name, value in vars(patterns).items() if name.endswith("_RE")]


@pytest.mark.parametrize("name,pattern", PATTERNS or [("NONE_YET_RE", "")])
def test_regex_compiles(name, pattern):
    re.compile(pattern if isinstance(pattern, str) else pattern.pattern)
'''

SCHEMA = '''-- Synthetic schema for the datamap fixture. Awkward on purpose:
-- quoted identifiers, a schema prefix, CHECKs with commas, table-level keys, both comment styles.

CREATE TABLE users (
    id              BIGSERIAL PRIMARY KEY,
    full_name       VARCHAR(120) NOT NULL,
    email           VARCHAR(255) UNIQUE,
    contact_no      VARCHAR(20),                  /* a phone number, though the name doesn't say so */
    dob             DATE,
    address_line    TEXT,
    city            VARCHAR(80),
    pincode         CHAR(6),
    pan_no          CHAR(10),
    aadhaar_no      VARCHAR(14),
    password_hash   TEXT NOT NULL,
    referral_code   VARCHAR(12),                  -- no sample column for this one
    status          VARCHAR(16) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'blocked', 'deleted')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS public.orders (
    id            BIGSERIAL,
    user_id       BIGINT REFERENCES users (id) ON DELETE SET NULL,
    order_total   NUMERIC(10, 2) NOT NULL,
    currency      CHAR(3) NOT NULL DEFAULT 'INR',
    stock_qty     INTEGER NOT NULL DEFAULT 0,
    status        VARCHAR(16) NOT NULL,
    created_at    TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at    TIMESTAMP WITH TIME ZONE,
    PRIMARY KEY (id),
    CONSTRAINT orders_total_positive CHECK (order_total >= 0)
);

CREATE TABLE payments (
    id             BIGSERIAL PRIMARY KEY,
    order_id       BIGINT NOT NULL REFERENCES orders (id),
    card_number    VARCHAR(23),                   -- legacy: stored before tokenisation
    amount         NUMERIC(10,2) NOT NULL,
    currency       CHAR(3) NOT NULL,
    billing_gstin  CHAR(15),
    status         VARCHAR(16) NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE support_tickets (
    id          BIGSERIAL PRIMARY KEY,
    user_id     BIGINT REFERENCES users (id),
    subject     VARCHAR(200),
    remarks     TEXT,
    status      VARCHAR(16) NOT NULL DEFAULT 'open',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ
);

CREATE TABLE event_attendees (
    id              BIGSERIAL PRIMARY KEY,
    event_code      VARCHAR(20) NOT NULL,
    attendee_name   VARCHAR(120) NOT NULL,
    attendee_dob    DATE,
    guardian_email  VARCHAR(255),
    city            VARCHAR(80),
    medical_notes   TEXT,                         -- allergies, mobility needs
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE audit_log (
    id             BIGSERIAL PRIMARY KEY,
    actor_user_id  BIGINT,
    "Action"       VARCHAR(40) NOT NULL,
    ip_address     INET,
    details        JSONB,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_orders_user ON public.orders (user_id);
'''

POLICY_CATEGORIES = ["identifier", "contact", "financial", "health", "children", "credential", "free_text_pii"]


def policy_template() -> str:
    lines = [
        "# Every needs_notice and retention_why must trace to DPDP-NOTES.md (cite the section).",
        "categories:",
        "  not_personal:",
        "    harm_tier: none",
        '    needs_notice: "no"',
        '    retention_months: ""',
        '    retention_why: "Not personal data."',
    ]
    for cat in POLICY_CATEGORIES:
        lines += [
            f"  {cat}:",
            '    harm_tier: "?"',
            '    needs_notice: "?"',
            '    retention_months: "?"',
            '    retention_why: "?"',
        ]
    lines += [
        'children_note: "?"',
        'j8_children_table: "?"   # "note_only" or "inherit" (your J8 decision)',
        "column_overrides: []",
    ]
    return "\n".join(lines) + "\n"


HASH_CHARS = "./ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"


def rand_chars(n: int) -> str:
    return "".join(RNG.choice(HASH_CHARS) for _ in range(n))


def grouped(number: str, sep: str) -> str:
    return sep.join([number[0:4], number[4:8], number[8:12]])


def build_samples(ck: dict) -> dict[str, tuple[list[str], list[list[str]]]]:
    verhoeff_digit, verhoeff_valid = ck["verhoeff_digit"], ck["verhoeff_valid"]
    luhn_valid, gstin_check_char, gstin_valid = ck["luhn_valid"], ck["gstin_check_char"], ck["gstin_valid"]

    # Sanity check against the published example before generating anything.
    assert verhoeff_valid("2363") and not verhoeff_valid("2364"), "Verhoeff tables are wrong"
    assert luhn_valid("79927398713"), "Luhn implementation is wrong"

    def synthetic_aadhaar() -> str:
        base = str(RNG.randint(2, 9)) + "".join(str(RNG.randint(0, 9)) for _ in range(10))
        number = base + verhoeff_digit(base)
        assert verhoeff_valid(number)
        return number

    aadhaar = [synthetic_aadhaar() for _ in range(3)]
    cards = ["4111 1111 1111 1111", "5555-5555-5555-4444", "4012888888881881"]
    assert all(luhn_valid(c) for c in cards)
    gstin = "29AAKCB7342R1Z" + gstin_check_char("29AAKCB7342R1Z")
    assert gstin_valid(gstin)
    bcrypt_1 = "$2b$12$" + rand_chars(53)
    bcrypt_2 = "$2b$12$" + rand_chars(53)
    argon = "$argon2id$v=19$m=65536,t=3,p=4$" + rand_chars(22) + "$" + rand_chars(43)

    return {
        "users": (
            ["id", "full_name", "email", "contact_no", "dob", "address_line", "city", "pincode",
             "pan_no", "aadhaar_no", "password_hash", "status", "created_at", "updated_at"],
            [
                ["1", "Meera Iyer", "meera.iyer@example.com", "+91 98450 12345", "1991-04-17",
                 "Flat 12B, Lakeview Apts, 4th Cross", "Bengaluru", "560034", "ABQPI4821K",
                 grouped(aadhaar[0], " "), bcrypt_1, "active", "2026-11-02T10:15:00+05:30", ""],
                ["2", "राहुल वर्मा", "RAHUL.V@EXAMPLE.IN", "09876501234", "1985-11-02",
                 "House 7, Sector 21", "Gurugram", "122016", "BVXPV7310M",
                 aadhaar[1], argon, "active", "2026-11-05T18:40:00+05:30", "2026-12-01T09:00:00+05:30"],
                ["3", "Fatima Shaikh", "fatima_s@example.org", "7021987654", "2000-01-30",
                 "22 Marine Lines Road", "Mumbai", "400020", "CKRPS2209Q",
                 grouped(aadhaar[2], "-"), bcrypt_2, "blocked", "2026-11-09T08:05:00+05:30", ""],
            ],
        ),
        "orders": (
            ["id", "user_id", "order_total", "currency", "stock_qty", "status", "created_at", "updated_at"],
            [
                ["1001", "1", "1499.00", "INR", "3", "paid", "2026-11-03T11:00:00+05:30", "2026-11-03T11:05:00+05:30"],
                ["1002", "2", "249.50", "INR", "0", "refunded", "2026-11-06T12:30:00+05:30", "2026-11-08T16:00:00+05:30"],
                ["1003", "3", "12999.00", "INR", "12", "pending", "2026-11-10T09:45:00+05:30", ""],
            ],
        ),
        "payments": (
            ["id", "order_id", "card_number", "amount", "currency", "billing_gstin", "status", "created_at"],
            [
                ["5001", "1001", cards[0], "1499.00", "INR", "", "captured", "2026-11-03T11:01:00+05:30"],
                ["5002", "1002", cards[1], "249.50", "INR", gstin, "refunded", "2026-11-06T12:31:00+05:30"],
                ["5003", "1003", cards[2], "12999.00", "INR", "", "authorized", "2026-11-10T09:46:00+05:30"],
            ],
        ),
        "support_tickets": (
            ["id", "user_id", "subject", "remarks", "status", "created_at", "updated_at"],
            [
                ["9001", "1", "Refund not received",
                 "Customer called from 98201 55678, wants the refund to the same card", "open",
                 "2026-11-12T10:00:00+05:30", ""],
                ["9002", "3", "Delivery issue",
                 "Courier left parcel with neighbour. Pls call back on +91-9123456780 after 6pm", "pending",
                 "2026-11-14T15:20:00+05:30", "2026-11-15T10:00:00+05:30"],
                ["9003", "2", "Charged twice",
                 "Duplicate charge on order 1002 for INR 249.50; refunded via original method", "closed",
                 "2026-11-08T09:10:00+05:30", "2026-11-08T16:05:00+05:30"],
            ],
        ),
        "event_attendees": (
            ["id", "event_code", "attendee_name", "attendee_dob", "guardian_email", "city",
             "medical_notes", "created_at"],
            [
                ["1", "HACK-JAN27", "Ananya Rao", "2011-06-09", "parent.rao@example.com", "Pune",
                 "Peanut allergy", "2026-12-01T10:00:00+05:30"],
                ["2", "HACK-JAN27", "Kabir Singh", "2010-02-14", "", "Delhi",
                 "", "2026-12-02T11:30:00+05:30"],
                ["3", "HACK-JAN27", "Devika Menon", "1996-08-23", "", "Kochi",
                 "Uses a wheelchair; needs ramp access", "2026-12-03T14:15:00+05:30"],
            ],
        ),
        "audit_log": (
            ["id", "actor_user_id", "Action", "ip_address", "details", "created_at"],
            [
                ["1", "1", "login", "203.0.113.24", '{"ua": "Mozilla/5.0"}', "2026-12-10T09:00:00+05:30"],
                ["2", "2", "password_change", "2001:db8::7", "{}", "2026-12-11T19:45:00+05:30"],
                ["3", "", "export_orders", "198.51.100.9",
                 '{"rows": 3, "requested_by": "meera.iyer@example.com"}', "2026-12-12T08:30:00+05:30"],
            ],
        ),
    }


FILES = {
    # ---------- package (stubs are filled in by DeepSeek, phase by phase) ----------
    "datamap/__init__.py": '__version__ = "0.1.0"\n',
    "datamap/__main__.py": "from datamap.cli import main\n\nraise SystemExit(main())\n",
    "datamap/checksums.py": CHECKSUMS,
    "datamap/yamlmini.py": YAMLMINI,
    "datamap/cli.py": "",
    "datamap/config.py": "",
    "datamap/model.py": "",
    "datamap/safety.py": "",
    "datamap/sqlschema.py": "",
    "datamap/samples.py": "",
    "datamap/patterns.py": "",
    "datamap/shapes.py": "",
    "datamap/tokens.py": "",
    "datamap/classify.py": "",
    "datamap/policy.py": "",
    "datamap/decisions.py": "",
    "datamap/report/__init__.py": "",
    "datamap/report/csv_out.py": "",
    "datamap/report/html_out.py": "",
    "datamap/report/review_md.py": "",
    "tests/__init__.py": "",
    "tests/test_checksums.py": CHECKSUM_TESTS,
    "tests/test_regexes_compile.py": REGEX_TEST,
    "outputs/.gitkeep": "",

    # ---------- project files ----------
    "pyproject.toml": '''[project]
name = "datamap"
version = "0.1.0"
description = "Builds a reviewable personal-data map from a Postgres schema and synthetic samples."
requires-python = ">=3.11"
dependencies = []

[project.scripts]
datamap = "datamap.cli:main"

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
include = ["datamap*"]
''',
    "requirements-dev.txt": "pytest==8.3.3\n",
    ".gitattributes": "* text eol=lf\n",
    "ai-log.txt": "# One line per DeepSeek suggestion you rejected or changed: what, why, what you did instead.\n",
    "README.md": '''# datamap

TODO: write from the README outline in PLAN.md (section 16).

One command:

    python -m datamap run --schema fixture/schema.sql --samples fixture/samples --review --out outputs
''',
    "AI.md": '''# AI use

- Planning:
- Code (what I kept):
- Threw away:
- Not AI: every DPDP obligation and section number (DPDP-NOTES.md), and DECISIONS-LOG.md.
- One thing the model got wrong about DPDP:
- No real personal data was pasted into any prompt; the fixture is synthetic.
''',
    "DPDP-NOTES.md": '''# DPDP notes (read from the Act myself)

Source: <official copy, URL, date accessed>

For each: answer, section number, short quote.

L1. Definitions of personal data and data principal:
L2. When notice is required and what it contains:
L3. Children: who is a child, consent required, prohibited processing:
L4. Erasure and retention:
L5. What a data principal can ask for:
L6. Breach obligations:
L7. Is there a special or sensitive category?
L8. Uses that don't need consent:
L9. Are the Rules notified, and what is in force today?
''',
    "DECISIONS-LOG.md": '''# Judgment calls

For each: the decision, one line of reasoning, the effect on the map.

J1. Foreign keys to people (user_id, actor_user_id):
J2. PIN code on its own:
J3. Business GSTIN:
J4. Harm tiers per category:
J5. Retention months per category:
J6. Confidence thresholds:
J7. Stored full card numbers:
J8. Other columns in a table that holds children's data:
''',
    "policy.yml": policy_template(),
    "decisions.yml": "decisions: []\n",
    "fixture/schema.sql": SCHEMA,
}


def main() -> None:
    if ROOT.exists():
        raise SystemExit(f"{ROOT}/ already exists; move it aside first.")
    checksums_ns: dict = {}
    exec(CHECKSUMS, checksums_ns)  # one source of truth: the same code the tool ships
    for rel, content in FILES.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    samples_dir = ROOT / "fixture" / "samples"
    samples_dir.mkdir(parents=True, exist_ok=True)
    for table, (header, rows) in build_samples(checksums_ns).items():
        with open(samples_dir / f"{table}.csv", "w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)
    archive = shutil.make_archive("datamap", "zip", root_dir=".", base_dir=str(ROOT))
    print(f"Wrote {ROOT}/ ({len(FILES)} files, schema, 6 sample CSVs) and {archive}")


if __name__ == "__main__":
    main()
```
