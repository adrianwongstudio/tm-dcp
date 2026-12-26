"""Stamp content hashes onto the assets index.html and api/index.html load.

GitHub Pages caches every file for ten minutes independently. Right after a
deploy a browser can therefore hold new markup beside a stale app.js — which
looks exactly like a broken feature: the element is in the page and nothing
ever fills it.

Versioning the URLs makes a deploy atomic from the browser's side. index.html
is the entry point and carries the hashes, so when it changes the browser is
forced to fetch the assets it names. The per-district data is versioned the
same way, but through districts.json rather than index.html: 188 data files
cannot each be named in the markup.

Run after anything that rewrites docs/. Idempotent.
"""
import os, re, sys, json, glob, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

ASSETS = ["styles.css", "app.js", "districts.json",
          "vendor/leaflet.css", "vendor/leaflet.js",
          "vendor/leaflet.markercluster.css", "vendor/leaflet.markercluster.js"]

# The language catalogues are fetched by name from app.js, never named in the
# markup, so they are versioned through __ASSETS__ the same way the index is.
def lang_assets(folder="i18n"):
    d = C.p("docs", folder)
    if not os.path.isdir(d):
        return []
    return sorted(f"{folder}/{f}" for f in os.listdir(d)
                  if f.endswith(".json") and not f.startswith("_"))


def digest_path(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:10]


def digest(name):
    return digest_path(C.p("docs", name))


_IMPORT = re.compile(r"((?:from|import) '\.{1,2}/(?:[a-z0-9]+/)*[a-z0-9]+\.js)(\?v=[0-9a-f]+)?'")


def stamp_modules():
    """One hash for the whole script set, written onto every import.

    The pages are app.js and api/guide.js plus the modules in docs/js/, and a module is fetched
    by the URL its importer names. If only app.js were versioned a deploy
    could serve new app.js beside a stale module. So the hash covers all of
    them, taken with the old hash stripped, and any change to any module
    gives every import a new URL. Returns the hash, which versions app.js.
    """
    paths = [C.p("docs", "app.js"), C.p("docs", "api", "guide.js")] + sorted(glob.glob(C.p("docs", "js", "**", "*.js"), recursive=True))
    plain = {}
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            plain[path] = _IMPORT.sub(r"\1'", fh.read())
    h = hashlib.sha256("".join(plain[p] for p in paths).encode()).hexdigest()[:10]
    for path, text in plain.items():
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(_IMPORT.sub(rf"\1?v={h}'", text))
    return h


def stamp_districts():
    """Hash each district's data into districts.json, so app.js can ask for a
    versioned URL without index.html having to name 188 files."""
    path = C.p("docs", "districts.json")
    if not os.path.exists(path):
        print("  no districts.json — nothing to stamp")
        return
    doc = json.load(open(path, encoding="utf-8"))
    n = 0
    for did, entry in doc["districts"].items():
        # geo.json is written by a different schedule from the other two, so
        # it carries its own hash: a month with no club moving must not force
        # every reader to re-fetch a map that has not changed.
        for key, name in (("vd", "data.json"), ("v", "live.json"),
                          ("vg", "geo.json"), ("vc", "coaches.json"),
                          ("vs", "standing.json"),
                          ("vy", "distyears.json"),
                          ("vf", "forecast.json")):
            h = digest_path(C.p("docs", "d", did, name))
            if h:
                entry[key] = h
                n += 1
            else:
                entry.pop(key, None)   # a file taken away must not be asked for
    json.dump(doc, open(path, "w", encoding="utf-8"), separators=(",", ":"))
    print(f"  stamped {n} district data files")


def stamp_references(html, versions):
    """Put each version on its file wherever the page names it, with or
    without an old one. Returns the page and how many were stamped."""
    changed = 0
    for name, ver in versions.items():
        pattern = re.compile(rf'({re.escape(name)})(\?v=[0-9a-f]+)?(["\'])')
        html, n = pattern.subn(rf'\g<1>?v={ver}\g<3>', html)
        changed += n
    return html, changed


def assets_block(versions, prefix=""):
    """The versioned address of each file a script fetches by name.

    A JSON block, not a script: it changes every build, and an executable
    inline script would need a new Content-Security-Policy hash each time.
    """
    return ('<script type="application/json" id="assets">{' +
            ",".join(f'"{n}":"{prefix}{n}?v={v}"' for n, v in versions.items()) + "}</script>")


ASSETS_BLOCK = re.compile(r'<script type="application/json" id="assets">.*?</script>', re.S)
BAR = re.compile(r'<header class="mast">.*?</header>', re.S)
DIALOG = re.compile(r'<div class="modalveil" id="contactVeil".*?</form>\n</div>', re.S)


def shared_markup(index, guide):
    """The guide with the board's own bar and contact dialog in it, their
    addresses written from one folder down."""
    bar = BAR.search(index)[0]
    bar = bar.replace("assets/", "../assets/").replace('href="#', 'href="../#')
    bar = bar.replace('href="api/"', 'href="./" aria-current="true"')
    dialog = DIALOG.search(index)[0]
    guide = BAR.sub(lambda _: bar, guide)
    return DIALOG.sub(lambda _: dialog, guide)


def stamp_guide(index, modules):
    path = C.p("docs", "api", "index.html")
    with open(path, encoding="utf-8") as fh:
        guide = shared_markup(index, fh.read())
    fetched = {n: digest(n) for n in
               ["districts.json"] + lang_assets() + lang_assets("i18n/api")}
    guide, changed = stamp_references(
        guide, {"styles.css": digest("styles.css"), "guide.js": modules})
    block = assets_block(fetched, "../")
    guide = ASSETS_BLOCK.sub(lambda _: block, guide)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(guide)
    print(f"  stamped the API guide: {changed + len(fetched)} references")


def main():
    # First, because it rewrites districts.json, whose own hash is taken below.
    stamp_districts()

    html_path = C.p("docs", "index.html")
    with open(html_path, encoding="utf-8") as fh:
        html = fh.read()

    modules = stamp_modules()
    versions = {name: digest(name) for name in ASSETS + lang_assets()}
    versions["app.js"] = modules
    missing = [n for n, v in versions.items() if v is None]
    if missing:
        print(f"  missing, not stamped: {', '.join(missing)}")

    versions = {n: v for n, v in versions.items() if v}
    html, changed = stamp_references(html, versions)
    # app.js fetches the index itself, so hand it the versioned URL rather than
    # letting it request an unversioned copy the preload never warmed.
    block = assets_block(versions)
    html = ASSETS_BLOCK.sub(lambda _: block, html)

    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"  stamped {changed} references: " +
          ", ".join(f"{n}={v}" for n, v in versions.items()))
    stamp_guide(html, modules)


if __name__ == "__main__":
    main()
