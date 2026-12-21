#!/usr/bin/env python3
"""Checks _data/profile.yml: its shape, the LinkedIn limits and the references of the one-page CV.

Run `python -I tools/check_profile.py` (exit 0 when everything holds, 1 with the list of problems otherwise).
Lengths are counted in UTF-16 units, the way JavaScript and LinkedIn's editor count.
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
DEFAULT_DATA = HERE.parent / "_data"

SECTIONS = ("intro", "about", "featured", "experience", "education", "licenses", "projects", "skills",
            "languages", "skill_groups")
RECORD_SECTIONS = ("experience", "education", "licenses", "projects", "languages", "skill_groups")
EMPLOYMENT_TYPES = {"Full-time", "Part-time", "Self-employed", "Freelance", "Contract", "Internship", "Apprenticeship"}
LOCATION_TYPES = {"On-site", "Hybrid", "Remote"}
REQUIRED = {
    "experience": ("id", "title", "employment_type", "company", "start", "end", "location", "location_type",
                   "description", "skills"),
    "education": ("id", "school", "degree", "start", "end"),
    "licenses": ("id", "name", "issuer", "issued"),
    "projects": ("id", "name", "description", "url"),
    "languages": ("id", "language", "proficiency"),
    "skill_groups": ("id", "name", "items"),
}
MONTH = re.compile(r"\d{4}-(0[1-9]|1[0-2])")
YEAR = re.compile(r"\d{4}")
SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def load(data_dir=DEFAULT_DATA):
    """(profile, limits) read from the data directory."""
    data_dir = Path(data_dir)
    read = lambda name: yaml.safe_load((data_dir / name).read_text(encoding="utf-8"))
    return read("profile.yml"), read("linkedin_limits.yml")


def load_cv(data_dir=DEFAULT_DATA):
    return yaml.safe_load((Path(data_dir) / "cv.yml").read_text(encoding="utf-8"))


def utf16_len(text):
    return len(text.encode("utf-16-le")) // 2


# ---- schema -------------------------------------------------------------------------

def schema_errors(profile):
    errors = []
    for section in SECTIONS:
        if section not in profile:
            errors.append(f"missing section {section}")
    for section in RECORD_SECTIONS:
        records = profile.get(section) or []
        seen = set()
        for i, rec in enumerate(records):
            rid = rec.get("id")
            where = f"{section}.{rid or i}"
            if not isinstance(rid, str) or not SLUG.fullmatch(rid):
                errors.append(f"{where}: id must be a lowercase slug")
            elif rid in seen:
                errors.append(f"{section}: duplicate id {rid}")
            seen.add(rid)
            for field in REQUIRED[section]:
                if field not in rec:
                    errors.append(f"{where}: missing {field}")
    listed = profile.get("skills") or []
    if len(listed) != len(set(listed)):
        errors.append("skills: repeated entries")
    top = (profile.get("about") or {}).get("top_skills") or []
    if len(top) > 5:
        errors.append("about.top_skills: at most 5")
    if listed[:len(top)] != top:
        errors.append("skills: the top skills must come first")
    for p in profile.get("experience") or []:
        where = f"experience.{p.get('id')}"
        if "start" in p and not MONTH.fullmatch(str(p["start"])):
            errors.append(f"{where}.start: expected YYYY-MM")
        if "end" in p and not (p["end"] == "present" or MONTH.fullmatch(str(p["end"]))):
            errors.append(f"{where}.end: expected YYYY-MM or present")
        if p.get("employment_type") not in EMPLOYMENT_TYPES | {None}:
            errors.append(f"{where}.employment_type: {p['employment_type']!r} is not a LinkedIn type")
        if p.get("location_type") not in LOCATION_TYPES | {None}:
            errors.append(f"{where}.location_type: {p['location_type']!r} is not a LinkedIn type")
        unknown = [s for s in p.get("skills") or [] if s not in listed]
        if unknown:
            errors.append(f"{where}.skills: not in the skills list: {unknown}")
    for e in profile.get("education") or []:
        for key in ("start", "end"):
            if key in e and not YEAR.fullmatch(str(e[key])):
                errors.append(f"education.{e.get('id')}.{key}: expected YYYY")
    for lic in profile.get("licenses") or []:
        if "issued" in lic and not MONTH.fullmatch(str(lic["issued"])):
            errors.append(f"licenses.{lic.get('id')}.issued: expected YYYY-MM")
    return errors


# ---- limits -------------------------------------------------------------------------

def _over(field, text, rule):
    n = utf16_len(text)
    return [f"{field}: {n} > {rule['max']} (over the limit)"] if n > rule["max"] else []


def limit_errors(profile, limits):
    errors = _over("headline", profile["intro"]["headline"], limits["headline"])
    errors += _over("about", profile["about"]["text"], limits["about"])
    for p in profile["experience"]:
        errors += _over(f"experience.{p['id']}.description", p["description"], limits["experience_description"])
    n = len(profile["skills"])
    if n > limits["skills"]["max"]:
        errors.append(f"skills: {n} > {limits['skills']['max']} (over the limit)")
    return errors


def skills_over_position_limit(profile, limits):
    """{position id: how many skills it lists} for positions with more skills than LinkedIn takes."""
    top = limits["position_skills"]["max"]
    return {p["id"]: len(p["skills"]) for p in profile["experience"] if len(p["skills"]) > top}


# ---- references of the one-page CV ----------------------------------------------------

def _ids(profile, section):
    return {r["id"] for r in profile.get(section) or []}


def resolve_errors(profile, cv):
    """Every block the one-page CV points at must exist in the long data."""
    errors = []
    for section, target in (("experience", "experience"), ("other_experience", "experience"),
                            ("certifications", "licenses"), ("education", "education"),
                            ("skills", "skill_groups"), ("languages", "languages")):
        for ref in cv.get(section) or []:
            if ref not in _ids(profile, target):
                errors.append(f"cv.{section}: {ref} is not a block of profile.{target}")
    contact = profile["intro"].get("contact") or {}
    for item in cv.get("contact") or []:
        if "from" in item and item["from"] not in contact:
            errors.append(f"cv.contact: {item['from']} is not in profile.intro.contact")
    for item in (cv.get("recent") or {}).get("items") or []:
        if "ref" in item and item["ref"] not in _ids(profile, "projects"):
            errors.append(f"cv.recent: {item['ref']} is not a block of profile.projects")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", default=str(DEFAULT_DATA), help="the _data directory")
    args = parser.parse_args(argv)
    profile, limits = load(args.data)
    problems = schema_errors(profile) + limit_errors(profile, limits) + resolve_errors(profile, load_cv(args.data))
    for p in problems:
        print(p)
    over = skills_over_position_limit(profile, limits)
    if over:
        print("note: positions with more skills than the first %d that are published: %s"
              % (limits["position_skills"]["max"], ", ".join(f"{k} ({v})" for k, v in over.items())))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
