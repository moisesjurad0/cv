"""Experience reads as on LinkedIn: how long each position lasted, and consecutive positions at one company under a single
heading with the total. LinkedIn counts both end months (Oct 2018 - Oct 2019 is 1 yr 1 mo)."""
import re

import pytest

import jekyll_lite
import textkit
from conftest import REPO

ID = re.compile(r'id="position-([\w-]+)"')


def pos(i, company, start, end):
    return {"id": i, "title": f"Role {i}", "company": company, "start": start, "end": end, "description": "x", "skills": [], "open_data": []}


def page(experience=None, now="2026-12-22"):
    def edit(d):
        if experience is not None:
            d["profile"]["experience"] = experience
    return jekyll_lite.build(REPO, data=edit, now=now)["/linkedin-version/"]


def durations(html):
    return re.findall(r'<span class="duration">([^<]*)</span>', html)


def groups(html):
    """[(company, total, [position ids])] of every grouped company."""
    return [(re.search(r'class="group-name">([^<]*)<', g)[1], re.search(r'class="group-total">([^<]*)<', g)[1].strip(), ID.findall(g))
            for g in re.findall(r'<div class="experience-group">(.*?)</div><!-- group -->', html, re.S)]


@pytest.mark.parametrize("start,end,text", [
    ("2018-10", "2019-10", "1 yr 1 mo"), ("2018-04", "2018-10", "7 mos"), ("2024-01", "2025-12", "2 yrs"),
    ("2020-03", "2020-03", "1 mo"), ("2020-01", "2020-12", "1 yr"), ("2024-01", "present", "3 yrs"), ("2024-11", "present", "2 yrs 2 mos")])
def test_a_position_shows_how_long_it_lasted_counting_both_end_months(start, end, text):
    assert durations(page([pos("a", "Acme", start, end)])) == [text]


def test_consecutive_positions_at_one_company_share_one_heading_with_the_total():
    html = page([pos("c", "Other", "2021-01", "2021-06"), pos("b", "Acme", "2019-11", "2020-11"), pos("a", "Acme", "2018-04", "2019-10")])
    assert groups(html) == [("Acme", "2 yrs 8 mos", ["b", "a"])]
    assert ID.findall(html) == ["c", "b", "a"]
    assert re.findall(r'<div class="company">([^<]*)</div>', html.split('id="education"')[0]) == ["Other"]      # the group says it once


def test_a_break_or_another_company_in_between_makes_no_group():
    assert groups(page([pos("b", "Acme", "2020-03", "2020-11"), pos("a", "Acme", "2018-04", "2019-10")])) == []
    assert groups(page([pos("c", "Acme", "2020-01", "2020-11"), pos("b", "Other", "2019-01", "2019-12"), pos("a", "Acme", "2018-04", "2018-12")])) == []


def test_a_group_that_ends_the_list_and_two_groups_in_a_row_are_closed():
    html = page([pos("d", "Beta", "2021-01", "2021-06"), pos("c", "Beta", "2020-01", "2020-12"), pos("b", "Acme", "2019-01", "2019-12"), pos("a", "Acme", "2018-01", "2018-12")])
    assert groups(html) == [("Beta", "1 yr 6 mos", ["d", "c"]), ("Acme", "2 yrs", ["b", "a"])]
    assert html.count("<div") == html.count("</div>")


def test_the_real_profile_groups_the_two_mdp_positions_only():
    assert groups(page()) == [("MDP Consulting", "1 yr 7 mos", ["mdp-claro", "mdp-belmond"])]


def test_the_company_field_to_copy_stays_on_every_position():
    assert textkit.verbatim(page([pos("b", "Acme", "2019-11", "2020-11"), pos("a", "Acme", "2018-04", "2019-10")]), "field-text").count("Acme") == 2
