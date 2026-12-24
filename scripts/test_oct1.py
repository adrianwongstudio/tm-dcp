"""Tests for the October 1 block: which clubs it carries, and with what counts.

    uv run scripts/test_oct1.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oct1

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def club(n, members):
    return {"n": n, "m": n, "d": "B", "a": "2", "md": members}


def main():
    october = {"short": (11, "A", "1"), "grown": (7, "A", "1"), "shrunk": (12, "A", "1"),
               "fine": (12, "A", "1"), "empty": (0, "A", "1")}
    now = [club("short", 11), club("grown", 12), club("shrunk", 11), club("fine", 12),
           club("empty", 0), club("new", 5)]
    oct1._snap = lambda py, district: october
    oct1._members_by_club = lambda py: {"short": 14}
    got = oct1.build("21", "2026-2027", {c["n"]: c["n"] for c in now}, now)
    counts = {c["n"]: c["c"] for c in got["clubs"]}
    check("the line is 12 members", got["limit"], 12)
    check("a club under 12 has both October counts", counts.get("short"), [11, 14])
    check("a club under 12 only in October is carried", counts.get("grown"), [7, None])
    check("a club under 12 only now is carried", counts.get("shrunk"), [12, None])
    check("a club chartered since October has no October count", counts.get("new"), [None, None])
    check("clubs at 12, and clubs with no members, are not", {"fine", "empty"} & set(counts), set())
    check("fewest October members first, no count last", list(counts), ["grown", "short", "shrunk", "new"])

    print("FAILED" if FAILED else "all passed")
    sys.exit(bool(FAILED))


if __name__ == "__main__":
    main()
