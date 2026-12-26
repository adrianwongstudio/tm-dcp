"""Browser tests: the built site, in a real Chromium, against the committed data.

Serves docs/ on a free local port and drives it with Playwright. These check
what only a browser can: that the page draws, that the Content-Security-Policy
blocks nothing the page needs, and that the dialog, language and live-region
behaviour work. Run with:  uv run tests/browser_test.py

First time on a machine: uv run playwright install chromium
"""
import io, os, re, sys, time, math, json, glob, threading, functools, http.server
from openpyxl import load_workbook
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")
GOALS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "goals")
FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def serve():
    """docs/ on a free port, quietly. Returns (server, base url)."""
    class Quiet(http.server.SimpleHTTPRequestHandler):
        # HTTP/1.1 for keep-alive. The board asks for fifteen ES modules at
        # once, and on 1.0 each is its own connection: the server resets some
        # of them under the burst, so live.js never runs, live.json is never
        # fetched and the club table never draws. That failed about one run in
        # three here, as a thirty-second wait for .clubrow with no other sign.
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

    handler = functools.partial(Quiet, directory=DOCS)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


def open_page(browser, url, problems, forecast=None, **opts):
    """A page with third parties blocked, collecting anything that goes wrong.
    forecast: None for the committed forecast.json, "off" for none, or the
    document the page is to be served instead."""
    page = browser.new_page(**opts)
    if forecast:
        body = json.dumps(forecast) if forecast != "off" else ""
        page.route("**/forecast.json*", lambda r: r.fulfill(
            status=404 if forecast == "off" else 200, content_type="application/json", body=body))
    page.route("**/cloudflareinsights.com/**", lambda r: r.abort())
    page.route("**/static.cloudflareinsights.com/**", lambda r: r.abort())
    page.route("**/basemaps.cartocdn.com/**", lambda r: r.abort())
    page.on("pageerror", lambda e: problems.append(f"pageerror: {e}"))
    page.on("console", lambda m: m.type == "error" and "ERR_FAILED" not in m.text
            and problems.append(f"console: {m.text}"))
    page.goto(url)
    # attached, not the default visible: clubs now draw inside a division's
    # own <details>, closed by default, so "the board has drawn" and "a club
    # row is on screen" are no longer the same thing. Tests that need one
    # open check for that themselves.
    page.wait_for_selector(".clubrow", state="attached")
    return page


def serve_saved(name, route):
    route.fulfill(path=os.path.join(GOALS, name))


def open_goals(browser, base, distyears="distyears.json", forecast=None, **opts):
    """District 21 as it stood on 21 December 2026, its goals card drawn.

    These figures move with every refresh and the years roll every July, so a
    test of exact numbers reads saved files. Otherwise it would fail on good
    data, and the refresh would not publish."""
    context = browser.new_context(**opts)
    for name, saved in (("live.json", "live.json"), ("data.json", "data.json"),
                        ("distyears.json", distyears)):
        context.route(f"**/d/21/{name}*", functools.partial(serve_saved, saved))
    page = open_page(context, f"{base}/?d=21&lang=en", [], forecast=forecast)
    page.locator("#distGoals").wait_for(state="visible")
    return page


def test_loads_clean(browser, base):
    problems = []
    page = open_page(browser, f"{base}/?d=21", problems)
    check("district 21 draws its clubs", page.locator(".clubrow").count() > 100, True)
    check("no page errors or CSP violations", problems, [])
    check("the wordmark names the district",
          "21" in page.locator("#districtPick").evaluate("e => e.options[e.selectedIndex].text"), True)
    page.close()


def test_live_region(browser, base):
    page = open_page(browser, f"{base}/?d=21&lang=en", [])
    status = page.locator("#srStatus")
    check("silent on load", status.inner_text(), "")
    # #q was the standalone "Every Club, Year by Year" table's own search box;
    # the table merge renamed it to #lq when that table folded into this one.
    page.locator("#lq").fill("a")
    page.locator("#srStatus:has-text('clubs shown')").wait_for()
    check("a search announces a count", status.inner_text().endswith("clubs shown"), True)
    page.locator("#lq").fill("zzzzzzzz")
    page.locator("#srStatus:has-text('No clubs match.')").wait_for()
    check("an empty result is announced", status.inner_text(), "No clubs match.")
    page.close()


def test_contact_dialog(browser, base):
    page = open_page(browser, f"{base}/?d=21", [])
    page.locator("#contactbtn").focus()
    page.keyboard.press("Enter")
    # Past the last control focus may rest on <body> (the browser's own UI) but
    # must never land on anything in the page behind the dialog.
    behind = []
    for _ in range(14):
        behind.append(page.evaluate("""(() => {
            const a = document.activeElement;
            return a !== document.body && !document.getElementById('contactModal').contains(a);
        })()"""))
        page.keyboard.press("Tab")
    check("Tab never reaches the page behind the dialog", any(behind), False)
    page.keyboard.press("Escape")
    check("Escape closes it", page.locator("#contactModal").is_hidden(), True)
    check("focus returns to the button", page.evaluate("document.activeElement.id"), "contactbtn")
    check("the club drawer is still inert", page.evaluate("document.getElementById('detail').inert"), True)
    check("the page is usable again", page.evaluate("document.querySelector('main').inert"), False)
    page.close()


def test_club_drawer(browser, base):
    page = open_page(browser, f"{base}/?d=21", [])
    drawer = page.locator("#detail")
    check("the drawer starts closed and inert", page.evaluate("document.getElementById('detail').inert"), True)
    page.locator("#grid .divsum").first.click()
    row = page.locator(".clubrow:visible").first
    row.focus()
    page.keyboard.press("Enter")
    page.wait_for_selector("#detail.open")
    check("opening moves focus to the close button", page.evaluate("document.activeElement.id"), "dclose")
    check("the drawer is named by the club", len(page.locator("#dname").inner_text()) > 0, True)
    page.keyboard.press("Escape")
    check("Escape closes it", page.evaluate("document.getElementById('detail').classList.contains('open')"), False)
    check("it is inert again", page.evaluate("document.getElementById('detail').inert"), True)
    check("focus returns to the club that opened it", page.evaluate("document.activeElement.classList.contains('clubrow')"), True)
    page.close()


def test_explanations_run_full_width(browser, base):
    page = open_page(browser, f"{base}/?d=21", [])
    narrow = page.evaluate("""() => {
        document.querySelectorAll('.howto').forEach(d => { d.open = true; });
        return [...document.querySelectorAll('.sechead .howtobody')]
            .filter(b => b.offsetWidth && b.offsetWidth < b.closest('.sechead').clientWidth - 1)
            .map(b => b.closest('section').id);
    }""")
    check("every open explanation runs the width of its section", narrow, [])
    split = page.evaluate("""() => [...document.querySelectorAll('.howtobody')]
        .filter(b => getComputedStyle(b).columnWidth !== 'auto' || getComputedStyle(b).columnCount !== 'auto').length""")
    check("no explanation is split into columns", split, 0)
    page.close()


def test_year_scrub(browser, base):
    page = open_page(browser, f"{base}/?d=21", [])
    open_year = page.locator(".clubrow").count()
    check("the open year's totals are shown once, above, not again under the grid",
          (page.locator("#lvTally .tallyitem").count(), page.locator("#tally .tallyitem").count()), (5, 0))
    page.locator("#scrub button", has_text="2023-2024").click()
    check("the chosen year is marked pressed",
          page.locator("#scrub button[aria-pressed=true]").inner_text(), "2023-2024")
    wait_until(lambda: page.locator(".clubrow").count() != open_year)
    closed_year = page.locator(".clubrow").count()
    check("a finished year draws its own roster", 0 < closed_year < open_year, True)
    check("and its own totals, which appear nowhere else", page.locator("#tally .tallyl").all_inner_texts(),
          ["Distinguished or better", "Stalled at 3\u20134", "Under 3 goals", "Perfect 10"])
    page.close()


