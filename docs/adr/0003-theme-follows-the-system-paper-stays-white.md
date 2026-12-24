# ADR 0003: The theme follows the system on screen; paper is always white

- Status: Accepted
- Date: 2026-12-21

## Context

The CV is read on screen, possibly in dark mode, and printed or exported to PDF as exactly one A4 page.

## Decision

Colours live in `assets/cv/theme.css`: a light set for screen and paper, and a dark set inside `@media screen and (prefers-color-scheme: dark)`. Paper is not `screen`, so a print or a PDF comes out white. The other stylesheets (`cv.css`, `profile.css`, `deadlink.css`, `tools/viewer.css`) use only those variables. Type weights are variables as well; the dark set drops each one step because light text on a dark ground looks heavier. There is no manual toggle.

## Consequences

- `tools/tests/test_theme.py` fails on any colour outside the variables and on any text below 4.5 contrast.
- `tools/tests/test_long_looks_like_short.py` compares the computed style of equivalent elements of both versions, in light and dark, in headless Chrome.
- The one-page version must still be printed to PDF after each text change to confirm it fits one A4 page; that check is manual.

## Alternatives considered

None recorded in the repository.
