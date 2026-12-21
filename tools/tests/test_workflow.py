"""The pipeline: check without secrets, package and deploy only from main, a smoke test with the commit marker,
a release on tags and a weekly external link check that warns without blocking."""
import re

import yaml

from conftest import REPO

WORKFLOW = REPO / ".github" / "workflows" / "site.yml"
PAGES = ["", "linkedin-version/", "linkedin-version/print", "full/", "full/print"]


def _wf():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _text():
    return WORKFLOW.read_text(encoding="utf-8")


def _job(name):
    return _wf()["jobs"][name]


def _on():
    wf = _wf()
    return wf.get("on", wf.get(True))  # YAML 1.1 reads a bare `on` as the boolean True


def test_the_workflow_is_valid_yaml_with_the_expected_jobs():
    assert set(_wf()["jobs"]) == {"check", "package", "deploy", "smoke", "release", "external-links", "keepalive"}


def test_triggers_cover_pull_requests_main_tags_the_daily_run_and_manual_runs():
    on = _on()
    assert "pull_request" in on and "workflow_dispatch" in on
    assert on["push"]["branches"] == ["main"] and on["push"]["tags"] == ["v*"]
    crons = [s["cron"] for s in on["schedule"]]
    assert "0 11 * * *" in crons, "06:00 Lima every day"
    assert len(crons) == 2, "plus the weekly external link check"


def test_check_job_never_sees_a_secret_or_the_pages_environment():
    job = _job("check")
    assert "environment" not in job
    assert "secrets." not in yaml.safe_dump(job)


def test_check_job_runs_the_tests_the_data_check_the_build_and_the_internal_links():
    steps = yaml.safe_dump(_job("check"))
    for needle in ("pytest tools/tests", "tools/check_profile.py", "jekyll build", "htmlproofer", "--disable-external",
                   "upload-artifact"):
        assert needle in steps, needle


def test_the_site_is_built_with_the_path_github_reports_and_the_commit_marker():
    text = _text()
    assert "steps.pages.outputs.base_path" in text and "--baseurl" in text
    assert "build_commit" in text and "${{ github.sha }}" in text


def test_package_reads_the_secret_from_the_github_pages_environment_and_only_off_pull_requests():
    job = _job("package")
    assert job["environment"] == "github-pages"
    assert "CV_DOC_MASTER_KEY: ${{ secrets.CV_DOC_MASTER_KEY }}" in yaml.safe_dump(job).replace("'", "")
    assert job["if"] == "github.ref == 'refs/heads/main'", "pull requests and tags never package or deploy"
    assert "cvdoc.py build" in yaml.safe_dump(job)


def test_secrets_appear_nowhere_but_package_and_the_deploy_job_has_none():
    for name in ("deploy", "smoke", "release", "external-links", "keepalive", "check"):
        assert "secrets.CV_DOC_MASTER_KEY" not in yaml.safe_dump(_job(name)), name
    assert _job("deploy")["needs"] == "package"


def test_smoke_probes_the_five_pages_for_the_commit_marker():
    job = _job("smoke")
    assert job["needs"] == "deploy"
    script = yaml.safe_dump(job)
    for page in PAGES:
        assert page in script or page == ""
    assert "build-commit" in script and "github.sha" in script


def test_release_runs_only_on_tags_and_ships_the_site_with_its_hash():
    job = _job("release")
    assert "refs/tags/v" in job["if"]
    assert job["permissions"]["contents"] == "write"
    text = yaml.safe_dump(job)
    assert "7z" in text and "sha256sum" in text and "generate-release-notes" in text


def test_external_links_are_checked_weekly_without_blocking_and_skip_the_domain_that_answers_999():
    job = _job("external-links")
    assert job.get("continue-on-error") is True
    text = yaml.safe_dump(job)
    assert "linkedin" in text and "--ignore-urls" in text
    assert "github.event.schedule" in job["if"]


def test_keepalive_job_is_scoped():
    job = _job("keepalive")
    assert "github.event_name == 'schedule'" in job["if"]
    assert job["permissions"] == {"actions": "write"}
    assert "workflows/site.yml/enable" in yaml.safe_dump(job)


def test_default_permissions_are_read_only_apart_from_pages():
    perms = _wf()["permissions"]
    assert perms == {"contents": "read", "pages": "write", "id-token": "write"}


def test_the_ruby_side_is_pinned_and_has_no_theme():
    gemfile = (REPO / "Gemfile").read_text(encoding="utf-8")
    assert re.search(r'gem "jekyll", "~> 4\.4"', gemfile) and "html-proofer" in gemfile
    assert "theme" not in gemfile.lower()
    assert (REPO / ".ruby-version").read_text(encoding="utf-8").strip()
