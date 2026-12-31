"""Guard the committed benchmark dataset.

Every record under ``data/`` must satisfy the harness schema and size cap, and must
not leak a hostname. This is the gate that keeps contributed result files well-formed
and tiny enough to live in the repository.
"""

from __future__ import annotations

import importlib
import json
from collections.abc import Callable
from pathlib import Path

from gwmock_benchmark.harness import MAX_RECORD_BYTES, check_provenance, validate_record

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_RECORDS = sorted(_DATA_DIR.rglob("*.json"))


def test_data_dir_exists():
    """The committed dataset directory is present and non-empty."""
    assert _RECORDS, f"no records found under {_DATA_DIR}"


# The tests below loop over the records instead of being parametrized: a parametrized test loses a case when a
# record is removed or renamed, which looks like a test that no longer runs.


def _problems_by_record(check: Callable[[Path, dict], list[str]]) -> list[str]:
    """Apply ``check`` to every committed record and return what it reports, each with the record's path."""
    found = []
    for path in _RECORDS:
        try:
            problems = check(path, json.loads(path.read_text()))
        except (ValueError, KeyError, TypeError) as error:  # one bad record must not hide the others
            problems = [f"{type(error).__name__}: {error}"]
        found.extend(f"{path.relative_to(_DATA_DIR)}: {problem}" for problem in problems)
    return found


def test_records_are_valid():
    """Each committed record satisfies the schema, size cap, and carries no hostname."""

    def check(path: Path, record: dict) -> list[str]:
        validate_record(record)
        problems = []
        if path.stat().st_size > MAX_RECORD_BYTES:
            problems.append(f"larger than {MAX_RECORD_BYTES} bytes")
        if "hostname" in record.get("provenance", {}):
            problems.append("leaks a hostname")
        return problems

    problems = _problems_by_record(check)
    assert not problems, "\n".join(problems)


def test_records_are_internally_consistent():
    """Each committed record has complete provenance and self-consistent derived metrics."""

    def check(path: Path, record: dict) -> list[str]:
        problems = check_provenance(record)
        suite_module = importlib.import_module(f"gwmock_benchmark.suites.{path.relative_to(_DATA_DIR).parts[0]}")
        if hasattr(suite_module, "check_contribution"):
            problems.extend(suite_module.check_contribution(record))
        return problems

    problems = _problems_by_record(check)
    assert not problems, "\n".join(problems)
