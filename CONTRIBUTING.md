# Contributing

Thanks for helping. This repository is one person's CV built as code, so the most useful contributions improve the code, the checks and the docs. The CV text itself (`_data/profile.yml`, `_data/cv.yml`) is the author's.

## Ways to contribute

- **Bug reports**: a page that renders badly, a check that lets something slip, a link that is dead.
- **Checks**: a test or a data rule that would have caught a real mistake. Say which one.
- **Docs and translations** of the README.
- **Small fixes** to the templates or styles. Open an issue first for anything larger.

## Ground rules

1. **Do not add personal data** to issues, tests or fixtures: no emails, phone numbers, ids or private links.
2. **The data stays in one place.** Texts live in `_data/profile.yml`; `_data/cv.yml` only references blocks of it ([ADR 0001](docs/adr/0001-one-data-file-is-the-source.md)).
3. **Colours and weights come from the variables** in `assets/cv/theme.css`; a test fails on any other colour ([ADR 0003](docs/adr/0003-theme-follows-the-system-paper-stays-white.md)).
4. **Never commit plaintext documents or keys.** Only `documentado/*.enc` belongs in the repository ([ADR 0004](docs/adr/0004-documented-cv-as-encrypted-data.md)).
5. English is the primary language of the code and docs.

## Development

```bash
python -m pip install -r tools/requirements.txt
python -I tools/check_profile.py          # data check
python -m pytest tools/tests -q           # needs Node for two tests; no Ruby needed
bundle exec jekyll serve                  # optional: the real build
```

Tests come first: write the failing test, watch it fail, then make it pass. When the CV content is edited on purpose, update the fixtures in `tools/tests/fixtures/` in the same commit.

## Pull requests

- Use [conventional commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
- One focused change per PR. Update `CHANGELOG.md` under `[Unreleased]`.
- Fill in the PR template.

By contributing you agree your contribution is licensed under the [MIT License](LICENSE) and that you follow the [Code of Conduct](CODE_OF_CONDUCT.md).
