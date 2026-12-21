#!/usr/bin/env python3
"""Documented-CV tool: encrypted documents and per-recipient secret links.

Run as `python -I tools/cvdoc.py ...`. The master key comes from the
CV_DOC_MASTER_KEY environment variable (base64, 32 bytes). Nothing readable is
ever written to the repository: documentado/docs.enc and documentado/links.enc
are AES-256-GCM blobs (12-byte random nonce || ciphertext+tag, base64 text).
"""
import argparse
import base64
import datetime as dt
import json
import mimetypes
import os
import re
import secrets
import shutil
import sys
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HERE = Path(__file__).resolve().parent
DEFAULT_STORE = HERE.parent / "documentado"
DEFAULT_BASE_URL = "https://moisesjurad0.github.io/cv"
DEFAULT_REDIRECT = "https://moisesjurad0.github.io/cv/"
MESSAGE = "No se pudo validar el enlace de seguridad para acceder al CV documentado de moisesjurad0."
MASTER_ENV = "CV_DOC_MASTER_KEY"
LIMA = dt.timezone(dt.timedelta(hours=-5))
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
               ".gif": "image/gif", ".webp": "image/webp"}


# ---- encoding and crypto ------------------------------------------------------

def b64(data):
    return base64.b64encode(data).decode("ascii")


def unb64(text):
    return base64.b64decode(text)


