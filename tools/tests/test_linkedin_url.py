"""The full version lives at /linkedin-version/; its first address, /full/, redirects there."""
import re
import subprocess

import pytest

from conftest import REPO

NEW_PATH = "/linkedin-version/"
SITE = "https://moisesjurad0.github.io"


def _read(rel):
    return (REPO / rel).read_text(encoding="utf-8")


def _config(key):
    return re.search(rf"^{key}:\s*'([^']*)'", _read("_config.yml"), re.M).group(1)


def _render(text):
    """Resolve the few Liquid URL expressions these pages use, the way Jekyll does."""
    base, full = _config("baseurl"), _config("full_version_path")
    table = {
        "{{ site.full_version_path | relative_url }}": base + full,
        "{{ site.full_version_path | absolute_url }}": _config("url") + base + full,
        "{{ site.full_version_path | append: 'print' | relative_url }}": base + full + "print",
        "{{ site.full_version_path | append: 'print' | absolute_url }}": _config("url") + base + full + "print",
        "{{ '/' | relative_url }}": base + "/",
    }
    for expr, value in table.items():
        text = text.replace(expr, value)
    return text


def _front_matter(rel):
    return re.match(r"---\n(.*?)\n---\n", _read(rel), re.S).group(1)


def test_config_points_the_full_version_to_linkedin_version():
    assert _config("full_version_path") == NEW_PATH


def test_full_version_pages_moved_with_their_permalinks():
    assert "layout: default" in _front_matter("linkedin-version/index.html")
    assert "permalink: /linkedin-version/" in _front_matter("linkedin-version/index.html").splitlines()
    assert "layout: print" in _front_matter("linkedin-version/print.html")
    assert "permalink: /linkedin-version/print" in _front_matter("linkedin-version/print.html").splitlines()
    assert "{% include experiences.html %}" in _read("linkedin-version/index.html")
    assert "{% include experiences.html %}" in _read("linkedin-version/print.html")


@pytest.mark.parametrize("stub, permalink, target", [
    ("full/index.html", "/full/", "/cv/linkedin-version/"),
    ("full/print.html", "/full/print", "/cv/linkedin-version/print"),
])
def test_old_addresses_redirect_to_the_new_ones(stub, permalink, target):
    front, html = _front_matter(stub).splitlines(), _render(_read(stub))
    assert "layout: null" in front and f"permalink: {permalink}" in front
    assert "{{" not in html and "{%" not in html, "unresolved Liquid: the stub must stay static"
    assert f'<meta http-equiv="refresh" content="0; url={target}">' in html
    assert f'<link rel="canonical" href="{SITE}{target}">' in html
    assert f'location.replace("{target}" + location.search + location.hash)' in html
    assert f'<a href="{target}">' in html, "a plain link for browsers without refresh or scripts"
    assert '<meta name="robots" content="noindex">' in html


def test_print_buttons_follow_the_new_address():
    html = _render(_read("_layouts/default.html"))
    assert html.count('data-print-url="/cv/linkedin-version/print"') == 2


def test_no_reference_to_the_old_address_is_left():
    stale = re.compile(r"/full/|/cv/full\b|`full/`")
    allowed = {"full/index.html", "full/print.html"}
    tracked = subprocess.run(["git", "ls-files"], capture_output=True, text=True, cwd=REPO, check=True).stdout.split()
    texts = [f for f in tracked if f.endswith((".html", ".yml", ".md", ".js", ".scss", ".css"))
             and not f.startswith(("assets/plugins/", "tools/tests/")) and f not in allowed]
    hits = [f"{f}:{n}" for f in texts for n, line in enumerate(_read(f).splitlines(), 1)
            if stale.search(line) and "redirect" not in line.lower()]
    assert hits == []




def test_both_pills_resolve_to_the_right_pages():
    assert 'class="version-switch" href="/cv/linkedin-version/"' in _render(_read("index.html"))
    assert 'class="version-switch" href="/cv/"' in _render(_read("_layouts/default.html"))
