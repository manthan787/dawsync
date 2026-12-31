"""Small, dependency-free release metadata checks used locally and in CI."""
from __future__ import annotations

import argparse
import hashlib
import zipfile
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent.parent
VERSION_PATTERN = re.compile(r'^__version__\s*=\s*["\']([^"\']+)["\']', re.MULTILINE)
SEMVER_PATTERN = re.compile(r"\d+\.\d+\.\d+")


def project_version(root: Path = ROOT) -> str:
    source = (root / "dawsync" / "__init__.py").read_text(encoding="utf-8")
    match = VERSION_PATTERN.search(source)
    if match is None or SEMVER_PATTERN.fullmatch(match.group(1)) is None:
        raise RuntimeError("dawsync.__version__ must be a three-part release version such as 0.2.0")
    return match.group(1)


def check_tag(tag: str, root: Path = ROOT) -> str:
    expected = "v" + project_version(root)
    if tag != expected:
        raise RuntimeError(f"Release tag {tag!r} does not match application version {expected!r}")
    return expected


def assemble(directory: Path, root: Path = ROOT):
    """Refuse incomplete or mixed-version releases before creating a draft."""
    prefix = f"DAWSync-{project_version(root)}-"
    expected = {prefix + suffix for suffix in (
        "macOS-Apple-Silicon.zip", "macOS-Intel.zip", "Windows-x64-Setup.exe",
        "Linux-x86_64.tar.gz", "Linux-x86_64.deb",
    )}
    helper = directory / (prefix + "REAPER-helper.zip")
    sums = directory / "SHA256SUMS.txt"
    actual = {p.name for p in directory.iterdir() if p not in (helper, sums) and p.is_file() and p.stat().st_size}
    if actual != expected:
        raise RuntimeError(f"Unexpected or missing release files: {sorted(expected ^ actual)}")
    with zipfile.ZipFile(helper, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in ("reaper/DAWSync.lua", "reaper/codec.lua", "docs/WINDOWS.md"):
            name = "README.md" if path.endswith(".md") else Path(path).name
            archive.write(root / path, "DAWSync-REAPER-helper/" + name)
    lines = []
    for name in sorted(expected | {helper.name}):
        with (directory / name).open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        lines.append(f"{digest}  {name}\n")
    sums.write_text("".join(lines), encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description="Validate DAWSync release metadata")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("version", help="Print the application version")
    check = subparsers.add_parser("check-tag", help="Require a v<version> release tag")
    check.add_argument("tag")
    package = subparsers.add_parser("assemble", help="Check artifacts, add helper and generate checksums")
    package.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command == "assemble":
        assemble(args.directory)
    if args.command == "check-tag":
        check_tag(args.tag)
    print(project_version())


if __name__ == "__main__":
    main()
