#!/usr/bin/env python3
"""Checks _data/profile.yml against its schema, the LinkedIn limits and the short CV references."""
import sys


def load(data_dir):
    raise NotImplementedError


def load_cv(data_dir):
    raise NotImplementedError


def utf16_len(text):
    raise NotImplementedError


def schema_errors(profile):
    raise NotImplementedError


def limit_errors(profile, limits):
    raise NotImplementedError


def skills_over_position_limit(profile, limits):
    raise NotImplementedError


def resolve_errors(profile, cv):
    raise NotImplementedError


def main(argv=None):
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
