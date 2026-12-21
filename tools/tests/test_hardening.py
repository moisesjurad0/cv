import datetime as dt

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
