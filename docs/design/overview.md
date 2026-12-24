# Design overview

Status: describes the repository as of this document. Every statement points to a file; where nothing is checked, it says so.

## Goals

- Publish two versions of one CV, a one-page A4 sheet and a long LinkedIn-style profile, that cannot disagree.
- Make the one-page version print as exactly one A4 page.
- Share a third, documented version privately, with one link per recipient.
- Keep the data, the templates and the look under automated checks.

## Non-goals

No analytics, no forms, no comments, no CMS. No manual theme toggle ([ADR 0003](../adr/0003-theme-follows-the-system-paper-stays-white.md)).

## Requirements

| # | Requirement | Where it is enforced |
|---|---|---|
| R1 | One source for every text | `_data/profile.yml`; [ADR 0001](../adr/0001-one-data-file-is-the-source.md) |
| R2 | Fields respect LinkedIn limits | `_data/linkedin_limits.yml`, `tools/check_profile.py`, `tools/tests/test_limits.py` |
| R3 | The one-page CV references blocks that exist | `tools/check_profile.py`, `tools/tests/test_short_cv.py` |
| R4 | The long version is the same sheet as the short one | `tools/tests/test_long_looks_like_short.py`, `test_no_visual_jumps.py` |
| R5 | Light/dark on screen, white on paper | `assets/cv/theme.css`, `tools/tests/test_theme.py` |
| R6 | Private links expire, can be revoked and never expose the key to the server | `tools/cvdoc.py`, `tools/tests/test_cvdoc.py`, `test_hardening.py`, `test_cross_lang.py` |
| R7 | Old addresses keep working | `full/`, [ADR 0005](../adr/0005-redirects-are-meta-refresh.md), `tools/tests/test_addresses.py` |

## Architecture

```mermaid
flowchart LR
    P["_data/profile.yml"] --> T["_layouts and _includes<br/>Liquid templates"]
    C["_data/cv.yml"] --> T
    T --> J["Jekyll build<br/>_site"]
    D["documentado/*.enc<br/>encrypted"] --> V["tools/cvdoc.py build"]
    J --> V
    V --> G["GitHub Pages<br/>/cv/ and /cv/d/id/"]
```

- **Data:** `_data/profile.yml` (long, single source), `_data/cv.yml` (layout of the one page), `_data/linkedin_limits.yml` (limits with their source).
- **Pages:** `index.html` (one page, layout `cv`), `linkedin-version/` (long, layout `profile`), `full/` (redirects), `404.html` (dead documented link).
- **Styles and scripts:** `assets/cv/` (`theme.css`, `cv.css`, `profile.css`, `deadlink.css`, `copy.js`, `deadlink.js`). Fonts come from Google Fonts (`_includes/fonts.html`).
- **Tools:** `tools/check_profile.py` (data check), `tools/cvdoc.py` (documented CV), `tools/viewer.*` (viewer of the documented CV).
- **Pipeline:** `.github/workflows/site.yml`: check, package, deploy, smoke, release, external-links, keepalive. Details in [guide.md](../guide.md#pipeline).

## Failure modes

| Failure | What happens | Where |
|---|---|---|
| A text exceeds a LinkedIn limit | the data check exits 1; CI stops | `tools/check_profile.py` |
| The one page references a missing block | the data check exits 1 | `tools/check_profile.py` |
| A cached old page is served after a deploy | the smoke job fails: the five public pages must carry this commit's `build-commit` marker | `site.yml`, `tools/tests/test_workflow.py` |
| A documented link expires or is revoked | its URL returns 404 and the page redirects to the one-page CV | `404.html`, `tools/cvdoc.py` |
| GitHub pauses scheduled workflows after 60 days without activity | the `keepalive` job re-enables the workflow on each scheduled run | `site.yml` |
| An external link dies | a weekly job warns without blocking; the LinkedIn domain is skipped because it answers 999 to programs | `site.yml` |
| The one page grows past one A4 sheet | **not checked automatically**: print `/cv/` to PDF after each text edit | [guide.md](../guide.md#checks) |

## How it is tested

`python -m pytest tools/tests -q` renders the site offline ([ADR 0002](../adr/0002-offline-liquid-renderer-for-tests.md)) and checks data, templates, text, CSS variables and contrast, addresses and redirects, the workflow file, and the documented CV (encryption, links, hardening). Two tests need Node and some compare computed styles in headless Chrome. CI additionally builds with the real Jekyll and checks internal links with `html-proofer`.

Fixtures in `tools/tests/fixtures/` hold the text the one-page CV had when it was migrated and the length and SHA-256 of every old text; update them in the same commit when the content is edited on purpose.