def test_area_visits(browser, base):
    page = open_page(browser, f"{base}/?d=21", [])
    area = page.locator(".divblock[data-dv=A] .areagrp").first
    check("every club in an area carries both visit rounds",
          area.locator(".cv i").count(), 2 * area.locator(".clubrow").count())
    check("the area goals sit under the clubs",
          area.evaluate("a => a.lastElementChild.classList.contains('goalstrip')"), True)
    page.close()


def test_sort(browser, base):
    page = open_page(browser, f"{base}/?d=21", [])
    score = page.locator("#lvth th[data-k=met]")
    check("the table starts sorted by score, high to low", score.get_attribute("aria-sort"), "descending")
    score.click()
    check("clicking the header reverses it", page.locator("#lvth th[data-k=met]").get_attribute("aria-sort"), "ascending")
    page.locator("#lvth th[data-k=name]").click()
    check("sorting by name moves the marker",
          [page.locator("#lvth th[aria-sort]").count(),
           page.locator("#lvth th[data-k=name]").get_attribute("aria-sort")], [1, "ascending"])
    sort = page.locator("#lvth th[data-k=div] button")
    check("a sortable heading is a button", sort.count(), 1)
    sort.focus()
    page.keyboard.press("Enter")
    check("Enter sorts by that column",
          page.locator("#lvth th[data-k=div]").get_attribute("aria-sort"), "ascending")
    check("focus stays on the heading after the redraw",
          page.evaluate("document.activeElement.closest('th') && document.activeElement.closest('th').dataset.k"), "div")
    page.keyboard.press("Space")
    check("Space sorts it the other way",
          page.locator("#lvth th[data-k=div]").get_attribute("aria-sort"), "descending")
    page.close()


def test_map(browser, base):
    page = open_page(browser, f"{base}/?d=21", [])
    page.wait_for_selector(".leaflet-marker-icon")
    check("the map draws pins or clusters",
          page.locator(".leaflet-marker-icon").count() > 0, True)
    check("the line under it says how many clubs have no address",
          "published an address" in page.locator("main").inner_text(), True)
    div = page.locator("#mpDiv button", has_text="Division A")
    div.click()
    check("a division filter is marked pressed", div.get_attribute("aria-pressed"), "true")
    check("the map still has pins after filtering",
          page.locator(".leaflet-marker-icon").count() > 0, True)
    page.close()


def wait_until(predicate, timeout=15.0):
    """Poll from here rather than in the page.

    The board's Content-Security-Policy has no 'unsafe-eval', and Playwright's
    wait_for_function evaluates its predicate as a string — which the policy
    blocks the moment the condition is not already true on the first look. It
    therefore passes or fails on timing. Locator counts run through the
    selector engine and need no eval.
    """
    end = time.time() + timeout
    while time.time() < end:
        if predicate():
            return True
        time.sleep(0.1)
    return False


def map_count(page):
    """How many clubs the section says it is showing.

    Counting `.leaflet-marker-icon` would count clusters as clubs, and a
    filter changes how the survivors cluster, so the chip is the only honest
    count on the page.
    """
    return int(re.match(r"\d+", page.locator("#mpChip").inner_text()).group())


def tile_zoom(page):
    """The zoom level currently rendered, read from a loaded tile's own URL.

    Nothing exposes Leaflet's map object to a test — S is module-scoped on
    purpose, the same as everywhere else on this page — so the zoom level
    is read the way a tile server would see it. Returns None mid-transition,
    while tiles from two zoom levels are both still on screen.
    """
    zs = page.evaluate(r"""() => [...new Set([...document.querySelectorAll('.leaflet-tile')]
        .map(t => { const m = t.src.match(/\/(\d+)\/\d+\/\d+/); return m ? +m[1] : null; })
        .filter(z => z !== null))]""")
    return zs[0] if len(zs) == 1 else None


def settled_tile_zoom(page, timeout=8.0):
    """tile_zoom(), but waited until it stops changing.

    flyToBounds eases continuously through several zoom levels on the way to
    the one it lands on, and tile_zoom can catch a single stray level mid
    flight as readily as the final one — this only accepts a reading once it
    holds for long enough that it has to be the settled view, not a frame of
    the animation passing through.
    """
    end = time.time() + timeout
    last, stable_since = None, None
    while time.time() < end:
        z = tile_zoom(page)
        if z is not None and z == last:
            if stable_since is None:
                stable_since = time.time()
            elif time.time() - stable_since >= 0.4:
                return z
        else:
            stable_since = None
        last = z
        time.sleep(0.1)
    return last


def club_lat(did, no):
    """A club's own published latitude, read from the committed geo.json
    rather than assumed, so the test still works after the monthly refresh."""
    with open(os.path.join(DOCS, "d", did, "geo.json"), encoding="utf-8") as fh:
        clubs = (json.load(fh) or {}).get("clubs") or []
    return next(c["lat"] for c in clubs if c["n"] == no)


def view_width_km(lat_deg, zoom, pixels):
    """Ground distance a run of pixels covers in Web Mercator, at this
    latitude and zoom — the same projection Leaflet and the tile server use."""
    meters_per_pixel = 156543.03392 * math.cos(math.radians(lat_deg)) / (2 ** zoom)
    return pixels * meters_per_pixel / 1000


def test_map_filters(browser, base):
    page = open_page(browser, f"{base}/?d=21", [])
    page.wait_for_selector(".leaflet-marker-icon")
    total = map_count(page)

    page.locator("#mpRestrict button", has_text="Restricted").click()
    restricted = map_count(page)
    check("restricting narrows the map", 0 < restricted < total, True)
    check("the chip reports itself pressed",
          page.locator("#mpRestrict button[aria-pressed=true]").inner_text(), "Restricted")

    page.locator("#mpRestrict button", has_text="Open to anyone").click()
    opened = map_count(page)
    check("only one membership chip is pressed at a time",
          page.locator("#mpRestrict button[aria-pressed=true]").count(), 1)
    # The two halves are the whole district: a club either restricts who may
    # join or it does not, so anything else means one of them is dropping clubs.
    check("open and restricted partition the district", restricted + opened, total)

    page.locator("#mpOnline button").click()
    check("online stacks with membership rather than replacing it",
          page.locator("#mpRestrict button[aria-pressed=true]").inner_text(), "Open to anyone")
    check("and narrows it further", map_count(page) <= opened, True)
    narrowed = map_count(page)

    page.select_option("#mpDay", "thu")
    check("picking a day narrows the map", map_count(page) < narrowed, True)
    page.select_option("#mpDay", "")
    check("any day puts the clubs back", map_count(page), narrowed)
    page.select_option("#mpTime", "evening")
    check("picking a time narrows the map", map_count(page) < narrowed, True)
    page.close()


def district_without_restriction_data():
    """A district whose geo.json still predates the restriction flag.

    Naming one would rot: the monthly pass replaces every district's geo.json,
    so whichever is stale today has the flag tomorrow. This asks the data
    instead, and when none is left the case has stopped being reachable.
    """
    for path in sorted(glob.glob(os.path.join(DOCS, "d", "*", "geo.json"))):
        with open(path, encoding="utf-8") as fh:
            clubs = (json.load(fh) or {}).get("clubs") or []
        if clubs and not any(c.get("r") for c in clubs):
            return os.path.basename(os.path.dirname(path))
    return None


