"""Nothing was lost moving the three old data files into profile.yml.

fixtures/legacy_manifest.json holds the length and SHA-256 of every text of the old files (data.yml, linkedin.yml
and the summary of cv.yml, as they were on master d50b31f on 2026-12-21). The texts are compared byte for byte, without
keeping a second copy of them. This test belongs to the migration: when the CV content is edited on purpose, update
the manifest entry in the same commit.
"""
import hashlib
import json

import pytest

import check_profile
from conftest import REPO

MANIFEST = json.loads((REPO / "tools" / "tests" / "fixtures" / "legacy_manifest.json").read_text(encoding="utf-8"))
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SECTION_OF = {"experience": "experience", "education": "education", "licenses": "licenses", "projects": "projects",
              "skill_groups": "skill_groups", "languages": "languages"}


@pytest.fixture(scope="module")
def profile():
    return check_profile.load(REPO / "_data")[0]


def _month(ym):
    year, month = ym.split("-")
    return MONTHS[int(month) - 1], year


def _period(rec):
    if "end" in rec and rec["end"] is not None and len(str(rec["start"])) == 4:  # education: years
        return f"{rec['start']} - {rec['end']}"
    m, y = _month(rec["start"])
    end = "Present" if rec["end"] == "present" else " ".join(_month(rec["end"]))
    return f"{m} {y} - {end}"


def _issued(rec):
    m, y = _month(rec["issued"])
    return f"{m}. {y}"


def _fetch(profile, path):
    parts = path.split(".")
    head = parts[0]
    if path == "intro.name":
        return f"{profile['intro']['first_name']} {profile['intro']['last_name']}"
    if path == "featured" or path == "projects_intro":
        return profile[path]
    if head in SECTION_OF:
        rec = next(r for r in profile[head] if r["id"] == parts[1])
        field = parts[2]
        if field == "period":
            return _period(rec)
        if field == "issued":
            return _issued(rec)
        value = rec.get(field)
        if field in ("credential_id",):
            return value or ""
        if field == "open_data":
            return value or []
        return value
    node = profile
    for p in parts:
        node = node[p]
    return node


def _digest(value):
    if isinstance(value, str):
        return {"len": len(value), "sha256": hashlib.sha256(value.encode("utf-8")).hexdigest()}
    blob = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return {"json_sha256": hashlib.sha256(blob.encode("utf-8")).hexdigest(), "items": len(value)}


def test_the_manifest_covers_the_whole_old_content():
    # 137 texts, minus the 9 of the three projects replaced on 2026-12-31 (questions-api-aws, aws-terraform,
    # argocd-app-of-apps) by the exam bot and the GitOps template.
    assert len(MANIFEST) == 128
    sections = {k.split(".")[0] for k in MANIFEST}
    assert {"intro", "about", "featured", "experience", "education", "licenses", "projects", "skill_groups",
            "languages", "projects_intro"} <= sections


@pytest.mark.parametrize("path", sorted(MANIFEST))
def test_text_is_identical_to_the_old_one(profile, path):
    assert _digest(_fetch(profile, path)) == MANIFEST[path], path


def test_no_old_position_or_certification_was_dropped(profile):
    old_ids = {k.split(".")[1] for k in MANIFEST if k.startswith(("experience.", "licenses."))}
    new_ids = {r["id"] for r in profile["experience"] + profile["licenses"]}
    assert old_ids == new_ids
