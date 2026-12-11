"""The only thing that talks to dashboards.toastmasters.org.

Two endpoints carry this whole site: the home page, which lists the districts
grouped by region, and the club performance CSV export, which carries a
district's entire year in one file.
"""
import csv, io, os, re, sys, datetime, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

# Region headings and district links appear in document order, so a single
# pass over the two patterns together reconstructs the grouping. The <select>
# lower down the page has the same 94 ids but throws the regions away.
_TOKEN = re.compile(r"(Region\s+\d+)|District\.aspx\?id=([0-9A-Za-z]+)&hideclub")


def parse_district_index(html):
    """[{"r": "Region 01", "d": ["02", "21", ...]}] in the page's own order."""
    regions, current, seen = [], None, set()
    for region, did in _TOKEN.findall(html):
        if region:
            label = re.sub(r"\s+", " ", region).strip()
            if current is None or current["r"] != label:
                current = {"r": label, "d": []}
                regions.append(current)
        elif current is not None and did not in seen:
            seen.add(did)
            current["d"].append(did)
    return [r for r in regions if r["d"]]


def district_index():
    """The live district list. None if the home page cannot be read."""
    html = C.get(f"{C.BASE}/")
    return parse_district_index(html) if html else None


# Each district's row on the home page opens with four Y/N cells: the
# District Success Plan, officer training, marketing plan and communication plan.
_REQ_ROW = re.compile(r"District\.aspx\?id=([0-9A-Za-z]+)&hideclub=1'\"><td[^>]*></td><td[^>]*>[^<]*</td>"
                      + r"<td[^>]*><b>([YN])</b></td>" * 4)
_REQS = ("dsp", "training", "mkt", "comm")


def parse_district_requirements(html):
    """{district id: {"dsp", "training", "mkt", "comm": bool}} from the home page."""
    return {m[0]: dict(zip(_REQS, (v == "Y" for v in m[1:]))) for m in _REQ_ROW.findall(html)}


@functools.cache
def district_requirements():
    """The four recognition requirements for every district, read once a run.
    Empty if the home page cannot be read."""
    html = C.get(f"{C.BASE}/")
    return parse_district_requirements(html) if html else {}


class FetchError(RuntimeError):
    """A district-year could not be fetched. Distinct from a district-year with
    no clubs, which the dashboard answers with a header-only CSV."""


def club_performance(district, program_year):
    """(csv text, source url) for one district-year.

    Raises FetchError if the dashboard never answered, so a network failure
    cannot be mistaken for a district too young to have that year.

    A closed year is served from its own archive path; the open year is only
    served from the unprefixed one.
    """
    stem = (f"{C.BASE}/export.aspx" if program_year == C.current_program_year()
            else f"{C.BASE}/{program_year}/export.aspx")
    url = f"{stem}?type=CSV&report=clubperformance~{district}~~~{program_year}"
    text = C.get(url)
    if text is None:
        raise FetchError(f"{district} {program_year}: no answer from {url}")
    return text, url


_GOAL_CELL = re.compile(r"images/[dsp]\.png' /> (\d+)")
_FIGURE = re.compile(r"(Base|Paid Clubs|Distinguished Clubs)<br /><span[^>]*>(\d+)</span>")
_UNIT = re.compile(r"Grid_Title_top[67]'>.*?\b(Division|Area) (\w+)", re.S)


def parse_division_goals(html):
    """The division and area goal tiers and actuals, as the district page shows them.

    Each division and each area is preceded by a goal row holding six numbers:
    paid goals for Distinguished, Select and President's, then the same three
    for Distinguished Clubs. Returns {"A": {"base", "paid", "dist", "goals":
    {"paid": [d, s, p], "dist": [d, s, p]}, "areas": {"01": {...}}}}.
    """
    divisions, division, goals = {}, None, None
    # Split on the row opener, not on whole rows: the Division Goals cells sit
    # after a closing tag with no row of their own.
    for row in re.split(r"<tr\b", html)[1:]:
        if "label_goals" in row:
            goals = [int(n) for n in _GOAL_CELL.findall(row)]
            continue
        unit = _UNIT.search(row)
        if unit is None or goals is None:
            continue
        kind, name = unit.groups()
        figures = {k: int(v) for k, v in _FIGURE.findall(row)}
        record = {"base": figures.get("Base"), "paid": figures.get("Paid Clubs"),
                  "dist": figures.get("Distinguished Clubs"),
                  "goals": {"paid": goals[:3], "dist": goals[3:6]}}
        goals = None
        if kind == "Division":
            division = record
            division["areas"] = {}
            divisions[name] = division
        elif division is not None:
            division["areas"][name] = record
    return divisions


def division_goals(district):
    """Division and area goals for the open year. None if the page never answered."""
    html = C.get(f"{C.BASE}/Division.aspx?id={district}")
    return parse_division_goals(html) if html else None


_AS_OF = re.compile(r'selected="selected" value="[^"]*">As of (\d{1,2}-\w{3}-\d{4})')
_BIG = re.compile(r"chart_table_big_numbers'>([\d,]+)<")
_TIER = re.compile(r"<br /><span>([\d,]+)</span>")
_TABLES = (("paid", "Paid Clubs"), ("payments", "Payments"), ("dist", "Distinguished Clubs"))


def _number(text):
    return int(text.replace(",", ""))


def parse_district_goals(html):
    """The district's base, to-date figure and four recognition goals.

    {"asof_iso", "paid": {"base", "now", "goals": [D, Select, President's,
    Smedley]}, "payments": {...}, "dist": {...}}. None if the page has no tables.
    """
    asof = _AS_OF.search(html)
    chunks = re.split(r"<th class='chart_table'[^>]*>(Paid Clubs|Payments|Distinguished Clubs)</th>", html)
    tables = dict(zip(chunks[1::2], chunks[2::2]))
    if asof is None or len(tables) < len(_TABLES):
        return None
    out = {"asof_iso": datetime.datetime.strptime(asof.group(1), "%d-%b-%Y").date().isoformat()}
    for key, title in _TABLES:
        base, now = map(_number, _BIG.findall(tables[title])[:2])
        out[key] = {"base": base, "now": now,
                    "goals": [_number(n) for n in _TIER.findall(tables[title])[:4]]}
    return out


def district_goals(district):
    """District recognition goals for the open year. None if the page never answered."""
    html = C.get(f"{C.BASE}/District.aspx?id={district}")
    return parse_district_goals(html) if html else None


def district_goals_on(district, day):
    """District recognition goals as published on one past date of that month.

    The dashboard answers a date it does not hold with its latest, so the date
    is checked. None if that date is not on the page.
    """
    html = C.get(f"{C.BASE}/District.aspx?id={district}&month={day.month}"
                 f"&day={day.month}/{day.day}/{day.year}")
    goals = parse_district_goals(html) if html else None
    return goals if goals and goals["asof_iso"] == day.isoformat() else None


def parse_club_visits(text):
    """{club number: [November round, May round]}, 1 where the visit is reported."""
    rows = csv.DictReader(io.StringIO(text))
    return {r["Club"]: [int(r["Nov Visit award"]), int(r["May Visit award"])]
            for r in rows if r.get("May Visit award") is not None}


def club_visits(district, program_year):
    """Area director visits for the open year. None if the export never answered."""
    text = C.get(f"{C.BASE}/export.aspx?type=CSV"
                 f"&report=divisionperformance~{district}~~~{program_year}")
    return parse_club_visits(text) if text else None
