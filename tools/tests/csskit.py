"""Tiny CSS reader for the tests: enough for the flat stylesheets of this site, no dependencies."""
import re

HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")


def strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def at_blocks(css, name="media"):
    """[(prelude, body)] of every `@<name> ... { ... }` block, with balanced braces."""
    css = strip_comments(css)
    found = []
    for m in re.finditer(rf"@{name}\b([^{{;]*)\{{", css):
        depth, i = 1, m.end()
        while depth and i < len(css):
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        found.append((m.group(1).strip(), css[m.end():i - 1]))
    return found


def without_at_blocks(css, keep=lambda prelude: False, name="media"):
    """The stylesheet with every `@<name>` block removed, except those whose prelude `keep` accepts."""
    css = strip_comments(css)
    for prelude, body in at_blocks(css, name):
        if not keep(prelude):
            css = css.replace(body, "", 1)
    return css


def rules(css):
    """[(selector, {property: value})] of the innermost rules, in source order."""
    out = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", strip_comments(css)):
        decls = {}
        for decl in m.group(2).split(";"):
            if ":" in decl:
                prop, value = decl.split(":", 1)
                decls[prop.strip()] = value.strip()
        out.append((" ".join(m.group(1).split()), decls))
    return out


def declarations(css, selector):
    """All declarations of the rules whose selector list contains `selector`, later ones winning."""
    merged = {}
    for sel, decls in rules(css):
        if selector in [s.strip() for s in sel.split(",")]:
            merged.update(decls)
    return merged


def hex_values(css):
    """Hex colours used as declaration values (selectors such as #dead-link do not count)."""
    return [h for _, decls in rules(css) for v in decls.values() for h in HEX.findall(v)]


def _channel(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_colour):
    h = hex_colour.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast(a, b):
    """WCAG 2 contrast ratio of two hex colours."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
