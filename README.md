# otio-rpp-adapter

[![Tests](https://github.com/drunkenQCat/otio-rpp-adapter/actions/workflows/ci.yaml/badge.svg)](https://github.com/drunkenQCat/otio-rpp-adapter/actions/workflows/ci.yaml)
[![Python Version](https://img.shields.io/badge/python-3.7%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE.md)

OpenTimelineIO (OTIO) adapter for Reaper project files (.rpp).

This adapter enables interoperability between [Reaper](https://www.reaper.fm/) (a digital audio workstation by Cockos) and the OpenTimelineIO ecosystem, facilitating audio post-production workflows and pipeline integration.

## Features

- **Read RPP Files**: Parse Reaper project files and convert them to OTIO timelines
- **Write RPP Files**: Convert OTIO timelines to editable REAPER projects
- **DaVinci Resolve Compatibility**: Generates Resolve-compatible OTIO with standard video effects and Fairlight audio effects
- **Track Conversion**: Converts Reaper tracks to OTIO tracks (both video and audio)
- **Clip Support**: Extracts clip timing, media references, and metadata
- **Fade Handling**: Parses FADEIN/FADEOUT parameters and maps them to Resolve Video Faders
- **Gap Detection**: Automatically creates gaps between non-contiguous clips
- **Windows Path Support**: Handles Windows-style paths with backslashes

## Installation

### Requirements

- CPython 3.7 or newer with a compatible OpenTimelineIO >= 0.17.0 installation.
- Source installs require Rust 1.95 and Cargo. A checkout uses the pinned
  [parser fork](https://github.com/drunkenQCat/rpp-parser) via a Git submodule.
  Source distributions bundle its build inputs and need no Git metadata.
  Cargo dependency versions are locked in `Cargo.lock`.

### Using uv (Recommended)

```bash
# Clone the repository
git clone --recurse-submodules https://github.com/drunkenQCat/otio-rpp-adapter.git
cd otio-rpp-adapter

# Install with uv
uv sync

# Install in development mode
uv pip install -e .
```

### Using pip

```bash
python -m pip install .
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

# Write an editable REAPER project using the OTIO plugin
otio.adapters.write_to_file(timeline, "output.rpp", "rpp_adapter")
project_text = otio.adapters.write_to_string(timeline, "rpp_adapter")
```

### Conversion scope

The adapter maps flat tracks with clips and gaps. The project SMPTE frame rate
and start offset map to OTIO timecode, while item positions, lengths and source
offsets stay in seconds. The writer supports external file references, missing
media placeholders, item fade parameters and symmetric SMPTE dissolves.
Leading and interior gaps become spacing between items. Track kind, trailing
gap duration and the Resolve audio companion flag use REAPER track extension
data. Unchanged companions from a REAPER import become a single physical track.

The native codec can parse unknown blocks and preserve pipe-prefixed text in its
private tree. Conversion through OTIO emits a located `RPPConversionWarning`
for omitted data such as automation, FX, MIDI event data, alternate takes and
routing. A simple nested parallel OTIO stack is flattened into project tracks.
Unsupported OTIO compositions within a track become gaps of the same duration.
Asymmetric dissolves use the shorter handle on both sides, preserving the edit
point. A dissolve with no usable overlap becomes a hard cut.

On RPP import, items on the same track are processed by start time. Items
with the same start time use their order in the file. When the overlap cannot
be represented as a two-item crossfade, earlier items own the time they
already occupy. A later item contributes only its uncovered tail. The
adapter preserves the tail's original end and advances its source offset by
the trimmed duration at unit playback speed. Fully covered items are omitted.
Each crop or omission emits a warning with the original track and item
location. Mappable crossfades are retained, and a later crossfade that
conflicts with an earlier one falls back to ordinary overlap handling. This
rule approximates a single editorial track. It loses the covered portion and
does not reproduce REAPER's overlapping playback, item layering or original
fade curves over a trimmed edge.

A REAPER subproject media item is distinct from a nested OTIO composition.
REAPER saves it as a `SOURCE RPP_PROJECT` block with a `FILE` path to the
child project. The adapter keeps the parent item's timing as an OTIO clip
with a MissingReference and warns with the child path when available.
It does not open the child project or its rendered proxy. Exporting that
placeholder back to RPP creates an empty source.

The adapter raises a located `ValueError` for source timing it cannot map
reliably, including retimed clips or tracks, trimmed tracks, invalid item
timing and unsupported time maps. REAPER
`LENGTH` is the item duration on the project timeline, while `SOFFS` is a
source-media offset. OTIO `LinearTimeWarp.time_scalar` changes playback speed
without modifying the item's reported duration. Mapping both clocks and
their transition handles is deferred. This version rejects non-unit REAPER
`PLAYRATE` and active OTIO time effects with a diagnostic.

The ruler supports integer and NTSC fractional frame rates, with the
REAPER drop-frame flag carried in adapter metadata. Mixed clip rates are
converted to the project rate. Media files are referenced in place. A file URI is
converted to a local path, and an unquoted path with spaces must be quoted in the
input RPP. Token values with line breaks or with all three RPP quote delimiters
when quoting is necessary cannot be serialized.

UTF-8 input accepts an optional BOM, LF or CRLF, internal blank lines and
tab-separated fields. Structurally invalid input, including projects beyond
128 levels of block nesting, raises `ValueError` through both public read
entry points. A valid empty project still imports as an empty timeline.

### Building packages

`git submodule update --init` prepares an existing checkout. The commands
`python -m pip install .` and `python -m pip install <sdist>` use the same pinned
Maturin backend and Cargo lock. GitHub Actions builds CPython `cp37-abi3` wheels
for Windows x86-64, manylinux 2.28 x86-64, and macOS Intel and Apple Silicon. It
installs those wheels in clean jobs through Python 3.13, including the original
3.7–3.11 matrix on x86-64, and independently installs the source archive. Other
architectures require a compatible Rust toolchain and OpenTimelineIO build.
Pull requests and releases call the same package workflow.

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
RPP file → native Rust parser → private tree → parsers and builders → OTIO timeline
OTIO timeline → project writer → private tree → native Rust serializer → RPP file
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
