"""Just enough Jekyll to render this site offline (no Ruby, no Docker): front matter, permalinks, nested
layouts, `site.data`, `relative_url` / `absolute_url` and Jekyll-style `{% include name.html k=v %}`.

The real build (Bundler + Jekyll) runs in CI. This renderer lets the data and the templates be tested on any PC.
Liquid itself comes from python-liquid, which follows the same language as Jekyll's Ruby Liquid.
"""
import datetime
import re
from pathlib import Path

import yaml
from liquid import DictLoader, Environment

FRONT = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*\r?\n?", re.S)
INCLUDE = re.compile(r"\{%(-?)\s*include\s+([\w./-]+)((?:\s+\w+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[\w.\[\]-]+))*)\s*(-?)%\}")
ARG = re.compile(r"(\w+)\s*=\s*(\"[^\"]*\"|'[^']*'|[\w.\[\]-]+)")
SKIP_DIRS = {"tools", "node_modules", "vendor", "documentado", "assets", "_site"}


def _split(text):
    m = FRONT.match(text)
    if not m:
        return None, text
    return yaml.safe_load(m.group(1)) or {}, text[m.end():]


def _rewrite_includes(text, used):
    """`{% include row.html a=b %}` becomes assigns plus a plain include; `include.a` becomes `include_a`.

    Jekyll gives every include call a fresh `include` hash, so the parameters the target file reads and the call does
    not pass are reset to nil first (plain Liquid assigns would otherwise leak from the previous call).
    """
    def call(m):
        left, name, args, right = m.groups()
        given = ARG.findall(args)
        names = {k for k, _ in given}
        parts = [f"{{% assign include_{k} = nil %}}" for k in sorted(used.get(name, set()) - names)]
        parts += [f"{{% assign include_{k} = {v} %}}" for k, v in given]
        parts.append(f"{{% include '{name}' %}}")
        if left:
            parts[0] = parts[0].replace("{%", "{%-", 1)
        if right:
            parts[-1] = parts[-1].replace(" %}", " -%}")
        return "".join(parts)

    return INCLUDE.sub(call, text)


def _rewrite_params(text):
    return re.sub(r"\binclude\.(\w+)", r"include_\1", text)


def load_data(root):
    data = {}
    for f in sorted((root / "_data").glob("*.yml")) if (root / "_data").is_dir() else []:
        data[f.stem] = yaml.safe_load(f.read_text(encoding="utf-8"))
    return data


def _filters(config):
    base = config.get("baseurl", "") or ""
    url = config.get("url", "") or ""

    def relative_url(value):
        value = str(value)
        return base + (value if value.startswith("/") else "/" + value)

    def absolute_url(value):
        return url + relative_url(value)

    return {"relative_url": relative_url, "absolute_url": absolute_url}


def build(root, data=None, config=None, now=None):
    """{permalink: html} for every page of the site under `root`.

    `data(d)` may mutate the loaded `site.data` dict before rendering; `config` overrides _config.yml keys;
    `now` (ISO date) is the day of the build, `site.time`.
    """
    root = Path(root)
    cfg_file = root / "_config.yml"
    cfg = (yaml.safe_load(cfg_file.read_text(encoding="utf-8")) or {}) if cfg_file.exists() else {}
    cfg.update(config or {})
    site_data = load_data(root)
    if data:
        data(site_data)
    site = dict(cfg, data=site_data, time=datetime.datetime.fromisoformat(now) if now else datetime.datetime.now())

    raw, used = {}, {}
    inc_dir = root / "_includes"
    if inc_dir.is_dir():
        for f in inc_dir.rglob("*.html"):
            name = f.relative_to(inc_dir).as_posix()
            raw[name] = f.read_text(encoding="utf-8")
            used[name] = set(re.findall(r"\binclude\.(\w+)", raw[name]))
    includes = {name: _rewrite_includes(_rewrite_params(text), used) for name, text in raw.items()}
    env = Environment(loader=DictLoader(includes))
    for name, fn in _filters(cfg).items():
        env.add_filter(name, fn)

    layouts = {}
    lay_dir = root / "_layouts"
    if lay_dir.is_dir():
        for f in lay_dir.glob("*.html"):
            layouts[f.stem] = _split(f.read_text(encoding="utf-8"))

    def render(body, **ctx):
        return env.from_string(_rewrite_includes(body, used)).render(site=site, **ctx)

    pages = {}
    for f in sorted(root.rglob("*")):
        rel = f.relative_to(root)
        if (not f.is_file() or f.suffix not in {".html", ".md"}
                or any(p.startswith(("_", ".")) or p in SKIP_DIRS for p in rel.parts[:-1])
                or rel.name.startswith(("_", "."))):
            continue
        front, body = _split(f.read_text(encoding="utf-8"))
        if front is None:
            continue
        permalink = front.get("permalink") or "/" + rel.with_suffix(".html").as_posix().replace("index.html", "")
        page = dict(front, url=permalink)
        html = render(body, page=page)
        layout = front.get("layout")
        while layout:
            lfront, lbody = layouts[layout]
            html = render(lbody, page=page, content=html)
            layout = (lfront or {}).get("layout")
        pages[permalink] = html
    return pages
