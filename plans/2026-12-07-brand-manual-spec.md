# Brand manual alignment (brand-forward)

Date: 2026-12-07. Source: Toastmasters Brand Manual 2.0, rev. 08/2026.

## Intent

The board follows the brand manual's colours and type in both themes, and an
automated check keeps it that way.

## Approaches

| | What | Trade-off |
|---|---|---|
| A. Tidy up | Drop the third font, add the disclaimer, rebase dark on Loyal Blue | Light page barely changes |
| **B. Brand-forward (chosen)** | A, plus a Loyal Blue masthead in both themes | Bigger visual change |

## Design

**Masthead.** Loyal Blue `#004165` with white text in both themes. The logo
artwork is not recoloured.

**Light theme.** Page `#F5F5F5` (Fair Gray), white cards, Loyal Blue ink, True
Maroon for anything you can act on.

**Dark theme.** Page `#004165`. Cards and inset surfaces are Loyal Blue with a
little white or black. White ink, Cool Gray tints for secondary text, a light
tint of True Maroon for links. No near-black.

**Status.** Green and red stay, since the manual has no status colours. Amber
stays Happy Yellow. Fills get an edge where they fall under 3:1 on blue, and
status text is lightened where it falls under 4.5:1.

**Type.** Montserrat for headings (H1 bold, H2 and below medium or heavier),
Source Sans 3 for everything else. IBM Plex Mono and its font files are removed;
figures use Source Sans 3 with tabular numbers.

**Disclaimer.** The page 37 wording, verbatim, in the footer, translated in all
six catalogues (machine-assisted, like the rest).

**Excel downloads.** The navy header fill `#1F3864` becomes Loyal Blue. Calibri
stays, because Excel cannot be relied on to have the brand fonts.

## The check

`tests/brand_test.py`, run by the existing browser-tests workflow. It fails when:

- a colour appears outside the approved list (manual colours plus the named
  tints and status colours), or outside the token blocks in `styles.css`;
- a font family other than Montserrat, Source Sans 3 and the manual's fallbacks
  (Segoe UI, Arial) is named, apart from the Arabic stack;
- text in either theme measures under 4.5:1 (3:1 for large text);
- the disclaimer is missing.

`DESIGN.md` is updated to match, and says that changing the approved list needs
the manual page that justifies it.

## Not doing

Gradients, layout changes, or the licensed Gotham and Myriad Pro files.

## Left to you

Marking the check as required in GitHub's branch settings, so a failing change
cannot be merged.