def test_map_filters_without_restriction_data(browser, base):
    """A district whose geo.json predates the flag has it on no club at all."""
    did = district_without_restriction_data()
    if did is None:
        print("  skip  every district now carries restriction data")
        return
    problems = []
    page = open_page(browser, f"{base}/?d={did}", problems)
    page.wait_for_selector(".leaflet-marker-icon")
    page.locator("#mpRestrict button", has_text="Restricted").click()
    check("no restriction data means no restricted clubs", map_count(page), 0)
    page.locator("#mpRestrict button", has_text="Open to anyone").click()
    check("and every club counts as open", map_count(page) > 0, True)
    check("nothing threw", problems, [])
    page.close()


def test_map_list(browser, base):
    page = open_page(browser, f"{base}/?d=21", [])
    page.wait_for_selector("#mpListRows .maprow")
    names = page.locator("#mpListRows .maprow .maprow-name").all_inner_texts()
    check("the list is alphabetical", names, sorted(names, key=str.casefold))
    # text_content, not inner_text: the heading is uppercased in CSS and
    # inner_text would be asserting the stylesheet rather than the count.
    check("the count matches the rows",
          page.locator("#mpListCount").text_content(), f"{len(names)} clubs in view")
    # Clubs with no pin close the panel in their own group, outside the count.
    page.locator("#mpDiv button", has_text="Division G").click()
    nomap = page.locator("#mpNoMapRows .maprow .maprow-name").all_inner_texts()
    check("an online-only club is listed without a pin",
          "Engaging Humour Toastmasters Club" in nomap, True)
    page.locator("#mpDiv button", has_text="All divisions").click()
    page.locator("#mpOnline").click()
    check("and stays listed under Meets online",
          page.locator("#mpNoMapRows .maprow").count() > 0, True)
    page.locator("#mpOnline").click()
    # A club inside a collapsed cluster is still in view, so the list is
    # longer than the pins drawn individually.
    check("clustered clubs are listed too",
          len(names) > page.locator("#mpCanvas .mappin").count(), True)

    # Opening a club comes before the zoom, because zooming can empty the list
    # and there would be no row left to click.
    row = page.locator("#mpListRows .maprow").first
    club_no = row.get_attribute("data-club")
    club_name = row.locator(".maprow-name").inner_text()
    row.click()

    # A row is a name on a list; clicking it should feel the same as clicking
    # the pin itself — the map's own popup, not a jump straight to the full
    # drawer, which stays one more deliberate click away. The one case it
    # cannot show the club on its own: it still shares a cluster with a
    # neighbour even at the fly's own 6km, two real clubs too close together
    # for any view that wide to tell their pins apart. A short list by name
    # stands in for the pin then, naming this one among the rest.
    page.wait_for_selector(".leaflet-popup")
    popup_name = page.locator(".mappop-name").inner_text()
    if popup_name == club_name:
        check("a row opens that club's popup on the map", popup_name, club_name)
        open_btn = page.locator(".mappop-open[data-club]")
    else:
        check("a club still sharing a cluster is named in a short list instead",
              page.locator(f'.mappop-open[data-club="{club_no}"]').count(), 1)
        open_btn = page.locator(f'.mappop-open[data-club="{club_no}"]')
    check("the full drawer does not open on its own",
          page.evaluate("document.getElementById('detail').classList.contains('open')"), False)

    # fitBounds never shows less than the box it was given, only more if the
    # canvas isn't square — so the narrower of the two sides is the one to
    # check; the wider one is free to show further than the 6km minimum.
    canvas = page.locator("#mpCanvas").bounding_box()
    km = view_width_km(club_lat("21", club_no), settled_tile_zoom(page),
                        min(canvas["width"], canvas["height"]))
    check("opening a club zooms to show at least 6km around it", km >= 5.9, True)
    # Showing "at least 6km" is also true of the world view the map starts
    # on — nothing moving would pass the check above just as well. 40km rules
    # that out without pinning the exact figure discrete zoom levels land on.
    check("and actually zoomed in, not left at the starting view", km <= 40, True)

    open_btn.click()
    page.wait_for_selector("#detail.open")
    check("the popup's own button still opens the full drawer",
          len(page.locator("#dname").inner_text()) > 0, True)
    page.keyboard.press("Escape")

    # One zoom step is not guaranteed to move any club out of view, so this
    # zooms until the list changes rather than assuming a fixed number of
    # steps. How far it has to go depends on where the district sits.
    before = len(names)
    rows = lambda: page.locator("#mpListRows .maprow").count()
    for _ in range(6):
        page.locator(".leaflet-control-zoom-in").click()
        if wait_until(lambda: rows() != before, timeout=2.0):
            break
    check("zooming in drops the clubs that left the view", rows() < before, True)
    page.close()


def test_map_list_edges(browser, base):
    page = open_page(browser, f"{base}/?d=21", [])
    page.wait_for_selector("#mpListRows .maprow")

    page.locator("#mpq").fill("zzzznotaclub")
    page.wait_for_selector("#mpList .mapempty")
    check("nothing matching says so rather than going blank",
          page.locator("#mpList .mapempty").is_visible(), True)
    check("and the count agrees", page.locator("#mpListCount").text_content(),
          "0 clubs in view")
    check("no stale rows are left behind", page.locator("#mpListRows .maprow").count(), 0)

    # A dissolved district has no geo.json, so the whole section stands down.
    page.goto(f"{base}/?d=01")
    page.wait_for_selector("#gonedistrict:not([hidden])")
    check("a district with no map leaves no list behind",
          page.locator("#mpList").is_visible(), False)

    page.goto(f"{base}/?d=61")
    page.wait_for_selector("#mpListRows .maprow")
    other = page.locator("#mpListRows .maprow .maprow-name").all_inner_texts()
    check("another district brings its own clubs", other[:5] == [], False)
    page.goto(f"{base}/?d=21")
    page.wait_for_selector("#mpListRows .maprow")
    d21 = page.locator("#mpListRows .maprow .maprow-name").all_inner_texts()
    check("and they are not the district we came from", other[:5] == d21[:5], False)
    page.close()


def test_map_stands_down_completely(browser, base):
    """standDownMap hides by setting the hidden attribute, which an author
    display rule silently beats. A map that cannot draw would otherwise leave
    an empty 620px column and two dead filter groups beside the fallback."""
    page = open_page(browser, f"{base}/?d=21", [])
    page.wait_for_selector("#mpListRows .maprow")
    shown = page.evaluate("""(() => {
      const stuck = [];
      for (const id of ['mpCanvas', 'mpq', 'mpList', 'mpRestrict', 'mpOnline']) {
        const el = document.getElementById(id);
        el.hidden = true;
        if (getComputedStyle(el).display !== 'none') stuck.push(id);
        el.hidden = false;
      }
      return stuck;
    })()""")
    check("everything the map stands down actually hides", shown, [])
    page.close()


def test_map_layering(browser, base):
    """Leaflet dresses and stacks its own furniture, and both fights are ours.

    Its stylesheet paints the popup white in a rule no more specific than the
    board's, so load order decides whether a dark board gets a white popup with
    white text in it. Its panes sit at 400 and its controls at 1000, which clear
    the club drawer at 40 unless the map is a stacking context of its own.
    """
    # In light mode the board's card is white and so is Leaflet's popup, so the
    # two are indistinguishable and the bug hides. Dark is where it shows.
    page = open_page(browser, f"{base}/?d=21", [], color_scheme="dark")
    page.wait_for_selector(".leaflet-marker-icon")
    card = page.evaluate("getComputedStyle(document.querySelector('.router')).backgroundColor")
    check("the popup wears the board's card, not Leaflet's white",
          page.evaluate("""(() => {
            const probe = document.createElement('div');
            probe.className = 'leaflet-popup-content-wrapper';
            document.body.appendChild(probe);
            const bg = getComputedStyle(probe).backgroundColor;
            probe.remove();
            return bg;
          })()"""), card)
    # Hit-testing cannot see this one: Leaflet's tile pane takes no pointer
    # events, so it paints over the drawer while elementFromPoint still reports
    # the drawer underneath. What has to hold is the stacking itself — the map
    # is a context of its own, sitting below the drawer as a single layer.
    check("the map is one stacking context, under the drawer rather than through it",
          page.evaluate("""(() => {
            const mz = getComputedStyle(document.querySelector('.mapwrap')).zIndex;
            const dz = getComputedStyle(document.getElementById('detail')).zIndex;
            return mz !== 'auto' && parseInt(mz, 10) < parseInt(dz, 10);
          })()"""), True)
    page.close()


