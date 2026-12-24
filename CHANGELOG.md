# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The repository has no tagged release yet, so everything so far sits under Unreleased.

## [Unreleased]

### Added
- The CV site: a one-page A4 CV and a long LinkedIn-style version, both built from `_data/profile.yml` (single source) and `_data/cv.yml` (layout of the one page).
- Data check (`tools/check_profile.py`) with LinkedIn limits and a test suite that renders the site offline.
- Documented CV: encrypted documents and per-recipient secret links (`tools/cvdoc.py`).
- GitHub Actions workflow `site.yml`: check, package, deploy, smoke, release, weekly external-link check, keepalive.
- The long version on the same sheet as the one-page CV, with the "LinkedIn version" / "A4 version" pills.
- Consecutive roles at one company are grouped and show how long each lasted.
- Documentation: README in English and Spanish, design overview, decision records, guide, community files and issue templates.

### Fixed
- CI: `python-liquid` is pinned below 3, whose `Environment` dropped `add_filter`.

[Unreleased]: https://github.com/moisesjurad0/cv/commits/main
