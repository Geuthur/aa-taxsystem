"""Tests that all permission strings used in the code match General.Meta.permissions."""

# Standard Library
import re
from pathlib import Path

# Django
from django.test import TestCase

# AA TaxSystem
from taxsystem import __app_name__
from taxsystem.models.general import General

PACKAGE_DIR = Path(__file__).resolve().parent.parent
# Django `permission_required`, `has_perm`, `has_perms` and Alliance Auth
# `permissions_required` (a list there means "any of them"). The argument is a
# string, a list or a tuple; every entry is checked.
PY_CALL_PATTERN = re.compile(
    r"""(?:permissions?_required|has_perms?)\(\s*"""
    r"""(\[[^\]]*\]|\([^)]*\)|["'][\w.]+["'])"""
)
PY_PERM_PATTERN = re.compile(r"""["'](\w+)\.(\w+)["']""")
TEMPLATE_PATTERN = re.compile(r"""perms\.(\w+)\.(\w+)""")


def _permissions_in_python(text):
    """Return (app_label, codename) for every entry of every permission check."""
    found = []
    for argument in PY_CALL_PATTERN.findall(text):
        found.extend(PY_PERM_PATTERN.findall(argument))
    return found


def _used_permissions():
    """Return (file, app_label, codename) for every permission string in the code."""
    found = []
    for path in PACKAGE_DIR.rglob("*"):
        if "tests" in path.parts or "migrations" in path.parts:
            continue
        if path.suffix == ".py":
            find = _permissions_in_python
        elif path.suffix == ".html":
            find = TEMPLATE_PATTERN.findall
        else:
            continue
        for label, codename in find(path.read_text(encoding="utf-8")):
            found.append((path.name, label, codename))
    return found


class TestPermissionPattern(TestCase):
    """The Python pattern finds every entry of every supported permission check."""

    def test_finds_every_entry_of_every_form(self):
        code = """
@permission_required("taxsystem.basic_access")
@permission_required(["taxsystem.basic_access", "taxsystem.manage_access"])
@permissions_required(
    ("taxsystem.manage_access", "taxsystem.full_access"),
)
@permissions_required("taxsystem.full_access")
user.has_perm('taxsystem.basic_access')
user.has_perms(["taxsystem.manage_access", "taxsystem.full_access"])
"""
        self.assertEqual(
            _permissions_in_python(code),
            [
                ("taxsystem", "basic_access"),
                ("taxsystem", "basic_access"),
                ("taxsystem", "manage_access"),
                ("taxsystem", "manage_access"),
                ("taxsystem", "full_access"),
                ("taxsystem", "full_access"),
                ("taxsystem", "basic_access"),
                ("taxsystem", "manage_access"),
                ("taxsystem", "full_access"),
            ],
        )


class TestPermissionStrings(TestCase):
    """Permission strings in views, hooks, API, managers and templates must match General."""

    def test_used_permissions_match_general(self):
        codenames = {codename for codename, __ in General._meta.permissions}
        used = _used_permissions()
        self.assertTrue(used)
        for filename, label, codename in used:
            with self.subTest(file=filename, permission=f"{label}.{codename}"):
                self.assertEqual(label, __app_name__)
                self.assertIn(codename, codenames)
