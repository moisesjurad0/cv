"""Automatic light/dark theme: dark follows the system on screen only; paper and attachments stay white."""
import re

import pytest

import csskit
import cvdoc
from conftest import REPO

CV = REPO / "assets" / "cv"
STYLESHEETS = {
    "theme.css": CV / "theme.css",
    "cv.css": CV / "cv.css",
    "deadlink.css": CV / "deadlink.css",
    "profile.css": CV / "profile.css",
    "viewer.css": REPO / "tools" / "viewer.css",
}
TEXT = ("--primary", "--text-main", "--text-muted", "--accent")
SURFACES = ("--bg-sheet", "--bg-sidebar")
MIN_CONTRAST = 4.5


def _css(name):
    return STYLESHEETS[name].read_text(encoding="utf-8")


def _is_print(prelude):
    return "print" in prelude


def _is_dark(prelude):
    return "prefers-color-scheme" in prelude and "dark" in prelude


def _variables(decls):
    return {k: v for k, v in decls.items() if k.startswith("--")}


def _light():
    return _variables(csskit.declarations(csskit.without_at_blocks(_css("theme.css")), ":root"))


def _dark():
    blocks = [body for prelude, body in csskit.at_blocks(_css("theme.css")) if _is_dark(prelude)]
    assert len(blocks) == 1, "theme.css needs exactly one dark block"
    return _variables(csskit.declarations(blocks[0], ":root"))


THEMES = {"light": _light, "dark": _dark}


def test_csskit_contrast_matches_known_values():
    assert csskit.contrast("#000", "#fff") == pytest.approx(21.0)
    assert csskit.contrast("#2563eb", "#ffffff") == pytest.approx(5.17, abs=0.01)


@pytest.mark.parametrize("name", sorted(STYLESHEETS))
def test_dark_rules_apply_to_screen_only(name):
    for prelude, _ in csskit.at_blocks(_css(name)):
        if "prefers-color-scheme" in prelude:
            assert re.search(r"\bscreen\b", prelude), f"{name}: `@media {prelude}` would also colour the paper"


def test_theme_has_a_dark_block_for_screens():
    preludes = [p for p, _ in csskit.at_blocks(_css("theme.css")) if _is_dark(p)]
    assert preludes and all("screen" in p for p in preludes)


def test_dark_set_defines_the_same_variables_as_the_light_set():
    light, dark = _light(), _dark()
    assert set(TEXT + SURFACES + ("--bg-page", "--line", "--accent-light")) <= set(light)
    assert set(dark) == set(light)


@pytest.mark.parametrize("name", ["cv.css", "deadlink.css", "profile.css", "viewer.css"])
def test_no_loose_colours_outside_theme_and_print(name):
    screen = csskit.without_at_blocks(_css(name), keep=lambda prelude: not _is_print(prelude))
    assert csskit.hex_values(screen) == [], f"{name}: move these colours to theme.css"


@pytest.mark.parametrize("theme", sorted(THEMES))
@pytest.mark.parametrize("surface", SURFACES)
@pytest.mark.parametrize("text", TEXT)
def test_text_contrast_on_sheet_and_sidebar(theme, surface, text):
    colours = THEMES[theme]()
    ratio = csskit.contrast(colours[text], colours[surface])
    assert ratio >= MIN_CONTRAST, f"{theme}: {text} on {surface} is {ratio:.2f}"


@pytest.mark.parametrize("text", TEXT)
def test_dark_text_contrast_on_the_page_background(text):
    # The viewer shows the dead-link message straight on the page background.
    dark = _dark()
    assert csskit.contrast(dark[text], dark["--bg-page"]) >= MIN_CONTRAST


def test_light_set_is_the_palette_the_paper_always_had():
    light = _light()
    assert light["--bg-sheet"] == "#fff"
    assert light["--bg-page"] == "#e2e8f0"
    assert (light["--primary"], light["--accent"], light["--text-main"]) == ("#0f172a", "#2563eb", "#334155")


def test_paper_class_carries_the_light_set():
    light_rule = [sel for sel, decls in csskit.rules(csskit.without_at_blocks(_css("theme.css")))
                  if "--bg-sheet" in decls]
    assert light_rule and ".paper" in [s.strip() for s in light_rule[0].split(",")]
    for _, body in csskit.at_blocks(_css("theme.css")):
        assert ".paper" not in body, "the dark block must not touch .paper"


