"""import-linter reads each module that Python can import from under src."""

from __future__ import annotations

import contextlib
import inspect
import os
from importlib.machinery import EXTENSION_SUFFIXES
from pathlib import Path

SRC = Path(__file__).parents[1] / "src"


def _unread(src: Path) -> list[str]:
    """Return the modules under ``src`` that import-linter does not read, though Python imports them.

    It reads the ``.py`` files of gwmock_benchmark, but neither a compiled module nor anything in or below a folder
    without ``__init__.py``. Of a module and a package of the same name it reads the module, and Python imports the package.
    A module beside gwmock_benchmark could replace import-linter itself, since the commit hook runs it in ``src``.
    """
    unread = []
    for folder, _, names in os.walk(src, followlinks=True):
        parts = Path(folder).relative_to(src).parts
        packages = [src.joinpath(*parts[: end + 1]) for end in range(len(parts))]
        is_read = parts[:1] == ("gwmock_benchmark",) and all(
            (package / "__init__.py").is_file() for package in packages
        )
        for name in names:
            # None for a data file. The files that Python caches in __pycache__, such as a.cpython-313.pyc, have a dot
            # left in the name, so no import statement reaches them.
            module = inspect.getmodulename(name)
            if not module or not module.isidentifier():
                continue
            is_hidden_by_module = name == "__init__.py" and Path(f"{folder}.py").is_file()
            if not is_read or not name.endswith(".py") or is_hidden_by_module:
                unread.append("/".join((*parts, name)))
    return sorted(unread)


def test_import_linter_reads_each_module_under_src():
    """Neither a folder without ``__init__.py``, nor a compiled module, nor a name used twice hides a module from it."""
    assert _unread(SRC) == []


def test_modules_that_import_linter_does_not_read_are_found(tmp_path):
    """Whatever Python can import and import-linter does not read is found, and nothing else is."""
    src = tmp_path / "src"
    compiled = f"gwmock_benchmark/compiled{EXTENSION_SUFFIXES[0]}"
    unread = [
        "gwmock_benchmark/__pycache__/source.py",
        "gwmock_benchmark/bytecode.pyc",
        compiled,
        "gwmock_benchmark/linked/module.py",
        "gwmock_benchmark/outer/inner/__init__.py",
        "gwmock_benchmark/part/bytecode.pyc",
        "gwmock_benchmark/part/module.py",
        "gwmock_benchmark/seen/nested/module.py",
        "gwmock_benchmark/twin/__init__.py",
        "importlinter/__init__.py",
        "sitecustomize.py",
    ]
    read_or_no_module = [
        "gwmock_benchmark/__init__.py",
        "gwmock_benchmark/__pycache__/module.cpython-313.pyc",
        "gwmock_benchmark/data_files/table.txt",
        "gwmock_benchmark/module.py",
        "gwmock_benchmark/seen/__init__.py",
        "gwmock_benchmark/seen/module.py",
        "gwmock_benchmark/twin.py",
        "gwmock_benchmark/twin/module.py",
        "gwmock_benchmark.egg-info/PKG-INFO",
    ]
    (tmp_path / "elsewhere").mkdir()
    (src / "gwmock_benchmark").mkdir(parents=True)
    # Windows may refuse to make the link. The loop below then makes a plain folder, which is unread as well.
    with contextlib.suppress(OSError):
        (src / "gwmock_benchmark/linked").symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    for name in unread + read_or_no_module:
        (src / name).parent.mkdir(parents=True, exist_ok=True)
        (src / name).touch()

    assert _unread(src) == sorted(unread)
