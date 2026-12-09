"""
Pytest fixtures for OTIO RPP Adapter tests.
"""

from pathlib import Path

import pytest


# Sample data directory
SAMPLE_DATA_DIR = Path(__file__).parent / "sample_data"


@pytest.fixture
def sample_data_dir() -> Path:
    """Return the path to the sample data directory."""
    return SAMPLE_DATA_DIR


@pytest.fixture
def sample_rpp_path(sample_data_dir: Path) -> Path:
    """Return the path to sample.rpp file."""
    return sample_data_dir / "sample.rpp"


@pytest.fixture
def sample_rpp_content(sample_rpp_path: Path) -> str:
    """Return the content of sample.rpp file."""
    return sample_rpp_path.read_text(encoding="utf-8")


@pytest.fixture
def fade_in_out_test_path(sample_data_dir: Path) -> Path:
    """Return the path to fade_in_out_test.rpp file."""
    return sample_data_dir / "fade_in_out_test.rpp"


@pytest.fixture
def timecode_test_path(sample_data_dir: Path) -> Path:
    """Return the path to timecode_test.rpp file."""
    return sample_data_dir / "timecode_test.rpp"


@pytest.fixture
def default_frame_rate() -> float:
    """Return the default frame rate (24.0)."""
    return 24.0
