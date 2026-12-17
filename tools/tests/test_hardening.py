import datetime as dt
import re

import cvdoc
from conftest import REPO

CSP = ("default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
       "base-uri 'none'; form-action 'none'; frame-src 'none'; connect-src 'none'")


def test_built_page_has_csp(store, master, sample_doc, fake_site):
    cvdoc.doc_add(store, master, sample_doc)
    link = cvdoc.link_add(store, master, para="a", comentario="b", vence="2099-01-01")
    cvdoc.build(fake_site, store, master)
    page = (fake_site / "d" / link["id"] / "index.html").read_text(encoding="utf-8")
    assert f'<meta http-equiv="Content-Security-Policy" content="{CSP}">' in page


def test_viewer_needs_nothing_the_csp_forbids():
    src = (REPO / "tools" / "viewer.js").read_text(encoding="utf-8")
    for banned in ("fetch(", "XMLHttpRequest", "WebSocket", "importScripts", "eval(", "new Function"):
        assert banned not in src


def test_gitignore_blocks_env_files():
    lines = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in lines and ".env.*" in lines


def test_doc_added_is_lima_date(store, master, sample_doc, monkeypatch):
    class FakeNow(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 16, 3, 0, tzinfo=dt.timezone.utc).astimezone(tz)  # 22:00 on the 15th in Lima
    monkeypatch.setattr(cvdoc.dt, "datetime", FakeNow)
    assert cvdoc.doc_add(store, master, sample_doc)["added"] == "2026-12-15"


def _workflow():
    return (REPO / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")


def _job(name):
    m = re.search(rf"^  {name}:\n(.*?)(?=^  \S|\Z)", _workflow(), re.S | re.M)
    return m.group(1)


def test_build_job_reads_secret_from_github_pages_environment():
    build = _job("build")
    assert re.search(r"environment:\s*\n?\s*(name:\s*)?github-pages", build)
    assert "CV_DOC_MASTER_KEY: ${{ secrets.CV_DOC_MASTER_KEY }}" in build
    assert "secrets." not in _job("deploy")


def test_keepalive_job_is_scoped():
    job = _job("keepalive")
    assert "github.event_name == 'schedule'" in job
    assert "actions: write" in job and "contents: write" not in job
    assert "secrets.CV_DOC_MASTER_KEY" not in job
