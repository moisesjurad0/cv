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
footer:!!document.querySelector('.site-footer'),
flush:{about:[r('#about h2'),r('#about .field-text')],featured:[r('#featured h2'),r('#featured ul')],skills:[r('#skills h2'),r('#skills .chips')],
languages:[r('#languages h2'),r('#languages ul')]},dateLine:(function(){var i=document.querySelector('#experience .experience-item');if(!i||!i.querySelector('h3')||!i.querySelector('.date'))return null;var h=i.querySelector('h3').getBoundingClientRect(),d=i.querySelector('.date').getBoundingClientRect();return {h3X:h.left,h3Y:h.top,dateX:d.left,dateY:d.top};}())};
var o=document.createElement('pre');o.id='__out';o.textContent=JSON.stringify(out);document.body.appendChild(o);}());</script>"""

# (label, window width, phone: the coarse-pointer rules forced on)
WINDOWS = [("wide", 1280, False), ("narrow", 412, False), ("icon", 1100, False), ("under", 900, False), ("phone", 800, True)]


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
def test_the_long_text_is_wider_than_the_short_cv_column(geo, dark):
    # Moi (21-12): the long version follows a real LinkedIn profile, not the A4 grid: text spans the sheet.
    short, long_ = geo["short", "wide", dark]["bullets"], geo["long", "wide", dark]["bullets"]
    assert long_["x"] < short["x"] and long_["w"] > short["w"]

def test_positions_are_divided_by_a_quiet_line(geo):
    seps = geo["long", "wide", False]["separators"]
    assert len(seps) > 5
    assert seps[0][0] == "none", "no line above the first position"
    bare = [s for s in seps[1:] if s != ["dotted", "1px"]]
    assert len(bare) == 1 and bare[0][0] == "none", "only the first role of the one company group has none: the group has it"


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


@THEMES
@pytest.mark.parametrize("label", ["wide", "narrow"])
def test_sections_without_dates_span_the_full_width_like_their_title(geo, dark, label):
    # Moi (21-12): «la seccion About se ve mal con ese huecaso en el lado izquierdo», «Featured tambien».
    if dark and label != "wide":
        pytest.skip("dark is measured at the wide window")
    long_ = geo["long", label, dark]
    for name, (title, body) in long_["flush"].items():
        assert abs(title["x"] - long_["name"]["x"]) <= 2, f"{name}: the title sits {title['x'] - long_['name']['x']:.0f}px right of the sheet's left edge"
        assert abs(body["x"] - title["x"]) <= 2, f"{name}: content starts {body['x'] - title['x']:.0f}px right of its title"


@THEMES
def test_each_role_has_its_dates_under_it_and_no_side_column(geo, dark):
    line = geo["long", "wide", dark]["dateLine"]
    assert line["dateY"] > line["h3Y"] + 10 and abs(line["dateX"] - line["h3X"]) <= 2, line
