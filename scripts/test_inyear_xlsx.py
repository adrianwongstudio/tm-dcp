"""The weekly workbook reads the export's Y/N Club Success Plan column."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_inyear_xlsx as G

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def main():
    check("Y is submitted", G.plan_cell("Y"), "submitted")
    check("N is not yet", G.plan_cell("N"), "not yet")
    check("an unpublished column stays blank", G.plan_cell(""), "")
    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
