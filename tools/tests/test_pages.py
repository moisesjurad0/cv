import subprocess
from pathlib import Path

from conftest import REPO

MESSAGE = "No se pudo validar el enlace de seguridad para acceder al CV documentado de moisesjurad0."
TARGET = "https://moisesjurad0.github.io/cv/"


def test_404_page_has_message_and_redirect_target():
    html = (REPO / "404.html").read_text(encoding="utf-8")
    assert MESSAGE in html
    assert f'data-redirect="{TARGET}"' in html
    assert "deadlink.js" in html and "deadlink.css" in html


def test_404_still_has_plain_fallback_for_other_paths():
    html = (REPO / "404.html").read_text(encoding="utf-8")
    assert 'id="plain-404"' in html


def test_deadlink_js_only_claims_paths_under_d():
    script = REPO / "tools" / "tests" / "deadlink_paths.mjs"
    r = subprocess.run(["node", str(script)], capture_output=True, text=True, cwd=REPO)
    assert r.returncode == 0, r.stdout + r.stderr


def test_viewer_shell_has_message_and_redirect(store, master, sample_doc, fake_site):
    import cvdoc
    cvdoc.doc_add(store, master, sample_doc)
    link = cvdoc.link_add(store, master, para="a", comentario="b", vence="2099-01-01")
    cvdoc.build(fake_site, store, master)
    page = (fake_site / "d" / link["id"] / "index.html").read_text(encoding="utf-8")
    assert MESSAGE in page and TARGET in page
    assert "http://" not in page.replace("http://www.w3.org", "")
    assert "src=\"http" not in page and "href=\"http" not in page.replace(TARGET, "")
