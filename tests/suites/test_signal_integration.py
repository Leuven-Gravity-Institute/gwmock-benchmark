"""Tests of the gwmock-signal benchmark suite that generate waveforms.

They need the ``[signal]`` extra and carry the ``integration`` mark, so the default run leaves them out.
"""

from __future__ import annotations

import pytest

from gwmock_benchmark.harness import validate_record
from gwmock_benchmark.suites import signal


@pytest.mark.integration
def test_performance_batched_record():
    """A batched performance cell returns a valid record with cold/warm metrics."""
    record = signal.run_performance(
        backend="ripple",
        method="batched",
        n_events=8,
        detectors=("H1", "L1"),
        end_time=signal._DEFAULT_START + 512.0,
        n_cpu_cores=1,
        n_gpus=0,
        label="test",
    )
    validate_record(record)
    assert record["suite"] == "performance"
    assert record["metrics"]["wall_seconds_warm"] > 0
    assert record["metrics"]["events_per_second_warm"] > 0


@pytest.mark.integration
def test_performance_rejects_batched_non_ripple():
    """The batched method is rejected for non-ripple backends."""
    with pytest.raises(ValueError, match="batched method"):
        signal.run_performance(backend="lal", method="batched", n_events=2)


@pytest.mark.integration
def test_performance_oversized_span_rejected():
    """A span whose product exceeds the cap is refused up front."""
    with pytest.raises(ValueError, match="max_product_gb"):
        signal.run_performance(backend="ripple", method="batched", n_events=2, end_time=signal._DEFAULT_START + 3.0e7)


@pytest.mark.integration
def test_consistency_records():
    """Consistency yields one valid record per approximant, all matching LAL closely."""
    records = signal.run_consistency(n_cpu_cores=1, n_gpus=0)
    assert records
    for record in records:
        validate_record(record)
        assert record["suite"] == "consistency"
        assert record["metrics"]["min_overlap"] > 0.999


@pytest.mark.integration
def test_committed_consistency_records_reproduce():
    """Re-running the deterministic suite reproduces every committed consistency record.

    This takes consistency out of the trust model: a fabricated overlap cannot survive
    an independent recomputation against the same toolchain.
    """
    from pathlib import Path

    from gwmock_benchmark.harness import load_records

    data_dir = Path(__file__).resolve().parents[2] / "data" / "signal" / "consistency"
    records = load_records(data_dir)
    assert records, f"no committed consistency records under {data_dir}"
    problems = signal.reproduce_consistency(records)
    assert not problems, "\n".join(problems)
