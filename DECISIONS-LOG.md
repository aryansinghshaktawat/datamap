# Judgment calls (internal decisions, not legal advice)

These are the choices made for the synthetic fixture. They are reflected in `policy.yml`
and the classification engine where applicable.

## J1. Foreign keys to people (`user_id`, `actor_user_id`)

**Decision:** treat references to a people table (`users.id`) and user/actor user-id
columns as **personal data**, category `identifier`, confidence medium, sent to review.
An indirect/pseudonymous key is still a link to an individual when combined with the
people table. `payments.order_id` is a foreign key to a non-people table (`orders`) and is
`not_personal`. Implemented via `PEOPLE_TABLES` / `PEOPLE_FK_PERSONAL` in `config.py`.

## J2. PIN code on its own

**Decision:** treat `users.pincode` as **personal `contact`**, confidence high when the
six-digit PIN-code pattern matches and the strong `pincode` name token agrees. A full PIN
code is finer-grained than a city and sits alongside address data in this schema, so the
conservative call is to include it rather than treat it like `city`. (A city/postcode
combination clearly identifies an individual; the README records the combination point.)

## J3. Business GSTIN

**Decision:** option (b), applied as a rule with evidence: a valid GSTIN is treated as
**personal `financial`** when the 10-character PAN embedded in it has `P` as its 4th
letter (individual/proprietorship); otherwise it is treated as a **business identifier**
and reported `not_personal` while still recording the masked valid-GSTIN evidence and
the J3 reasoning. The fixture's `payments.billing_gstin` embeds PAN `AAKCB7342R` whose
4th letter is `C`, so it lands as `not_personal` high with `V-GSTIN-BUSINESS` evidence.
This makes the call auditable instead of guessing from the GSTIN alone.

## J4. Harm tiers per category

**Decision:** internal high harm for `identifier`, `financial`, `health`, `children` and
`credential`; standard for `contact` and `free_text_pii`; none for `not_personal`.
This treats Aadhaar/PAN/DOB/IP under `identifier`, credentials under `credential`, and
children as high harm because of the s.9 regime. High harm is internal risk ranking, not
a statutory category (see DPDP-NOTES L7).

## J5. Retention months per category

| Category | Months | Why (short) |
|---|---:|---|
| `identifier` | 36 | Account/identity record while active, erase within 36 months after closure unless law requires longer (s.8(7)). |
| `contact` | 24 | Customer/support relationship; erase within 24 months after last interaction (s.8(7)). |
| `financial` | 96 | Only while needed for tax/accounting legal compliance; otherwise erase when purpose ends (s.8(7)). |
| `health` | 12 | Event safety only; erase within 12 months after event unless law requires longer (s.8(7)). |
| `children` | 12 | Event participation with verifiable parental consent (s.9); erase within 12 months after event unless law requires longer (s.8(7)). |
| `credential` | 12 | Account lifetime only; erase within 12 months after closure (s.8(7)). |
| `free_text_pii` | 12 | Support ticket lifetime; erase within 12 months after closure (s.8(7)). |

These months are company retention choices; the statutory anchor is the erasure rule in
s.8(7) (and s.12(3) for erasure requests), not a number prescribed by the Act.

## J6. Confidence thresholds

**Decision:** keep the plan's defaults: valid pattern or strong/weak name agreement at
>=2/3 of non-empty samples = high; name-only or value-only (>=1/3) = medium + review;
free text with detected PII = medium + review; free text with no PII = low + review; no
samples = low + review (except the specified children-context medium exception when the
table actually has samples); nothing fires = low + review. Location tokens (`city`,
`state`, `country`) are an internal not-personal medium exception without review.

## J7. Stored full card numbers

**Decision:** yes — a stored full card number is a finding in itself beyond classifying
the column as financial. Card-network rules / PCI DSS do not permit retaining full
primary account numbers and sensitive authentication data in the ordinary course; the
fixture's `payments.card_number` is a legacy pre-tokenisation field. The README states
this explicitly and flags tokenisation/purging as a separate remediation item.

## J8. Other columns in a table that holds children's data

**Decision:** `note_only` (option a). When a table contains a `children` column
(`event_attendees.attendee_dob`), every other personal column in that table
(`attendee_name`, `guardian_email`, `medical_notes`) gets the note
“Table holds data about under-18s; see children note”, while keeping its own category's
harm tier, notice and retention values. The `children` column itself keeps the full
parental-consent note and retention rule. `policy.yml` records
`j8_children_table: "note_only"`; switching to `inherit` would make those columns inherit
the children values instead.
