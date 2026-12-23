"""Every dashboards.toastmasters.org address, and how to read what comes back.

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


# Each district's row on the home page opens with Y/N cells, one per
# requirement the year published, named by the headings on the region rows.
_REQ_NAMES = {"DSP": "dsp", "Training": "training", "Mkt Plan": "mkt",
              "Comm Plan": "comm", "RA Mtgs": "ra"}
_REQ_HEAD = re.compile(rf"<td class='Grid_Table Grid_Title_top4'>({'|'.join(_REQ_NAMES)})</td>")
# A closed year writes N as a grey span where Y stays bold.
_MARK = r"<(?:b|span class='grayFont')>([YN])</(?:b|span)>"
# A recognised district has its badge in the first cell.
_REQ_ROW = re.compile(r"District\.aspx\?id=([0-9A-Za-z]+)&hideclub=1'\"><td[^>]*>(?:<img[^>]*>)?</td>"
                      r"<td[^>]*>[^<]*</td>((?:<td[^>]*>" + _MARK.replace("([YN])", "[YN]") + "</td>)+)")


def parse_district_requirements(html):
    """{district id: {requirement: bool}} from a home page, open or archived."""
    names = [_REQ_NAMES[n] for n in dict.fromkeys(_REQ_HEAD.findall(html))]
    out = {}
    for did, cells in _REQ_ROW.findall(html):
        marks = re.findall(_MARK, cells)
        if len(marks) == len(names):
            out[did] = {k: m == "Y" for k, m in zip(names, marks)}
    return out


@functools.cache
def district_requirements():
    """The recognition requirements for every district, read once a run.
    Empty if the home page cannot be read."""
    html = C.get(f"{C.BASE}/")
    return parse_district_requirements(html) if html else {}


@functools.cache
def year_requirements(program_year):
    """The same for one closed year, from its archived home page."""
    html = C.get(f"{C.BASE}/{program_year}/")
    return parse_district_requirements(html) if html else {}


class FetchError(RuntimeError):
    """A district-year could not be fetched. Distinct from a district-year with
    no clubs, which the dashboard answers with a header-only CSV."""


def export_url(district, program_year, report="clubperformance", day=None):
    """The CSV export's address for one district-year, as of `day` or the latest.

    A closed year is served from its own archive path; the open year is only
    served from the unprefixed one.
    """
    archive = "" if program_year == C.current_program_year() else f"/{program_year}"
    on = f"{day:%m/%d/%Y}" if day else ""
    return (f"{C.BASE}{archive}/export.aspx?type=CSV"
            f"&report={report}~{district}~{on}~{on}~{program_year}")


def club_performance(district, program_year):
    """(csv text, source url) for one district-year.

    Raises FetchError if the dashboard never answered, so a network failure
    cannot be mistaken for a district too young to have that year.
    """
    url = export_url(district, program_year)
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


def district_goals_on(district, day, program_year=None):
    """District recognition goals as published on one past date of that month.

    The dashboard answers a date it does not hold with its latest, so the date
    is checked. None if that date is not on the page. A closed year is named by
    program_year and read from its archive.
    """
    stem = f"{C.BASE}/{program_year}" if program_year else C.BASE
    html = C.get(f"{stem}/District.aspx?id={district}&month={day.month}"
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
    text = C.get(export_url(district, program_year, "divisionperformance"))
    return parse_club_visits(text) if text else None
