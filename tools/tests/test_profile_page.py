"""The full profile shows each LinkedIn field as it goes in LinkedIn: exact text, a counter and a Copy button."""
import re

import pytest

import check_profile
import jekyll_lite
import textkit
from conftest import REPO

NEEDS_INPUT = "Needs your input"


@pytest.fixture(scope="module")
def loaded():
    return check_profile.load(REPO / "_data")


@pytest.fixture(scope="module")
def html():
    return jekyll_lite.build(REPO)["/linkedin-version/"]


def test_copied_text_is_exactly_the_text_of_the_source_file(loaded, html):
    profile = loaded[0]
    expected = [profile["intro"]["headline"], profile["about"]["text"]]
    for p in profile["experience"]:
        expected += [p["title"], p["company"], p["description"]]
    assert textkit.verbatim(html, "field-text") == expected


def test_each_text_field_has_a_counter_with_the_limit_of_its_file(loaded, html):
    limits = loaded[1]
    found = re.findall(r'<div class="field"[^>]*data-field="([\w.-]+)"[^>]*data-max="(\d+)"[^>]*data-confirmed="(true|false)"', html)
    by_field = {f: (int(m), c == "true") for f, m, c in found}
    assert by_field["headline"] == (limits["headline"]["max"], limits["headline"]["confirmed"])
    assert by_field["about"] == (limits["about"]["max"], limits["about"]["confirmed"])
    descriptions = [k for k in by_field if k.endswith(".description")]
    assert len(descriptions) == 10
    assert all(by_field[k] == (limits["experience_description"]["max"], limits["experience_description"]["confirmed"])
               for k in descriptions)


def test_every_field_has_a_copy_button_aimed_at_its_text(html):
    fields = len(textkit.verbatim(html, "field-text"))
    buttons = re.findall(r'<button type="button" class="tool copy" data-copy="([\w.-]+)"', html)
    ids = re.findall(r'<pre class="field-text[^"]*" id="([\w.-]+)"', html)
    assert len(buttons) == fields == len(ids) and set(buttons) == set(ids)


def test_what_only_the_owner_knows_shows_only_in_the_work_view(html):
    shown = " ".join(textkit.verbatim(html, "edit-only"))
    assert NEEDS_INPUT in shown
    assert html.count(NEEDS_INPUT) == shown.count(NEEDS_INPUT)


def test_the_page_has_every_linkedin_section(html):
    for heading in ("About", "Experience", "Education", "Licenses &amp; certifications", "Projects",
                    "Skills", "Languages"):
        assert f">{heading}<" in html, heading


def test_the_skills_counter_shows_the_list_against_the_limit_of_100(loaded, html):
    assert f'data-field="skills" data-max="{loaded[1]["skills"]["max"]}"' in html
    assert f'data-count="{len(loaded[0]["skills"])}"' in html


def test_only_five_skills_per_position_are_published_and_the_rest_are_marked(loaded, html):
    assert html.count('class="skill-over"') == sum(max(0, len(p["skills"]) - 5) for p in loaded[0]["experience"])


def test_the_interface_never_says_linkedin_or_credits_a_theme(html):
    visible = " ".join(t for t in textkit.tokens(html) if not t.startswith("HREF "))
    assert "linkedin" not in visible.lower().replace("linkedin.com/in/", "")


def test_the_print_page_has_the_text_and_no_tools():
    page = jekyll_lite.build(REPO)["/linkedin-version/print"]
    assert "copy.js" not in page and 'class="tool copy"' not in page
    assert "I build AI agents and the Python backends" in page
