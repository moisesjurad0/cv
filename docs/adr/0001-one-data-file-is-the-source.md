# ADR 0001: One data file is the source of every CV text

- Status: Accepted
- Date: 2026-12-21

## Context

The CV used to live in three data files (`data.yml`, `linkedin.yml` and the summary part of `cv.yml`), so the same fact could be written in more than one place. The site needs a one-page A4 CV and a long version for LinkedIn that must agree.

## Decision

`_data/profile.yml` is the single source, one record per position, certification, project and so on, shaped like LinkedIn's editor. `_data/cv.yml` is only the layout of the one-page CV: a list of ids of blocks of `profile.yml`. A block may carry a `short:` override next to its long text; without one the one-page CV uses the long text. The long data never reads `cv.yml` or any `short:`. A value of `null` means only the owner knows it: it is never published.

## Consequences

- A text is edited in one place; both versions follow.
- `tools/check_profile.py` can check one schema, the LinkedIn limits (`_data/linkedin_limits.yml`) and every reference of `cv.yml`.
- `tools/tests/test_migration.py` compares every text of the old files, byte for byte, against `tools/tests/fixtures/legacy_manifest.json`. When the content is edited on purpose, that manifest and the short CV fixture are updated in the same commit.
- A test renders the long profile with `cv.yml` and every `short:` removed and compares it, so the rule "the long version never reads the short one" cannot rot.

## Alternatives considered

Keeping the three files, which is what the migration replaced.
