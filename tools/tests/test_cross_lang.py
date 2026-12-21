import json
import shutil
import subprocess

import pytest

import cvdoc
from conftest import REPO

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def test_node_webcrypto_decrypts_what_python_encrypted(tmp_path):
    key = cvdoc.os.urandom(32)
    plaintext = "<p>Diploma ñandú — ✓ 日本</p>"
    blob = cvdoc.b64(cvdoc.encrypt(key, plaintext.encode("utf-8")))
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"payload": blob, "key": cvdoc.b64u(key), "expected": plaintext}))
    r = subprocess.run(
        ["node", str(REPO / "tools" / "tests" / "webcrypto_decrypt.mjs"), str(case)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr


def test_node_rejects_wrong_key(tmp_path):
    key = cvdoc.os.urandom(32)
    blob = cvdoc.b64(cvdoc.encrypt(key, b"x"))
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"payload": blob, "key": cvdoc.b64u(cvdoc.os.urandom(32)), "expect_fail": True}))
    r = subprocess.run(
        ["node", str(REPO / "tools" / "tests" / "webcrypto_decrypt.mjs"), str(case)],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr
