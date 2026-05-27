from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "yaml_auto_fix_advanced.py"

spec = importlib.util.spec_from_file_location("yaml_auto_fix_advanced", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
import sys
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def test_validate_or_fix_ok_roundtrip():
    text = "name: Alice\nage: 30\nitems:\n  - one\n  - two\n"
    ok, normalized, message = module.validate_or_fix(text)
    assert ok is True
    assert message is None
    assert "name: Alice" in normalized
    assert "items:" in normalized


def test_validate_or_fix_fixes_tabs():
    text = "root:\n\tchild: value\n\tlist:\n\t\t- a\n\t\t- b\n"
    ok, normalized, message = module.validate_or_fix(text)
    assert normalized
    assert "child: value" in normalized
    assert "- a" in normalized
    assert ok is True
    assert message is None or "Heuristic fix applied" in message


def test_validate_or_fix_rejects_unfixable_yaml():
    text = "name: [one, two\n"
    ok, normalized, message = module.validate_or_fix(text)
    assert ok is False
    assert normalized == ""
    assert message is not None


def test_normalize_basic_adds_final_newline():
    assert module.normalize_basic("a: 1") == "a: 1\n"
