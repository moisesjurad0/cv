"""Visible text of an HTML page as a list of tokens, so two pages can be compared by what a reader sees.

Whitespace is collapsed, markup is dropped (so are scripts, icons and the <nav> pills, which are interface, not CV), and every link contributes its address, so a changed
text, a changed href or a changed order all show up as a difference.
"""
import re
from html.parser import HTMLParser

SKIP = {"script", "style", "svg", "nav"}
VOID = {"br", "img", "hr", "input", "meta", "link", "wbr"}


class _Tokens(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tokens, self._skip, self._in_title = [], 0, False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in SKIP:
            self._skip += 1
        elif self._skip:
            return
        elif tag == "title":
            self._in_title = True
        elif tag == "meta" and attrs.get("name") == "description":
            self.tokens.append("META description: " + attrs.get("content", ""))
        elif tag == "a" and "href" in attrs:
            self.tokens.append("HREF " + attrs["href"])

    def handle_endtag(self, tag):
        if tag in SKIP and self._skip:
            self._skip -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._skip:
            return
        text = re.sub(r"\s+", " ", data).strip()
        if text:
            self.tokens.append(("TITLE " if self._in_title else "") + text)


def tokens(html):
    parser = _Tokens()
    parser.feed(html)
    parser.close()
    return parser.tokens


def verbatim(html, css_class):
    """The exact text of the first element carrying `css_class`, newlines kept (for copy fields)."""
    parser = _Verbatim(css_class)
    parser.feed(html)
    parser.close()
    return parser.found


class _Verbatim(HTMLParser):
    def __init__(self, css_class):
        super().__init__(convert_charrefs=True)
        self.css_class, self.found, self._depth, self._buf = css_class, [], 0, None

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        if self._buf is not None:
            self._depth += 1
        elif self.css_class in (dict(attrs).get("class") or "").split():
            self._buf, self._depth = [], 1

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self._buf is not None:
            self._depth -= 1
            if self._depth == 0:
                self.found.append("".join(self._buf))
                self._buf = None

    def handle_data(self, data):
        if self._buf is not None:
            self._buf.append(data)
