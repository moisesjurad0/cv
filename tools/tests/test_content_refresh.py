"""Content refresh of 2026-12-27: one public headline, no ECS anywhere, Kubernetes described as it was used."""
import re

import pytest

import check_profile
import jekyll_lite
from conftest import REPO

HEADLINE = "Python Developer · AI Agents · LLM"
KUBERNETES = "Ran scheduled jobs on Kubernetes, in a basic setup."
OLD_TITLES = ("Python Engineer", "Python Backend Engineer", "AI Engineer")


@pytest.fixture(scope="module")
def profile():
    return check_profile.load(REPO / "_data")[0]


@pytest.fixture(scope="module")
def pages():
    return jekyll_lite.build(REPO)


def _all_text(profile):
    out = []

    def walk(n):
        if isinstance(n, dict):
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
        elif isinstance(n, str):
            out.append(n)

    walk(profile)
    return out


def test_the_headline_is_the_same_in_every_place(profile):
    assert profile["intro"]["headline"] == HEADLINE
    assert profile["intro"]["short"]["headline"] == HEADLINE
    assert all(h.startswith(HEADLINE) for h in profile["intro"]["headline_alternatives"])


def test_the_meta_description_carries_the_headline_words():
    config = (REPO / "_config.yml").read_text(encoding="utf-8")
    assert "Python Developer, AI Agents, LLM" in config


def test_no_old_title_is_left_in_any_data_file():
    for name in ("profile.yml", "cv.yml"):
        text = (REPO / "_data" / name).read_text(encoding="utf-8")
        for old in OLD_TITLES:
            assert old not in text, (name, old)
    assert not re.search(r"\bAI engineer\b", "\n".join(_all_text(check_profile.load(REPO / "_data")[0])))


def test_ecs_is_not_claimed_anywhere_in_the_data(profile):
    for text in _all_text(profile):
        assert not re.search(r"\bECS\b|Elastic Container Service", text), text


def test_ecs_is_not_in_any_built_page(pages):
    for path, html in pages.items():
        assert not re.search(r"\bECS\b|Elastic Container Service", html), path


def test_every_built_page_shows_the_new_headline_or_is_the_documented_one(pages):
    shown = [p for p, h in pages.items() if HEADLINE in h]
    assert "/" in shown, "the one-page CV"
    assert any("linkedin-version" in p for p in shown), "the long version"
    for path, html in pages.items():
        for old in OLD_TITLES:
            assert old not in html, (path, old)


def test_vpc_is_only_a_personal_project(profile):
    jobs = {p["id"]: p["description"] for p in profile["experience"]}
    for pos_id in ("unacem", "indra", "hitss"):
        assert "VPC" not in jobs[pos_id]
    self_employed = jobs["self-employed"]
    assert "In personal projects, provisioned AWS infrastructure with Terraform: a VPC and an EC2 host" in self_employed


def test_telefonica_says_scheduled_jobs_on_kubernetes_modestly(profile):
    indra = next(p for p in profile["experience"] if p["id"] == "indra")
    assert KUBERNETES in indra["description"]
    text = indra["description"].lower()
    for forbidden in ("expert", "cronjob", "administer", "cluster"):
        assert forbidden not in text.replace("clusters", "")  # words he did not claim


def test_kubernetes_is_not_labelled_personal_only_in_the_skill_groups(profile):
    devops = next(g for g in profile["skill_groups"] if g["id"] == "devops")
    assert "Kubernetes (scheduled jobs)" in devops["items"]
    assert "local clusters" not in devops["items"]
    assert "Kubernetes (scheduled jobs)" in devops["short"]["items"]


def test_aws_terraform_project_describes_only_what_the_repo_does(profile):
    proj = next(p for p in profile["projects"] if p["id"] == "aws-terraform")
    assert proj["description"].startswith("An AWS EC2 host as code")
    assert "ECS" not in proj["description"]


def test_the_one_page_cv_carries_the_kubernetes_sentence_too(pages):
    assert KUBERNETES in pages["/"]