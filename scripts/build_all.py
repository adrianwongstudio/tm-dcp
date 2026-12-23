"""Build every district the dashboard currently lists.

Threaded because each district is four independent fetches and the work is
entirely network-bound, but kept to a handful of workers: this is somebody
else's server and the whole run is only a few hundred requests.

Resumable: --only rebuilds named districts, and a district that fails leaves
the files it already had in place rather than replacing them with nothing.
"""
import os, sys, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import build_district
import gen_inyear_xlsx
import oct1
import pool


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="district ids; default is all of them")
    ap.add_argument("--skip-xlsx", action="store_true", help="JSON only, for a fast refresh")
    ap.add_argument("--keep-history", action="store_true",
                    help="reuse finished years already on file; the weekly refresh does")
    args = ap.parse_args()

    doc, ids = C.districts_from_index()
    todo = args.only or ids
    y = C.current_program_year()
    oct1.fetch_year(f"{int(y[:4]) - 1}-{y[:4]}", ids)
    def build_one(did):
        clubs, live, years = build_district.write(did, keep_history=args.keep_history)
        # No open year, no workbook: the workbook is this year's
        # conversation with a club officer, and there is none to have.
        if live and not args.skip_xlsx:
            gen_inyear_xlsx.build(did)
        return clubs, live, years

    results, failures = {}, []
    for did, out, err in pool.run(todo, build_one):
        if err:
            failures.append(did)
            print(f"  {did:>3}  FAILED\n{err}", flush=True)
            continue
        clubs, live, years = out
        results[did] = {"clubs": live or clubs, "years": years, "live": live}
        print(f"  {did:>3}  {clubs:4d} clubs / {years} years / {live:4d} live", flush=True)

    for did, info in results.items():
        entry = doc["districts"].setdefault(did, {"name": C.district_name(did)})
        entry.update(info)
    json.dump(doc, open(C.p("docs", "districts.json"), "w", encoding="utf-8"),
              separators=(",", ":"))

    # A recognition code nobody mapped is silent data loss: it publishes as a
    # blank badge, which looks like a club that earned nothing.
    import csvmap
    if csvmap.UNKNOWN_STATUS:
        print(f"  WARNING: unmapped Club Distinguished Status codes: "
              f"{sorted(csvmap.UNKNOWN_STATUS)} — add them to csvmap.STATUS")

    gone = sum(1 for d, i in results.items() if not i["live"])
    print(f"built {len(results)}/{len(todo)} ({gone} with no open year); "
          f"failed {len(failures)}: {failures}")
    # A handful of districts failing is a bad afternoon at Toastmasters; a
    # tenth of them failing is a broken run and must not reach the site.
    if len(failures) > max(1, len(todo) // 10):
        sys.exit(f"{len(failures)} districts failed — refusing to call this a build")


if __name__ == "__main__":
    main()
