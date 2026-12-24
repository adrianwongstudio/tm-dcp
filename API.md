# Toastmasters club progress API, v1

Distinguished Club Program progress for every Toastmasters club, this year and the
five before it, with where clubs meet and each district's forecast, as JSON files. No
key and no sign-up, and web pages on other sites can fetch them directly.

This is an independent project, not an official Toastmasters International API.
The figures come from [dashboards.toastmasters.org](https://dashboards.toastmasters.org).

## Addresses

All start with `https://adrianwongstudio.github.io/tm-dcp/api/v1/`.

| File | What it holds | Rebuilt |
|---|---|---|
| `districts.json` | Every district, with the address of each file it has | Weekly |
| `districts/{id}/clubs.json` | This year's progress, club by club | Weekly |
| `districts/{id}/history.json` | Finished years, club by club | Yearly, in August |
| `districts/{id}/meetings.json` | Where and when clubs meet | Monthly |
| `districts/{id}/forecast.json` | The district's chance of finishing Distinguished | Weekly, from the last month end |

Start from `districts.json`. Its `districts` list has the current districts: `url` is
the clubs file, and `history_url`, `meetings_url` and `forecast_url` are the others, or
`null` where a district has no such file. A district created this year has no history.
`dissolved_districts` lists the ones that no longer exist, which have history only.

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
left it out, or if it appeared to hold an email, a phone number or an online meeting
login. A club with no physical location is often missing from this file altogether.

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
- A district that is dissolved keeps only `history.json`.
- Within v1, fields may be added but not renamed or removed. A change that would
  break your tool gets a new version.
