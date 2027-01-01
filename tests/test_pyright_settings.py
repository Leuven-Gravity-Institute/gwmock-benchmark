"""The files that pyright checks, as ``pyproject.toml`` names them."""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["pyright"]


def test_pyright_checks_the_whole_package() -> None:
    """Pyright passes when ``include`` matches nothing, so a wrong path would switch the check off unnoticed."""
    assert SETTINGS["include"] == ["src/gwmock_benchmark"]
    assert (ROOT / "src/gwmock_benchmark/__init__.py").is_file()
    # Any other key could switch checks off (typeCheckingMode, a report option) or leave files out (exclude, ignore).
    assert SETTINGS.keys() == {"include", "pythonVersion", "strict"}
    assert not (ROOT / "pyrightconfig.json").exists(), "pyright would read it instead of pyproject.toml"
    files = [file.relative_to(ROOT) for file in (ROOT / "src/gwmock_benchmark").rglob("*.py")]
    # Pyright leaves these folders out by default.
    skipped = [
        file for file in files for part in file.parts if part[0] == "." or part in {"node_modules", "__pycache__"}
    ]
    assert skipped == []


def test_each_entry_of_the_strict_list_is_a_file() -> None:
    """Pyright ignores an entry that matches nothing, so a renamed file would leave strict mode unnoticed."""
    assert SETTINGS["strict"]
    assert [entry for entry in SETTINGS["strict"] if not (ROOT / entry).is_file()] == []


def test_no_function_is_left_out_by_decorator() -> None:
    """Pyright skips a function under ``no_type_check``, and suiteguard reports suppression comments but not decorators."""
    files = sorted((ROOT / "src/gwmock_benchmark").rglob("*.py"))
    assert files
    assert [str(file) for file in files if "no_type_check" in file.read_text(encoding="utf-8")] == []


def test_no_stub_file_stands_in_for_a_module() -> None:
    """Pyright reads a stub (``.pyi``) instead of the module it names, and suiteguard does not look into stubs."""
    stubs = []
    for folder, subfolders, files in ROOT.walk():
        # Leaves out virtual environments, whose packages bring stubs of their own, and hidden folders.
        subfolders[:] = [name for name in subfolders if name[0] != "." and not (folder / name / "pyvenv.cfg").exists()]
        stubs += [str(folder / file) for file in files if file.endswith(".pyi")]
    assert stubs == []
    assert not (ROOT / "typings").exists(), "pyright looks there for the types of a dependency first"
