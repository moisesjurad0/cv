"""Field limits live in _data/linkedin_limits.yml with their source; a field over its limit fails the check."""
import copy
import subprocess
import sys

import pytest
import yaml

import check_profile
from conftest import REPO


@pytest.fixture(scope="module")
def loaded():
    return check_profile.load(REPO / "_data")


def test_each_limit_names_a_number_a_source_and_whether_it_is_confirmed(loaded):
    limits = loaded[1]
    assert set(limits) == {"headline", "about", "experience_description", "skills", "position_skills"}
    for name, rule in limits.items():
        assert isinstance(rule["max"], int) and rule["max"] > 0, name
        assert isinstance(rule["confirmed"], bool), name
        assert isinstance(rule["source"], str) and rule["source"].strip(), name


def test_only_what_linkedin_publishes_is_marked_confirmed(loaded):
    confirmed = {k for k, v in loaded[1].items() if v["confirmed"]}
    assert confirmed == {"about", "skills"}
    assert {k: v["max"] for k, v in loaded[1].items()} == {
        "headline": 220, "about": 2600, "experience_description": 2000, "skills": 100, "position_skills": 5}


def test_the_real_profile_is_inside_every_limit(loaded):
    assert check_profile.limit_errors(*loaded) == []


def test_measured_lengths_match_the_design_page(loaded):
    profile = loaded[0]
    assert check_profile.utf16_len(profile["intro"]["headline"]) == 112
    assert check_profile.utf16_len(profile["about"]["text"]) == 2083
    assert max(check_profile.utf16_len(p["description"]) for p in profile["experience"]) == 1776


def test_length_counts_like_javascript_utf16_units():
    assert check_profile.utf16_len("abc") == 3
    assert check_profile.utf16_len("\U0001F600") == 2  # one character, two UTF-16 units
    assert check_profile.utf16_len("Telef\u00f3nica") == 10


@pytest.mark.parametrize("mutation, field", [
    (lambda p: p["about"].update(text="x" * 2601), "about"),
    (lambda p: p["intro"].update(headline="x" * 221), "headline"),
    (lambda p: p["experience"][0].update(description="x" * 2001), "experience.unacem.description"),
    (lambda p: p.update(skills=[f"s{i}" for i in range(101)]), "skills"),
    (lambda p: p["about"].update(text="x" * 2599 + "\U0001F600"), "about"),
])
def test_a_field_over_its_limit_is_reported(loaded, mutation, field):
    profile = copy.deepcopy(loaded[0])
    mutation(profile)
    errors = check_profile.limit_errors(profile, loaded[1])
    assert any(field in e and "over" in e for e in errors), errors


def test_a_field_exactly_at_its_limit_passes(loaded):
    profile = copy.deepcopy(loaded[0])
    profile["about"]["text"] = "x" * 2600
    assert check_profile.limit_errors(profile, loaded[1]) == []


def test_positions_with_more_skills_than_linkedin_takes_are_listed_not_failed(loaded):
    over = check_profile.skills_over_position_limit(*loaded)
    assert over == {"unacem": 11, "self-employed": 9, "indra": 7, "hitss": 7, "sanitas": 6}


def test_check_command_exits_0_on_the_real_data_and_1_on_an_overlong_field(tmp_path):
    run = lambda d: subprocess.run([sys.executable, "-I", str(REPO / "tools" / "check_profile.py"), "--data", str(d)],
                                   capture_output=True, text=True)
    ok = run(REPO / "_data")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    bad = tmp_path / "_data"
    bad.mkdir()
    for f in (REPO / "_data").glob("*.yml"):
        (bad / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    data = yaml.safe_load((bad / "profile.yml").read_text(encoding="utf-8"))
    data["about"]["text"] = "x" * 2601
    (bad / "profile.yml").write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    failed = run(bad)
    assert failed.returncode == 1 and "about" in failed.stdout
