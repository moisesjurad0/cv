"""The two versions link to each other with a pill that never covers the page."""
import re

import csskit
from conftest import REPO

SHEET_PX = 210 / 25.4 * 96  # the A4 sheet of the short CV, 210mm


def _read(rel):
    return (REPO / rel).read_text(encoding="utf-8")


def _px(value):
    return float(re.fullmatch(r"(-?[\d.]+)px", value).group(1))


def _max_width_blocks(css):
    """{max-width in px: block body} of the screen media queries."""
    out = {}
    for prelude, body in csskit.at_blocks(css):
        m = re.search(r"max-width:\s*(\d+)px", prelude)
        if m and "screen" in prelude:
            out[int(m.group(1))] = out.get(int(m.group(1)), "") + body
    return out


# ---- the pill on the short CV ----------------------------------------------------

def test_short_cv_links_to_the_linkedin_version_after_the_sheet():
    html = _read("index.html")
    nav = re.search(r'<nav class="version-nav".*?</nav>', html, re.S).group(0)
    assert html.index("</main>") < html.index(nav)
    assert "Full version" not in html and "&rarr;" not in nav
    assert re.search(r'<span class="version-switch-label">LinkedIn version</span>', nav)
    assert 'title="Full career history, LinkedIn-style"' in nav
    assert "<svg" in nav and 'aria-hidden="true"' in nav
    assert 'href="{{ site.full_version_path | relative_url }}"' in nav


def test_pill_is_fixed_bottom_right_and_36px_tall():
    pill = csskit.declarations(csskit.without_at_blocks(_read("assets/cv/cv.css")), ".version-switch")
    assert (pill["position"], pill["right"], pill["bottom"], pill["height"]) == ("fixed", "16px", "16px", "36px")
    assert pill["color"] == "var(--accent)" and pill["background"] == "var(--bg-sheet)"
    assert "clamp(" not in " ".join(pill.values()) and "vw" not in pill["height"]


def test_pill_shrinks_to_an_icon_below_1200_and_keeps_its_label_for_screen_readers():
    blocks = _max_width_blocks(_read("assets/cv/cv.css"))
    assert sorted(blocks) == [939, 1199]
    icon = csskit.declarations(blocks[1199], ".version-switch")
    assert (icon["width"], icon["padding"]) == ("36px", "0")
    label = csskit.declarations(blocks[1199], ".version-switch-label")
    assert label.get("display") != "none" and label.get("visibility") != "hidden"
    assert (label["position"], label["width"], label["overflow"]) == ("absolute", "1px", "hidden")


def test_pill_leaves_the_flow_only_while_the_margin_can_hold_it():
    css = _read("assets/cv/cv.css")
    base = csskit.declarations(csskit.without_at_blocks(css), ".version-switch")
    blocks = _max_width_blocks(css)
    icon_width = _px(csskit.declarations(blocks[1199], ".version-switch")["width"])
    # Narrowest window of the icon state: the margin beside the sheet must hold offset + circle.
    margin = (940 - SHEET_PX) / 2
    assert margin - _px(base["right"]) - icon_width > 0
    under = csskit.declarations(blocks[939], ".version-switch")
    assert under["position"] == "static"
    assert under["width"] == "auto", "the label comes back under the sheet"
    nav = csskit.declarations(blocks[939], ".version-nav")
    assert nav["width"] == "210mm" and nav["justify-content"] == "flex-end"


def test_pill_has_a_keyboard_focus_ring():
    ring = csskit.declarations(csskit.without_at_blocks(_read("assets/cv/cv.css")), ".version-switch:focus-visible")
    assert ring["outline"] == "2px solid var(--accent)"


def test_fake_site_nav_is_never_part_of_the_documented_cv():
    # The viewer copies only <main>; the pill must stay outside it.
    html = _read("index.html")
    main = re.search(r'<main class="resume-container".*?</main>', html, re.S).group(0)
    assert "version-switch" not in main


# ---- the mirror pill on the full version ------------------------------------------

def test_full_version_links_back_to_the_one_page_cv():
    html = _read("_layouts/default.html")
    nav = re.search(r'<nav class="version-nav[^"]*".*?</nav>', html, re.S).group(0)
    assert re.search(r'<span class="version-switch-label">One-page CV</span>', nav)
    assert 'href="{{ \'/\' | relative_url }}"' in nav
    assert html.index("{{ content }}") < html.index(nav) < html.index("{% include footer.html %}")
    assert "version-switch" not in _read("_layouts/print.html")


def test_full_version_pill_is_hidden_on_paper():
    css = _read("_sass/_print.scss")
    assert re.search(r"\.version-nav,\s*\.version-switch,[^{]*\{\s*display:\s*none\s*!important", css)


def test_full_version_pill_has_the_same_three_states():
    css = _read("_sass/_base.scss")
    pill = csskit.declarations(csskit.without_at_blocks(css), ".version-switch")
    assert (pill["position"], pill["right"], pill["bottom"], pill["height"]) == ("fixed", "16px", "16px", "36px")
    blocks = _max_width_blocks(css)
    assert len(blocks) == 2
    icon_from, flow_from = sorted(blocks, reverse=True)
    assert csskit.declarations(blocks[icon_from], ".version-switch")["width"] == "36px"
    assert csskit.declarations(blocks[flow_from], ".version-switch")["position"] == "static"
    # Orbit's page is 1000px wide: the circle must fit beside it at the narrowest floating window.
    assert (flow_from + 1 - 1000) / 2 - 16 - 36 > 0


def test_orbit_theme_is_not_themed_yet():
    sass = [p for p in (REPO / "_sass").rglob("*.scss")] + [REPO / "assets" / "css" / "main.scss"]
    assert all("prefers-color-scheme" not in p.read_text(encoding="utf-8") for p in sass)
