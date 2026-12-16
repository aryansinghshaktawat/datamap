# DPDP notes (read from the Act / Gazette text)

Source: Digital Personal Data Protection Act, 2023 (No. 22 of 2023), Gazette of India,
Ministry of Law and Justice, dated 11 August 2023 (MeitY copy:
https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf);
commencement notification G.S.R. 843(E) dated 13 November 2025; Digital Personal Data
Protection Rules, 2025, G.S.R. 846(E) dated 13 November 2025. Accessed 16 December 2026.
Section numbers and quotations below were checked against the Gazette text; verify the
official copies before submission.

## L1. Definitions of personal data and data principal

- **Personal data — s.2(t):** “personal data means any data about an individual who is
  identifiable by or in relation to such data”.
- **Data Principal — s.2(j):** “Data Principal means the individual to whom the personal
  data relates and where such individual is— (i) a child, includes the parents or lawful
  guardian of such a child; (ii) a person with disability, includes her lawful guardian,
  acting on her behalf”.

Consequence for the map: data about a company or an anonymous aggregate is not personal
data by itself; a value that identifies or can identify an individual (directly or in
combination) is. This is why `not_personal` is a real category and why location fields
are called out separately in the README.

## L2. Notice: when and what

- **When — s.5(1):** Every request made to a Data Principal under s.6 for consent must be
  “accompanied or preceded by a notice given by the Data Fiduciary to the Data Principal”.
  Section 5(2) covers consent given before commencement and requires notice as soon as
  reasonably practicable.
- **Contents — s.5(1):** “(i) the personal data and the purpose for which the same is
  proposed to be processed; (ii) the manner in which she may exercise her rights under
  sub-section (4) of section 6 and section 13; and (iii) the manner in which the Data
  Principal may make a complaint to the Board, in such manner and as may be prescribed.”
  Section 5(3) requires the option to access the notice in English or a language in the
  Eighth Schedule.

Consequence: `policy.yml` sets `needs_notice: "yes"` for personal categories; the notice
must identify the data and purpose and explain rights/complaint route.

## L3. Children

- **Who is a child — s.2(f):** “child means an individual who has not completed the age of
  eighteen years”.
- **Consent — s.9(1):** “The Data Fiduciary shall, before processing any personal data of
  a child or a person with disability who has a lawful guardian obtain verifiable consent
  of the parent of such child or the lawful guardian, as the case may be, in such manner as
  may be prescribed.”
- **Detrimental processing — s.9(2):** “A Data Fiduciary shall not undertake such
  processing of personal data that is likely to cause any detrimental effect on the
  well-being of a child.”
- **Prohibited processing — s.9(3):** “A Data Fiduciary shall not undertake tracking or
  behavioural monitoring of children or targeted advertising directed at children.”
  (Section 9(4)–(5) provide limited exemptions/age-flexibility by notification; none is
  assumed here.)

Consequence: `event_attendees.attendee_dob` has two under-18 samples at the reference
date, so it is classified `children` and carries the parental-consent note and retention
reason.

## L4. Erasure and retention

- **s.8(7):** “A Data Fiduciary shall, unless retention is necessary for compliance with
  any law for the time being in force,— (a) erase personal data, upon the Data Principal
  withdrawing her consent or as soon as it is reasonable to assume that the specified
  purpose is no longer being served, whichever is earlier; and (b) cause its Data
  Processor to erase any personal data that was made available by the Data Fiduciary for
  processing to such Data Processor.”
- **s.12(3):** on a Data Principal’s erasure request, the Data Fiduciary “shall erase her
  personal data unless retention of the same is necessary for the specified purpose or for
  compliance with any law for the time being in force.”

Consequence: each `retention_why` in `policy.yml` starts from purpose/consent withdrawal
and the s.8(7) legal-compliance exception; the chosen months are internal retention
periods, not statutory numbers.

## L5. What a Data Principal can ask for

- **Access — s.11(1):** a summary of the personal data being processed and the processing
  activities, the identities of other Data Fiduciaries and Data Processors with whom the
  data has been shared (with a description of the data shared), and any other prescribed
  information (s.11(1)(a)–(c)).
- **Correction and erasure — s.12:** correction, completion, updating and erasure of
  personal data (s.12(1)–(3)).
- **Grievance redressal — s.13:** readily available means of grievance redressal and a
  response within the prescribed period; exhaust grievance redressal before the Board.
- **Nomination — s.14:** the right to nominate another individual to exercise rights in
  the event of death or incapacity.

This is why the map exists: an organisation cannot answer access, correction, erasure,
grievance or nomination requests unless it knows where personal data lives.

## L6. Personal-data breach

- **s.8(6):** “In the event of a personal data breach, the Data Fiduciary shall give the
  Board and each affected Data Principal, intimation of such breach in such form and
  manner as may be prescribed.”

Consequence: high-harm columns get an internal high tier so incident response can
prioritise the data whose breach would be most damaging; breach intimation itself is
required by s.8(6).

## L7. Is there a special or sensitive category?

No. The definitions in s.2 define “personal data” in s.2(t) broadly and do not create a
separate “sensitive” or “special category” of personal data. The statute singles out
children for specific obligations in s.9 and Significant Data Fiduciaries for additional
obligations in s.10, but those are not a statutory sensitivity classification of data.
Accordingly, “high harm” in `policy.yml` and the HTML is an internal risk tier of this
company, not a legal category. Differing treatment of children is grounded in s.9, not in
a special-category label.

## L8. Legitimate uses (processing without consent)

Section 7 permits certain consent-free uses: (a) voluntary provision for a specified
purpose where the Data Principal has not indicated non-consent; (b) State benefits /
services; (c) State functions, sovereignty and security; (d) legal disclosure
obligations; (e) compliance with judgments/orders; (f) medical emergencies; (g) public
health measures; (h) disaster management; and (i) employment-related purposes.

None of the fixture columns is shown to fall within the State, judicial, medical,
public-health, disaster or employment uses. Section 7(a) is purpose-specific and is not
relied on for these customer/account/payment/support/event columns without further facts.
Policy therefore sets `needs_notice: "yes"` for all personal categories.

## L9. Are the DPDP Rules notified, and what is in force today?

Yes, the Rules were notified, but commencement is phased:

- **Act commencement — G.S.R. 843(E) dated 13 November 2025:**
  - from publication (13 November 2025): s.1(2), s.2, ss.18–26, ss.35, 38–43 and
    s.44(1) and (3);
  - one year after publication (13 November 2026): s.6(9) and s.27(1)(d);
  - eighteen months after publication (13 May 2027): ss.3–5, s.6(1)–(8) and (10),
    ss.7–10, ss.11–17, s.27 except s.27(1)(d), ss.28–34, ss.36–37 and s.44(2).
- **DPDP Rules, 2025 — G.S.R. 846(E) dated 13 November 2025:**
  - Rules 1, 2 and 17–21 came into force on publication (13 November 2025);
  - Rule 4 comes into force one year after publication (13 November 2026);
  - Rules 3, 5–16, 22 and 23 come into force eighteen months after publication
    (13 May 2027).

**Dated caveat (16 December 2026):** the phase-1 and phase-2 Act provisions and Rules
1, 2, 4 and 17–21 are in force today. The substantive notice, consent, legitimate-use,
security, breach, erasure, children and data-principal-rights provisions (including
ss.5, 8, 9 and 11–17) are scheduled to commence on 13 May 2027 and are **not yet in
force** on 16 December 2026. This map and `policy.yml` are prepared against the notified
text as a readiness exercise; re-check the Gazette before relying on them on a later date.
