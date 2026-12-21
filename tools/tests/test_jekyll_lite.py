"""The offline renderer the other tests rely on: just enough Jekyll to build this site without Ruby.

It is not a replacement for Jekyll: the real build runs in CI. It exists so the data, the includes and the
one-page CV text can be tested on a PC that has no Ruby or Docker.
"""
import jekyll_lite


def _site(tmp_path, files):
    for rel, text in files.items():
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    return tmp_path


def test_front_matter_permalink_layout_and_content(tmp_path):
    root = _site(tmp_path, {
        "_config.yml": "baseurl: /cv\nurl: https://example.org\n",
        "_layouts/base.html": "<html>{{ page.title }}|{{ content }}</html>",
        "index.html": "---\nlayout: base\npermalink: /\ntitle: T\n---\n<p>hi</p>",
    })
    assert jekyll_lite.build(root) == {"/": "<html>T|<p>hi</p></html>"}


def test_layouts_nest(tmp_path):
    root = _site(tmp_path, {
        "_layouts/outer.html": "[{{ content }}]",
        "_layouts/inner.html": "---\nlayout: outer\n---\n<{{ content }}>",
        "a.html": "---\nlayout: inner\npermalink: /a/\n---\nx",
    })
    assert jekyll_lite.build(root)["/a/"] == "[<x>]"


def test_url_filters_use_baseurl_and_url(tmp_path):
    root = _site(tmp_path, {
        "_config.yml": "baseurl: /cv\nurl: https://example.org\n",
        "a.html": "---\nlayout: null\npermalink: /a/\n---\n{{ '/x/' | relative_url }} {{ '/x/' | absolute_url }}",
    })
    assert jekyll_lite.build(root)["/a/"] == "/cv/x/ https://example.org/cv/x/"


def test_data_files_are_site_data(tmp_path):
    root = _site(tmp_path, {
        "_data/cv.yml": "name: Ana\n",
        "a.html": "---\nlayout: null\npermalink: /a/\n---\n{{ site.data.cv.name }}",
    })
    assert jekyll_lite.build(root)["/a/"] == "Ana"


def test_jekyll_style_includes_with_parameters(tmp_path):
    root = _site(tmp_path, {
        "_includes/row.html": "<i>{{ include.label }}={{ include.value | escape }}</i>",
        "_includes/plain.html": "<b>{{ who }}</b>",
        "a.html": "---\nlayout: null\npermalink: /a/\n---\n{% assign who = 'me' %}"
                  "{% include row.html label=\"k\" value=who %}{%- include plain.html -%}",
    })
    assert jekyll_lite.build(root)["/a/"] == "<i>k=me</i><b>me</b>"


def test_data_can_be_replaced_before_building(tmp_path):
    root = _site(tmp_path, {
        "_data/cv.yml": "name: Ana\n",
        "a.html": "---\nlayout: null\npermalink: /a/\n---\n{{ site.data.cv.name }}",
    })
    out = jekyll_lite.build(root, data=lambda d: d["cv"].update(name="Bea"))
    assert out["/a/"] == "Bea"


def test_files_without_front_matter_are_not_pages(tmp_path):
    root = _site(tmp_path, {"README.md": "# readme", "_includes/x.html": "x", "b.html": "---\npermalink: /b/\n---\nb"})
    assert list(jekyll_lite.build(root)) == ["/b/"]


def test_include_parameters_do_not_leak_into_the_next_include(tmp_path):
    root = _site(tmp_path, {
        "_includes/row.html": "[{% if include.extra %}{{ include.extra }}{% else %}none{% endif %}]",
        "a.html": "---\nlayout: null\npermalink: /a/\n---\n{% include row.html extra=\"x\" %}{% include row.html %}",
    })
    assert jekyll_lite.build(root)["/a/"] == "[x][none]"


def test_an_include_can_call_another_include_with_its_own_parameters(tmp_path):
    root = _site(tmp_path, {
        "_includes/inner.html": "<{{ include.v }}>",
        "_includes/outer.html": "{% include inner.html v=include.a %}-{% include inner.html v=include.b %}",
        "a.html": "---\nlayout: null\npermalink: /a/\n---\n{% include outer.html a=\"1\" b=\"2\" %}",
    })
    assert jekyll_lite.build(root)["/a/"] == "<1>-<2>"
