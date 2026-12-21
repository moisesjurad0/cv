"""The two versions link to each other with a pill that never covers the page."""
import re

import csskit
import jekyll_lite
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

def test_short_cv_links_to_the_full_profile_after_the_sheet():
    html = jekyll_lite.build(REPO)["/"]
    nav = re.search(r'<nav class="version-nav".*?</nav>', html, re.S).group(0)
    assert html.index("</main>") < html.index(nav)
    assert re.search(r'<span class="version-switch-label">Full profile</span>', nav)
    assert 'title="Every position, as on the full profile"' in nav
    assert "<svg" in nav and 'aria-hidden="true"' in nav
    assert "LinkedIn" not in nav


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


def test_the_pill_is_never_part_of_the_documented_cv():
    # The viewer copies only <main>; the pill must stay outside it.
    html = jekyll_lite.build(REPO)["/"]
    main = re.search(r'<main class="resume-container".*?</main>', html, re.S).group(0)
    assert "version-switch" not in main


# ---- the mirror on the full profile -------------------------------------------------

def test_full_profile_has_two_tabs_and_links_back_to_the_one_page_cv():
    html = jekyll_lite.build(REPO)["/linkedin-version/"]
    tabs = re.search(r'<nav class="tabs"[^>]*>(.*?)</nav>', html, re.S).group(1)
    assert re.search(r'<a href="/cv/">One-page CV</a>', tabs)
    assert re.search(r'<a href="/cv/linkedin-version/" aria-current="page">Full profile</a>', tabs)


def test_full_profile_hides_tabs_and_tools_on_paper():
    css = _read("assets/cv/profile.css")
    blocks = [body for prelude, body in csskit.at_blocks(css) if "print" in prelude]
    assert len(blocks) == 1
    for selector in (".tabs", ".tool"):
        assert csskit.declarations(blocks[0], selector)["display"] == "none"
    assert csskit.declarations(blocks[0], "body")["background"] == "#fff"


def test_clean_view_hides_the_tools_and_the_work_view_shows_them():
    css = csskit.without_at_blocks(_read("assets/cv/profile.css"))
    for hidden in (".tool", ".edit-only"):
        assert csskit.declarations(css, hidden)["display"] == "none", hidden
        shown = csskit.declarations(css, f'[data-mode="edit"] {hidden}')
        assert shown["display"] not in ("none", None), hidden
