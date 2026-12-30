# Profile an account

Find which accounts a login, e-mail address or phone number is linked to, without mistaking namesakes for one person.

## When to use it

A login, an e-mail address or a phone number is a lead, and the plan allows profiling the person behind it.

## Prerequisites

- A plan with a research question that justifies profiling, and written limits ([Plan](../process/plan.md)).
- Read [Ethics and law](../explanation/ethics-and-law.md). Profiling private persons is the most intrusive thing AKITA can do.

## Steps

1. **Variants.** From a name, [Permutator](../reference/tools/permutator.md) and [Translit](../reference/tools/translit.md) produce logins and spellings:

   ```
   akita tool run permutator -p first_name=Jan -p last_name=Kowalski -p domains="gmail.com,wp.pl"
   akita tool run translit "Иван Петров"
   ```

2. **Login across sites.** [Maigret](../reference/tools/maigret.md) or [Sherlock](../reference/tools/sherlock.md), as background jobs:

   ```
   akita tool install maigret
   akita tool start maigret jkowalski
   ```

3. **E-mail.** [MailScope](../reference/tools/mailscope.md) for the domain and Gravatar; [Holehe](../reference/tools/holehe.md) for registered services:

   ```
   akita tool run mailscope jan.kowalski@example.com
   akita tool start holehe jan.kowalski@example.com
   ```

4. **Phone.** [PhoneScope](../reference/tools/phonescope.md); [tg-phone](../reference/tools/tg-phone.md) for Telegram.

5. **Confirm each hit by content.** For every candidate profile compare photo, bio, links, writing style, dates and places. Extract stable IDs with [socid-extractor](../reference/tools/socid.md); numeric IDs survive renames.

6. **Triage.** Send confirmed profiles to triage with a reason; reject namesakes with a reason that does not repeat their personal data:

   ```
   akita triage add https://example.social/jkowalski --label "Profile matching photo and bio"
   ```

## Expected result

A short list of accounts, each with the evidence that links it to the subject, pinned on the Board; rejected candidates recorded in triage.

## When something fails

- Hundreds of hits for a common login: narrow to the platforms relevant to the case, or start from an e-mail or phone number instead.
- Rate limits (HTTP 429): run later or on another route; record that coverage was incomplete.
- No hits: the person may use other names; absence is not proof that there are no accounts.

> **Warning:** do not create fake accounts, do not contact the person or their contacts, do not use breached passwords, and do not collect data on family members or minors unless the plan explicitly requires it.
