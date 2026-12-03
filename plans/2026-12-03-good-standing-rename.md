# Renaming *Clubs Not in Good Standing*

**Status.** Decided and implemented. Framing A and base column (option 2) chosen.

## What is wrong with the name

Three separate problems, and only the first is cosmetic.

**1. It names a policy status the table does not measure.** Verified against
Toastmasters' Policy and Protocol, **Policy 2.0: Club and Membership
Eligibility, section 4, Good Standing of Clubs**, read 3 December 2026:

> A Member Club is considered paid and in good standing when its dues have been
> received by World Headquarters for the current dues period for a minimum of
> eight (8) members—at least three (3) of whom were members of the club during
> the previous renewal period.

So good standing turns on **dues received**, and on a **three-renewing-member
test this table never checks**. Eight is the right number — the earlier draft of
this note was wrong to call good standing a "paperwork" status; officer lists,
training and the Club Success Plan appear nowhere in section 4. But the table
reads 20 October rather than the renewal deadline, and models no renewing-member
condition, so it approximates the status rather than reporting it. *Dues
Renewals*, two sections above, is the closer record.

Section 4 also sets the consequence as suspension from active status, and
section 2 requires **20** members to charter a club. Eight is therefore not a
charter threshold, and the shipped instruction line saying so was corrected.

**2. It reads as a verdict, not a list.** Every other section on the page is
named for what it contains: *Dues Renewals*, *Club Officer Lists*, *Club
Success Plan*. This one is named for a judgement, so a reader cannot tell what a
row will hold until they read the instruction line.

**3. It collides with Toastmasters' own reports.** The daily reports already
publish a deficient-club list measured against the **start-of-year membership
base** rather than a current count, which is why that list looks shorter and
healthier than this table. A reader who knows those reports will assume this
table is one of them, and the numbers will not agree. DESIGN.md already records
what this costs: using a house term as if it were an ordinary noun shipped a
real bug in the Chinese and Arabic catalogues.

## Two framings

**A — name it by what is counted (recommended).**

> ## Clubs Below Eight Members
> Every club with fewer than eight members on 1 October this year, with last
> year's count alongside. Eight is the minimum a club needs to keep its
> charter. Select a club for its full record.

Inferable cold, parallel to its three siblings, no house term, and the number
in the title is the number in the table.

**B — name it by the intent.**

> ## Clubs at Risk of Closing

Truer to why the table exists, but it reproduces the original fault: it states a
conclusion and leaves the reader to guess the measure. It also hard-codes an
editorial judgement about clubs that may be mid-rebuild.

**Recommendation: A.** B can live in the instruction line, where it costs
nothing and claims nothing.

Rejected: *Clubs Below Charter Strength* (charter strength is twenty, not
eight), *Small Clubs* (says nothing), *CD Clubs* / *New CD Clubs* (the house
abbreviations this rename exists to avoid).

## Strings that change under A

| Where | From | To |
|---|---|---|
| `docs/index.html:297` | Clubs Not in Good Standing | Clubs Below Eight Members |
| `docs/index.html:299` | Every club with fewer than 8 members on October 1st this year, with last year's count alongside. Select a club for its full record. | Every club with fewer than eight members on 1 October this year, with last year's count alongside. Eight is the minimum a club needs to keep its charter. Select a club for its full record. |
| `docs/js/smallclubs.js:37` | `T('Clubs Not in Good Standing')` | `T('Clubs Below Eight Members')` |
| `docs/js/smallclubs.js:41` | sheet `Under 8 on Oct 1st` | sheet `Below Eight on Oct 1` |
| `docs/js/smallclubs.js:31` | `_Under8_Oct1_<y>.xlsx` | `_BelowEight_Oct1_<y>.xlsx` |
| `README.md:243` | *Clubs Not in Good Standing* | *Clubs Below Eight Members* |

Then `docs/i18n/_source.json` and the six catalogues: two keys retire, two
arrive. `uv run scripts/i18n_extract.py --check` is the gate. The module name
`smallclubs.js`, the ids `small8` / `s8*` and the `oct1` block stay as they are —
renaming them touches `live.json`, the build and every cache key for no reader-
visible gain.

## What the table also carries

The start-of-year base is the substance of the criticism, not just the name.
Three ways to answer it, in rising cost:

1. **Nothing.** The second column already carries last October's count, so a
   reader can see whether a club has been small for a year. Cheapest, and it
   leaves the two lists disagreeing with each other.
2. **A base column.** Add the 30 June membership base beside the two October
   counts, so one row shows base, now, and a year ago. The table then reconciles
   against the Toastmasters reports instead of contradicting them. Needs the
   base on the row, from the build or from the live club record.
3. **A base column and a trend mark.** As 2, plus marking each row as *already
   below* or *fallen below since July*, which is the split the house reports
   draw across two separate lists. Most useful to a club growth director, most
   work, and a fourth numeric column in a two-column layout is tight.

**Chosen: 2.** It fixes the disagreement, and the *fallen below since July*
split is derivable by eye once the base is on the row.

The base is read client-side from the live club row (`S.l.clubs[].mb`, already
in every `live.json` and already shown as *Membership base* in the club
drawer), not carried a second time in the `oct1` block. The column therefore
appears in all 100-odd districts with no rebuild, and `standing.js` already
sets the precedent for looking a club up in the live roster at draw time. The
base is fixed on 30 June and does not drift during the year, so the live figure
and the 20 October snapshot's figure are the same number.

Columns are now: Club, Division, Area, Membership base, Oct 1st *this year*,
Oct 1st *last year*. A figure under eight is marked low, the base included, so
a red base reads as *already short in July* and a black base beside a red
October count reads as *fell below since*. `Membership base` was already a
catalogue key, so the column header needed no new translation.

District 21 today: 22 clubs listed, bases from 5 to 18, and **20 of the 22
opened the year at or above eight**. That is the criticism made concrete — a
list measured on the start-of-year base would show almost none of these clubs,
because almost all of them were fine in July and are not fine now.