def b64u(data):
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def unb64u(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def encrypt(key, plaintext):
    nonce = os.urandom(12)
    return nonce + AESGCM(key).encrypt(nonce, plaintext, None)


def decrypt(key, blob):
    return AESGCM(key).decrypt(blob[:12], blob[12:], None)


def master_bytes(master):
    key = unb64(master)
    if len(key) != 32:
        raise ValueError(f"{MASTER_ENV} must be 32 bytes, base64 encoded")
    return key


# ---- encrypted store ---------------------------------------------------------

def _load(store, name, master):
    path = Path(store) / name
    if not path.exists():
        return []
    blob = unb64(path.read_text(encoding="ascii").strip())
    return json.loads(decrypt(master_bytes(master), blob))


def _save(store, name, master, items):
    Path(store).mkdir(parents=True, exist_ok=True)
    blob = encrypt(master_bytes(master), json.dumps(items, ensure_ascii=False).encode("utf-8"))
    (Path(store) / name).write_text(b64(blob) + "\n", encoding="ascii")


def load_docs(store, master):
    return _load(store, "docs.enc", master)


def load_links(store, master):
    return _load(store, "links.enc", master)


# ---- documents ---------------------------------------------------------------

def _file_to_html(path):
    suffix = path.suffix.lower()
    if suffix in (".html", ".htm"):
        return path.read_text(encoding="utf-8")
    if suffix in IMAGE_TYPES:
        uri = f"data:{IMAGE_TYPES[suffix]};base64,{b64(path.read_bytes())}"
        return f'<img class="doc-img" alt="" src="{uri}">'
    if suffix in (".txt", ".md"):
        from html import escape
        return f"<pre>{escape(path.read_text(encoding='utf-8'))}</pre>"
    raise ValueError(f"unsupported file type {suffix!r}: use .html, an image (png/jpg/gif/webp) or .txt")


def doc_add(store, master, path, name=None):
    path = Path(path)
    docs = load_docs(store, master)
    doc = {"id": secrets.token_urlsafe(6), "name": name or path.stem,
           "html": _file_to_html(path), "added": today_lima().isoformat()}
    docs.append(doc)
    _save(store, "docs.enc", master, docs)
    return doc


def doc_list(store, master):
    return load_docs(store, master)


def doc_remove(store, master, doc_id):
    docs = load_docs(store, master)
    kept = [d for d in docs if d["id"] != doc_id]
    if len(kept) == len(docs):
        raise KeyError(f"no document with id {doc_id}")
    _save(store, "docs.enc", master, kept)


# ---- links -------------------------------------------------------------------

def today_lima(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    return now.astimezone(LIMA).date()


def _parse_date(text):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        raise ValueError(f"date must be YYYY-MM-DD, got {text!r}")
    return dt.date.fromisoformat(text)


def link_add(store, master, para, comentario, vence):
    _parse_date(vence)
    links = load_links(store, master)
    link = {"id": secrets.token_urlsafe(24), "key": b64u(os.urandom(32)), "para": para,
            "comentario": comentario, "vence": vence, "creado": today_lima().isoformat()}
    links.append(link)
    _save(store, "links.enc", master, links)
    return link


def link_revoke(store, master, link_id):
    links = load_links(store, master)
    kept = [l for l in links if l["id"] != link_id]
    if len(kept) == len(links):
        raise KeyError(f"no link with id {link_id}")
    _save(store, "links.enc", master, kept)


def link_prune(store, master, today=None):
    today = today or today_lima()
    links = load_links(store, master)
    kept = active_links(links, today)
    _save(store, "links.enc", master, kept)
    return len(links) - len(kept)


def active_links(links, today):
    return [l for l in links if _parse_date(l["vence"]) >= today]


def link_url(link, base_url=DEFAULT_BASE_URL):
    return f"{base_url.rstrip('/')}/d/{link['id']}/#k={link['key']}"


# ---- build -------------------------------------------------------------------

def _read(site, rel):
    return (Path(site) / rel).read_text(encoding="utf-8")


def _short_cv_main(site):
    html = _read(site, "index.html")
    m = re.search(r'<main class="resume-container".*?</main>', html, re.S)
    if not m:
        raise RuntimeError("the short CV <main class=\"resume-container\"> was not found in the site index.html")
    return m.group(0)


def _documented_html(main, docs):
    parts = [main]
    for d in docs:
        # `paper`: attachments keep the light colours in both themes (see assets/cv/theme.css).
        parts.append(f'<section class="doc-page paper">{d["html"]}</section>')
    return "\n".join(parts)


def _shell(site, payload_b64, redirect):
    template = (HERE / "viewer.html").read_text(encoding="utf-8")
    css = "\n".join(_read(site, f"assets/cv/{n}") for n in ("theme.css", "cv.css", "deadlink.css"))
    css += "\n" + (HERE / "viewer.css").read_text(encoding="utf-8")
    scripts = {
        "@@CSS@@": css,
        "@@DEADLINK_JS@@": _read(site, "assets/cv/deadlink.js"),
        "@@VIEWER_JS@@": (HERE / "viewer.js").read_text(encoding="utf-8"),
        "@@MESSAGE@@": MESSAGE,
        "@@REDIRECT@@": redirect,
        "@@PAYLOAD@@": payload_b64,
    }
    for token, value in scripts.items():
        template = template.replace(token, value)
    return template


def build(site, store, master, today=None, redirect=DEFAULT_REDIRECT):
    """Write <site>/d/<id>/index.html for every non-expired link. Returns how many."""
    store = Path(store)
    if not (store / "links.enc").exists() and not (store / "docs.enc").exists():
        return 0
    today = today or today_lima()
    docs = load_docs(store, master)
    links = active_links(load_links(store, master), today)
    out = Path(site) / "d"
    if out.exists():
        shutil.rmtree(out)
    if not links:
        return 0
    html = _documented_html(_short_cv_main(site), docs).encode("utf-8")
    for link in links:
        blob = encrypt(unb64u(link["key"]), html)
        target = out / link["id"]
        target.mkdir(parents=True)
        (target / "index.html").write_text(_shell(site, b64(blob), redirect), encoding="utf-8")
    return len(links)


# ---- CLI ---------------------------------------------------------------------

def _env_file_value(path, name):
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def _status(link, today):
    return "active" if _parse_date(link["vence"]) >= today else "expired"


def main(argv=None, env=None, out=None):
    env = os.environ if env is None else env
    out = out or sys.stdout
    p = argparse.ArgumentParser(prog="cvdoc")
    p.add_argument("--store", default=str(DEFAULT_STORE))
    p.add_argument("--env-file", help="read CV_DOC_MASTER_KEY from this .env file if not in the environment")
    p.add_argument("--base-url", default=DEFAULT_BASE_URL)
    sub = p.add_subparsers(dest="cmd", required=True)
    doc = sub.add_parser("doc").add_subparsers(dest="sub", required=True)
    a = doc.add_parser("add"); a.add_argument("file"); a.add_argument("--name")
    doc.add_parser("list")
    r = doc.add_parser("remove"); r.add_argument("id")
    link = sub.add_parser("link").add_subparsers(dest="sub", required=True)
    a = link.add_parser("add")
    a.add_argument("--para", required=True); a.add_argument("--comentario", default="")
    a.add_argument("--vence", required=True, help="YYYY-MM-DD, inclusive, Lima time")
    link.add_parser("list")
    r = link.add_parser("revoke"); r.add_argument("id")
    link.add_parser("prune")
    b = sub.add_parser("build"); b.add_argument("--site", required=True)
    b.add_argument("--redirect", default=DEFAULT_REDIRECT)
    args = p.parse_args(argv)

    store = Path(args.store)
    if args.cmd == "build" and not (store / "links.enc").exists() and not (store / "docs.enc").exists():
        print("cvdoc: no documented CV data, nothing to build", file=out)
        return 0
    master = env.get(MASTER_ENV)
    if not master and args.env_file:
        master = _env_file_value(args.env_file, MASTER_ENV)
    if not master:
        print(f"cvdoc: {MASTER_ENV} is not set", file=sys.stderr)
        return 2

    try:
        if args.cmd == "doc":
            if args.sub == "add":
                d = doc_add(store, master, args.file, args.name)
                print(f"added {d['id']}  {d['name']}", file=out)
            elif args.sub == "list":
                for d in doc_list(store, master):
                    print(f"{d['id']}  {d['name']}  ({len(d['html'])} chars)", file=out)
            else:
                doc_remove(store, master, args.id)
                print("removed", file=out)
        elif args.cmd == "link":
            today = today_lima()
            if args.sub == "add":
                l = link_add(store, master, args.para, args.comentario, args.vence)
                print(f"para: {l['para']}  vence: {l['vence']}", file=out)
                print(link_url(l, args.base_url), file=out)
            elif args.sub == "list":
                for l in load_links(store, master):
                    print(f"{l['id']}  {_status(l, today):7}  vence {l['vence']}  para {l['para']}  | {l['comentario']}", file=out)
                    print(f"    {link_url(l, args.base_url)}", file=out)
            elif args.sub == "revoke":
                link_revoke(store, master, args.id)
                print("revoked", file=out)
            else:
                print(f"pruned {link_prune(store, master)} expired link(s)", file=out)
        else:
            n = build(args.site, store, master, redirect=args.redirect)
            print(f"built {n} documented CV link(s)", file=out)
    except (KeyError, ValueError, RuntimeError) as e:
        print(f"cvdoc: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