def test_menu(browser, base):
    page = open_page(browser, f"{base}/?d=21", [], viewport={"width": 1400, "height": 800})
    btn, nav = page.locator("#menubtn"), page.locator("#mastnav")
    check("the links start folded away", nav.is_visible(), False)
    check("the utilities stay in the bar",
          [page.locator(s).is_visible() for s in ("#contactbtn", ".distpick", ".langpick", "#themetoggle")], [True] * 4)
    btn.click()
    check("the menu opens", [nav.is_visible(), btn.get_attribute("aria-expanded")], [True, "true"])
    check("it holds the sections and the API guide", nav.locator("a").evaluate_all("as => as.map(a => a.getAttribute('href'))"),
          ["#inyear", "#signals", "#board", "#clubtable", "#map", "api/"])
    page.locator("h1").click()
    check("a click elsewhere folds it", nav.is_visible(), False)
    btn.click()
    page.keyboard.press("Escape")
    check("Escape folds it and returns focus",
          [nav.is_visible(), page.evaluate("document.activeElement.id")], [False, "menubtn"])
    btn.click()
    nav.locator("a", has_text="Map").click()
    check("choosing a section goes to it and folds the menu",
          [page.evaluate("location.hash"), nav.is_visible()], ["#map", False])
    page.close()


def test_bar_is_one_row_in_every_language(browser, base):
    for lang in ("en", "ar", "de", "es", "fr", "zh-Hans", "zh-Hant"):
        page = open_page(browser, f"{base}/?d=21&lang={lang}", [], viewport={"width": 1341, "height": 800})
        page.locator("#menubtn").click()
        wraps, spills = [], []
        for width in (761, 1100, 1440):
            page.set_viewport_size({"width": width, "height": 800})
            middles = page.eval_on_selector_all(
                ".brandmark,.menubtn,.contactbtn,.distpick,.langpick,.themetoggle",
                "els => els.map(e => { const r = e.getBoundingClientRect(); return r.y + r.height / 2 })")
            if max(middles) - min(middles) > 20:
                wraps.append(width)
            box = page.locator("#mastnav").bounding_box()
            if box["x"] < 0 or box["x"] + box["width"] > width:
                spills.append(width)
        check(f"{lang}: the bar keeps one row and the menu stays on screen", [wraps, spills], [[], []])
        page.close()


def test_phone_bar_is_one_row(browser, base):
    for lang in ("en", "ar"):
        page = open_page(browser, f"{base}/?d=21&lang={lang}", [], viewport={"width": 375, "height": 800})
        middles = page.eval_on_selector_all(
            ".brandmark,.distpick,.langpick,.themetoggle,.menubtn",
            "els => els.map(e => { const r = e.getBoundingClientRect(); return Math.round(r.y + r.height / 2) })")
        check(f"{lang}: the phone bar keeps one row", len(set(middles)), 1)
        page.close()


def test_phone_menu(browser, base):
    page = open_page(browser, f"{base}/?d=21", [], viewport={"width": 390, "height": 800})
    btn = page.locator("#menubtn")
    check("the menu button shows on a phone", btn.is_visible(), True)
    check("the links start folded away", page.locator("#mastnav").is_visible(), False)
    check("the district pill stays on the bar, not folded into the menu",
          page.locator(".distpick").is_visible(), True)
    check("theme toggle stays beside the button", page.locator("#themetoggle").is_visible(), True)
    btn.click()
    check("the button reports it is open", btn.get_attribute("aria-expanded"), "true")
    check("the links show", page.locator("#mastnav a").first.is_visible(), True)
    page.keyboard.press("Escape")
    check("Escape folds it and returns focus", [page.locator("#mastnav").is_visible(),
          page.evaluate("document.activeElement.id")], [False, "menubtn"])
    btn.click()
    page.locator("#mastnav a", has_text="Club list").click()
    check("choosing a link folds the menu", page.locator("#mastnav").is_visible(), False)
    page.close()


def test_trend_percentages(browser, base):
    page = open_page(browser, f"{base}/?d=21&lang=en", [])
    column = page.locator(".stackcol").first
    total = int(page.locator(".stackn").first.inner_text().split()[0])
    shown = [t.split() for t in column.locator(".segn").all_inner_texts()]
    check("each band shows its count and its share",
          shown, [[n, f"{math.floor(int(n) / total * 100 + .5)}%"] for n, *_ in shown])
    check("all three bands are labelled", len(shown), 3)
    page.close()


def test_language(browser, base):
    page = open_page(browser, f"{base}/?d=21&lang=es", [])
    check("Spanish sets the document language", page.evaluate("document.documentElement.lang"), "es")
    check("the skip link is translated", page.locator(".skip").inner_text(), "Saltar al panel")
    page.close()


def test_at_risk(browser, base):
    with open(os.path.join(DOCS, "d", "21", "live.json")) as f:
        live = json.load(f)
    want = {c["n"]: str(c["md"]) for c in live["clubs"] if 0 < c["md"] < 12}
    page = open_page(browser, f"{base}/?d=21&lang=en", [])
    got = page.locator("#s8Table tbody tr").evaluate_all(
        "rows => Object.fromEntries(rows.map(r => [r.dataset.n, r.cells[3].textContent]))")
    check("At-Risk lists every club under 12 members now, with its count", got, want)
    check("the count matches the rows", page.locator("#s8Chip").inner_text(), f"{len(want)} clubs")
    october = page.locator("#s8Table tbody tr td:nth-child(6)").evaluate_all(
        "cells => cells.every(c => c.classList.contains('low') === (+c.textContent > 0 && +c.textContent < 12))")
    check("an October count under 12 is marked", october, True)
    page.set_viewport_size({"width": 1280, "height": 900})
    check("every At-Risk column fits a laptop", page.locator("#s8Table").evaluate(
        "t => t.parentElement.scrollWidth <= t.parentElement.clientWidth"), True)
    page.close()


def test_membership_rule(browser, base):
    with open(os.path.join(DOCS, "d", "21", "live.json")) as f:
        live = json.load(f)
    want = {c["n"]: f"meets the membership rule for {c['memlv']}" if c["memlv"]
            else "short of 20 members and of +3 net growth" for c in live["clubs"]}
    page = open_page(browser, f"{base}/?d=21&lang=en", [])
    got = page.locator("#lvtb .lvrow:has(.lvmem[title])").evaluate_all(
        "rows => rows.map(r => [r.dataset.n, r.querySelector('.lvmem').title.split(', ').pop()])")
    check("the club table says which level each club's members are enough for", dict(got), want)
    page.close()


def test_goals_on_rebuilt_data(browser, base):
    """The committed files, whatever this week's figures are."""
    with open(os.path.join(DOCS, "d", "21", "live.json")) as f:
        goals = json.load(f)["distgoals"]
    page = open_page(browser, f"{base}/?d=21&lang=en", [])
    want = [f"{goals[k]['now']:,}" for k in ("paid", "payments", "dist")] if goals else []
    check("the three goals show the figures in live.json",
          page.locator("#distGoals .dgnow").all_inner_texts(), want)
    page.close()


