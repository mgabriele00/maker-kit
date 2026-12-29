---
name: brand-design
description: Choose an app's brand with the owner from visual proposals (palette light/dark, type pair, logo mark, app icon, sample screen), then write the UI_UX brand section with AA-checked colour tokens and the logo SVGs. Used by app-bootstrap (brand phase); also usable alone to rebrand a maker-kit project.
argument-hint: "[notes on the brand]"
---

# Brand design

Outcome: the owner has **chosen** one brand direction by looking at it, and the project has:

- `docs/UI_UX.md` §2 filled: 2.1 logo, 2.2 colour tokens (light + dark, roles below + semantic colours), 2.3 typography, 2.4 shape/spacing/motion;
- `docs/design/logo-mark.svg`, `logo-mark-mono.svg` (`currentColor`), `app-icon.svg` (1024×1024, full bleed, mark centred at ~62%), `logo-wordmark.svg`, and `docs/design/README.md` listing them;
- `.maker-kit.json` → `phases.brand = "done"` when run by app-bootstrap.

Read first: `GLOSSARY.md`, `docs/PRODUCT.md` (or the brief and interview notes if PRODUCT is not written yet) so the proposals speak about this app's users and screens. Talk to the owner in their language.

## 1. Ask, don't assume

One open question, in the owner's words: what should someone feel when they open the app, and is there anything (colours, styles, other apps' looks) they dislike. If they already said it in the interview, play it back in two lines instead and ask what is missing. Do not offer a menu of styles before they describe it.

## 2. Show 3–4 directions

Make the proposals visible, not described:

1. Call the claude-artifacts `guide` tool with intent `design` and follow its answer about what to start from; read its `design` topic before writing the page.
2. Publish one canvas with 3–4 **distinct** directions side by side. Each direction shows:
   - name and one-line idea;
   - palette swatches with hex, light and dark;
   - type pair (display + text) with a sample of the app's own words;
   - logo mark (inline SVG, simple geometric shapes, readable at 24 px) and the app icon;
   - one realistic sample screen of **this** app (its main flow, real glossary terms, real numbers), in light and dark.
3. Keep every text pair ≥ 4.5:1 already in the proposals.
4. Give the owner the link and ask which direction, and what to change.

If the artifacts server is unavailable, write the same content to `docs/design/proposals.html` and ask the owner to open it.

## 3. Iterate

Apply the owner's feedback (republish the canvas, mark the chosen direction). The name of the app in the wordmark and the logo is written exactly as the owner writes it. Stop when the owner says which direction it is.

## 4. Write the tokens and assets

1. Build the full colour scheme for both themes from the chosen palette. The role names are those of Material 3, used as neutral names on every stack; `docs/STACK.md` and ARCHITECTURE say how they become theme values (a theme object, CSS variables). Roles: primary, onPrimary, primaryContainer, onPrimaryContainer, secondary, onSecondary, secondaryContainer, onSecondaryContainer, tertiary, surface, onSurface, onSurfaceVariant, surfaceContainerLowest, surfaceContainerLow, surfaceContainer, surfaceContainerHigh, surfaceContainerHighest, outline, outlineVariant, error, onError, errorContainer, onErrorContainer; plus the semantic extension (success, warning, danger families and any app-specific surface) with their meaning.
2. Write UI_UX §2.2 with **exactly** this row shape (the checker parses it):

   ```
   | Role | Light | Dark |
   |---|---|---|
   | primary (<colour name>) | `#RRGGBB` | `#RRGGBB` |
   ```

3. Run `python3 ${CLAUDE_SKILL_DIR}/scripts/contrast_check.py docs/UI_UX.md`. Adjust the failing colours (keep their hue, move lightness) until it exits 0. Never relax the threshold.
4. Write §2.1 (concept, files table, usage rules: minimum size, clear space, no recolouring), §2.3 (fonts bundled with the app, licences next to them, type scale table, tabular figures if the app shows numbers), §2.4 (spacing grid, radius per component family, elevation, motion durations, haptics if any). Add the proposals canvas link and the date to the UI_UX header line.
5. Write the SVG files: clean hand-written SVG, `viewBox` set, no embedded raster, no external fonts in the mark (the wordmark may reference the brand font with a generic fallback).
6. If the domain-modeling glossary or ADRs need an entry (e.g. a brand decision that is hard to reverse), leave it to `maker-kit:domain-modeling` rules: brand choices rarely meet the ADR bar.
