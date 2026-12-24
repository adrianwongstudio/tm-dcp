# Toastmasters club progress API, v1

Distinguished Club Program progress for every Toastmasters club, this year and the
five before it, with month-end figures, district, division and area goals, clubs to
follow up with, coaches, meeting places and forecasts, as JSON files. No key and no
sign-up, and web pages on other sites can fetch them directly.

This is an independent project, not an official Toastmasters International API.
The figures come from [dashboards.toastmasters.org](https://dashboards.toastmasters.org).

## Addresses

All start with `https://adrianwongstudio.github.io/tm-dcp/api/v1/`.

| File | What it holds | Rebuilt |
|---|---|---|
| `districts.json` | Every district, with the address of each file it has | Weekly |
| `districts/{id}/clubs.json` | This year's progress, club by club | Weekly |
| `districts/{id}/goals.json` | This year's district, division and area goals | Weekly |
| `districts/{id}/follow-up.json` | Clubs behind on dues, officer lists or plans, and small clubs | Weekly |
| `districts/{id}/coaches.json` | Club coaches | Weekly |
| `districts/{id}/forecast.json` | The district's chance of finishing Distinguished | Weekly, from the last month end |
| `districts/{id}/meetings.json` | Where and when clubs meet | Monthly |
| `districts/{id}/months/{year}.json` | Every club at each month end, such as `months/2025-2026.json` | Monthly |
| `districts/{id}/history.json` | Finished years, club by club | Yearly, in August |
| `districts/{id}/goals-history.json` | Finished years' district goals, month by month | Yearly, in August |

Start from `districts.json`. Its `districts` list has the current districts: `url` is
the clubs file, and each other file has its own, such as `goals_url`, or `null` where a
district has no such file. `months_urls` is an object of addresses keyed by program
year. A district created this year has no finished years. `dissolved_districts` lists
the ones that no longer exist, which keep only `history.json`, `goals-history.json` and
the month-end files.

District ids are text: `21`, `02` and `F` are all valid, and `2` is not.

There is no search or filtering. Download a district and filter it yourself.

## Example

Clubs in District 21, Division B, that have met five goals or more:

```js
const url = 'https://adrianwongstudio.github.io/tm-dcp/api/v1/districts/21/clubs.json';
const { clubs } = await (await fetch(url)).json();
const found = clubs.filter(c => c.division === 'B' && c.goals_met >= 5);
```

## clubs.json

| Field | Meaning |
|---|---|
| `district` | District id |
| `program_year` | July to June, such as `2026-2027` |
| `as_of` | The date Toastmasters gives for the figures |
| `updated` | The date this site last read them |
| `source` | Where the figures come from |
| `targets` | The number each entry in a club's `counts` has to reach |
| `clubs` | One entry per club, by club number |

Each club:

| Field | Meaning |
|---|---|
| `number` | Club number, as eight-digit text. Keep the leading zeros |
| `name`, `division`, `area` | As Toastmasters lists them |
| `status` | Toastmasters' own word, such as `Active`, `Low`, `Ineligible` or `Suspended` |
| `members` | Current members. `0` means the club is not running |
| `member_base` | Members at the start of the program year |
| `net_growth` | `members` minus `member_base` |
| `membership_requirement_met` | 20 members or more, or net growth of 5 or more |
| `success_plan_submitted` | `true` or `false`; `null` if Toastmasters does not say |
| `goals_met` | Goals met so far, out of 10 |
| `goals_reachable` | Goals met plus goals still open |
| `highest_level_reachable` | `Distinguished`, `Select`, `President's` or `Smedley`, from goals alone. `null` if fewer than five goals are reachable or there is no Club Success Plan |
| `next_deadline` | The next `date` something unmet is due, and one `item` due then (a name from `counts`). `null` if nothing is left |
| `area_director_visits` | Whether the `november` and `may` visits are reported. `null` if Toastmasters does not say |
| `goals` | The ten goals, each `met`, `open` or `closed` (can no longer be met this year) |
| `counts` | The twelve figures behind the goals |

Two goals each rest on two counts, and need both:

- `officers_trained`: `officers_trained_jun_aug` and `officers_trained_nov_feb`
- `dues_and_officer_list`: `dues_on_time` and `officer_list_on_time`

A club that has met five goals is not Distinguished yet: it also needs the
membership requirement and a Club Success Plan, and recognition is settled on 30 June.

## history.json

`district`, `source` and `targets` are as in `clubs.json`. `program_years` lists the
years covered, and `updated` is the date they were last read. Each club has a `number`,
a `name` and `years`, an object keyed by program year:

| Field | Meaning |
|---|---|
| `division`, `area` | Where the club sat that year |
| `members`, `member_base` | Members at the end and the start of the year |
| `goals_met` | Goals met, out of 10 |
| `recognition` | The level Toastmasters awarded, such as `Select Distinguished`, or `null` for none |
| `success_plan_submitted` | `true` or `false`; `null` before 2025-2026, when it was not published |
| `counts` | The twelve figures behind the goals |

A club is listed under the district that held it that year. One that changed district
has its earlier years in the other district's file, under the same `number`.
`Smedley Distinguished` appears from 2025-2026; before that a ten-goal club was
recorded as `President's Distinguished`.

## meetings.json

`updated` is the date the details were read. Each club has:

| Field | Meaning |
|---|---|
| `number`, `name`, `division`, `area` | As in `clubs.json` |
| `latitude`, `longitude` | Where Toastmasters places the club |
| `address`, `city`, `country` | As the club gave them |
| `day`, `time` | The club's own words, such as `2nd & 4th Wednesday`. Not a fixed format |
| `website` | The club's site |
| `online_attendance` | `true` if the club says people can attend online |
| `membership_restricted` | `true` if the club limits who can join |

Any of `address`, `city`, `country`, `day`, `time` and `website` is `null` if the club
left it out. These are published as the club typed them, so an `address` may hold a
contact or an online meeting login instead of a place. A club with no physical location is often missing from this file altogether.

## months/{year}.json

Every club at each month end of a program year, from July 2021. To keep the files small,
clubs are rows rather than objects: `columns` names the values, in order, and `months`
is an object of rows keyed by month, such as `2025-10`. The columns mean what they do in
`history.json`. There are no club names; match on `number`.

```js
const { columns, months } = await (await fetch(url)).json();
const october = months['2025-10'].map(row =>
  Object.fromEntries(columns.map((name, i) => [name, row[i]])));
```

## goals.json

| Field | Meaning |
|---|---|
| `requirements` | Whether the district has met each other requirement for recognition, such as `district_success_plan` |
| `goals` | `paid_clubs`, `membership_payments` and `distinguished_clubs` for the district |
| `divisions` | Each `division` with its `paid_clubs`, `distinguished_clubs` and `areas`; each `area` has the same two goals |
| `months` | The district's `goals` at each month end so far, oldest first, dated by `as_of` |

Each goal has its `base` at the start of the year, the `current` figure and the figure
`needed` for each level. Divisions and areas have no `smedley` level, and their `base` is
the number of clubs for both goals. `requirements`, `goals` or `divisions` is `null` if
Toastmasters did not give it.

## goals-history.json

`years` is an object keyed by program year. Each has its `requirements` and `months`, as
in `goals.json`. The last month is where the year finished. Toastmasters published fewer
requirements in earlier years, and a month it no longer holds is missing.

## follow-up.json

| Field | Meaning |
|---|---|
| `dues_renewals` | Clubs whose October dues are missing or short, or that are new |
| `officer_lists` | Clubs whose July or January officer list is missing |
| `success_plans` | Clubs with no Club Success Plan |
| `under_eight_on_october_1` | Clubs with fewer than eight members, with `members` and `members_last_year` (`null` if the club was not found then). Read from the 20 October report, which is when October renewals show. The whole field is `null` until then |

The first three give each club's `number`, `name`, `division`, `area`, the report's own
`status` and the `period` it is for, such as `2026-10`. `division` or `area` may be `null`.

## coaches.json

Each club with a coach has a `number`, a `name` and `coaches`, each with a `name` and the
date they began, `since`. The club's `name` is `null` if the district no longer lists it.

## forecast.json

An estimate made by this project, not by Toastmasters.

| Field | Meaning |
|---|---|
| `program_year`, `as_of` | The year, and the month end the forecast starts from |
| `status` | `ok`, or `too_early` in the first months of the year and at its end, when the figures are `null` |
| `chances` | The chance, from 0 to 1, of finishing at each level or better: `distinguished`, `select`, `presidents`, `smedley` |
| `goals` | `paid_clubs`, `membership_payments` and `distinguished_clubs`, each with the figure `projected` for 30 June, the figure `needed` for Distinguished and the `chance` of reaching it |
| `weakest_goal` | The goal most likely to hold the district back |
| `uses_district_history` | `false` for a new district, whose forecast is rougher |
| `past_accuracy_percent` | How often the same method was right about Distinguished in past years |

## Updates and changes

- The weekly files are rebuilt every Sunday. Checking more than once a day gains nothing.
- If a district could not be read, its file keeps the earlier figures. Check `as_of` or
  `updated`.
- On 1 July a new program year begins and `clubs.json` starts over.
- A district that is dissolved keeps only its finished years and month ends.
- Within v1, fields may be added but not renamed or removed. A change that would
  break your tool gets a new version.
