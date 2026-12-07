# Brand manual alignment: build plan

Spec: [2026-12-07-brand-manual-spec.md](2026-12-07-brand-manual-spec.md).
Executed in one session, each task checked before the next.

1. **Failing check.** `tests/brand_test.py`: approved colours and fonts,
   disclaimer in the page and six catalogues, contrast and computed fonts in
   both themes. Added to `browser-tests.yml`. Run it and see it fail.
2. **Type.** `styles.css`, `core.js`: Plex Mono out (and its two font files),
   manual fallbacks only, tabular figures, no synthesised italic.
3. **Colour.** `styles.css`: literals into tokens, Fair Gray page, Loyal Blue
   masthead, Loyal Blue dark theme.
4. **Disclaimer and Excel.** `index.html`, `docs/i18n/*.json`, `workbooks.js`,
   `gen_inyear_xlsx.py`.
5. **Finish.** `stamp_assets.py`, all tests, look at it in the browser,
   `DESIGN.md`.

## Review focus

- Narrow screens: wider figures after the font swap must not overflow the tables.
- Arabic keeps its own font stack and right-to-left layout.
- Controls inside the blue masthead (district and language menus, phone menu)
  stay readable in both themes.
- Maroon and red fills keep a visible shape on blue.