def test_district_goals(browser, base):
    page = open_goals(browser, base, forecast="off")
    card = page.locator("#distGoals")
    check("three district goals are drawn", card.locator(".dgrow").count(), 3)
    check("paid clubs lists its four targets", card.locator(".dgrow").first.locator(".dgkey").inner_text().split(),
          "Distinguished 175 Select 179 President's 182 Smedley 187".split())
    check("paid clubs shows its latest figure in the bar", card.locator(".dgnow").first.inner_text(), "158")
    check("the goal ticks spread over the last 45% of the bar",
          card.locator(".dgrow").first.locator(".dgmark").evaluate_all("ms=>ms.map(m=>m.style.insetInlineStart)"),
          ["55%", "70%", "81.25%", "100%"])
    check("each goal tick carries its number", card.locator(".dgrow").first.locator(".dglab").all_inner_texts(),
          ["175", "179", "182", "187"])
    check("the numbers all sit on one line above the bar",
          len(set(card.locator(".dgrow").first.locator(".dglab").evaluate_all(
              "ls=>ls.map(l=>Math.round(l.getBoundingClientRect().top))"))), 1)
    check("every goal has its own month table, under its bar",
          card.locator(".dgrow > .dgmonths").count(), 3)
    table = card.locator(".dgrow").first.locator(".dgmonths")
    check("the table runs July to June", table.locator("thead th[data-m]").evaluate_all("ts=>ts.map(t=>t.dataset.m)"),
          [f"2026-{m:02d}" for m in range(7, 13)] + [f"2027-{m:02d}" for m in range(1, 7)])
    check("each month is headed by its last day, the running month by its refresh",
          table.locator("thead th[data-m]").all_inner_texts(),
          ["JUL 31", "AUG 31", "SEP 30", "OCT 31", "NOV 30", "DEC 20",
           "JAN 31", "FEB 28", "MAR 31", "APR 30", "MAY 31", "JUN 30"])
    check("paid clubs shows each month's total, months to come blank",
          table.locator("tr.dgtotal td").all_inner_texts(),
          ["168", "169", "174", "154", "158", "158", "", "", "", "", "", ""])
    check("and each month's change, July against the base",
          table.locator("tr.dgchange td").all_inner_texts(),
          ["\u22125", "+1", "+5", "\u221220", "+4", "0", "", "", "", "", "", ""])
    check("payments count July from nothing, not the base",
          card.locator(".dgrow").nth(1).locator("tr.dgchange td").first.inner_text(), "+1,252")
    dist = card.locator(".dgrow").nth(2).locator(".dgmonths td").all_inner_texts()
    check("distinguished clubs leave a zero blank, total and change", "0" in dist, False)
    check("the open year's level waits for a prediction",
          card.locator("#dgReqs .dglevel").inner_text(), "Distinguished Status\nTBD")
    check("the five requirements sit in one row with the level", card.locator("#dgReqs .dgreq:not(.dglevel)").count(), 5)
    tops = card.locator("#dgReqs .dgreq:not(.dglevel)").evaluate_all("es=>es.map(e=>Math.round(e.getBoundingClientRect().top))")
    check("all on the same line", len(set(tops)), 1)
    check("each says whether it is complete", card.locator("#dgReqs .dgreq:not(.dglevel)").all_inner_texts(),
          ["District Success Plan (DSP)\nComplete", "District Officer Training\nComplete",
           "Marketing Plan\nComplete", "Communication Plan\nComplete",
           "Region Advisor Meetings\nNot published yet"])
    tabs = card.locator("#dgYears .yr")
    check("five finished years and the open one", tabs.all_inner_texts(),
          ["2021-2022", "2022-2023", "2023-2024", "2024-2025", "2025-2026", "2026-2027 \u00b7 now"])
    check("the open year is selected first", tabs.last.get_attribute("aria-pressed"), "true")
    check("no as-of line under the bars", card.locator(".dgasof").count(), 0)
    page.close()


FORECAST = {"py": "2026-2027", "asof_iso": "2026-12-31", "status": "ok", "p": [0.134, 0.09, 0.04, 0.02],
            "band": "unlikely", "weakest": "paid", "accuracy_pct": 85, "own_history": True,
            "accuracy_years": ["2023-2024", "2025-2026"],
            "goals": {"paid": {"proj": 158.0, "goal": 175, "p_met": 0.1, "band": "unlikely"},
                      "payments": {"proj": 6939.8, "goal": 6471, "p_met": 0.73, "band": "likely"},
                      "dist": {"proj": 75.1, "goal": 78, "p_met": 0.35, "band": "toss_up"}}}


def test_district_forecast(browser, base):
    def level(forecast):
        page = open_goals(browser, base, forecast=forecast)
        return page, page.locator("#dgReqs .dglevel").inner_text()

    page, text = level(FORECAST)
    check("the open year shows a band and its chance, not a level",
          text, "Distinguished Status\nUnlikely \u00b7\u00a013%")
    check("each goal shows its own chance without opening anything",
          page.locator("#dgRows .dgchance").all_inner_texts(),
          [f"Chance of meeting the Distinguished goal: {n}%" for n in (10, 73, 35)])
    line = page.locator("#dgFc").inner_text()
    check("one line names the weakest link", line,
          "Weakest link: paid clubs, 158 projected by June 30 against 175 for Distinguished.")
    check("and is at most twenty words", len(line.split()) <= 20, True)
    check("the working is closed until asked for", page.locator("#dgHow").get_attribute("open"), None)
    check("its heading says what it explains", page.locator("#dgHow summary").inner_text(), "How Distinguished prediction works")
    page.locator("#dgHow summary").click()
    check("it lists each goal's chance in words", page.locator("#dgHowBody tbody tr").evaluate_all(
        "rs=>rs.map(r=>r.innerText.split('\\t').join(' | '))"), [
        "Paid clubs | 158 | 175 | Unlikely (10\u201330%)",
        "Membership payments | 6,940 | 6,471 | Likely (70\u201390%)",
        "Distinguished clubs | 75 | 78 | Toss-up (30\u201370%)"])
    check("and the accuracy and the not-official line", page.locator("#dgHowBody p").all_inner_texts(), [
        "Forecasts made at the end of December were right 85% of the time in 2023-24 to 2025-26.",
        "A forecast from this site, not an official Toastmasters status. "
        "Based on the district's month-end reports and the two years before.",
        "Distinguished needs all three goals, so no goal is shown with a lower chance than the overall one."])
    page.locator("#dgYears .yr").first.click()
    check("nor any goal's chance", page.locator("#dgRows .dgchance").count(), 0)
    check("a finished year keeps its own level and shows no forecast",
          (page.locator("#dgReqs .dglevel").inner_text(), page.locator("#dgFc").is_hidden(),
           page.locator("#dgHow").is_hidden()), ("Distinguished Status\nNone", True, True))
    page.close()

    on_track = {**FORECAST, "band": "very_likely", "p": [0.95] * 4}
    on_track["goals"] = {k: {**g, "proj": g["goal"] + 1, "p_met": p}
                         for (k, g), p in zip(FORECAST["goals"].items(), (1.0, 0.995, 0.0))}
    page, text = level(on_track)
    check("every goal projected above its goal is on track",
          page.locator("#dgFc").inner_text(), "All three goals are on track for Distinguished.")
    check("no chance reads as certain or impossible",
          [t.split(": ")[1] for t in page.locator("#dgRows .dgchance").all_inner_texts()],
          [">99%", ">99%", "<1%"])
    page.close()

    page = open_goals(browser, base, forecast=FORECAST, viewport={"width": 375, "height": 812})
    page.locator("#dgHow summary").click()
    check("on a phone the working fits without scrolling sideways", page.locator(".dgfcwrap").evaluate(
        "w=>w.scrollWidth<=w.clientWidth"), True)
    page.close()

    page, text = level({**FORECAST, "own_history": False})
    page.locator("#dgHow summary").click()
    check("a district with no history of its own is forecast too, and says from what",
          (text, page.locator("#dgHowBody p").nth(1).inner_text()),
          ("Distinguished Status\nUnlikely \u00b7\u00a013% (estimate)",
           "A forecast from this site, not an official Toastmasters status. Based on the district's "
           "month-end reports, its clubs' past results and its region's last two years."))
    page.close()
    page, text = level({"py": "2026-2027", "asof_iso": "2026-08-31", "status": "too_early"})
    check("before the first month end it stays TBD", text, "Distinguished Status\nTBD")
    check("and no goal has a chance yet", page.locator("#dgRows .dgchance").count(), 0)
    page.close()
    page, text = level({**FORECAST, "py": "2025-2026"})
    check("a forecast for last year is not shown", (text, page.locator("#dgFc").is_hidden()),
          ("Distinguished Status\nTBD", True))
    page.close()


