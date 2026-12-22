"""The public addresses stay the same: /cv/, /cv/linkedin-version/ (+ /print), /cv/full/ (+ /print) and the 404."""
import re
import subprocess

import pytest
import yaml

import jekyll_lite
from conftest import REPO

SITE = "https://moisesjurad0.github.io"
BASE = "/cv"
FULL = "/linkedin-version/"


@pytest.fixture(scope="module")
def pages():
    return jekyll_lite.build(REPO)


def _config():
    return yaml.safe_load((REPO / "_config.yml").read_text(encoding="utf-8"))


def test_config_keeps_the_published_address():
    cfg = _config()
    assert (cfg["url"], cfg["baseurl"], cfg["full_version_path"]) == (SITE, BASE, FULL)


def test_the_site_builds_exactly_these_pages(pages):
    assert sorted(pages) == ["/", "/404.html", "/full/", "/full/print", "/linkedin-version/", "/linkedin-version/print"]


def test_no_page_leaves_liquid_unresolved(pages):
    for permalink, html in pages.items():
        assert "{{" not in html and "{%" not in html, permalink


@pytest.mark.parametrize("permalink, target", [
    ("/full/", BASE + FULL),
    ("/full/print", BASE + FULL + "print"),
])
def test_old_addresses_redirect_to_the_new_ones(pages, permalink, target):
    html = pages[permalink]
    assert f'<meta http-equiv="refresh" content="0; url={target}">' in html
    assert f'<link rel="canonical" href="{SITE}{target}">' in html
    assert f'location.replace("{target}" + location.search + location.hash)' in html
    assert f'<a href="{target}">' in html, "a plain link for browsers without refresh or scripts"
    assert '<meta name="robots" content="noindex">' in html


def test_stubs_are_static_pages_without_layout():
    for stub in ("full/index.html", "full/print.html"):
        front = (REPO / stub).read_text(encoding="utf-8").split("---")[1].splitlines()
        assert "layout: null" in front


def test_the_short_cv_points_at_the_full_profile(pages):
    assert 'class="version-switch" href="/cv/linkedin-version/"' in pages["/"]


def test_the_full_profile_points_back_at_the_one_page_cv(pages):
    assert 'href="/cv/"' in pages["/linkedin-version/"]


def test_no_reference_to_the_old_address_is_left():
    stale = re.compile(r"/full/|/cv/full\b|`full/`")
    allowed = {"full/index.html", "full/print.html"}
    tracked = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, text=True, cwd=REPO, check=True).stdout.split()
    texts = [f for f in tracked if f.endswith((".html", ".yml", ".md", ".js", ".css")) and not f.startswith("tools/tests/")
             and f not in allowed]
    hits = [f"{f}:{n}" for f in texts for n, line in enumerate((REPO / f).read_text(encoding="utf-8").splitlines(), 1)
            if stale.search(line) and "redirect" not in line.lower()]
    assert hits == []


def test_no_page_carries_a_footer_with_the_owner_or_the_release():
    # Moi (21-12): «abajo dice Moisés Jurado · main, como una marca de registrado ... no quiero que se vea como un repo».
    pages = jekyll_lite.build(REPO, config={"release": "main"})
    for permalink in ("/", "/linkedin-version/", "/linkedin-version/print"):
        html = pages[permalink]
        assert "site-footer" not in html and "\u00a9" not in html and "&copy;" not in html, permalink
        assert "&middot; main" not in html and "· main" not in html, permalink


def test_every_public_page_carries_the_commit_marker_the_smoke_test_reads(pages):
    for permalink in ("/", "/linkedin-version/", "/linkedin-version/print", "/full/", "/full/print"):
        assert '<meta name="build-commit" content="dev">' in pages[permalink], permalink


def test_the_marker_is_the_configured_commit():
    pages = jekyll_lite.build(REPO, config={"build_commit": "abc1234"})
    assert all('<meta name="build-commit" content="abc1234">' in pages[p] for p in ("/", "/full/", "/linkedin-version/"))
