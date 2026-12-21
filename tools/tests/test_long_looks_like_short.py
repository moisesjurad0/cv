"""The long version is the same sheet as the one-page CV: same fonts, sizes, colours and themes, only taller.

Both pages are built, opened in headless Chrome (light and dark) and the computed style of equivalent elements is
compared. A fonts <link> is dropped so the test needs no network; the family string is compared all the same.
"""
import html as html_lib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import jekyll_lite
from conftest import REPO

PROPS = ["fontFamily", "fontSize", "lineHeight", "fontWeight", "color", "letterSpacing", "textTransform",
         "backgroundColor", "borderBottomColor", "borderBottomWidth", "boxShadow"]
# (name, selector on the one-page CV, selector on the long version)
PAIRS = [
    ("page", "body", "body"),
    ("sheet", ".resume-container", ".resume-container"),
    ("h1", "main h1", "main h1"),
    ("tagline", ".tagline", ".tagline"),
    ("h2", ".main-content h2:not(.first)", ".main-content h2:not(.first)"),
    ("h3", ".exp-header h3", ".exp-header h3"),
    ("company", ".company", ".company"),
    ("date", ".exp-header .date", ".exp-header .date"),
    ("paragraph", ".main-content > p", "#about .field-text"),
    ("bullet", ".experience-item li", ".experience-item .field-text.bullets"),
    ("contact", ".contact-item a", ".contact-item a"),
    ("pill", ".version-switch", ".version-switch"),
]
PICK = """<script>(function(){var pairs=%s,which=%d,out={};pairs.forEach(function(p){var e=document.querySelector(p[which]);
if(!e){out[p[0]]=null;return;}var c=getComputedStyle(e),r={};%s.forEach(function(k){r[k]=c[k];});out[p[0]]=r;});
out.sheetWidth=getComputedStyle(document.querySelector('.resume-container')).width;out.sheetHeight=document.querySelector('.resume-container').offsetHeight;var o=document.createElement('pre');o.id='__out';o.textContent=JSON.stringify(out);document.body.appendChild(o);}());</script>"""


def _chrome():
    names = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")
    found = os.environ.get("CHROME") or next((shutil.which(n) for n in names if shutil.which(n)), None)
    for guess in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                  r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"):
        found = found or (guess if Path(guess).exists() else None)
    if not found:
        if os.environ.get("CI"):
            pytest.fail("CI must have a Chrome to compare the two versions")
        pytest.skip("no Chrome on this machine")
    return found


DARK_BLOCK = "@media screen and (prefers-color-scheme: dark)"


@pytest.fixture(scope="module")
def sheets(tmp_path_factory):
    """{theme: folder} with both pages and a copy of the stylesheets whose dark block is forced on or off.

    Forcing the media query in the CSS (instead of a browser flag) behaves the same on every Chrome and OS.
    """
    built = jekyll_lite.build(REPO, config={"baseurl": "."})
    theme = (REPO / "assets" / "cv" / "theme.css").read_text(encoding="utf-8")
    assert theme.count(DARK_BLOCK) == 1
    folders = {}
    for name, forced in (("light", "@media not all"), ("dark", "@media screen")):
        root = tmp_path_factory.mktemp(name)
        shutil.copytree(REPO / "assets", root / "assets")
        (root / "assets" / "cv" / "theme.css").write_text(theme.replace(DARK_BLOCK, forced), encoding="utf-8")
        for page, key in (("short", "/"), ("long", "/linkedin-version/")):
            html = re.sub(r"<link[^>]+fonts\.(googleapis|gstatic)\.com[^>]*>", "", built[key])
            html = html.replace("</body>", PICK % (json.dumps(PAIRS), 1 if page == "short" else 2, json.dumps(PROPS)) + "</body>")
            (root / f"{page}.html").write_text(html, encoding="utf-8")
        folders[name] = root
    return folders


def _computed(root, page):
    cmd = [_chrome(), "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           f"--user-data-dir={root / ('profile-' + page)}", "--window-size=1280,900", "--virtual-time-budget=4000",
           "--dump-dom", (root / f"{page}.html").as_uri()]
    dom = subprocess.run(cmd, capture_output=True, text=True, timeout=120).stdout
    raw = re.search(r'<pre id="__out">(.*?)</pre>', dom, re.S)
    assert raw, dom[-400:]
    return json.loads(html_lib.unescape(raw.group(1)))


@pytest.fixture(scope="module")
def styles(sheets):
    return {(n, d): _computed(sheets["dark" if d else "light"], n) for n in ("short", "long") for d in (False, True)}


@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
@pytest.mark.parametrize("name", [p[0] for p in PAIRS])
def test_equivalent_elements_look_the_same_in_both_versions(styles, name, dark):
    short, long_ = styles["short", dark][name], styles["long", dark][name]
    assert short is not None, f"the one-page CV lost {name}"
    assert long_ is not None, f"the long version has no {name}"
    assert long_ == short


@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
def test_the_sheet_is_the_same_a4_width_and_grows_taller(styles, dark):
    assert styles["long", dark]["sheetWidth"] == styles["short", dark]["sheetWidth"]
    assert styles["long", dark]["sheetHeight"] > 2 * styles["short", dark]["sheetHeight"], "several A4 pages, not one"


def test_the_check_can_tell_themes_apart(styles):
    light, dark = styles["long", False]["sheet"], styles["long", True]["sheet"]
    assert light["backgroundColor"] != dark["backgroundColor"], "dark mode did not reach the page: the test is blind"
    assert styles["long", False]["page"]["backgroundColor"] != styles["long", True]["page"]["backgroundColor"]


def test_the_check_can_tell_a_different_size_apart(styles):
    assert styles["short", False]["h1"]["fontSize"] != styles["short", False]["h2"]["fontSize"]
