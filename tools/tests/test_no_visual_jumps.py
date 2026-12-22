"""Switching between the A4 version and the LinkedIn version must not make anything jump.

Moi (21-12): «la palabra Moisés Jurado se mueve un poquito a la derecha cuando voy a la versión larga», «el tamaño del
botón LinkedIn version y A4 version es distinto», «no quiero que haya saltos visuales». Both pages are built, opened
in headless Chrome at several window widths and in both themes, and the geometry of what the eye anchors on is
compared: the name, the side padding, the text column, the pill and the height of the A4 sheet.
"""
import html as html_lib
import json
import re
import shutil
import subprocess

import pytest

import jekyll_lite
from conftest import REPO
from test_long_looks_like_short import DARK_BLOCK, _chrome

COARSE = " and (pointer: coarse)"
PROBE = """<script>(function(){function r(s){var e=document.querySelector(s);if(!e)return null;var b=e.getBoundingClientRect(),
k=document.querySelector('.resume-container').getBoundingClientRect();return {x:b.left-k.left,y:b.top-k.top,w:b.width,h:b.height};}
function cs(s,p){var e=document.querySelector(s);return e?getComputedStyle(e)[p]:null;}
var items=[].slice.call(document.querySelectorAll('#experience .experience-item'));
var out={name:r('main h1'),pill:r('.version-switch'),sheet:r('.resume-container'),
pillLabelFits:(function(){var l=document.querySelector('.version-switch-label');return !l||l.clientWidth<=1||l.scrollWidth<=l.clientWidth+1;}()),
headPadding:[cs('.sidebar, .profile-head','paddingLeft'),cs('.sidebar, .profile-head','paddingTop')],
gutter:getComputedStyle(document.documentElement).scrollbarGutter,
prose:r('.main-content > p, #about .field-text'),bullets:r('.experience-item ul, .experience-item .field-text.bullets'),
weights:{h1:cs('main h1','fontWeight'),h3:cs('.exp-header h3','fontWeight'),company:cs('.company','fontWeight'),
skillTitle:cs('.skill-title','fontWeight')},
separators:items.map(function(e){var c=getComputedStyle(e);return [c.borderTopStyle,c.borderTopWidth];}),
footer:!!document.querySelector('.site-footer')};
var o=document.createElement('pre');o.id='__out';o.textContent=JSON.stringify(out);document.body.appendChild(o);}());</script>"""

# (label, window width, phone: the coarse-pointer rules forced on)
WINDOWS = [("wide", 1280, False), ("icon", 1100, False), ("under", 900, False), ("phone", 800, True)]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    built = jekyll_lite.build(REPO, config={"baseurl": "."})
    theme = (REPO / "assets" / "cv" / "theme.css").read_text(encoding="utf-8")
    cv = (REPO / "assets" / "cv" / "cv.css").read_text(encoding="utf-8")
    assert theme.count(DARK_BLOCK) == 1 and COARSE in cv
    roots = {}
    for dark in (False, True):
        for phone in (False, True):
            root = tmp_path_factory.mktemp(f"{'dark' if dark else 'light'}{'-phone' if phone else ''}")
            shutil.copytree(REPO / "assets", root / "assets")
            (root / "assets" / "cv" / "theme.css").write_text(
                theme.replace(DARK_BLOCK, "@media screen" if dark else "@media not all"), encoding="utf-8")
            (root / "assets" / "cv" / "cv.css").write_text(cv.replace(COARSE, "") if phone else cv, encoding="utf-8")
            for page, key in (("short", "/"), ("long", "/linkedin-version/")):
                html = re.sub(r"<link[^>]+fonts\.(googleapis|gstatic)\.com[^>]*>", "", built[key])
                (root / f"{page}.html").write_text(html.replace("</body>", PROBE + "</body>"), encoding="utf-8")
            roots[dark, phone] = root
    return roots


