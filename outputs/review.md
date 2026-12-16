# Datamap review

Run date: 2026-12-16

Columns: 52; personal: 21; needs notice: 21; high harm: 13; awaiting review: 7; human decisions: 0.

How to use this file: review each medium- or low-confidence column below, fill in the ready-to-edit YAML block at the end, save it as a file, and run the tool with `--apply PATH`. The decision is merged into `decisions.yml` and survives later runs without `--apply`.

## audit_log.actor_user_id (bigint)

- Current call: identifier, medium confidence
- Samples seen: 2
- Evidence: T-NUMERIC: numeric type is evidence against contact, free-text and name shapes; N-IDENTIFIER-WEAK: name token 'user'; N-PEOPLE-LINK: reference to a people table or user identifier (J1: treated as personal)
- Why it is in review: name only
- Notes: Name suggests identifier; no sample evidence on at least 1/3 of samples.
- Is this column personal data?  [ ] yes   [ ] no

## audit_log.details (jsonb)

- Current call: free_text_pii, medium confidence
- Samples seen: 3
- Evidence: N-FREE_TEXT_PII-STRONG: name token 'details'; T-FREE-TEXT: free-text candidate SQL type; V-FREETEXT-PII: Free text contains PII: 1 email address(s) in 1/3 samples
- Why it is in review: free text
- Notes: Free text contains PII: 1 email address(s) in 1/3 samples
- Is this column personal data?  [ ] yes   [ ] no

## orders.user_id (bigint)

- Current call: identifier, medium confidence
- Samples seen: 3
- Evidence: T-NUMERIC: numeric type is evidence against contact, free-text and name shapes; N-IDENTIFIER-WEAK: name token 'user'; N-PEOPLE-LINK: reference to a people table or user identifier (J1: treated as personal)
- Why it is in review: name only
- Notes: Name suggests identifier; no sample evidence on at least 1/3 of samples.
- Is this column personal data?  [ ] yes   [ ] no

## support_tickets.remarks (text)

- Current call: free_text_pii, medium confidence
- Samples seen: 3
- Evidence: N-FREE_TEXT_PII-STRONG: name token 'remarks'; T-FREE-TEXT: free-text candidate SQL type; V-FREETEXT-PII: Free text contains PII: 2 Indian mobile number(s) (…5678, …6780) in 2/3 samples
- Why it is in review: free text
- Notes: Free text contains PII: 2 Indian mobile number(s) (…5678, …6780) in 2/3 samples
- Is this column personal data?  [ ] yes   [ ] no

## support_tickets.subject (varchar(200))

- Current call: free_text_pii, low confidence
- Samples seen: 3
- Evidence: N-FREE_TEXT_PII-WEAK: name token 'subject'; T-FREE-TEXT: free-text candidate SQL type; V-FREETEXT-PII: 0/3 samples contain recognized PII patterns
- Why it is in review: free text
- Notes: Free text with no PII found in samples; may contain personal data.
- Is this column personal data?  [ ] yes   [ ] no

## support_tickets.user_id (bigint)

- Current call: identifier, medium confidence
- Samples seen: 3
- Evidence: T-NUMERIC: numeric type is evidence against contact, free-text and name shapes; N-IDENTIFIER-WEAK: name token 'user'; N-PEOPLE-LINK: reference to a people table or user identifier (J1: treated as personal)
- Why it is in review: name only
- Notes: Name suggests identifier; no sample evidence on at least 1/3 of samples.
- Is this column personal data?  [ ] yes   [ ] no

## users.referral_code (varchar(12))

- Current call: not_personal, low confidence
- Samples seen: 0
- Evidence: N-NOTPERSONAL: name token 'code'
- Why it is in review: no samples
- Notes: No samples available for this column; best guess from name and type only.
- Is this column personal data?  [ ] yes   [ ] no

## Ready-to-edit decisions

Replace `personal` with "yes" or "no"; if yes, use one of the seven personal categories; add a note of at least 10 characters, `decided_by`, and `decided_on` (YYYY-MM-DD).

```yaml
decisions:
  - table: "audit_log"
    column: "actor_user_id"
    personal: "?"
    category: ""
    note: ""
    decided_by: ""
    decided_on: ""
  - table: "audit_log"
    column: "details"
    personal: "?"
    category: ""
    note: ""
    decided_by: ""
    decided_on: ""
  - table: "orders"
    column: "user_id"
    personal: "?"
    category: ""
    note: ""
    decided_by: ""
    decided_on: ""
  - table: "support_tickets"
    column: "remarks"
    personal: "?"
    category: ""
    note: ""
    decided_by: ""
    decided_on: ""
  - table: "support_tickets"
    column: "subject"
    personal: "?"
    category: ""
    note: ""
    decided_by: ""
    decided_on: ""
  - table: "support_tickets"
    column: "user_id"
    personal: "?"
    category: ""
    note: ""
    decided_by: ""
    decided_on: ""
  - table: "users"
    column: "referral_code"
    personal: "?"
    category: ""
    note: ""
    decided_by: ""
    decided_on: ""
```

## Stale decisions

None.
