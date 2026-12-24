# Toastmasters club progress API, v1

This program year's Distinguished Club Program progress for every club in every
current district, as JSON files. No key and no sign-up, and web pages on other
sites can fetch them directly.

This is an independent project, not an official Toastmasters International API.
The figures come from [dashboards.toastmasters.org](https://dashboards.toastmasters.org).

## Addresses

    https://adrianwongstudio.github.io/tm-dcp/api/v1/districts.json
    https://adrianwongstudio.github.io/tm-dcp/api/v1/districts/{id}/clubs.json

`districts.json` lists every current district with the address of its clubs file.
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

## Updates and changes

- The files are rebuilt every Sunday. Checking more than once a day gains nothing.
- If a district could not be read that week, its file keeps the earlier figures.
  Check `as_of`.
- On 1 July a new program year begins and the files start over.
- A district that is dissolved loses its file.
- Within v1, fields may be added but not renamed or removed. A change that would
  break your tool gets a new version.
