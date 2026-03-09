# otio-rpp-adapter

[![Tests](https://github.com/drunkenQCat/otio-rpp-adapter/actions/workflows/ci.yaml/badge.svg)](https://github.com/drunkenQCat/otio-rpp-adapter/actions/workflows/ci.yaml)
[![Python Version](https://img.shields.io/badge/python-3.7%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE.md)

OpenTimelineIO (OTIO) adapter for Reaper project files (.rpp).

This adapter enables interoperability between [Reaper](https://www.reaper.fm/) (a digital audio workstation by Cockos) and the OpenTimelineIO ecosystem, facilitating audio post-production workflows and pipeline integration.

## Features

- **Read RPP Files**: Parse Reaper project files and convert them to OTIO timelines
- **DaVinci Resolve Compatibility**: Generates Resolve-compatible OTIO with standard video effects and Fairlight audio effects
- **Track Conversion**: Converts Reaper tracks to OTIO tracks (both video and audio)
- **Clip Support**: Extracts clip timing, media references, and metadata
- **Fade Handling**: Parses FADEIN/FADEOUT parameters and maps them to Resolve Video Faders
- **Gap Detection**: Automatically creates gaps between non-contiguous clips
- **Windows Path Support**: Handles Windows-style paths with backslashes

## Installation

### Requirements

- Python >= 3.7
- OpenTimelineIO >= 0.17.0
- rpp >= 0.5

### Using uv (Recommended)

```bash
# Clone the repository
git clone https://github.com/drunkenQCat/otio-rpp-adapter.git
cd otio-rpp-adapter

# Install with uv
uv sync

# Install in development mode
uv pip install -e .
```

### Using pip

```bash
pip install otio-rpp-adapter
```

## Usage

### Command Line

Convert an RPP file to OTIO:

```bash
# Using otioconvert
otioconvert -i input.rpp -o output.otio

# Using Python
python -c "import opentimelineio as otio; otio.adapters.read_from_file('input.rpp', 'rpp_adapter').write_to_file('output.otio')"
```

### Python API

```python
import opentimelineio as otio

# Read RPP file
timeline = otio.adapters.read_from_file("project.rpp", "rpp_adapter")

# Access tracks
for track in timeline.tracks:
    print(f"Track: {track.name} ({track.kind})")
    for item in track:
        if isinstance(item, otio.schema.Clip):
            print(f"  Clip: {item.name}")

# Write to OTIO file
timeline.write_to_file("output.otio")
```

### Reading from String

```python
import opentimelineio as otio

rpp_content = """<REAPER_PROJECT 0.1 "7.00" 1234567890
  <TRACK {AAAAAAAA-0000-0000-0000-000000000000}
    NAME "My Track"
    <ITEM
      POSITION 0
      LENGTH 5.0
      NAME "clip.mp4"
      <SOURCE VIDEO
        FILE "clip.mp4"
      >
    >
  >
>"""

timeline = otio.adapters.read_from_string(rpp_content, "rpp_adapter")
```

## Project Structure

```
otio-rpp-adapter/
├── src/otio_rpp_adapter/       # Main package
│   ├── __init__.py             # Package initialization
│   ├── rpp_adapter.py          # Adapter entry point
│   ├── plugin_manifest.json    # OTIO plugin registration
│   ├── config.py               # Configuration constants
│   ├── utils.py                # Utility functions
│   ├── models/                 # Data models
│   │   ├── item_data.py        # ItemData dataclass
│   │   └── source_info.py      # SourceTypeInfo dataclass
│   ├── parsers/                # RPP parsing
│   │   ├── item_parser.py      # Item element parser
│   │   └── source_parser.py    # Source element parser
│   ├── builders/               # OTIO object builders
│   │   ├── clip_builder.py     # Clip and Gap creation
│   │   ├── track_builder.py    # Track conversion
│   │   └── timeline_builder.py # Timeline assembly
│   └── effects/                # Resolve compatibility
│       ├── constants.py        # Effect definitions
│       ├── factories.py        # Effect creation
│       ├── fades.py            # Fade handling
│       └── metadata.py         # Metadata factories
├── tests/                      # Test suite
│   ├── sample_data/            # Test fixtures
│   └── test_*.py               # Unit tests
├── pyproject.toml              # Project configuration
└── README.md                   # This file
```

## Development

### Setup Development Environment

```bash
# Clone the repository
git clone https://github.com/drunkenQCat/otio-rpp-adapter.git
cd otio-rpp-adapter

# Install with development dependencies
uv sync

# Install pre-commit hooks (optional)
uv run pre-commit install
```

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run with coverage
uv run pytest --cov=otio_rpp_adapter

# Run specific test file
uv run pytest tests/test_fade_effects.py -v
```

### Code Style

This project uses [ruff](https://github.com/astral-sh/ruff) for linting and formatting:

```bash
# Check code style
uv run ruff check src/

# Auto-fix issues
uv run ruff check src/ --fix

# Format code
uv run ruff format src/
```

### Type Checking

```bash
uv run pyright src/
```

## Architecture

### Data Flow

```
RPP File → rpp library → RPP Elements → Parsers → Models → Builders → OTIO Timeline
```

### Key Components

1. **Parsers** (`parsers/`): Extract data from RPP elements into dataclasses
2. **Models** (`models/`): Type-safe data representations of RPP items
3. **Builders** (`builders/`): Convert models to OTIO objects
4. **Effects** (`effects/`): Create Resolve-compatible effects and metadata

### DaVinci Resolve Compatibility

The adapter generates OTIO files compatible with DaVinci Resolve by:

- Adding 7 standard video effects (Transform, Cropping, Dynamic Zoom, etc.)
- Adding Fairlight audio effects for audio tracks
- Mapping RPP fade parameters to Video Faders effect
- Preserving Resolve_OTIO metadata namespace

## Supported RPP Features

| Feature | Status | Notes |
|---------|--------|-------|
| TRACK elements | ✅ | Converted to OTIO tracks |
| ITEM elements | ✅ | Converted to OTIO clips |
| SOURCE (VIDEO) | ✅ | ExternalReference created |
| SOURCE (WAV/MP3/FLAC/OGG) | ✅ | ExternalReference created |
| POSITION | ✅ | Clip start time |
| LENGTH | ✅ | Clip duration |
| SOFFS | ✅ | Source offset |
| NAME | ✅ | Track/clip names |
| FADEIN/FADEOUT | ✅ | Mapped to Video Faders |
| FILE paths | ✅ | Windows paths supported |

## Limitations

- **Write Support**: Currently read-only; write_to_string() is a placeholder
- **MIDI Support**: MIDI sources are recognized but not fully processed
- **Effects**: Only standard Resolve effects are generated; RPP effects are not preserved
- **Markers**: Not yet implemented
- **Nesting**: Nested tracks/compound items not supported

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`uv run pytest`)
5. Run linting (`uv run ruff check src/`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

## License

This project is licensed under the Apache License 2.0 - see the [LICENSE.md](LICENSE.md) file for details.

## Acknowledgments

- [OpenTimelineIO](https://github.com/PixarAnimationStudios/OpenTimelineIO) - The core library
- [rpp](https://github.com/leafac/reaper) - Reaper project file parser
- [DaVinci Resolve](https://www.blackmagicdesign.com/products/davinciresolve) - For the OTIO compatibility reference

## Contact

- **Author**: Quantum Cat (songjh123123@outlook.com)
- **Repository**: https://github.com/drunkenQCat/otio-rpp-adapter
- **Issues**: https://github.com/drunkenQCat/otio-rpp-adapter/issues
