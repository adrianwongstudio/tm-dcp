"""Collect every English string the board can show, and check the catalogues.

The English in docs/index.html, docs/app.js and docs/js/*.js is the source. A
catalogue in
docs/i18n/<lang>.json is keyed by that English, so a key that goes missing
falls back to the words already in the markup rather than to a blank or a
label like "hero.lede.1". That is also why this script exists: nothing points
at the catalogues from the page, so without a check they drift silently.

The API guide's own strings are in docs/i18n/api/, so the board does not
download them. What the guide shares with the board stays in the board's.

  uv run scripts/i18n_extract.py          # write _source.json, report drift
  uv run scripts/i18n_extract.py --check  # report only, non-zero if stale

Run it after changing any English text, then fix what it names.
"""
import os, re, sys, json, html

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

# Markup whose innerHTML is a key, and the two attributes that carry one.
EL = re.compile(r'<(\w+)\s[^>]*\bdata-i18n(?![\w-])[^>]*>(.*?)</\1>', re.S)
LABEL = re.compile(r'<\w+(?:\s[^>]*)?\saria-label="([^"]+)"(?:\s[^>]*)?\sdata-i18n-label', re.S)
LABEL2 = re.compile(r'<\w+(?:\s[^>]*)?\sdata-i18n-label(?:\s[^>]*)?\saria-label="([^"]+)"', re.S)
PH = re.compile(r'<\w+(?:\s[^>]*)?\splaceholder="([^"]+)"(?:\s[^>]*)?\sdata-i18n-ph', re.S)
PH2 = re.compile(r'<\w+(?:\s[^>]*)?\sdata-i18n-ph(?:\s[^>]*)?\splaceholder="([^"]+)"', re.S)
# T('…') and T("…") in app.js, single-line literals only — a string broken
# across lines is a string a translator cannot be handed anyway.
TCALL = re.compile(r"\bT\(\s*(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\")")


def norm(s):
    """What the browser's innerHTML gives back: entities resolved, runs of
    whitespace collapsed to one space."""
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def unjs(s):
    return (s.replace("\\'", "'").replace('\\"', '"')
             .replace("\\n", "\n").replace("\\\\", "\\")
             .replace("\\u2014", "—").replace("\\u2013", "–")
             .replace("\\u00b7", "·").replace("\\u2026", "…"))


def from_markup(path):
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    src = src[src.index("<body>"):]
    out = []
    for m in EL.finditer(src):
        out.append(norm(m.group(2)))
    for rx in (LABEL, LABEL2, PH, PH2):
        out += [norm(x) for x in rx.findall(src)]
    return out


def from_js(path):
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    # comments explain T() as often as they call it, so they go first
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r"(?m)^\s*//.*$", "", src)
    return [unjs(a or b) for a, b in TCALL.findall(src)]


# Some labels never appear as a literal: the goal names, the window names and
# the recognition levels arrive in the data, and the counting words come out of
# an array. They are shown to the reader all the same, so a catalogue needs
# them and this script has to know they are not orphans.
# STATUS holds the daily reports' own status wording, which reaches the page
# through standing.json rather than the markup, so it is invisible to from_js.
ARRAYS = ("SHORT", "GOAL10", "NUM", "STATUS")
# Every workbook sheet name that arrives translated, and Excel stops a sheet
# name at 31 characters. docs/js/workbooks/xlsx.js cuts an over-long one at a word
# boundary so the file still opens, but a name that has to be cut is a name the
# reader never sees, so it is caught here instead. French leaves no room on the
# three table titles: two are already 30 and 31 characters, so the next
# rewording of either would go over. Keep this list in step with TABLES in
# docs/js/standing.js and the buildXlsx call in docs/js/smallclubs.js.
SHEET_CAP = 31
SHEET_KEYS = ("Dues Renewals", "Club Officer Lists", "Club Success Plan",
              "Fewer Than 12 Members")

# config.json's own wording reaches the page through the data documents
CONFIG_KEYS = ("eyebrow", "title_suffix")
UPDATE_KEYS = ("cadence", "weekday")


