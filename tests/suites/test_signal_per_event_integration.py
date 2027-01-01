"""Tests of the per-event path of the gwmock-signal performance suite.

They need the ``[signal]`` extra and carry the ``integration`` mark, so the default run leaves them out.
"""

from __future__ import annotations

import pytest

from gwmock_benchmark.harness import validate_record
from gwmock_benchmark.suites import signal

_BACKENDS = ("ripple", "lal", "pycbc")


@pytest.mark.integration
@pytest.mark.parametrize("backend", _BACKENDS)
def test_performance_per_event_record(backend):
    """A per-event performance cell returns a valid record, with the data product written to disk."""
    record = signal.run_performance(
        backend=backend,
        method="per-event",
        n_events=2,
        detectors=("H1",),
        segment_duration=32.0,
        end_time=signal._DEFAULT_START + 64.0,
        n_cpu_cores=1,
        n_gpus=0,
        write_data=True,
    )
    validate_record(record)
    assert record["metrics"]["events_per_second_warm"] > 0
    assert record["metrics"]["output_bytes"] >= 2 * 32 * 4096 * 8


@pytest.mark.integration
@pytest.mark.parametrize("backend", _BACKENDS)
def test_per_event_catalogue_agrees_with_batched(backend):
    """One signal across a segment boundary is the same from every backend as from the batched path.

    The comparison starts at 25 Hz: the signals start at 20 Hz, and the backends differ in how they begin there.
    """
    import numpy as np

    rate, start, detectors = 4096.0, signal._DEFAULT_START, ["H1", "L1"]
    run = {
        "sampling_frequency": rate,
        "minimum_frequency": 20.0,
        "segment_duration": 32.0,
        "start_time": start,
        "end_time": start + 64.0,
    }
    event = {
        "detector_frame_mass_1": 40.0,
        "detector_frame_mass_2": 25.0,
        "luminosity_distance": 500.0,
        "spin_1z": 0.3,
        "spin_2z": -0.2,
        "inclination": 0.6,
        "coa_phase": 1.1,
        "right_ascension": 1.3,
        "declination": -0.4,
        "polarization_angle": 0.7,
        "coa_time": start + 32.01,
    }
    catalogue = {name: np.array([value]) for name, value in event.items()}
    assert catalogue.keys() == signal.build_catalogue(1).keys()

    def band(segments):
        strain = np.concatenate([np.asarray(segment.data) for segment in segments], axis=1)
        assert strain.shape == (2, 2 * 32 * 4096)
        assert all(np.any(np.asarray(segment.data)) for segment in segments)
        frequencies = np.fft.rfftfreq(strain.shape[1], 1 / rate)
        return np.fft.rfft(strain, axis=1)[:, (frequencies > 25.0) & (frequencies < 1000.0)]

    batched = band(
        signal._batched_catalogue("IMRPhenomD", detectors, catalogue, run=run, chunk_size=None, n_chirp_mass_bins=1)
    )
    per_event = band(
        signal._per_event_catalogue(signal._waveform_backend(backend), "IMRPhenomD", detectors, catalogue, run=run)
    )
    difference = np.linalg.norm(per_event - batched, axis=1) / np.linalg.norm(batched, axis=1)
    assert np.all(difference < 0.01), difference
