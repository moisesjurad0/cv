"""_data/profile.yml is the single source: every record has the shape of the LinkedIn editor."""
import copy

import pytest
import yaml

import check_profile
from conftest import REPO

SECTIONS = ["intro", "about", "featured", "experience", "education", "licenses", "projects",
            "skills", "languages", "skill_groups"]


@pytest.fixture(scope="module")
def profile():
    return check_profile.load(REPO / "_data")[0]


def _mutated(profile, fn):
    p = copy.deepcopy(profile)
    fn(p)
    return check_profile.schema_errors(p)


def test_the_real_profile_has_no_schema_errors(profile):
    assert check_profile.schema_errors(profile) == []


def test_profile_has_every_section(profile):
    assert set(SECTIONS) <= set(profile)


def test_record_counts_are_the_ones_of_the_old_files(profile):
    counts = {s: len(profile[s]) for s in ("experience", "education", "licenses", "projects", "languages",
                                           "skill_groups", "featured")}
    assert counts == {"experience": 10, "education": 2, "licenses": 4, "projects": 5, "languages": 2,
                      "skill_groups": 7, "featured": 4}


def test_each_position_has_the_linkedin_editor_fields(profile):
    fields = {"id", "title", "employment_type", "company", "start", "end", "location", "location_type",
              "description", "skills"}
    assert all(fields <= set(p) for p in profile["experience"])


def test_what_only_the_owner_knows_is_null_not_invented(profile):
    for p in profile["experience"]:
        assert p["employment_type"] is None and p["location"] is None and p["location_type"] is None
    assert profile["intro"]["industry"] is None and profile["intro"]["location"] is None


def test_ids_are_unique_slugs_inside_each_section(profile):
    for section in ("experience", "education", "licenses", "projects", "languages", "skill_groups"):
        ids = [r["id"] for r in profile[section]]
        assert len(ids) == len(set(ids)), section
        assert all(i == i.lower() and " " not in i for i in ids), section


def test_every_position_skill_is_in_the_skills_list_and_the_top_five_come_first(profile):
    listed = profile["skills"]
    assert len(listed) == len(set(listed))
    assert listed[:5] == profile["about"]["top_skills"]
    assert {s for p in profile["experience"] for s in p["skills"]} <= set(listed)


@pytest.mark.parametrize("mutation, needle", [
    (lambda p: p["experience"][0].pop("title"), "experience.unacem: missing title"),
    (lambda p: p["experience"][1].update(id="unacem"), "duplicate id unacem"),
    (lambda p: p["experience"][0].update(start="Jan 2024"), "experience.unacem.start"),
    (lambda p: p["experience"][0].update(end="now"), "experience.unacem.end"),
    (lambda p: p["experience"][0].update(employment_type="Full time"), "experience.unacem.employment_type"),
    (lambda p: p["experience"][0].update(location_type="Moon"), "experience.unacem.location_type"),
    (lambda p: p["experience"][0]["skills"].append("Not In The List"), "experience.unacem.skills"),
    (lambda p: p["about"].update(top_skills=["a"] * 6), "about.top_skills"),
    (lambda p: p["licenses"][0].update(issued="2023"), "licenses.psd1.issued"),
    (lambda p: p.pop("languages"), "missing section languages"),
])
def test_schema_rejects_a_broken_record(profile, mutation, needle):
    errors = _mutated(profile, mutation)
    assert any(needle in e for e in errors), errors


def test_valid_choices_are_accepted(profile):
    def ok(p):
        p["experience"][0].update(employment_type="Full-time", location="Lima, Peru", location_type="Remote")
    assert _mutated(profile, ok) == []
