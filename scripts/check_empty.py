"""Fail if too many districts came back with no live clubs.

A dashboard outage can answer every district with an empty report, and a
rebuild from that would publish a board of empty districts. A few districts
are empty for real (new, or between years), so up to a tenth of them, and
always one, may be empty. Run before the commit, so a bad run publishes
nothing.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def empty(districts):
    """The ids of districts with no live clubs."""
    return [k for k, v in districts.items() if not v.get("clubs")]


def too_many(districts, thin):
    """True if more districts are empty than a real year would have."""
    return len(thin) > max(1, len(districts) // 10)


def main():
    with open(C.p("docs", "districts.json"), encoding="utf-8") as fh:
        districts = json.load(fh)["districts"]
    thin = empty(districts)
    print(f"{len(districts)} districts, {len(thin)} with no live clubs: {thin}")
    if too_many(districts, thin):
        sys.exit("too many districts came back empty - refusing to commit")


if __name__ == "__main__":
    main()
