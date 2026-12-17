import datetime as dt
import json
import re

import pytest

import cvdoc
from conftest import SAMPLE_MARKER, SHORT_MARKER


def read_tree(root):
    return b"".join(p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file())


def make_link(store, master, vence, para="Acme HR", comentario="first contact"):
    return cvdoc.link_add(store, master, para=para, comentario=comentario, vence=vence)


# ---- crypto ---------------------------------------------------------------

def test_encrypt_decrypt_round_trip():
    key = b"k" * 32
    blob = cvdoc.encrypt(key, "héllo ñ".encode())
    assert cvdoc.decrypt(key, blob) == "héllo ñ".encode()


def test_nonce_is_random_per_call():
    key = b"k" * 32
    assert cvdoc.encrypt(key, b"same")[:12] != cvdoc.encrypt(key, b"same")[:12]


def test_wrong_key_fails():
    blob = cvdoc.encrypt(b"a" * 32, b"x")
    with pytest.raises(Exception):
        cvdoc.decrypt(b"b" * 32, blob)


# ---- store ----------------------------------------------------------------

def test_docs_and_links_are_encrypted_at_rest(store, master, sample_doc):
    cvdoc.doc_add(store, master, sample_doc)
    make_link(store, master, "2099-01-01")
    raw = read_tree(store)
    assert SAMPLE_MARKER.encode() not in raw
    assert b"Acme HR" not in raw
    assert (store / "docs.enc").exists() and (store / "links.enc").exists()
    assert [d["name"] for d in cvdoc.doc_list(store, master)] == ["diploma"]


def test_doc_remove(store, master, sample_doc):
    d = cvdoc.doc_add(store, master, sample_doc)
    cvdoc.doc_remove(store, master, d["id"])
    assert cvdoc.doc_list(store, master) == []


def test_image_becomes_data_uri(store, master, tmp_path):
    img = tmp_path / "scan.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\nfake")
    d = cvdoc.doc_add(store, master, img)
    assert 'src="data:image/png;base64,' in d["html"]


def test_link_fields_and_url(store, master):
    link = make_link(store, master, "2099-01-01")
    assert len(link["id"]) >= 22
    assert re.fullmatch(r"[A-Za-z0-9_-]+", link["id"])
    assert len(cvdoc.unb64u(link["key"])) == 32
    url = cvdoc.link_url(link, "https://moisesjurad0.github.io/cv")
    assert url == f"https://moisesjurad0.github.io/cv/d/{link['id']}/#k={link['key']}"


def test_bad_vence_rejected(store, master):
    with pytest.raises(ValueError):
        make_link(store, master, "31/12/2099")


# ---- expiry ---------------------------------------------------------------

def test_expiry_yesterday_excluded_today_included(store, master):
    today = dt.date(2026, 12, 16)
    make_link(store, master, "2026-12-15", para="old")
    make_link(store, master, "2026-12-16", para="today")
    make_link(store, master, "2026-12-17", para="future")
    links = cvdoc.load_links(store, master)
    assert [l["para"] for l in cvdoc.active_links(links, today)] == ["today", "future"]


def test_today_lima_is_utc_minus_5():
    now = dt.datetime(2026, 12, 16, 3, 0, tzinfo=dt.timezone.utc)  # 22:00 on the 15th in Lima
    assert cvdoc.today_lima(now) == dt.date(2026, 12, 15)


# ---- build ----------------------------------------------------------------

def test_build_writes_only_active_links(store, master, sample_doc, fake_site):
    cvdoc.doc_add(store, master, sample_doc)
    live = make_link(store, master, "2099-01-01")
    dead = make_link(store, master, "2000-01-01")
    cvdoc.build(fake_site, store, master)
    assert (fake_site / "d" / live["id"] / "index.html").exists()
    assert not (fake_site / "d" / dead["id"]).exists()


def test_build_output_has_no_plaintext(store, master, sample_doc, fake_site):
    cvdoc.doc_add(store, master, sample_doc)
    link = make_link(store, master, "2099-01-01", para="SECRET-RECIPIENT", comentario="SECRET-NOTE")
    cvdoc.build(fake_site, store, master)
    page = (fake_site / "d" / link["id"] / "index.html").read_bytes()
    everything = read_tree(fake_site / "d")
    for needle in (SAMPLE_MARKER, SHORT_MARKER, "SECRET-RECIPIENT", "SECRET-NOTE", link["key"]):
        assert needle.encode() not in everything
    assert b"payload" in page  # the encrypted blob is there


def test_build_payload_decrypts_with_link_key(store, master, sample_doc, fake_site):
    cvdoc.doc_add(store, master, sample_doc)
    link = make_link(store, master, "2099-01-01")
    cvdoc.build(fake_site, store, master)
    page = (fake_site / "d" / link["id"] / "index.html").read_text(encoding="utf-8")
    blob = re.search(r'<script id="payload"[^>]*>([^<]+)</script>', page).group(1)
    html = cvdoc.decrypt(cvdoc.unb64u(link["key"]), cvdoc.unb64(blob)).decode()
    assert SAMPLE_MARKER in html and SHORT_MARKER in html
    assert html.index(SHORT_MARKER) < html.index(SAMPLE_MARKER)


def test_revoke_removes_link_from_next_build(store, master, sample_doc, fake_site):
    cvdoc.doc_add(store, master, sample_doc)
    link = make_link(store, master, "2099-01-01")
    cvdoc.build(fake_site, store, master)
    assert (fake_site / "d" / link["id"]).exists()
    cvdoc.link_revoke(store, master, link["id"])
    fresh = fake_site.parent / "site2"
    import shutil
    shutil.copytree(fake_site, fresh, ignore=shutil.ignore_patterns("d"))
    cvdoc.build(fresh, store, master)
    assert not (fresh / "d" / link["id"]).exists()


def test_build_without_store_is_noop(store, master, fake_site):
    assert cvdoc.build(fake_site, store, master) == 0
    assert not (fake_site / "d").exists()


# ---- CLI ------------------------------------------------------------------

def test_cli_flow(store, master, sample_doc, fake_site, capsys):
    env = {"CV_DOC_MASTER_KEY": master}
    run = lambda *a: cvdoc.main(["--store", str(store), *a], env=env)
    assert run("doc", "add", str(sample_doc)) == 0
    assert run("link", "add", "--para", "Acme", "--comentario", "hi", "--vence", "2099-01-01") == 0
    out = capsys.readouterr().out
    assert "/d/" in out and "#k=" in out
    assert run("link", "list") == 0
    assert "active" in capsys.readouterr().out
    assert run("build", "--site", str(fake_site)) == 0


def test_cli_requires_master_key(store, capsys):
    assert cvdoc.main(["--store", str(store), "doc", "list"], env={}) == 2
    assert "CV_DOC_MASTER_KEY" in capsys.readouterr().err
