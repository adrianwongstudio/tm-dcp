"""Brand checks: colours, type, contrast and the website disclaimer.

Follows the Toastmasters Brand Manual 2.0 (rev. 08/2026); DESIGN.md says why.
Adding a colour or font here needs the manual page, or the status or contrast
reason, that justifies it. Run with:  uv run tests/brand_test.py
"""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_test import FAILED, check, open_page, serve

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

COLOURS = {
    # manual p.14 palette, p.16 and p.18 gradient ends, white and black
    "004165", "772432", "a9b2b1", "f2df74", "006094", "f5f5f5", "ffffff", "000000",
    # Cool Gray tints
    "f0f1f1", "d0d5d4", "e5e8e8", "d4d8d8", "bec5c4",
    # Loyal Blue shaded for dark surfaces
    "00395a", "003451", "002b43",
    # Loyal Blue tints: light-theme text, edges, pips
    "3b6980", "477085", "4d7286", "366074", "758b98", "8a9fad", "5f8399",
    "d3dce2", "c3cfd7", "93a6b1", "556a77",
    # True Maroon tint for dark-theme links
    "d6bdc1",
    # status colours: the manual has none
    "46b583", "ca4b44", "d2564f", "062015", "1e1403", "1f6e4c", "7a5405",
    "a33128", "1b6042", "684704", "7fd3ab", "f5aba6",
    # shadows and veil
    "00263a", "001420",
}
FONTS = {"montserrat", "source sans 3", "segoe ui", "arial", "sans-serif", "inherit",
         # Arabic: the brand faces carry no Arabic glyphs
         "noto naskh arabic", "geeza pro", "tahoma"}
DISCLAIMER = ("The information on this website is for the sole use of Toastmasters' members, "
              "for Toastmasters business only. It is not to be used for solicitation and "
              "distribution of non-Toastmasters material or information.")
LANGS = ("ar", "de", "es", "fr", "zh-Hans", "zh-Hant")
LITERAL = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([^)]*\)")


def rgb_hex(literal):
    """'#fff' or 'rgba(0,20,32,.4)' as six lowercase hex digits, alpha dropped."""
    if literal.startswith("#"):
        digits = literal[1:].lower()
        return "".join(c * 2 for c in digits) if len(digits) == 3 else digits
    return "".join(f"{int(float(n)):02x}" for n in re.findall(r"[\d.]+", literal)[:3])


def css_declarations():
    css = re.sub(r"/\*.*?\*/", "",
                 (DOCS / "styles.css").read_text() + (DOCS / "trio" / "trio.css").read_text(), flags=re.S)
    return [d.strip() for d in re.split(r"[;{}]", css)]


def families(declaration):
    """The font families a font or font-family declaration names."""
    found = re.match(r"font-family:(.*)", declaration, re.S) or \
        re.match(r"font:.*?[\d.]+px(?:/[\d.]+)?\s+(.*)", declaration, re.S)
    if not found:
        return []
    return [f.strip().strip("\"'").lower() for f in found.group(1).split(",")]


def scripts_and_page():
    return [DOCS / "index.html", DOCS / "api" / "index.html", DOCS / "api" / "guide.js",
            DOCS / "trio" / "index.html", DOCS / "trio" / "trio.js", DOCS / "app.js", *sorted((DOCS / "js").glob("*.js"))]


def test_colours():
    decls = css_declarations()
    loose = [d for d in decls if LITERAL.search(d) and not d.startswith("--")]
    check("colours live only in tokens", loose, [])
    used = {rgb_hex(m) for d in decls for m in LITERAL.findall(d)}
    check("every colour is approved", sorted(used - COLOURS), [])
    strays = [f"{p.name}: {m}" for p in scripts_and_page()
              for m in re.findall(r"(?<![&\w])#[0-9a-fA-F]{6}\b|rgba?\([\d.,\s]+\)", p.read_text())]
    check("no colour is written into the page or its scripts", strays, [])


def test_fonts():
    declared = css_declarations()
    for p in (DOCS / "js").glob("*.js"):
        declared += re.findall(r"font-family:[^;\"]+", p.read_text())
    used = {f for d in declared for f in families(d)}
    check("only brand fonts are named", sorted(used - FONTS), [])
    shipped = sorted(p.name for p in (DOCS / "fonts").iterdir())
    check("only brand fonts are shipped", shipped,
          ["Montserrat-Variable.woff2", "SourceSans3-Variable.woff2"])


def test_workbook_headers():
    check("browser workbooks head in Loyal Blue",
          'fgColor rgb="FF004165"' in (DOCS / "js" / "workbooks" / "xlsx.js").read_text(), True)
    check("built workbooks head in Loyal Blue",
          'fgColor="004165"' in (ROOT / "scripts" / "gen_inyear_xlsx.py").read_text(), True)


