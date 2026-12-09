"""REAPER project ruler settings and their OTIO frame rates."""

import math

from otio_rpp_adapter.config import DEFAULTS
from otio_rpp_adapter.utils import get_element

# TIMEMODE stores the preset, nominal rate and fractional/drop-frame flag.
# The external sync clock in SMPTESYNC is independent of the project ruler.
_PRESETS = {
    (24, 2): 0,
    (24, 0): 1,
    (25, 0): 2,
    (30, 1): 3,
    (30, 2): 4,
    (30, 0): 5,
    (75, 0): 6,
    (48, 0): 7,
    (50, 0): 8,
    (60, 0): 9,
}


def read_timecode(project):
    """Return (frames per second, drop-frame flag), defaulting to 24 fps."""
    mode = get_element(project, "TIMEMODE")
    if isinstance(mode, list) and len(mode) >= 6:
        try:
            nominal, flag = int(mode[4]), int(mode[5])
            if nominal > 0:
                rate = nominal * 1000 / 1001 if flag in (1, 2) else float(nominal)
                return rate, flag == 1
        except ValueError:
            pass
    return DEFAULTS.FRAME_RATE, False


def timecode_row(rate, drop_frame=False):
    """Build the REAPER ruler row for integer or NTSC fractional rates."""
    if not math.isfinite(rate) or not 0 < rate <= 1000:
        raise ValueError(f"Unsupported REAPER project frame rate: {rate}")
    nominal = round(rate)
    flag = 0
    if math.isclose(rate, nominal * 1000 / 1001, abs_tol=0.0001):
        flag = 1 if drop_frame and nominal in (30, 60) else 2
    elif rate != nominal:
        raise ValueError(f"Unsupported REAPER fractional frame rate: {rate}")
    preset = _PRESETS.get((nominal, flag), -1)
    return ["TIMEMODE", "5", str(preset), "-1", str(nominal), str(flag), "-1", "-1", "0"]
