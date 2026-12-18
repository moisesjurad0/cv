# CV of Moises Jurado

Two versions of the same CV, built with Jekyll and served by GitHub Pages:

| Version | URL | Source |
|---|---|---|
| One page (A4, the default) | `/cv/` | `_data/cv.yml`, `index.html`, `assets/cv/cv.css` |
| Full, LinkedIn-sourced | `/cv/linkedin-version/` | `_data/data.yml` (Orbit theme) |

`_data/linkedin.yml` holds what LinkedIn needs beyond that text: headline options, top skills and the Featured plan.

The one-page version must print as exactly one A4 page. Check it after every edit: build the site and print `/cv/` to PDF.

Colours live in `assets/cv/theme.css`: a light set for screen and paper, and a dark set inside `@media screen and (prefers-color-scheme: dark)`. The one-page CV, the documented CV and the 404 page follow the system theme, and a print or a PDF always comes out white, because paper is not `screen`. `cv.css`, `deadlink.css` and `tools/viewer.css` use only those variables (a test fails on any other colour, and on any text below 4.5 contrast). Supporting documents carry the class `paper` and stay white in both themes. The full version (Orbit) is not themed yet.

The two versions link to each other with a pill fixed at the bottom-right (`.version-switch`), hidden on paper. On the one-page CV it shows icon and label from 1200 px of window width, only the icon from 940 px, and below that it stops floating and sits under the sheet, since no margin is left to hold it. The full version has the same pill, "One-page CV", with its own widths in `_sass/_base.scss`.

The address of the full version is set by `full_version_path` in `_config.yml`, the folder `linkedin-version/` and its two permalinks. Its first address still works: the two pages in the folder `full` redirect `/cv/full/` and `/cv/full/print` to the new one with a meta refresh, a canonical link and `location.replace` (GitHub Pages cannot answer with a 301).

## Documented CV (private links)

A third version: the one-page CV followed by supporting documents, easy to print. It lives in this public repo but only as encrypted data (`documentado/docs.enc`, `documentado/links.enc`, AES-256-GCM). Each recipient gets a secret link `https://moisesjurad0.github.io/cv/d/<id>/#k=<key>`; the key is in the URL fragment, so it never reaches the server.

Setup: `python -m pip install -r tools/requirements.txt`, and put `CV_DOC_MASTER_KEY` (base64, 32 bytes) in the environment (or pass `--env-file`). Run everything as `python -I tools/cvdoc.py ...`.

```
cvdoc.py doc add scan.png            # .html, .png/.jpg/.gif/.webp or .txt; images are embedded
cvdoc.py doc list | doc remove <id>
cvdoc.py link add --para "Acme HR" --comentario "interview 12-Jan" --vence 2027-02-01
cvdoc.py link list                   # para, comentario, vence, status and the full URL
cvdoc.py link revoke <id>
```

Commit only `documentado/*.enc`; keep plaintext documents out of the repo (`documentado/plain/` is ignored).

Expiry: `vence` is inclusive, in Lima time (UTC-5). The workflow (`.github/workflows/pages.yml`) runs on every push to `master`, daily at 06:00 Lima and on demand; it builds Jekyll, runs `cvdoc.py build` and deploys. Expired and revoked links are simply not generated, so their URLs return 404, and `404.html` shows the message and redirects to the short CV after about 8 seconds. Run `link prune` to also delete expired entries from `links.enc`. After `link add` or `link revoke`, commit and push to publish the change.

Settings (once): the workflow reads `CV_DOC_MASTER_KEY` from the `github-pages` environment (Settings > Environments > github-pages > Environment secrets), with deployment branches limited to `master`, so a run from another branch cannot read it. Pages source must be "GitHub Actions". A `keepalive` job re-enables the workflow on each scheduled run so GitHub's 60-day inactivity pause on schedules never starts.

Tests: `python -m pytest tools/tests -q` (needs Node for the WebCrypto cross-check).

## Credits

The full version uses the Orbit theme, designed by Xiaoying Riley at [3rd Wave Media](http://themes.3rdwavemedia.com/) and ported to Jekyll by [sharu725](https://github.com/sharu725). The theme's license terms are in `LICENSE.md`.

To build the site locally, use the `docker-compose.yml` in this folder: `docker compose up`, then open `http://localhost:4000/cv/`.