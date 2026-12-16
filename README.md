# CV of Moises Jurado

Two versions of the same CV, built with Jekyll and served by GitHub Pages:

| Version | URL | Source |
|---|---|---|
| One page (A4, the default) | `/cv/` | `_data/cv.yml`, `index.html`, `assets/cv/cv.css` |
| Full, LinkedIn-sourced | `/cv/full/` | `_data/data.yml` (Orbit theme) |

`_data/linkedin.yml` holds what LinkedIn needs beyond that text: headline options, top skills and the Featured plan.

The one-page version must print as exactly one A4 page. Check it after every edit: build the site and print `/cv/` to PDF.

The address of the full version is set by `full_version_path` in `_config.yml`, the folder `full/` and its two permalinks.

## Credits

The full version uses the Orbit theme, designed by Xiaoying Riley at [3rd Wave Media](http://themes.3rdwavemedia.com/) and ported to Jekyll by [sharu725](https://github.com/sharu725). The theme's license terms are in `LICENSE.md`.

To build the site locally, use the `docker-compose.yml` in this folder: `docker compose up`, then open `http://localhost:4000/cv/`.