def test_district_level(browser, base):
    # District 102's finished years, the ones with a Smedley district among them
    page = open_goals(browser, base, distyears="distyears-102.json")
    card = page.locator("#distGoals")
    card.locator('.yr[data-y="2024-2025"]').click()
    check("all three goals at the top tier make the district Smedley",
          card.locator("#dgReqs .dglevel").inner_text(), "Distinguished Status\nSmedley")
    page.close()


def test_district_past_years(browser, base):
    page = open_goals(browser, base)
    card = page.locator("#distGoals")
    card.locator('.yr[data-y="2023-2024"]').click()
    check("a finished year shows no as-at date", "June 30" in (card.locator("#dgAsOf").text_content() or ""), False)
    check("with that day's figure", card.locator(".dgnow").first.inner_text(), "96")
    check("and its three goal bars", card.locator(".dgrow").count(), 3)
    check("a year short of a goal reaches no level",
          card.locator("#dgReqs .dglevel").inner_text(), "Distinguished Status\nNone")
    table = card.locator(".dgrow").first.locator(".dgmonths")
    check("with its own July to June table",
          table.locator("thead th[data-m]").all_inner_texts(),
          ["JUL 31", "AUG 31", "SEP 30", "OCT 31", "NOV 30", "DEC 31",
           "JAN 31", "FEB 29", "MAR 31", "APR 30", "MAY 31", "JUN 30"])
    check("each month's total", table.locator("tr.dgtotal td").all_inner_texts(),
          ["101", "102", "105", "93", "95", "95", "97", "100", "103", "89", "93", "96"])
    check("and change, July against the base",
          table.locator("tr.dgchange td").all_inner_texts(),
          ["\u22126", "+1", "+3", "\u221212", "+2", "0", "+2", "+3", "+3", "\u221214", "+4", "+3"])
    card.locator('.yr[data-y="2022-2023"]').click()
    check("a month the dashboard never held is blank, and so is the change after it",
          [table.locator(f"tr.{r} td").all_inner_texts()[:2] for r in ("dgtotal", "dgchange")],
          [["", "110"], ["", ""]])
    check("plans not published then say so", card.locator("#dgReqs .dgreq:not(.dglevel)").all_inner_texts(),
          ["District Success Plan (DSP)\nComplete", "District Officer Training\nComplete",
           "Marketing Plan\nNot tracked", "Communication Plan\nNot tracked",
           "Region Advisor Meetings\nNot tracked"])
    card.locator('.yr[data-y="2025-2026"]').click()
    check("2025-26 has all five", card.locator("#dgReqs .dgreq.met:not(.dglevel)").count(), 5)
    card.locator("#dgYears .yr").last.click()
    check("back to the open year and its tables", card.locator(".dgmonths").count(), 3)
    check("which carries no June 30 line", card.locator("#dgAsOf").is_visible(), False)
    page.close()


def test_district_paths(browser, base):
    problems = []
    page = open_page(browser, f"{base}/?d=999", problems)
    check("an unknown district falls back to a real one", page.evaluate("new URL(location).searchParams.get('d')") != "999", True)
    page.close()

    page = browser.new_page()
    page.route("**/cloudflareinsights.com/**", lambda r: r.abort())
    page.route("**/static.cloudflareinsights.com/**", lambda r: r.abort())
    page.goto(f"{base}/?d=01")
    page.wait_for_selector("#gonedistrict:not([hidden])")
    check("a dissolved district says so, not 'failed to load'",
          "could not load" in page.locator("main").inner_text().lower(), False)
    page.close()


def history_error(browser, base, answer, wait=None):
    """The page's message when data.json is answered by `answer`, or None."""
    page = browser.new_page()
    for pat in ("**/cloudflareinsights.com/**", "**/static.cloudflareinsights.com/**",
                "**/basemaps.cartocdn.com/**"):
        page.route(pat, lambda r: r.abort())
    page.route("**/d/21/data.json*", answer)
    if wait:
        page.clock.install()
    page.goto(f"{base}/?d=21")
    page.wait_for_selector("#lvTally .tallyitem", state="attached")
    if wait:
        page.clock.fast_forward(wait)
    msg = page.locator("main p[role=alert]", has_text="data.json")
    try:
        msg.wait_for(state="attached", timeout=5000)
        text = msg.inner_text()
    except Exception:
        text = None
    page.close()
    return text


def test_history_fails_loudly(browser, base):
    text = history_error(browser, base,
        lambda r: r.fulfill(status=404, content_type="text/html", body="<html>Not found</html>"))
    check("a missing data.json says it was a 404", text, "Could not load data.json. 404")
    text = history_error(browser, base, lambda r: None, wait=31_000)
    check("a data.json that never answers gives up and says so",
          text is not None and "timed out" in text, True)


def stalled(browser, base, pattern, path="/?d=21"):
    """A page whose request matching `pattern` never answers, 31 seconds on."""
    page = browser.new_page()
    for pat in ("**/cloudflareinsights.com/**", "**/static.cloudflareinsights.com/**",
                "**/basemaps.cartocdn.com/**"):
        page.route(pat, lambda r: r.abort())
    seen, page.failed, pending = [], [], set()
    page.route(pattern, lambda r: seen.append(r))
    page.on("request", lambda r: pending.add(r))
    page.on("requestfinished", lambda r: pending.discard(r))
    page.on("requestfailed", lambda r: (pending.discard(r), page.failed.append(r.url)))
    page.clock.install()
    page.goto(base + path)
    # Jump only once every other request has landed: the jump expires every
    # timeout at once, and on a slow runner it would cut off a file that was
    # still arriving, which thirty real seconds never would.
    while not seen or pending - {r.request for r in seen}:
        page.wait_for_timeout(50)
    page.clock.fast_forward(31_000)
    return page


def appears(page, selector):
    """Whether `selector` is in the page within ten seconds."""
    try:
        page.wait_for_selector(selector, state="attached", timeout=10_000)
        return True
    except Exception:
        return False


def test_startup_stalls_give_up(browser, base):
    page = stalled(browser, base, "**/i18n/de.json*", "/?d=21&lang=de")
    check("a stalled catalogue falls back to English and draws",
          appears(page, ".clubrow"), True)
    page.close()
    page = stalled(browser, base, "**/districts.json*")
    check("a stalled district list says it could not load",
          appears(page, "main p[role=alert]:has-text('Could not load the district list')"), True)
    page.close()
    page = stalled(browser, base, "**/d/21/coaches.json*")
    check("a stalled side file still lets the board draw",
          appears(page, ".clubrow"), True)
    page.close()
    page = stalled(browser, base, "**/d/21/live.json*")
    check("a stalled live.json says the in-year view could not load",
          appears(page, "#inyear p[role=alert]:has-text('in-year view could not load')"), True)
    page.close()
    # the map starts hidden, so the only sign is the request being given up
    page = stalled(browser, base, "**/d/21/geo.json*")
    page.wait_for_timeout(1000)
    check("a stalled geo.json is given up",
          any("geo.json" in u for u in page.failed), True)
    check("and the map stays down", appears(page, "#map[hidden]"), True)
    page.close()


