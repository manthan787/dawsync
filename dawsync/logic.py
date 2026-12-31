"""Read Logic project metadata and prepare local, non-destructive Logic imports."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import plistlib
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET

from .common import SyncError, finite, inside, safe_name, sha256, wav_info
from .package import validate


@dataclass(frozen=True)
class LogicInfo:
    source: Path
    name: str
    alternative: str
    bpm: float
    numerator: int
    denominator: int
    sample_rate: int
    source_hash: str


def _plist(path: Path) -> dict:
    try:
        if path.stat().st_size > 16 * 1024 * 1024:
            raise SyncError("Logic metadata is too large.")
        data = plistlib.loads(path.read_bytes())
    except (OSError, plistlib.InvalidFileException, ValueError, OverflowError) as exc:
        raise SyncError(f"Cannot read Logic {path.name}. Save the project and make it available offline.") from exc
    if not isinstance(data, dict):
        raise SyncError(f"Invalid Logic {path.name}.")
    return data


def inspect_project(source: Path) -> LogicInfo:
    source = source.expanduser().resolve()
    if source.suffix.lower() != ".logicx" or not source.is_dir():
        raise SyncError("Choose the saved .logicx package inside your Logic project folder.")
    # Never guess which arrangement to export when there are multiple alternatives.
    info = inside(source, "Resources/ProjectInformation.plist")
    active = _plist(info).get("ActiveVariant") if info.is_file() else None
    alternatives = inside(source, "Alternatives")
    if active is None:
        choices = [p.name for p in alternatives.glob("[0-9][0-9][0-9]") if (p / "ProjectData").is_file()]
        if len(choices) != 1:
            raise SyncError("Cannot identify the active Logic alternative. Open and save it in Logic first.")
        variant = choices[0]
    elif re.fullmatch(r"[0-9]{1,3}", str(active)):
        variant = str(active).zfill(3)
    else:
        raise SyncError("Invalid active Logic alternative.")
    base = f"Alternatives/{variant}/"
    project = inside(source, base + "ProjectData")
    if not project.is_file() or not project.stat().st_size:
        raise SyncError("Logic ProjectData is missing. Save the active project first.")
    meta = _plist(inside(source, base + "MetaData.plist"))
    bpm = finite(meta.get("BeatsPerMinute"), "Logic tempo")
    num = meta.get("SongSignatureNumerator")
    den = meta.get("SongSignatureDenominator")
    rate = finite(meta.get("SampleRate"), "Logic sample rate")
    if not 20 <= bpm <= 999 or not rate.is_integer() or not 8000 <= rate <= 192000:
        raise SyncError("Unsupported Logic tempo or sample rate.")
    if type(num) is not int or not 1 <= num <= 32 or type(den) is not int or den not in (1, 2, 4, 8, 16, 32):
        raise SyncError("Invalid Logic time signature.")
    return LogicInfo(source, source.stem, variant, bpm, num, den, int(rate), sha256(project))


def _label(text: str) -> str:
    return re.sub(r"[\x00-\x1f\ufffe\uffff]", " ", text)


def import_revision(folder: Path, destination: Path) -> Path:
    """FCPXML uses absolute media URLs, so generate it on the receiving machine."""
    m = validate(folder)
    destination = destination.expanduser().resolve()
    if any(p.suffix.lower() == ".logicx" for p in (destination, *destination.parents)) or destination.is_relative_to(folder.resolve()):
        raise SyncError("Choose a destination outside the source revision and Logic project.")
    target = destination / (safe_name(m["project_name"]) + "_" + m["revision_id"][:12] + "_logic")
    if target.exists():
        raise SyncError("This Logic return already exists. Use the existing session.fcpxml.")
    rate = m["sample_rate"]
    duration = f'{m["tracks"][0]["frames"]}/{rate}s'
    tempo = m["tempo"]
    timing = f'{tempo["bpm"]:g} BPM, {tempo["numerator"]}/{tempo["denominator"]}, {rate} Hz'
    root = ET.Element("fcpxml", version="1.8")
    resources = ET.SubElement(root, "resources")
    ET.SubElement(resources, "format", id="r1", name="FFVideoFormat1080p25",
                  frameDuration="1/25s", width="1920", height="1080")
    project = ET.SubElement(root, "project", name=_label(m["project_name"]) + " — " + timing)
    seq = ET.SubElement(project, "sequence", format="r1", duration=duration, tcStart="0s", audioLayout="stereo")
    if rate in (32000, 44100, 48000, 88200, 96000, 176400, 192000):
        seq.set("audioRate", f"{rate / 1000:g}k")
    gap = ET.SubElement(ET.SubElement(seq, "spine"), "gap", start="0s", offset="0s", duration=duration)
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        stage = Path(tmp)
        (stage / "audio").mkdir()
        for index, track in enumerate(m["tracks"], 1):
            reference = track["role"] == "reference"
            name = ("REFERENCE — " if reference else "") + _label(track["name"])
            relative = f'audio/{index:03d}_{safe_name(name)}.wav'
            copied = stage / relative
            shutil.copyfile(inside(folder, track["file"]), copied)
            if sha256(copied) != m["files"][track["file"]]["sha256"]:
                raise SyncError("Media changed during import. Wait for sync and try again.")
            asset = f"r{index + 1}"
            ET.SubElement(resources, "asset", id=asset, name=name, src=(target / relative).as_uri(),
                          hasAudio="1", audioSources="1", audioChannels=str(wav_info(copied)["channels"]),
                          audioRate=str(rate), start="0s", duration=duration)
            ET.SubElement(gap, "asset-clip", ref=asset, name=name, lane=str(-index), offset="0s",
                          start="0s", duration=duration, enabled="0" if reference else "1")
        for marker in m.get("markers", []):
            frame = round(marker["seconds"] * rate)
            if frame < m["tracks"][0]["frames"]:
                ET.SubElement(gap, "marker", start=f"{frame}/{rate}s", value=_label(marker["name"]))
        ET.indent(root)
        xml = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n' + ET.tostring(root, encoding="unicode")
        (stage / "session.fcpxml").write_text(xml + "\n", encoding="utf-8")
        (stage / "README.txt").write_text(
            f"Set Logic to {timing}.\nChoose File > Import > Final Cut Pro XML and select session.fcpxml.\n"
            "Keep this folder in place. Save as a new Logic project with its audio copied in.\n"
            "Alternatively, drag the numbered WAVs to bar 1 on separate tracks. Keep references muted.\n",
            encoding="utf-8")
        stage.rename(target)
    return target / "session.fcpxml"
