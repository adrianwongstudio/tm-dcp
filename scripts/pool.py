"""Run one function over many items on a few threads.

The builds are bound by the network, not the CPU, so a handful of threads is
enough to keep several districts in flight at once.
"""
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

WORKERS = 4


def run(items, fn, workers=WORKERS):
    """Yield (item, result, error) for each item as fn finishes with it.

    error is None, or the traceback text when fn raised, so one bad district
    never stops the rest. Results come back on the caller's thread, in the
    order they finish, so the caller can print and tally without a lock.
    """
    with ThreadPoolExecutor(workers) as ex:
        jobs = {ex.submit(fn, item): item for item in items}
        for job in as_completed(jobs):
            try:
                yield jobs[job], job.result(), None
            except Exception:
                yield jobs[job], None, traceback.format_exc()
