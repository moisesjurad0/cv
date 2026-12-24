# ADR 0002: The tests render the site with an offline Liquid renderer

- Status: Accepted
- Date: 2026-12-21

## Context

The site is built by Jekyll, which needs Ruby and Bundler. The data, the templates and the text of the one-page CV should be tested on any computer, without that toolchain.

## Decision

`tools/tests/jekyll_lite.py` renders just enough Jekyll offline: front matter, permalinks, nested layouts, `site.data`, `relative_url` / `absolute_url` and Jekyll-style `include`. Liquid itself comes from `python-liquid`, pinned below 3 in `tools/requirements.txt` because version 3 dropped `Environment.add_filter`. The real build (Bundler, Jekyll `~> 4.4`) runs in CI, followed by an internal link check with `html-proofer` (see `.github/workflows/site.yml` and `Gemfile`).

## Consequences

- `python -m pytest tools/tests -q` needs no Ruby; two tests need Node, and the browser-based style tests use headless Chrome.
- Two renderers exist, so a difference between them is possible. CI is the arbiter: it builds with the real Jekyll and probes the five public pages for the commit marker.
- The pin `python-liquid>=2,<3` is a maintenance item: it exists because a first CI run failed without it.

## Alternatives considered

Running only the real build in CI, which would leave the data and templates untested locally.
