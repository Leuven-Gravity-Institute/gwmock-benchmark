"""Test importing the python-gwmock_benchmark package and its modules."""

from __future__ import annotations

import importlib
import pkgutil

import gwmock_benchmark


def get_all_submodules(package):
    """Discover all submodules in the package.

    Args:
        package: The package to inspect.

    """
    submodules = []
    for _, mod_name, _ in pkgutil.walk_packages(package.__path__, package.__name__ + "."):
        submodules.append(mod_name)
    return submodules


def test_import_main_package():
    """Test that the main gwmock_benchmark package can be imported."""
    assert hasattr(gwmock_benchmark, "__version__")
    assert gwmock_benchmark.__version__ is not None


def test_import_submodules(subtests):
    """Test that all submodules can be imported.

    It loops over them instead of being parametrized: a parametrized test loses a case when a module
    is removed or renamed, which looks like a test that no longer runs. Each failing module is still
    reported.
    """
    names = get_all_submodules(gwmock_benchmark)
    assert names
    for name in names:
        with subtests.test(msg=name):
            importlib.import_module(name)
