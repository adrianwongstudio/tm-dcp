"""Tests for the empty-districts guard."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_empty

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def board(n, empty):
    """(districts, empty ids) for n districts, the first `empty` with no clubs."""
    d = {f"{i:02d}": {"clubs": 0 if i < empty else 40} for i in range(n)}
    return d, check_empty.empty(d)


def main():
    d = {"01": {"clubs": 12}, "02": {"clubs": 0}, "03": {}}
    check("zero and missing clubs both count as empty", check_empty.empty(d), ["02", "03"])
    check("one empty of five is allowed", check_empty.too_many(*board(5, 1)), False)
    check("two empty of five is too many", check_empty.too_many(*board(5, 2)), True)
    check("a tenth of 100 is allowed", check_empty.too_many(*board(100, 10)), False)
    check("more than a tenth is too many", check_empty.too_many(*board(100, 11)), True)
    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
