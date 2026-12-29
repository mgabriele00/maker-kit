# <App name> — UI/UX guidelines

Material 3, customised. Brand direction <!-- fill T:brand: direction name, logo name, date chosen, link to the proposals canvas -->.
Every screen must follow this document; the reviewer checks it. Domain words in the UI are the UI terms of [GLOSSARY.md](../GLOSSARY.md).

## 1. Principles

<!-- fill T:ux: 5–7 numbered principles specific to how and where this app is used (one hand? glanceable? offline?), each a bold title + one sentence. -->

## 2. Brand

### 2.1 Logo

<!-- fill T:brand: written by maker-kit:brand-design: concept in one sentence, files table (logo-mark.svg, app-icon.svg, logo-wordmark.svg, logo-mark-mono.svg in docs/design), usage rules (minimum size, clear space, never recolour). -->

### 2.2 Colour tokens

Light theme (default) and dark theme. All text pairs meet **WCAG AA** (≥ 4.5:1; ≥ 3:1 for ≥ 24 px text and non-text UI), checked by `contrast_check.py` of maker-kit:brand-design.

| Role (M3 `ColorScheme`) | Light | Dark |
|---|---|---|
| <!-- fill T:brand: one row per role: primary, onPrimary, primaryContainer, onPrimaryContainer, secondary, onSecondary, secondaryContainer, onSecondaryContainer, tertiary, surface, onSurface, onSurfaceVariant, surfaceContainerLowest…Highest, outline, outlineVariant, error, onError, errorContainer, onErrorContainer; values as `#RRGGBB` in backticks --> | | |

Semantic extension (`ThemeExtension<…Colors>`):

| Token | Light | Dark | Meaning |
|---|---|---|---|
| <!-- fill T:brand: success / warning / danger families and any app-specific surface --> | | | |

**Rule**: a state colour is always paired with an icon, a sign or a label.

### 2.3 Typography

<!-- fill T:brand: font pair (bundled as assets, licences in assets/fonts/LICENSES), tabular figures on numbers if the app shows numbers, and the M3 type scale table (style | font / weight / size / line height). -->

### 2.4 Shape, spacing, elevation, motion

- **Spacing** on a 4 dp grid: `xs 4 · sm 8 · md 12 · lg 16 · xl 24 · xxl 32 · xxxl 40`. Screen padding 16 (compact) / 24 (medium+).
- **Radius**, **elevation**, **motion**, **haptics**: <!-- fill T:brand: values per component family; motion 150 ms state changes, 250 ms emphasised sheets/pages unless the brand says otherwise; respect `MediaQuery.disableAnimations`. -->

## 3. Layout and navigation

### 3.1 Breakpoints

| Class | Width | Navigation | Layout |
|---|---|---|---|
| compact | < 600 | `NavigationBar` (bottom) | single pane |
| medium | 600–839 | `NavigationRail` | single pane or list–detail when landscape |
| expanded | ≥ 840 | `NavigationRail` (extended labels) | list–detail two panes |
<!-- fill T:platforms: orientation rules per form factor; delete rows for form factors not supported. -->

### 3.2 Shell

<!-- fill T:ux: tabs in order with what each opens, where settings live, global indicators. -->

### 3.3 Screen map (V0)

<!-- fill T:ux: tree of every V0 screen and sheet under its tab. -->

## 4. Components (`lib/core/design_system`)

All prefixed <!-- fill T:ux: component prefix, e.g. the app name -->, each with a golden test in light and dark and a widget test of its semantics.

| Component | Spec |
|---|---|
| <!-- fill T:ux: buttons (variants, 48/56 dp sizes, loading state), text field, specialised inputs the domain needs, picker with "create new", list tile, empty state, sheet, snackbar with undo, info button + help card, sync indicator, plus the app-specific components --> | |

## 5. Interaction patterns

### 5.1 Forms
Primary action fixed at the bottom (safe area), enabled as soon as the form is valid. Required fields marked by label, not asterisks only. Keyboard type matches the field. Units always visible next to numbers.

### 5.2 Confirm vs undo
<!-- fill T:ux: which actions are immediate with an undo snackbar, which ask for confirmation; never a confirmation dialog for saving ordinary forms. -->

### 5.3 Lists
Search at the top (sticky), filter chips below, sort in the overflow menu. Rows ≥ 64 dp with name, secondary line, and the key value right-aligned. Swipe actions are never the only way to reach an action.

### 5.4 Empty, loading, error
- Empty: an empty state with the next useful action.
- Loading: skeletons matching the final layout; never a blank screen with a central spinner for lists.
- Error: inline banner with retry; the message says what happened and what to do, in plain language, never codes or stack traces.

### 5.5 Numbers and formats
<!-- fill T:i18n: locale formats for money, numbers, dates and times, with examples. -->

### 5.6 Offline and sync
<!-- fill T:offline: how pending writes and online-only actions are shown. -->

## 6. Key flows

<!-- fill T:ux: one `### 6.n <Flow>` per key V0 flow: entry point, steps, what the user sees at each step, warnings, success feedback. Include onboarding. -->

## 7. Accessibility

- AA contrast (§2.2); never colour alone.
- Every interactive element has a semantics label; icon buttons have tooltips.
- Text scaling: all screens usable at 130%; key flows usable at 200% (tests use `textScaler`).
- Focus order follows reading order; sheets trap focus; back closes sheets.
- Respect reduce motion and system dark mode.

## 8. Copywriting

<!-- fill T:i18n: language and register (e.g. Italian, informal "tu"), tone rules, glossary terms to use and avoid in the UI, how errors and warnings are worded, ARB file name, translator descriptions and ICU plurals. -->
