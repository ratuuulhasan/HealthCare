# Phase 02 — Global design system

Completed on 1 December 2026.

## Delivered

static/site.css now has one token block and grouped component rules. Historical green palettes, repeated component overrides and obsolete portrait styling were removed. The approved purple direction is the baseline.

| Foundation | Decision |
| --- | --- |
| Primary / hover | #4820ed / #3512c5 |
| Text / secondary text | #1d105b / #655d77 |
| Surface / subtle / tint | #ffffff / #faf8ff / #eee8ff |
| Border | #d8d2e8 |
| Dark search / footer | #1d0d60 / #0d061f |
| Error / error background | #a32138 / #fff1f3 |
| Keyboard focus | 3px #b36b00 outline with 3px offset |
| Typography | Existing Nirmala UI, Segoe UI, sans-serif stack; 1rem base, 1.6 line-height, responsive headings |
| Spacing | 4, 8, 12, 16, 24, 32 and 48px tokens |
| Corners | 8px controls and 16px reusable surfaces |
| Content width | 1180px maximum with responsive gutters |
| Icons | Existing local Bootstrap Icons font |
| Breakpoints | 980px tablet navigation, 700px compact hero, 600px single-column forms/cards |

Reusable rules cover navigation, buttons, form controls, help/error states, notices, panels, directory cards, discovery tiles, profile/chamber surfaces, dashboard links, FAQ, pagination and footer. Buttons and standard input fields have a minimum 44px height. Disabled, hover, active, keyboard-focus and aria-invalid styles are defined. Reduced-motion preference is respected.

The existing Bengali font stack was retained to avoid introducing a remote font dependency. English and Bengali continue to use the same local stack. Primary button foreground remains white in its normal and hover states.

## Verification

The existing browser harness passed 16 public routes at each of 1440, 768 and 390px, including document width, headings and inline images. Menu operation, grid/list mode and combined search submission passed. Nine previously generated role-page snapshots also passed layout checks at all three widths. Desktop/mobile homepage and mobile doctor dashboard screenshots were visually inspected.

The harness's historical console message says 11 public routes; its actual route array contains 16. Role snapshots are layout evidence only, and file-origin restrictions affect icon fonts in those snapshots. Live public pages load the local icon font.

A final mobile typography correction preserves the intentional headline line break so Bengali words on either side do not run together.

No backend changes were required. Existing backend test results remain the earlier 22-test pass. Full authenticated browser submissions and cross-browser/accessibility acceptance remain later-phase work.

## Next phase

Phase 03 covers header/homepage composition and reference-specific behavior, including the current search navigation semantics and content arrangement. Owner approval is required before beginning Phase 03.