def test_away_chip_stall_gives_up(browser, base):
    """District 96 is dissolved; its clubs' chips lead to their years in 21."""
    page = browser.new_page()
    for pat in ("**/cloudflareinsights.com/**", "**/static.cloudflareinsights.com/**",
                "**/basemaps.cartocdn.com/**"):
        page.route(pat, lambda r: r.abort())
    seen, pending = [], set()
    page.route("**/d/21/*.json*", lambda r: seen.append(r))
    page.on("request", lambda r: pending.add(r))
    page.on("requestfinished", lambda r: pending.discard(r))
    page.on("requestfailed", lambda r: pending.discard(r))
    page.clock.install()
    page.goto(f"{base}/?d=96&c=01134527")
    page.wait_for_selector("#detail.open #dyears .dyr.away")
    page.locator("#dyears .dyr.away").first.click()
    while not seen or pending - {r.request for r in seen}:
        page.wait_for_timeout(50)
    page.clock.fast_forward(31_000)
    try:
        page.wait_for_url("**/?*d=21*", timeout=10_000)
        went = True
    except Exception:
        went = False
    check("a stalled away district sends the reader to it instead of waiting", went, True)
    page.close()


def district_doc(did, name):
    with open(os.path.join(DOCS, "d", did, name), encoding="utf-8") as f:
        return json.load(f)


def download(page, selector):
    """{sheet name: rows} of the workbook a button saves, or None if it saves nothing."""
    try:
        with page.expect_download(timeout=10000) as got:
            page.locator(selector).first.evaluate("button => button.click()")
    except PlaywrightTimeout:
        return None
    with open(got.value.path(), "rb") as f:
        book = load_workbook(io.BytesIO(f.read()))
    return {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in book}


def test_new_district_downloads(browser, base):
    """A district created this year has no finished years of its own."""
    did = next(d for d in sorted(os.listdir(os.path.join(DOCS, "d")))
               if not district_doc(d, "data.json")["years"])
    problems = []
    page = open_page(browser, f"{base}/?d={did}&lang=en", problems)
    for kind in ("Division", "Area"):
        book = download(page, f'.scopedl[data-kind="{kind}"]')
        check(f"new district {did}: the {kind} download has its club sheet", "Clubs" in (book or {}), True)
        rows = (book or {}).get("Five years", [])
        check(f"new district {did}: the {kind} download shows the years its clubs bring",
              any(isinstance(v, int) for r in rows[3:] for v in r[2:]), True)
    check(f"new district {did}: nothing went wrong", problems, [])
    page.close()


def test_scope_download_has_newcomers(browser, base):
    """A club on today's roster and in no finished year still belongs in the file."""
    live, hist = district_doc("21", "live.json"), district_doc("21", "data.json")
    new = next(c for c in live["clubs"] if c["d"] and c["a"])
    hist["clubs"] = [c for c in hist["clubs"] if c["n"] != new["n"]]
    page = browser.new_page()
    page.route("**/d/21/data.json*", lambda r: r.fulfill(json=hist))
    page.goto(f"{base}/?d=21&lang=en")
    page.wait_for_selector(".clubrow", state="attached")
    for kind, at in (("Division", f'[data-label="{new["d"]}"]'),
                     ("Area", f'[data-label="{new["a"]}"][data-div="{new["d"]}"]')):
        book = download(page, f'.scopedl[data-kind="{kind}"]{at}')
        want = sorted(int(c["n"]) for c in live["clubs"]
                      if c["d"] == new["d"] and (kind == "Division" or c["a"] == new["a"]))
        got = sorted(r[1] for r in (book or {}).get("Clubs", []) if isinstance(r[1], int))
        check(f"the {kind} download holds every club on today's roster", got, want)
    page.close()


def test_history_names_other_districts(browser, base):
    """The year-by-year workbook names the district each brought year came from."""
    did, club = next((d, c) for d in sorted(os.listdir(os.path.join(DOCS, "d")))
                     if district_doc(d, "data.json")["years"]
                     for c in district_doc(d, "data.json")["clubs"] if c.get("ay"))
    page = open_page(browser, f"{base}/?d={did}&lang=en", [])
    rows = (download(page, "#histXlsx") or {}).get("Year by year", [])
    col = next(r for r in rows if "Club No" in r).index("Years brought from another district")
    got = next(r[col] for r in rows if r[2] == int(club["n"]))
    want = "; ".join(f"{y[2:4]}\u2013{y[7:9]} District {club['ay'][y]['x']}" for y in sorted(club["ay"]))
    check(f"district {did}: brought years name their district", got, want)
    page.close()


def test_follow_up_tables_by_keyboard(browser, base):
    """Every row that opens a club can be reached and opened without a mouse."""
    page = open_page(browser, f"{base}/?d=21&lang=en", [])
    for table in ("duesTable", "oflTable", "planTable", "s8Table"):
        rows = page.locator(f"#{table} tbody tr")
        buttons = page.locator(f"#{table} tbody tr .rowbtn")
        check(f"#{table}: each row has one button", buttons.count(), rows.count())
        if not buttons.count():
            continue
        name = buttons.first.inner_text()
        buttons.first.focus()
        page.keyboard.press("Enter")
        check(f"#{table}: Enter opens that club", page.locator("#detail.open #dname").evaluate(
            "h => h.dataset.name"), name)
        page.keyboard.press("Escape")
        check(f"#{table}: focus returns to the row", page.evaluate(
            "document.activeElement.classList.contains('rowbtn')"), True)
    page.close()


def held(browser, base, pattern):
    """A District 21 page whose requests matching `pattern` wait to be let go."""
    page = browser.new_page()
    for pat in ("**/cloudflareinsights.com/**", "**/static.cloudflareinsights.com/**",
                "**/basemaps.cartocdn.com/**"):
        page.route(pat, lambda r: r.abort())
    page.waiting = []
    page.route(pattern, lambda r: page.waiting.append(r))
    page.goto(f"{base}/?d=21&lang=en")
    return page


def test_side_files_never_hold_the_page(browser, base):
    """The page draws without its side files, and takes each one in when it lands."""
    coach = next(iter(district_doc("21", "coaches.json")))
    for name, shown in (("coaches", f'.clubrow[data-n="{coach}"] .coach'),
                        ("standing", "#duesTable tbody"),
                        ("distyears", "#dgYears .yr:nth-child(2)"),
                        ("forecast", "#dgHowBody table")):
        page = held(browser, base, f"**/d/21/{name}.json*")
        check(f"the page draws while {name}.json is still coming",
              appears(page, ".clubrow") and appears(page, "#lvTally .tallyitem"), True)
        check(f"without what {name}.json holds", page.locator(shown).count(), 0)
        for route in page.waiting:
            route.continue_()
        check(f"{name}.json is drawn when it lands", appears(page, shown), True)
        page.close()

    page = held(browser, base, "**/d/21/coaches.json*")
    page.wait_for_selector(f'.clubrow[data-n="{coach}"]', state="attached")
    page.locator(f'.clubrow[data-n="{coach}"]').evaluate("row => row.click()")
    for route in page.waiting:
        route.continue_()
    check("a club already open gains its coach", appears(page, "#dcoach .coach"), True)
    page.close()


def test_missing_requirements(browser, base):
    """A district whose requirements could not be read keeps the rest of its year."""
    live = {**district_doc("21", "live.json"), "distreqs": None}
    page = browser.new_page()
    page.route("**/d/21/live.json*", lambda r: r.fulfill(json=live))
    page.goto(f"{base}/?d=21&lang=en")
    check("the year in progress still draws", appears(page, "#lvBars .barrow"), True)
    check("and the requirements say they are not published",
          page.locator("#dgReqs .dgreq[data-r=dsp] span").all_inner_texts(), ["Not published yet"])
    page.close()


