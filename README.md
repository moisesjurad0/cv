<div align="center">

<img src="docs/logo.svg" width="96" alt="cv mark">

# cv

**Two versions of one CV, from one data file.**
A one-page A4 CV and a long LinkedIn-style version, both built by Jekyll and served by GitHub Pages from the same YAML.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Jekyll](https://img.shields.io/badge/Jekyll-GitHub%20Pages-CC0000.svg)](https://jekyllrb.com)
[![Site](https://github.com/moisesjurad0/cv/actions/workflows/site.yml/badge.svg)](https://github.com/moisesjurad0/cv/actions/workflows/site.yml)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

English | [Español](README.es.md)

</div>

---

## Why

A CV that lives in two places drifts: the page says one thing, the LinkedIn profile another, and nobody remembers which is right. Here every text lives once, in `_data/profile.yml`, shaped like LinkedIn's editor. The one-page CV and the long version are both views of that file.

> One source of truth, two sheets. To change a text, edit one record.

## How it works

```mermaid
flowchart LR
    P["_data/profile.yml<br/>the single source"] --> L["/cv/linkedin-version/<br/>long version<br/>every field"]
    P --> S["/cv/<br/>one-page A4<br/>blocks picked by id"]
    C["_data/cv.yml<br/>layout of the one page"] --> S
    F["/cv/full/<br/>old address"] -. redirect, meta refresh .-> L
```

`cv.yml` is only a list of ids of blocks of `profile.yml`; a block can carry a `short:` override for the one-page sheet. The long data never reads `cv.yml` or any `short:`.

| Version | URL | What it is |
|---|---|---|
| One page (A4, the default) | `/cv/` | built from references to blocks of the full data |
| Long version (LinkedIn version) | `/cv/linkedin-version/` (and `/print`) | every field, with a character counter and a Copy button |

## Quick start

Needs Python 3 (Node for two tests; Ruby only for the real build, which CI runs).

```bash
python -m pip install -r tools/requirements.txt
python -I tools/check_profile.py          # schema, limits, references of the one-page CV; exit 1 on a problem
python -m pytest tools/tests -q           # renders the site offline, no Ruby needed
bundle exec jekyll serve                  # optional: the real build, then print /cv/ to PDF
```

The one-page version must print as exactly one A4 page: print `/cv/` to PDF after every edit that changes its text.

## FAQ

**Does it collect anything?**
No analytics and no forms. The pages load the Outfit and Inter fonts from Google Fonts (`_includes/fonts.html`); the rest is served from this site.

**What is the documented CV?**
A third version: the one-page CV followed by supporting documents. It is published only as encrypted data, and each recipient gets a secret link that can expire or be revoked. See [docs/documented-cv.md](docs/documented-cv.md).

**Does it follow the system theme?**
Yes: light or dark on screen, and always white on paper. See [docs/guide.md](docs/guide.md#look).

**When should I not use it?**
If you only need one CV and no LinkedIn text to paste, a single document is simpler. This repository holds one person's CV: the content is his, so you can fork the code, not the text.

## Documentation

- [docs/design/overview.md](docs/design/overview.md): goals, requirements, architecture, failure modes, how it is tested
- [docs/adr/](docs/adr/): why it is built this way (0001 to 0005)
- [docs/guide.md](docs/guide.md): where the content lives, checks, look, pipeline
- [docs/documented-cv.md](docs/documented-cv.md): the encrypted private links
- [CONTRIBUTING](CONTRIBUTING.md) · [SECURITY](SECURITY.md) · [CHANGELOG](CHANGELOG.md)

## Contributing

Issues and pull requests that improve the code, the checks or the docs are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## About the author

**Moises Jurado** is a Python, backend and DevOps engineer. This is his CV, built as code so that it is tested like code.

[![LinkedIn](https://img.shields.io/badge/LinkedIn-moisesjurad0-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/moisesjurad0/)
[![Credly](https://img.shields.io/badge/Credly-certifications-FF6B00?logo=credly&logoColor=white)](https://www.credly.com/users/moisesjurad0)
[![GitHub](https://img.shields.io/badge/GitHub-moisesjurad0-181717?logo=github&logoColor=white)](https://github.com/moisesjurad0)

**Also by the same author:** [design-and-ship](https://github.com/moisesjurad0/design-and-ship) · [panoptic-board](https://github.com/moisesjurad0/panoptic-board) · [portfolio](https://github.com/moisesjurad0/moisesjurad0.github.io)

## License

Code: [MIT](LICENSE) © Moises Jurado. The content of the CV is the author's own and is not covered by it.
