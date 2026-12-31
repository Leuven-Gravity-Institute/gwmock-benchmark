"""Guard the committed benchmark dataset.

Every record under ``data/`` must satisfy the harness schema and size cap, and must
not leak a hostname. This is the gate that keeps contributed result files well-formed
and tiny enough to live in the repository.
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path

from gwmock_benchmark.harness import MAX_RECORD_BYTES, check_provenance, validate_record

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_RECORDS = sorted(_DATA_DIR.rglob("*.json"))


def test_data_dir_exists():
    """The committed dataset directory is present and non-empty."""
    assert _RECORDS, f"no records found under {_DATA_DIR}"


# The tests below loop over the records instead of being parametrized: a parametrized test loses a case when a
# record is removed or renamed, which looks like a test that no longer runs. Each failing record is still reported.


def test_records_are_valid(subtests):
    """Each committed record satisfies the schema, size cap, and carries no hostname."""
    for path in _RECORDS:
        with subtests.test(msg=str(path.relative_to(_DATA_DIR))):
            record = json.loads(path.read_text())
            validate_record(record)
            assert path.stat().st_size <= MAX_RECORD_BYTES
            assert "hostname" not in record.get("provenance", {}), f"{path} leaks a hostname"


def test_records_are_internally_consistent(subtests):
    """Each committed record has complete provenance and self-consistent derived metrics."""
    for path in _RECORDS:
        with subtests.test(msg=str(path.relative_to(_DATA_DIR))):
            record = json.loads(path.read_text())
            problems = check_provenance(record)
            package = path.relative_to(_DATA_DIR).parts[0]
            suite_module = importlib.import_module(f"gwmock_benchmark.suites.{package}")
            if hasattr(suite_module, "check_contribution"):
                problems.extend(suite_module.check_contribution(record))
            assert not problems, "\n".join(problems)
