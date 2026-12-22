"""What the district forecast reads: each district's month-end goals, its club
lists, and the region it sits in. Loaded once, then asked by district, program
year and month."""
import os, sys, json, glob, gzip, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def prev(py, k=1):
    """The program year k years before py."""
    a = int(py[:4]) - k
    return f"{a}-{a + 1}"


def mkey(py, month):
    """'YYYY-MM' of a calendar month inside program year py."""
    y = int(py[:4]) if month >= 7 else int(py[:4]) + 1
    return f"{y}-{month:02d}"


def read(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_gz(path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def june_recognised(months, py):
    """Clubs with a Distinguished status in py's June list, or None if it is missing."""
    rows = months.get(mkey(py, 6))
    return None if rows is None else {r[0] for r in rows if r[5]}


class Data:
    """dy[d][py]['YYYY-MM'] = {paid, payments, dist}; cm[d][py]['YYYY-MM'] = club rows.

    The open year's months come from live.json, finished years from distyears.json.
    """

    def __init__(self, root=None):
        self.root = root or C.ROOT
        index = read(self.p("docs", "districts.json"))
        self.region = {d: r["r"] for r in index["regions"] for d in r["d"]}
        self.dy, self.cm, self.finished = {}, {}, set()
        for d in self.region:
            self.load_district(d)

    def p(self, *parts):
        return os.path.join(self.root, *parts)

    def load_district(self, d):
        path = self.p("docs", "d", d, "distyears.json")
        raw = read(path) if os.path.exists(path) else {}
        self.finished |= set(raw)
        self.dy[d] = {py: {m["asof_iso"][:7]: m for m in v["months"]} for py, v in raw.items()}
        live = self.p("docs", "d", d, "live.json")
        if os.path.exists(live):
            lv = read(live)
            if lv.get("distmonths"):
                self.dy[d][lv["py"]] = {m["asof_iso"][:7]: m for m in lv["distmonths"]}
        self.cm[d] = {}
        for py in sorted(os.listdir(self.p("data", "monthly"))):
            club = self.p("data", "monthly", py, f"{d}.json.gz")
            if os.path.exists(club):
                self.cm[d][py] = read_gz(club)

    def test_years(self):
        """Finished years that have two finished years before them."""
        return sorted(y for y in self.finished if prev(y) in self.finished and prev(y, 2) in self.finished)

    def rec(self, d, py, month):
        return self.dy.get(d, {}).get(py, {}).get(mkey(py, month))

    def jun(self, d, py):
        return self.rec(d, py, 6)

    def clubs(self, d, py):
        return self.cm.get(d, {}).get(py, {})

    def recognised(self, d, py):
        return june_recognised(self.clubs(d, py), py)

    @functools.cache
    def recognised_anywhere(self, py):
        """The same over every district archived, dissolved ones too: a club keeps
        its number when it changes district."""
        lists = map(read_gz, glob.glob(self.p("data", "monthly", py, "*.json.gz")))
        return set().union(*(june_recognised(months, py) or () for months in lists))


class WithoutHistory:
    """The data for a district d with no history of its own before year Y: a new one,
    or in the back-test any district made to look new. Its clubs' recognition is
    looked up in whatever district held them."""

    def __init__(self, D, d, Y):
        self.D, self.d, self.Y = D, d, Y

    def __getattr__(self, name):
        return getattr(self.D, name)

    def hidden(self, d, py):
        return d == self.d and py < self.Y

    def rec(self, d, py, month):
        return None if self.hidden(d, py) else self.D.rec(d, py, month)

    def jun(self, d, py):
        return self.rec(d, py, 6)

    def clubs(self, d, py):
        return {} if self.hidden(d, py) else self.D.clubs(d, py)

    def recognised(self, d, py):
        return self.D.recognised_anywhere(py) if self.hidden(d, py) else self.D.recognised(d, py)
