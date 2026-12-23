"""When the board's data is next due.

The promise the page makes, set in config.json. It is later than the refresh
workflow's cron, because GitHub starts a scheduled job hours after it is asked
to. It is a weekly instant, not a date: readers are spread across the world,
and Sunday evening UTC is Monday morning in Sydney. The build resolves
it to a UTC instant and the page turns that into the reader's own day and
clock, so neither end has to reason about the other's offset.
"""
import datetime
from zoneinfo import ZoneInfo
import common as C

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday")


def _schedule_zone():
    """The timezone the promise is written in."""
    return ZoneInfo(C.UPDATES.get("timezone") or "UTC")


def _schedule_time():
    """(hour, minute) the data is promised by. Midnight if it is not named."""
    raw = str(C.UPDATES.get("time") or "00:00")
    try:
        hh, _, mm = raw.partition(":")
        return int(hh), int(mm or 0)
    except ValueError:
        return 0, 0


def _as_utc(moment):
    return moment.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _named_instant(text, zone):
    """A date or datetime the owner wrote, read in the schedule's own zone.

    A bare date means the usual time on that day — "we are back on the 5th"
    rather than "we are back at midnight on the 5th".
    """
    try:
        moment = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if "T" not in text and " " not in text:
        hh, mm = _schedule_time()
        moment = moment.replace(hour=hh, minute=mm)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=zone)
    return moment


def next_update(now=None):
    """(instant, repeat) — when the data is next due, UTC, and how often.

    `updates.weekday` and `updates.time` are the standing promise, and the
    instant returned is simply the next time it comes round. `repeat` is 7
    with it, because the page must be able to carry the promise forward on
    its own: a build is what re-dates this field, and the moment it names
    always arrives before the next build does. Without the repeat the line
    would go blank every week between the hour it promised and the run that
    delivered it — and stay blank for a week if a run were missed.

    `updates.next` overrides the standing promise for a pause or a one-off,
    and comes back with a repeat of 0, since a date said once does not come
    round again. It is spent after it passes, and the weekday takes over.
    """
    now = now or C.now_local()
    zone = _schedule_zone()

    named = (C.UPDATES.get("next") or "").strip()
    if named:
        moment = _named_instant(named, zone)
        if moment and moment > now:
            return _as_utc(moment), 0

    want = (C.UPDATES.get("weekday") or "").strip().lower()
    days = [d.lower() for d in WEEKDAYS]
    if want not in days:
        return "", 0
    hh, mm = _schedule_time()
    local = now.astimezone(zone)
    due = local.replace(hour=hh, minute=mm, second=0, microsecond=0)
    due += datetime.timedelta(days=(days.index(want) - local.weekday()) % 7)
    if due <= now:
        due += datetime.timedelta(days=7)
    return _as_utc(due), 7
