"""The one-page CV is built from references to blocks of the long data (profile.yml), with an optional
per-block `short:` override written next to the long text. The long version never reads the short one."""
import copy
import re

import pytest

import check_profile
import jekyll_lite
import textkit
from conftest import REPO

PUBLISHED = (REPO / "tools" / "tests" / "fixtures" / "short_cv_published.txt").read_text(encoding="utf-8").splitlines()
LONG_TEMPLATES = ["_layouts/profile.html", "linkedin-version/index.html", "linkedin-version/print.html",
                  "_includes/field.html", "_includes/profile_body.html", "_includes/month.html", "_includes/period.html"]


def _short(data=None):
    return jekyll_lite.build(REPO, data=data)["/"]


def _walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _walk(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk(v, f"{path}[{i}]")
    else:
        yield path, node


def _strip_short(node):
    if isinstance(node, dict):
        return {k: _strip_short(v) for k, v in node.items() if k != "short"}
    if isinstance(node, list):
        return [_strip_short(v) for v in node]
    return node


# ---- the short CV is what is published today --------------------------------------

def test_short_cv_text_equals_the_one_published_today():
    assert textkit.tokens(_short()) == PUBLISHED


def test_short_cv_keeps_the_sheet_markup_the_documented_cv_copies():
    html = _short()
    assert html.count('<main class="resume-container">') == 1 and "</main>" in html


# ---- every short block resolves to a long block -----------------------------------

def test_every_short_block_resolves_to_an_existing_long_block():
    profile, _ = check_profile.load(REPO / "_data")
    cv = check_profile.load_cv(REPO / "_data")
    assert check_profile.resolve_errors(profile, cv) == []
    assert len(cv["experience"]) == 4 and len(cv["other_experience"]) == 5


@pytest.mark.parametrize("section, bad", [
    ("experience", "no-such-position"), ("other_experience", "ghost"), ("certifications", "nope"),
    ("education", "nope"), ("skills", "nope"), ("languages", "klingon"),
])
def test_a_reference_to_a_missing_long_block_is_reported(section, bad):
    profile, _ = check_profile.load(REPO / "_data")
    cv = copy.deepcopy(check_profile.load_cv(REPO / "_data"))
    cv[section].append(bad)
    errors = check_profile.resolve_errors(profile, cv)
    assert any(bad in e and section in e for e in errors), errors


def test_a_missing_contact_or_recent_reference_is_reported():
    profile, _ = check_profile.load(REPO / "_data")
    cv = copy.deepcopy(check_profile.load_cv(REPO / "_data"))
    cv["contact"].append({"icon": "mail", "from": "fax"})
    cv["recent"]["items"].append({"ref": "ghost"})
    errors = check_profile.resolve_errors(profile, cv)
    assert any("fax" in e for e in errors) and any("ghost" in e for e in errors)


# ---- override next to the long text; without it, the long text ----------------------

def test_without_a_short_override_the_company_is_the_long_one():
    html = _short(lambda d: d["profile"]["experience"][2].pop("short"))
    tokens = textkit.tokens(html)
    assert "Indra" in tokens and "Telef\u00f3nica" not in tokens


def test_without_a_short_summary_the_about_text_is_used():
    def drop(d):
        d["profile"]["about"].pop("short")
    text = " ".join(textkit.tokens(_short(drop)))
    about = re.sub(r"\s+", " ", check_profile.load(REPO / "_data")[0]["about"]["text"]).strip()
    assert about in text


def test_without_short_bullets_the_long_description_is_used():
    def drop(d):
        d["profile"]["experience"][0]["short"].pop("bullets")
    text = " ".join(textkit.tokens(_short(drop)))
    first = check_profile.load(REPO / "_data")[0]["experience"][0]["description"].splitlines()[0]
    assert first in text
    assert "Built the REST APIs and database schemas (FastAPI, SQLAlchemy, SQLModel)" not in text


def test_a_certification_without_override_uses_the_long_name():
    def point(d):
        d["cv"]["certifications"].append("cloud-quest")
    tokens = textkit.tokens(_short(point))
    assert "AWS Cloud Quest: Cloud Practitioner (training badge)" in tokens


def test_positions_merged_into_one_block_come_from_one_long_record():
    profile, _ = check_profile.load(REPO / "_data")
    hitss = next(p for p in profile["experience"] if p["id"] == "hitss")
    assert hitss["short"]["role"] == "Technical Leader & Software Developer"
    assert (hitss["short"]["start"], hitss["short"]["end"]) == ("2018-10", "2020-11")
    assert "mdp-claro" not in check_profile.load_cv(REPO / "_data")["experience"]


# ---- the long version never reads the short one -------------------------------------

def test_long_templates_do_not_mention_the_short_data():
    for rel in LONG_TEMPLATES:
        text = (REPO / rel).read_text(encoding="utf-8")
        assert "data.cv" not in text and ".short" not in text and "cv_" not in text, rel


def test_long_pages_are_identical_with_every_short_override_and_the_short_file_removed():
    def strip(d):
        d["profile"] = _strip_short(d["profile"])
        d.pop("cv")
    with_short = jekyll_lite.build(REPO)
    without = jekyll_lite.build(REPO, data=strip)
    long_pages = [p for p in with_short if p.startswith("/linkedin-version/")]
    assert long_pages == ["/linkedin-version/", "/linkedin-version/print"]
    for p in long_pages:
        assert with_short[p] == without[p], p


def test_the_long_data_holds_no_pointer_to_the_short_file():
    profile = check_profile.load(REPO / "_data")[0]
    keys = {path.rsplit(".", 1)[-1] for path, _ in _walk(_strip_short(profile))}
    assert not keys & {"ref", "from", "cv", "show"}
