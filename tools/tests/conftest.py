import base64
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cvdoc  # noqa: E402

REPO = Path(__file__).resolve().parents[2]

SAMPLE_MARKER = "FAKE-DIPLOMA-UNIQUE-MARKER-7731"
SAMPLE_HTML = f"<h1>Sample diploma</h1><p>{SAMPLE_MARKER}</p>"
SHORT_MARKER = "SHORT-CV-BODY-MARKER"


@pytest.fixture
def master():
    return base64.b64encode(os.urandom(32)).decode()


@pytest.fixture
def fake_site(tmp_path):
    """A minimal Jekyll output: the short CV, its theme and css and the dead-link assets."""
    site = tmp_path / "site"
    (site / "assets" / "cv").mkdir(parents=True)
    (site / "index.html").write_text(
        "<!DOCTYPE html><html><body><nav class=\"screen-only\">x</nav>"
        f"<main class=\"resume-container\"><h1>{SHORT_MARKER}</h1></main></body></html>",
        encoding="utf-8",
    )
    for name in ("theme.css", "cv.css", "deadlink.css", "deadlink.js"):
        src = REPO / "assets" / "cv" / name
        text = src.read_text(encoding="utf-8") if src.exists() else "/* stub */"
        (site / "assets" / "cv" / name).write_text(text, encoding="utf-8")
    return site


@pytest.fixture
def store(tmp_path):
    d = tmp_path / "documentado"
    d.mkdir()
    return d


@pytest.fixture
def sample_doc(tmp_path):
    f = tmp_path / "diploma.html"
    f.write_text(SAMPLE_HTML, encoding="utf-8")
    return f
