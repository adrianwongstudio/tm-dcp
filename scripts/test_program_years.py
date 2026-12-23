"""Tests for the window of finished program years, and for the weeks after 30 June
when the year just closed may not be in the dashboard's archive yet.

    uv run scripts/test_program_years.py
"""
import os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import build_district as B
import dashboards

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def history_without(missing, today):
    """The years build_history keeps when one year's fetch fails, or the error's name."""
    def fetch(district, py):
        if py == missing:
            raise dashboards.FetchError(py)
        return "Club Number,Club Name,Goals Met\n123,Club,5\n", ""
    try:
        return B.build_history("21", fetch=fetch, today=today)["years"]
    except dashboards.FetchError:
        return "FetchError"


def main():
    day = datetime.date
    now = ["2021-2022", "2022-2023", "2023-2024", "2024-2025", "2025-2026"]
    rolled = now[1:] + ["2026-2027"]
    check("five finished years while 2026-2027 runs", C.program_years(day(2026, 12, 23)), now)
    check("2026-2027 is still open on 30 June", C.program_years(day(2027, 6, 30)), now)
    check("and finished on 1 July", C.program_years(day(2027, 7, 1)), rolled)

    check("a year just closed may be missing from the archive in July",
          history_without("2026-2027", day(2027, 7, 4)), rolled[:-1])
    check("but not once the archive has settled",
          history_without("2026-2027", day(2027, 8, 15)), "FetchError")
    check("and an older year never may",
          history_without("2025-2026", day(2027, 7, 4)), "FetchError")

    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