def test_map_error_is_logged(browser, base):
    logged = []
    page = browser.new_page()
    page.on("console", lambda m: m.type == "error" and logged.append(m.text))
    page.route("**/d/21/geo.json*", lambda r: r.fulfill(json={"clubs": [None]}))
    page.goto(f"{base}/?d=21&lang=en")
    page.wait_for_selector(".clubrow", state="attached")
    page.wait_for_timeout(500)
    check("a map that cannot draw says why in the console", any("map failed" in t for t in logged), True)
    page.close()


def field_names(doc):
    """Every named field in an API file, leaving out keys that are years or months."""
    if isinstance(doc, list):
        return set().union(*map(field_names, doc))
    if not isinstance(doc, dict):
        return set()
    return {k for k in doc if not k[0].isdigit()}.union(*map(field_names, doc.values()))


def test_api_guide(browser, base):
    """The guide opens from the board, its links work and it names every field."""
    problems = []
    page = open_page(browser, f"{base}/?d=21&lang=en", problems)
    page.locator("#menubtn").click()
    page.locator("#mastnav a[href='api/']").click()
    page.wait_for_selector(".guide h1")
    links = page.eval_on_selector_all("a[href]", "as => as.map(a => a.href)")
    local = {u.split("#")[0] for u in links if u.startswith(base)}
    check("every link on this site opens", [u for u in local if not page.request.get(u).ok], [])
    check("every jump link lands", page.evaluate(
        "[...document.querySelectorAll('a[href^=\"#\"]')].map(a => a.hash).filter(h => !document.querySelector(h))"), [])

    named = set(page.locator(".guide .text code").all_text_contents())
    for path in sorted(u for u in local if u.endswith(".json")):
        doc = page.request.get(path).json()
        fields = field_names(doc) | set(doc.get("columns", []))
        missing = {f for f in fields if f not in named}
        check(f"{path.rsplit('/', 1)[1]}: every field is in the guide", sorted(missing), [])

    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    panel = page.locator("#start .panel")
    page.locator("#lang").select_option("python")
    check("one language shows at a time", panel.locator("pre:visible").count(), 1)
    panel.locator(".copy").click()
    panel.locator(".copy", has_text="Copied").wait_for()
    check("Copy takes the language on show", page.evaluate("navigator.clipboard.readText()"),
          panel.locator("pre:visible").text_content())

    toc = page.locator("#toc")
    toc.locator("a", has_text="Forecast").click()
    toc.locator("[aria-current][href='#forecast']").wait_for()
    check("the contents mark one section, the one being read", toc.locator("[aria-current]").all_inner_texts(), ["Forecast"])
    for width in (320, 761, 1101, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        check(f"the guide fits a {width}px screen",
              page.evaluate("document.documentElement.scrollWidth <= innerWidth"), True)

    page.set_viewport_size({"width": 375, "height": 800})
    check("the contents fold away on a phone", toc.is_visible(), False)
    page.locator("#tocbtn").click()
    toc.locator("a", has_text="Coaches").click()
    check("choosing a section goes to it and folds them",
          [page.evaluate("location.hash"), toc.is_visible()], ["#coaches", False])
    check("the guide loads clean", problems, [])
    page.close()


BAR = ".brandmark, .menubtn, .contactbtn, .distpick, .langpick, .themetoggle"


def test_api_guide_bar(browser, base):
    """The guide keeps the board's bar, and every control on it works there."""
    problems = []
    page = open_page(browser, f"{base}/?d=02&lang=en", problems, viewport={"width": 1440, "height": 900})
    texts = "els => els.map(e => e.innerText.trim())"
    on_board = page.eval_on_selector_all(BAR, texts)
    page.goto(f"{base}/api/", wait_until="networkidle")
    check("the guide's bar reads as the board's does", page.eval_on_selector_all(BAR, texts), on_board)

    page.locator("#contactbtn").click()
    check("Contact opens on the guide", page.locator("#contactModal").is_visible(), True)
    page.keyboard.press("Escape")
    before = page.evaluate("getComputedStyle(document.body).backgroundColor")
    page.locator("#themetoggle").click()
    check("the theme turns over", page.evaluate("getComputedStyle(document.body).backgroundColor") != before, True)
    # not the label: the markup says District 21 before any script has run
    with page.expect_navigation(wait_until="networkidle"):
        page.locator("#districtPick").select_option("21")
    check("switching district stays on the guide", page.url, f"{base}/api/?d=21")
    page.locator("#menubtn").click()
    check("the menu marks the guide", page.locator("#mastnav [aria-current]").inner_text(), "API guide")
    page.locator("#mastnav a", has_text="Club list").click()
    page.wait_for_selector(".clubrow", state="attached")
    check("a section link goes back to the board", page.url, f"{base}/#clubtable")
    check("in the district picked on the guide", page.locator("#districtPick").input_value(), "21")
    check("the bar works clean", problems, [])
    page.close()


def test_api_guide_languages(browser, base):
    """Every string on the guide is translated, and it fits the screen."""
    folder = os.path.join(DOCS, "i18n", "api")
    for lang in ("ar", "de", "es", "fr", "zh-Hans", "zh-Hant"):
        with open(os.path.join(folder, f"{lang}.json")) as f:
            words = json.load(f)
        problems = []
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.on("console", lambda m: m.type == "error" and problems.append(m.text))
        page.goto(f"{base}/api/?lang={lang}#coaches")
        page.wait_for_selector("#districtPick option[value='02']", state="attached")
        check(f"{lang}: the guide's title and heading are translated",
              [page.title(), page.locator(".guide h1").inner_text()],
              [words["API guide: Toastmasters Distinguished Status"], words["Toastmasters progress API"]])
        left = page.evaluate("""words => [...document.querySelectorAll('[data-i18n]')]
            .map(e => e.innerHTML.replace(/\\s+/g, ' ').trim())
            .filter(t => t in words && words[t] !== t)""", words)
        check(f"{lang}: nothing is left in English", left, [])
        check(f"{lang}: a link to a section lands on it", page.locator("#toc [aria-current]").get_attribute("href"), "#coaches")
        check(f"{lang}: code still runs left to right",
              page.eval_on_selector(".panel pre", "e => getComputedStyle(e).direction"), "ltr")
        spills = []
        for width in (320, 375, 761, 1101, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
                spills.append(width)
        check(f"{lang}: the guide fits every screen", spills, [])
        check(f"{lang}: the guide loads clean", problems, [])
        page.close()


def main():
    server, base = serve()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for t in (test_loads_clean, test_live_region, test_contact_dialog,
                      test_club_drawer, test_explanations_run_full_width, test_year_scrub, test_area_visits, test_sort, test_map, test_map_filters, test_map_filters_without_restriction_data,
                      test_map_list, test_map_list_edges, test_map_stands_down_completely,
                      test_map_layering,
                      test_menu,
                      test_bar_is_one_row_in_every_language, test_phone_menu, test_phone_bar_is_one_row, test_trend_percentages,
                      test_language, test_at_risk, test_membership_rule, test_new_district_downloads, test_scope_download_has_newcomers,
                      test_history_names_other_districts, test_follow_up_tables_by_keyboard, test_side_files_never_hold_the_page,
                      test_missing_requirements, test_map_error_is_logged, test_goals_on_rebuilt_data, test_district_goals, test_district_forecast, test_district_past_years, test_district_level, test_district_paths, test_history_fails_loudly, test_startup_stalls_give_up, test_away_chip_stall_gives_up, test_api_guide, test_api_guide_bar, test_api_guide_languages):
                print(t.__name__)
                t(browser, base)
            browser.close()
    finally:
        server.shutdown()
    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