def test_disclaimer(browser, base):
    page = open_page(browser, f"{base}/?d=21&lang=en", [])
    footer = " ".join(page.locator(".foot").inner_text().split())
    check("the footer carries the manual's disclaimer (p.37)", DISCLAIMER in footer, True)
    page.goto(f"{base}/api/")
    footer = " ".join(page.locator(".foot").inner_text().split())
    check("so does the API guide's", DISCLAIMER in footer, True)
    page.goto(f"{base}/trio/")
    footer = " ".join(page.locator(".foot").inner_text().split())
    check("so does the Trio page's", DISCLAIMER in footer, True)
    page.close()
    missing = [lang for lang in LANGS
               if DISCLAIMER not in json.loads((DOCS / "i18n" / f"{lang}.json").read_text())]
    check("every catalogue translates it", missing, [])


def test_logo_size(browser, base):
    """The logo is at least 72 pixels wide on screen at every width (manual p.8)."""
    for width in (320, 375, 767, 768, 1440):
        page = open_page(browser, f"{base}/?d=21&lang=en", [],
                         viewport={"width": width, "height": 900})
        shown = page.eval_on_selector(".tmlogo", "e => e.getBoundingClientRect().width")
        check(f"the logo is at least 72px wide at {width}px", shown >= 72, True)
        page.close()


# Every visible text node: its colour against what is painted behind it.
AUDIT = """() => {
  const parse = c => {
    const n = c.match(/[\\d.]+/g).map(Number);
    const k = c.startsWith('color(') ? 255 : 1;
    return [n[0]*k, n[1]*k, n[2]*k, n[3] ?? 1];
  };
  const over = (top, under) => [0,1,2].map(i => top[i]*top[3] + under[i]*(1-top[3])).concat(1);
  const lum = c => [0,1,2].reduce((sum, i) => {
    const v = c[i]/255;
    return sum + [.2126,.7152,.0722][i] * (v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4);
  }, 0);
  const ground = el => {
    const layers = [];
    for (; el; el = el.parentElement) {
      const bg = parse(getComputedStyle(el).backgroundColor);
      if (bg[3]) layers.push(bg);
      if (bg[3] === 1) break;
    }
    return layers.reduceRight((under, top) => over(top, under), [255,255,255,1]);
  };
  const failures = {}, fonts = new Set();
  for (const el of document.querySelectorAll('body *')) {
    const text = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
    if (!text || el.closest('select, script, style, [inert], .srnote, .sr, .skip')) continue;
    if (!el.checkVisibility({opacityProperty: true, visibilityProperty: true})) continue;
    const s = getComputedStyle(el);
    fonts.add(s.fontFamily.split(',')[0].replaceAll('"', ''));
    const bg = ground(el);
    const fg = over(parse(el instanceof SVGElement ? s.fill : s.color), bg);
    const [hi, lo] = [lum(fg), lum(bg)].sort((a, b) => b - a);
    const ratio = (hi + .05) / (lo + .05);
    const size = parseFloat(s.fontSize);
    const need = size >= 24 || (size >= 18.66 && +s.fontWeight >= 700) ? 3 : 4.5;
    if (ratio < need) failures[`${el.tagName.toLowerCase()}.${el.getAttribute('class') ?? ''}`] =
      `${ratio.toFixed(2)} "${text.slice(0, 30)}"`;
  }
  return {failures, fonts: [...fonts].sort()};
}"""


def audit(page, label):
    result = page.evaluate(AUDIT)
    check(f"{label}: text contrast", result["failures"], {})
    check(f"{label}: only brand fonts render",
          sorted(set(result["fonts"]) - {"Montserrat", "Source Sans 3"}), [])


def test_theme(browser, base, theme):
    page = open_page(browser, f"{base}/?d=21&lang=en", [], color_scheme=theme,
                     viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
    check(f"{theme}: the masthead is Loyal Blue",
          page.eval_on_selector(".mast", "e => getComputedStyle(e).backgroundColor"), "rgb(0, 65, 101)")
    ground = {"light": "rgb(245, 245, 245)", "dark": "rgb(0, 0, 0)"}[theme]
    check(f"{theme}: the page ground is as chosen",
          page.eval_on_selector("body", "e => getComputedStyle(e).backgroundColor"), ground)
    audit(page, f"{theme} page")
    page.add_style_tag(content=".stick tbody tr{background:var(--card)}")
    audit(page, f"{theme} hovered rows")
    page.locator(".clubrow:visible").first.click()
    page.wait_for_selector("#detail.open")
    audit(page, f"{theme} club drawer")
    page.keyboard.press("Escape")
    page.locator("#contactbtn").click()
    audit(page, f"{theme} contact dialog")
    page.goto(f"{base}/api/")
    page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
    audit(page, f"{theme} API guide")
    page.goto(f"{base}/trio/")
    page.wait_for_selector("#actions:not([hidden])")
    audit(page, f"{theme} Trio page")
    page.close()


def main():
    test_colours()
    test_fonts()
    test_workbook_headers()
    server, base = serve()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            test_disclaimer(browser, base)
            test_logo_size(browser, base)
            for theme in ("light", "dark"):
                test_theme(browser, base, theme)
            browser.close()
    finally:
        server.shutdown()
    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