def _probe(root, page, width):
    cmd = [_chrome(), "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           f"--user-data-dir={root / ('profile-' + page + str(width))}", f"--window-size={width},900",
           "--virtual-time-budget=4000", "--dump-dom", (root / f"{page}.html").as_uri()]
    dom = subprocess.run(cmd, capture_output=True, text=True, timeout=120).stdout
    raw = re.search(r'<pre id="__out">(.*?)</pre>', dom, re.S)
    assert raw, dom[-400:]
    return json.loads(html_lib.unescape(raw.group(1)))


@pytest.fixture(scope="module")
def geo(site):
    out = {}
    for label, width, phone in WINDOWS:
        for page in ("short", "long"):
            out[page, label, False] = _probe(site[False, phone], page, width)
    for page in ("short", "long"):
        out[page, "wide", True] = _probe(site[True, False], page, 1280)
    return out


THEMES = pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])


@THEMES
def test_the_name_sits_at_the_same_place_on_both_sheets(geo, dark):
    short, long_ = geo["short", "wide", dark]["name"], geo["long", "wide", dark]["name"]
    assert (round(long_["x"], 1), round(long_["y"], 1)) == (round(short["x"], 1), round(short["y"], 1))


@THEMES
def test_the_top_left_padding_is_the_same_on_both_sheets(geo, dark):
    assert geo["long", "wide", dark]["headPadding"] == geo["short", "wide", dark]["headPadding"]


@pytest.mark.parametrize("label", [w[0] for w in WINDOWS])
def test_both_pills_have_the_same_size_at_every_width(geo, label):
    short, long_ = geo["short", label, False]["pill"], geo["long", label, False]["pill"]
    assert (round(long_["w"], 1), round(long_["h"], 1)) == (round(short["w"], 1), round(short["h"], 1))
    assert geo["short", label, False]["pillLabelFits"] and geo["long", label, False]["pillLabelFits"]


@pytest.mark.parametrize("label", ["wide", "under", "phone"])
def test_a_labelled_pill_keeps_one_width_whatever_its_label(geo, label):
    # The label is longer on one page («LinkedIn version») than on the other («A4 version»): width is fixed, not auto.
    assert geo["short", label, False]["pill"]["w"] > geo["short", "icon", False]["pill"]["w"]


@THEMES
def test_the_scrollbar_never_moves_the_sheet(geo, dark):
    # The long page scrolls and the short one may not: a reserved gutter keeps the centred sheet still.
    assert geo["short", "wide", dark]["gutter"] == geo["long", "wide", dark]["gutter"] == "stable"


@THEMES
def test_the_long_text_column_has_the_measure_of_the_short_cv(geo, dark):
    short, long_ = geo["short", "wide", dark], geo["long", "wide", dark]
    for key in ("prose", "bullets"):
        assert round(long_[key]["x"]) == round(short[key]["x"]), key
        assert abs(long_[key]["w"] - short[key]["w"]) <= 1, key


def test_positions_are_divided_by_a_quiet_line(geo):
    seps = geo["long", "wide", False]["separators"]
    assert len(seps) > 5
    assert seps[0][0] == "none", "no line above the first position"
    assert all(style == "dotted" and width == "1px" for style, width in seps[1:])


def test_no_footer_on_either_sheet(geo):
    assert not geo["short", "wide", False]["footer"] and not geo["long", "wide", False]["footer"]


def test_dark_text_is_one_step_lighter_than_light_text(geo):
    # Light text on a dark ground blooms (irradiation): the dark theme drops each weight one step.
    light, dark = geo["short", "wide", False]["weights"], geo["short", "wide", True]["weights"]
    assert light == {"h1": "700", "h3": "600", "company": "600", "skillTitle": "600"}
    assert dark == {"h1": "600", "h3": "500", "company": "500", "skillTitle": "500"}


def test_the_dark_short_cv_is_still_exactly_one_a4_page(geo):
    a4 = 297 / 25.4 * 96
    for dark in (False, True):
        assert abs(geo["short", "wide", dark]["sheet"]["h"] - a4) < 1, "dark" if dark else "light"
