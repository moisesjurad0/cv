# ADR 0005: Moved pages redirect with a meta refresh

- Status: Accepted
- Date: 2026-12-21

## Context

The long version first lived at `/full/` and now lives at `/linkedin-version/`. Old links must keep working, so the old address redirects. GitHub Pages cannot answer a 301.

## Decision

`full/index.html` and `full/print.html` are small pages that combine a `<meta http-equiv="refresh">`, a canonical link and `location.replace`, and read the target from `full_version_path` in `_config.yml`. The `noindex` robots meta keeps them out of search.

## Consequences

- One value in `_config.yml` moves the target; the two redirect pages follow it.
- The redirect is a page load, not an HTTP status; clients that do not run a browser engine see a link instead.

## Alternatives considered

A 301 response, which GitHub Pages cannot serve.
