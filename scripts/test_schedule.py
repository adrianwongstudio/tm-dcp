"""Tests for the update promise the page prints.

    uv run scripts/test_schedule.py
"""
import os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_district as B
import common as C
import schedule

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def main():
    # The hero's update note. The build resolves the standing promise to one
    # UTC instant and says how often it comes round; the page is what turns
    # that into the reader's day and clock, and what carries it forward.
    utc = datetime.timezone.utc
    at = lambda s: datetime.datetime.fromisoformat(s).replace(tzinfo=utc)
    saved = dict(C.UPDATES)
    try:
        C.UPDATES.update({"cadence": "New data every {day}", "weekday": "Sunday",
                            "time": "21:00", "timezone": "UTC", "next": ""})
        check("the hour named, not midnight",
              schedule.next_update(at("2026-10-14T09:00")), ("2026-10-18T21:00:00Z", 7))
        check("on the day itself, before the hour, it is still today's",
              schedule.next_update(at("2026-10-11T15:40")), ("2026-10-11T21:00:00Z", 7))
        check("and never the hour that has just gone",
              schedule.next_update(at("2026-10-11T21:00")), ("2026-10-18T21:00:00Z", 7))
        # What emptied the line in the wild: the build names an hour, the run
        # that re-dates it lands after that hour, and a cron can be hours late
        # or miss a week. The weekly repeat is what lets the page cover it.
        check("a standing promise says how often it comes round",
              schedule.next_update(at("2026-10-14T09:00"))[1], 7)
        C.UPDATES["next"] = "2027-01-05"
        check("a bare date the owner names lands at the usual hour",
              schedule.next_update(at("2026-10-14T09:00")), ("2027-01-05T21:00:00Z", 0))
        C.UPDATES["next"] = "2026-10-15T22:30"
        check("and a time with it is taken as written",
              schedule.next_update(at("2026-10-14T09:00")), ("2026-10-15T22:30:00Z", 0))
        check("a date said once does not come round again",
              schedule.next_update(at("2026-10-14T09:00"))[1], 0)
        C.UPDATES["next"] = "2026-01-01"
        check("an override that has gone hands back to the weekday",
              schedule.next_update(at("2026-10-14T09:00")), ("2026-10-18T21:00:00Z", 7))
        C.UPDATES.update({"weekday": "", "next": ""})
        check("no weekday and no override promises nothing",
              schedule.next_update(at("2026-10-14T09:00")), ("", 0))
        check("but the cadence still travels, for the page to judge",
              B._site_for_publishing()["update_cadence"], "New data every {day}")
    finally:
        C.UPDATES.clear()
        C.UPDATES.update(saved)

    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
