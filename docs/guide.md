# Guide: content, checks, look and pipeline

Operational notes for working on the CV site. The short version is in the [README](../README.md); the reasons for the choices are in [adr/](adr/).

## Where the content lives

- `_data/profile.yml` is the single source. One record per position, certification, project and so on, shaped like
  LinkedIn's editor. A value of `null` means only the owner knows it: it is never published and shows only in the work
  view (add `#edit` to the address of the full profile).
- `_data/linkedin_limits.yml` has each field limit with its source and whether LinkedIn confirms it. A limit marked
  `confirmed: false` shows as `~220` on the page.
- `_data/cv.yml` is the layout of the one-page CV: a list of ids of blocks of `profile.yml`. A block can carry a
  `short:` override next to its long text; without one the one-page CV uses the long text. The long data never reads
  `cv.yml` or any `short:` (a test renders the full profile with both removed and compares).

To change a text, edit `profile.yml`. To make the one-page CV say something different from the long text, add or change
that block's `short:`. To add a block to the one-page CV, add its id to the list in `cv.yml`.

## Checks

```
python -m pip install -r tools/requirements.txt
python -I tools/check_profile.py          # schema, limits, references of the one-page CV; exit 1 on a problem
python -m pytest tools/tests -q           # needs Node for two tests; no Ruby needed
```

The tests render the site with a small offline Liquid renderer (`tools/tests/jekyll_lite.py`), so the data, the
templates and the text of the one-page CV are tested without Ruby. The real build (Bundler, Jekyll 4.4) runs in CI.
`tools/tests/fixtures/` holds the text the one-page CV had when it was migrated (2026-12-21) and the length and SHA-256
of every old text; when the CV content is edited on purpose, update them in the same commit.

The one-page version must print as exactly one A4 page. Build the site (`bundle exec jekyll serve`) and print `/cv/` to PDF after
every edit that changes its text.

## Look

Colours live in `assets/cv/theme.css`: a light set for screen and paper, and a dark set inside
`@media screen and (prefers-color-scheme: dark)`. The one-page CV, the full profile, the documented CV and the 404
page follow the system theme, and a print or a PDF always comes out white, because paper is not `screen`. The other
stylesheets (`cv.css`, `profile.css`, `deadlink.css`, `tools/viewer.css`) use only those variables; a test fails on any
other colour and on any text below 4.5 contrast. Type weights are variables too (`--weight-bold`, `--weight-semibold`,
`--weight-medium`): the dark set drops each one step, because light text on a dark ground looks heavier and blurs.

The one-page CV links to the long version with a pill labelled «LinkedIn version», fixed at the bottom-right (`.version-switch`), hidden on paper; the long version has the same pill labelled «A4 version», pointing back. The long version is the same sheet (cv.css, theme.css) grown taller; a test compares the computed style of equivalent elements in both, light and dark.
It shows icon and label from 1200 px of window width, only the icon from 940 px, and below that it sits under the sheet.
Both pills have one fixed width whatever their label, and the page reserves the scrollbar gutter, so switching versions
moves nothing: the long sheet keeps the short CV's grid (the name at the sidebar's padding, the text in the main
column's measure, the dates in a strip under the sidebar's width) and a test checks that geometry in Chrome.

## Pipeline

`.github/workflows/site.yml`:

1. `check` (no secrets, runs on pull requests too): data check, tests, Jekyll build with the path GitHub reports,
   internal link check.
2. `package` and `deploy` (only `main`): documented CV links with the key of the `github-pages` environment, then Pages.
3. `smoke`: the five public pages must carry this commit's `build-commit` marker (a bare 200 can be a cached old page).
4. `release` (tags `v*`): the site as `.7z` with its SHA-256 and generated notes. Tag a version when you finish pasting
   into LinkedIn: the difference between the last version and `main` is what is left to paste.
5. `external-links` (Mondays): warns about dead external links without blocking; the LinkedIn domain is skipped because
   it answers 999 to programs.
6. `keepalive`: re-enables the workflow on each scheduled run so GitHub's 60-day pause never starts.

Settings (once): Pages source "GitHub Actions"; the secret `CV_DOC_MASTER_KEY` in the `github-pages` environment, with
deployment branches limited to `main`.
