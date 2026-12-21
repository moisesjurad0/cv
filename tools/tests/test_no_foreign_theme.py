"""The site carries none of the third-party theme it was migrated away from (design 94, section 8)."""
import hashlib
import subprocess

from conftest import REPO

THEME_BLOBS = REPO / "tools" / "tests" / "fixtures" / "theme_blobs.txt"
EMPTY_BLOB = "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
FOREIGN_PATHS = ("assets/plugins/", "_sass/", "assets/css/", "assets/images/", "assets/js/")
FOREIGN_WORDS = ("xiaoying", "riley", "3rdwavemedia", "sharu725", "orbit theme", "font-awesome", "bootstrap")
SELF = {"tools/tests/test_no_foreign_theme.py"}


def _worktree_files():
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                         capture_output=True, text=True, cwd=REPO, check=True).stdout
    return sorted({p for p in out.splitlines() if p and (REPO / p).is_file()})


def _blob(path):
    data = (REPO / path).read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def test_no_file_is_a_byte_copy_of_a_theme_file():
    theme = set(THEME_BLOBS.read_text(encoding="utf-8").split())
    assert len(theme) > 2000, "the theme manifest is missing its entries"
    copies = [p for p in _worktree_files() if _blob(p) in theme and _blob(p) != EMPTY_BLOB]
    assert copies == []


def test_no_theme_directory_is_present():
    files = _worktree_files()
    assert [p for p in files if p.startswith(FOREIGN_PATHS)] == []


def test_no_theme_credit_or_dependency_in_any_text_file():
    hits = []
    for p in _worktree_files():
        # _data/ is the author's content (a job's tech stack may name Bootstrap); everything else is site code.
        if p in SELF or p.startswith(("tools/tests/fixtures/", "_data/")) or not p.endswith(
                (".html", ".yml", ".md", ".css", ".js", ".json", ".txt", ".py", ".mjs", "Gemfile")):
            continue
        text = (REPO / p).read_text(encoding="utf-8").lower()
        hits += [f"{p}: {w}" for w in FOREIGN_WORDS if w in text]
    assert hits == []