def from_data(js_src):
    out = []
    for name in ARRAYS:
        m = re.search(rf"const {name}=\[(.*?)\];", js_src, re.S)
        if m:
            out += [a or b for a, b in re.findall(
                r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'', m.group(1))]
    m = re.search(r"const LVL=\[(.*?)\];", js_src, re.S)
    if m:
        out += [a or b for a, b in re.findall(
            r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'', m.group(1))]
    # one district is enough: every district's documents carry the same labels
    for rel in (("docs", "d", "21", "live.json"), ("docs", "d", "21", "data.json")):
        path = C.p(*rel)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        out += doc.get("goals", []) + doc.get("rows", [])
        out += [w.get("lbl", "") for w in (doc.get("agg", {}).get("close") or [])]
    cfg = C.p("config.json")
    if os.path.exists(cfg):
        with open(cfg, encoding="utf-8") as fh:
            site = (json.load(fh) or {}).get("site", {})
        out += [site.get(k, "") for k in CONFIG_KEYS]
        cfg_all = json.load(open(cfg, encoding="utf-8")) or {}
        upd = cfg_all.get("updates", {})
        out += [upd.get(k, "") for k in UPDATE_KEYS]
    return [unjs(x) for x in out if x]


def js_sources():
    """Every file the board's JavaScript strings live in, sorted.

    It was docs/app.js alone until the board's JS was split into modules under
    docs/js/. Reading app.js by name after that quietly dropped every string
    that moved with them, so this asks the directory rather than naming files.
    """
    paths = [C.p("docs", "app.js")]
    d = C.p("docs", "js")
    if os.path.isdir(d):
        paths += [os.path.join(r, n) for r, _, ns in os.walk(d) for n in ns if n.endswith(".js")]
    return sorted(p for p in paths if os.path.exists(p))


def guide_keys():
    """Every string on the API guide, its title included."""
    path = C.p("docs", "api", "index.html")
    with open(path, encoding="utf-8") as fh:
        title = re.search(r"<title>(.*?)</title>", fh.read())[1]
    return [norm(title)] + from_markup(path) + from_js(C.p("docs", "api", "guide.js"))


def check_catalogues(d, keys, check):
    """Write the folder's _source.json unless only checking, and report each
    catalogue's drift. Returns (stale, overlong)."""
    uniq = sorted(set(k for k in keys if k), key=lambda s: (len(s), s))
    print(f"  {os.path.relpath(d, C.p())}: {len(uniq)} strings")
    if not check:
        with open(os.path.join(d, "_source.json"), "w", encoding="utf-8") as fh:
            json.dump(uniq, fh, ensure_ascii=False, indent=1)
            fh.write("\n")

    stale = overlong = 0
    for name in sorted(os.listdir(d)):
        if not name.endswith(".json") or name.startswith("_"):
            continue
        with open(os.path.join(d, name), encoding="utf-8") as fh:
            cat = json.load(fh)
        cat = {k: v for k, v in cat.items() if not k.startswith("_")}
        missing = [k for k in uniq if k not in cat]
        orphan = [k for k in cat if k not in set(uniq)]
        flag = "" if not (missing or orphan) else "  <-- stale"
        print(f"  {name:14s} {len(cat):4d} strings, {len(missing):3d} missing, "
              f"{len(orphan):3d} no longer in the page{flag}")
        for k in missing[:5]:
            print(f"      missing: {k[:90]}")
        for k in orphan[:5]:
            print(f"      orphan:  {k[:90]}")
        stale += len(missing) + len(orphan)

        over = [(k, cat[k]) for k in SHEET_KEYS
                if k in cat and len(cat[k]) > SHEET_CAP]
        for k, v in over:
            print(f"      sheet name {len(v)} > {SHEET_CAP} chars: {v}  ({k})")
        overlong += len(over)
    return stale, overlong


def main():
    check = "--check" in sys.argv
    sources = js_sources()
    # from_data looks for whole array literals, so it is given the modules
    # joined rather than one at a time: SHORT, GOAL10, NUM, STATUS and LVL now
    # live in five different ones.
    js_src = "".join(open(p, encoding="utf-8").read() for p in sources)
    board = from_markup(C.p("docs", "index.html"))
    for path in sources:
        board += from_js(path)
    board += from_data(js_src)

    stale, overlong = check_catalogues(C.p("docs", "i18n"), board, check)
    stale += check_catalogues(C.p("docs", "i18n", "api"),
                              set(guide_keys()) - set(board), check)[0]

    if overlong:
        print(f"  {overlong} sheet name(s) over {SHEET_CAP} characters: Excel "
              "cuts these, so the reader loses the end of the name")

    if check and (stale or overlong):
        sys.exit(1)


if __name__ == "__main__":
    main()
