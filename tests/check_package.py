"""Verify that the production project and installed wheel use the native codec."""

import ast
import importlib.machinery
import importlib.util
from pathlib import Path
import re
import sys


def check_source():
    import tomllib

    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    lock = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))
    declared = project["project"]["dependencies"] + [
        dependency
        for group in project["dependency-groups"].values()
        for dependency in group
    ]
    assert all(re.match(r"[\w.-]+", dep)[0].lower() != "rpp" for dep in declared)
    assert "rpp" not in project.get("tool", {}).get("uv", {}).get("sources", {})
    assert all(package["name"] != "rpp" for package in lock["package"])
    for path in (root / "src").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert all(name.name.split(".")[0] != "rpp" for name in node.names), path
            if isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] != "rpp", path


def check_sdist():
    import tarfile

    root = Path(__file__).resolve().parents[1]
    archive, = (root / "dist").glob("*.tar.gz")
    with tarfile.open(archive) as stream:
        members = {member.name.split("/", 1)[-1]: member for member in stream.getmembers()}
        assert all(".git" not in Path(member).parts for member in members)
        parser = root / "native/rpp-parser"
        for path in [parser / "Cargo.toml", *sorted((parser / "src").rglob("*.rs"))]:
            name = path.relative_to(root).as_posix()
            packed = stream.extractfile(members[name]).read().decode("utf-8").replace("\r\n", "\n")
            assert packed == path.read_text(encoding="utf-8"), name


def check_installed():
    from otio_rpp_adapter import _rpp_native

    assert importlib.util.find_spec("rpp") is None
    assert not any(
        path.name.lower().startswith("rpp-")
        for directory in sys.path
        for path in Path(directory).glob("*.dist-info")
    )
    path = Path(_rpp_native.__file__).resolve()
    checkout_source = Path(__file__).resolve().parents[1] / "src"
    assert checkout_source not in path.parents, path
    assert any(path.name.endswith(suffix) for suffix in importlib.machinery.EXTENSION_SUFFIXES)
    print("Installed native codec:", path)


if __name__ == "__main__":
    {"source": check_source, "sdist": check_sdist, "installed": check_installed}[sys.argv[1]]()
