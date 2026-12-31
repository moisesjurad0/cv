"""Content refresh of 2026-12-27 and 2026-12-28: one public headline, no ECS anywhere, Kubernetes described as it was used,
the agreed Telefonica and UNACEM sentences, AWS SAM shown with CloudFormation, the new skills."""
import re

import pytest

import check_profile
import jekyll_lite
from conftest import REPO

HEADLINE = ("Python Developer · AI Agents · FastAPI · Azure · AWS · Serverless | "
            "Backend, end to end: from idea to production")
KUBERNETES = ("Built Python bots that loaded, registered and closed customer claims, packaged with Docker and scheduled "
              "as Kubernetes CronJobs, from every 10 minutes to twice a day. Shipped them through Bitbucket Pipelines, "
              "with tests and SonarCloud checks, and Jenkins.")
BLUE_GREEN = ("Built the blue-green deployment template for containerized apps on Azure App Service: warm-up check, "
              "manual approval and slot swap. Automated access roles and a budget with alerts in Terraform.")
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
    assert all(h.startswith("Python Developer · AI Agents") for h in profile["intro"]["headline_alternatives"])
    assert len(HEADLINE) <= 220


def test_the_meta_description_carries_the_headline_words():
    config = (REPO / "_config.yml").read_text(encoding="utf-8")
    assert "Python Developer, AI Agents, FastAPI, Azure, AWS, Serverless" in config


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


def test_telefonica_says_what_the_bots_did_and_how_they_shipped(profile):
    indra = next(p for p in profile["experience"] if p["id"] == "indra")
    assert KUBERNETES in indra["description"]
    assert "Ran scheduled jobs on Kubernetes." not in indra["description"]
    assert "Jenkins" in indra["description"]
    text = indra["description"].lower()
    for forbidden in ("expert", "administer", "aks", "azure kubernetes"):
        assert forbidden not in re.findall(r"[a-z]+", text) and forbidden not in text.replace("tasks", ""), forbidden


def test_unacem_has_the_blue_green_template_once(profile):
    unacem = next(p for p in profile["experience"] if p["id"] == "unacem")
    assert unacem["description"].count(BLUE_GREEN) == 1
    assert unacem["end"] == "present"
    assert unacem["description"].count("role assignments") == 0, "access roles are said once, in the new sentence"


def test_aws_sam_shows_lambda_and_cloudformation(profile):
    cloud = next(g for g in profile["skill_groups"] if g["id"] == "cloud")
    assert "SAM" in cloud["items"] and "CloudFormation" in cloud["items"]
    assert "SAM (CloudFormation)" in cloud["short"]["items"]
    self_employed = next(p for p in profile["experience"] if p["id"] == "self-employed")
    assert "AWS SAM (CloudFormation), AWS Lambda" in self_employed["description"]
    assert "AWS SAM (CloudFormation)" in self_employed["short"]["bullets"][1]


def test_new_skills_are_in_the_groups_and_the_list_but_not_in_the_headline(profile):
    groups = {g["id"]: g["items"] for g in profile["skill_groups"]}
    assert "Django" in groups["python-backend"]
    shorts = {g["id"]: g["short"]["items"] for g in profile["skill_groups"] if "short" in g}
    assert "Scrapy" in shorts["python-backend"] and "Playwright" in shorts["python-backend"]
    assert "Prometheus" in shorts["devops"] and "Grafana" in shorts["devops"]
    assert "Prometheus" in groups["devops"] and "Grafana" in groups["devops"]
    for name in ("Playwright", "Scrapy"):
        assert name in groups["python-backend"]
    for name in ("Django", "Prometheus", "Grafana", "Scrapy", "Playwright"):
        assert name in profile["skills"], name
        assert name not in HEADLINE
    assert len(profile["skills"]) == len(set(profile["skills"]))


def test_no_claim_he_cannot_back_and_no_unpublished_link(profile):
    for text in _all_text(profile):
        assert not re.search(r"\bAKS\b|Azure Kubernetes|\bECS\b|canary|Azure Policy|full-?stack|front-?end", text, re.I), text
        assert "personal practice" not in text.lower(), text
    urls = {p["url"] for p in profile["projects"]}
    assert urls == {
        "https://github.com/moisesjurad0/panoptic-board",
        "https://github.com/moisesjurad0/design-and-ship",
        "https://github.com/moisesjurad0/practice-exam-playwright-scraper",
        "https://github.com/moisesjurad0/helm-argocd-gitops-k8s-template",
    }
    assert profile["intro"]["first_name"] + " " + profile["intro"]["last_name"] == "Moises Jurado"


def test_kubernetes_is_not_labelled_personal_only_in_the_skill_groups(profile):
    devops = next(g for g in profile["skill_groups"] if g["id"] == "devops")
    assert "Kubernetes (scheduled jobs)" in devops["items"]
    assert "local clusters" not in devops["items"]
    assert "Kubernetes (scheduled jobs)" in devops["short"]["items"]


def test_the_exam_bot_replaces_the_two_older_projects(profile, pages):
    ids = [p["id"] for p in profile["projects"]]
    assert "questions-api-aws" not in ids
    assert "aws-terraform" not in ids
    proj = next(p for p in profile["projects"] if p["id"] == "practice-exam-bot")
    assert proj["url"] == "https://github.com/moisesjurad0/practice-exam-playwright-scraper"
    assert "sample exam" in proj["description"]
    assert "ECS" not in proj["description"]
    assert "scraper.quiz01" not in "".join(pages.values())
    assert any(proj["url"].split("//")[1] in html for html in pages.values())


def test_the_gitops_template_replaces_the_2023_app_of_apps_project(profile, pages):
    ids = [p["id"] for p in profile["projects"]]
    assert "argocd-app-of-apps" not in ids
    proj = next(p for p in profile["projects"] if p["id"] == "gitops-k8s-template")
    assert proj["url"] == "https://github.com/moisesjurad0/helm-argocd-gitops-k8s-template"
    for word in ("Helm", "Argo CD", "dev and prod", "kind", "GitHub Actions"):
        assert word in proj["description"]
    assert "k8s-argoCD-app-of-apps-definition" not in "".join(pages.values())
    assert any(proj["url"].split("//")[1] in html for html in pages.values())


def test_the_one_page_cv_carries_the_new_sentences_too(pages):
    assert KUBERNETES in pages["/"]
    assert BLUE_GREEN in pages["/"]