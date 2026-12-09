"""Located diagnostics shared by the two conversion directions."""

import warnings


class RPPConversionWarning(UserWarning):
    """A conversion succeeded with an approximation or omitted data."""


def warn_loss(location, detail):
    warnings.warn(f"{location}: {detail}", RPPConversionWarning, stacklevel=2)


def location_for(parent, tag, index, name):
    return f"{parent}/{tag}[{index + 1}] {name!r}"