def test_sheet_page_and_shadow_come_from_variables():
    css = csskit.without_at_blocks(_css("cv.css"))
    assert csskit.declarations(css, "body")["background"] == "var(--bg-page)"
    sheet = csskit.declarations(css, ".resume-container")
    assert sheet["background"] == "var(--bg-sheet)"
    assert sheet["box-shadow"] == "var(--shadow-sheet)"
    assert not re.search(r"^\s*--", css, re.M), "cv.css must not define variables: they live in theme.css"


def test_print_block_keeps_white_paper_and_hides_the_pill():
    blocks = [body for prelude, body in csskit.at_blocks(_css("cv.css")) if _is_print(prelude)]
    assert len(blocks) == 1
    assert csskit.declarations(blocks[0], "body")["background"] == "#fff"
    assert csskit.declarations(blocks[0], ".version-switch")["display"] == "none"
    assert csskit.declarations(blocks[0], ".resume-container")["box-shadow"] == "none"


def test_viewer_print_button_and_attachments_use_variables():
    css = _css("viewer.css")
    assert "var(--bg-sheet)" in csskit.declarations(css, "#toolbar button")["background"]
    assert csskit.declarations(css, ".doc-page")["background"] == "var(--bg-sheet)"


def test_dead_link_colours_come_from_variables():
    css = _css("deadlink.css")
    assert csskit.declarations(css, ".dead-message")["color"] == "var(--primary)"
    assert csskit.declarations(css, ".dead-sub")["color"] == "var(--text-muted)"
    assert csskit.declarations(css, ".dead-bar-fill")["background"] == "var(--accent)"
    assert csskit.declarations(css, ".deadlink-page")["background"] == "var(--bg-sheet)"


@pytest.mark.parametrize("page", ["_layouts/cv.html", "_layouts/profile.html", "404.html"])
def test_pages_load_theme_before_their_own_stylesheet(page):
    html = (REPO / page).read_text(encoding="utf-8")
    own = {"cv.html": "cv.css", "profile.html": "profile.css"}.get(page.rsplit("/", 1)[-1], "deadlink.css")
    assert "'/assets/cv/theme.css' | relative_url" in html
    assert html.index("theme.css") < html.index(own)


def test_404_body_takes_the_themed_background():
    assert '<body class="deadlink-page">' in (REPO / "404.html").read_text(encoding="utf-8")


def _built_viewer(store, master, sample_doc, fake_site):
    cvdoc.doc_add(store, master, sample_doc)
    link = cvdoc.link_add(store, master, para="a", comentario="b", vence="2099-01-01")
    cvdoc.build(fake_site, store, master)
    page = (fake_site / "d" / link["id"] / "index.html").read_text(encoding="utf-8")
    blob = re.search(r'<script id="payload"[^>]*>([^<]+)</script>', page).group(1)
    return page, cvdoc.decrypt(cvdoc.unb64u(link["key"]), cvdoc.unb64(blob)).decode()


def test_viewer_embeds_the_theme_before_the_cv_styles(store, master, sample_doc, fake_site):
    page, _ = _built_viewer(store, master, sample_doc, fake_site)
    style = re.search(r"<style>(.*?)</style>", page, re.S).group(1)
    dark = [p for p, _ in csskit.at_blocks(style) if _is_dark(p)]
    assert dark and all("screen" in p for p in dark)
    assert style.index("--bg-sheet") < style.index(".resume-container")
    assert "Content-Security-Policy" in page and "<link" not in page


def test_viewer_attachments_are_white_paper(store, master, sample_doc, fake_site):
    _, html = _built_viewer(store, master, sample_doc, fake_site)
    assert '<section class="doc-page paper">' in html
    assert '<section class="doc-page">' not in html
    assert 'class="resume-container paper"' not in html, "the CV sheet itself follows the theme"


# Moi asked for «más contraste» on the dark CV (21-12): body text and muted text stay well above AAA.
@pytest.mark.parametrize("text,floor", [("--text-main", 14.0), ("--text-muted", 10.0), ("--primary", 16.0)])
@pytest.mark.parametrize("surface", SURFACES)
def test_dark_text_has_extra_contrast(text, floor, surface):
    dark = _dark()
    ratio = csskit.contrast(dark[text], dark[surface])
    assert ratio >= floor, f"dark: {text} on {surface} is {ratio:.2f}, wants {floor}"
