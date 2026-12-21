"""assets/cv/copy.js: counts like LinkedIn's editor (UTF-16 units) and copies the exact text of the field."""
import json
import shutil
import subprocess

import pytest

import check_profile
from conftest import REPO

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
JS = REPO / "assets" / "cv" / "copy.js"


def _node(expr):
    script = f"const c = require({json.dumps(str(JS))}); console.log(JSON.stringify({expr}));"
    r = subprocess.run(["node", "-e", script], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.parametrize("text", ["", "abc", "Telef\u00f3nica", "\U0001F600 x", "a\nb\n"])
def test_js_count_equals_the_python_check(text):
    assert _node(f"c.count({json.dumps(text)})") == check_profile.utf16_len(text)


@pytest.mark.parametrize("n, mx, confirmed, label", [
    (1979, 2600, True, "1979 / 2600"),
    (113, 220, False, "113 / ~220"),
])
def test_counter_label_marks_unconfirmed_limits_with_a_tilde(n, mx, confirmed, label):
    assert _node(f"c.label({n}, {mx}, {str(confirmed).lower()})") == label


def test_counter_flags_a_field_over_its_limit():
    assert _node("c.isOver(2601, 2600)") is True
    assert _node("c.isOver(2600, 2600)") is False


def test_copy_reads_the_text_of_the_element_not_a_rendered_copy():
    src = JS.read_text(encoding="utf-8")
    assert "textContent" in src and "navigator.clipboard.writeText" in src
    assert "innerHTML" not in src and "innerText" not in src


def test_edit_mode_comes_from_the_address_hash():
    src = JS.read_text(encoding="utf-8")
    assert "#edit" in src and "hashchange" in src
