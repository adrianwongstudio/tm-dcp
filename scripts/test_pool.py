"""Tests for the thread pool helper."""
import os, sys, time, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pool

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def main():
    out = {item: (res, err) for item, res, err in pool.run(range(10), lambda n: n * n)}
    check("every item comes back once", sorted(out), list(range(10)))
    check("with its own result", all(out[n] == (n * n, None) for n in out), True)

    def boom(n):
        if n == 3:
            raise ValueError("district 3 broke")
        return n
    out = {item: (res, err) for item, res, err in pool.run(range(6), boom)}
    check("a failing item does not stop the rest", sorted(out), list(range(6)))
    check("its result is None", out[3][0], None)
    check("and its error is the traceback", "ValueError: district 3 broke" in out[3][1], True)
    check("the others carry no error", [n for n in out if out[n][1]], [3])

    live, peak, lock = [0], [0], threading.Lock()
    def slow(n):
        with lock:
            live[0] += 1; peak[0] = max(peak[0], live[0])
        time.sleep(0.05)
        with lock:
            live[0] -= 1
    list(pool.run(range(12), slow, workers=4))
    check("work runs on up to four threads at once", peak[0], 4)

    check("no items yields nothing", list(pool.run([], lambda n: n)), [])

    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
