from __future__ import annotations

from pathlib import Path
import hashlib
import os
import subprocess
import sys
import time
import unicodedata

from . import logic
from .ableton import exported_sources, import_revision, inspect_set, prepare_render
from .common import SyncError, new_id, read_json, wav_info
from .macos import APP, export_set, transport_idle
from .package import create_revision, validate
from .state import State


def data_directory() -> Path:
    if home := os.environ.get("DAWSYNC_HOME"):
        return Path(home).expanduser()
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "DAWSync"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/DAWSync"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "DAWSync"


DATA = data_directory()


def expected_render_duration(plan: dict) -> float:
    beats_per_bar = plan.get("numerator", 4) * 4 / plan.get("denominator", 4)
    return plan["bars"] * beats_per_bar * 60 / plan["bpm"]


def publish_completed(job: Path, exchange: Path, project_id: str, state_path: Path) -> Path:
    plan = read_json(job / "plan.json")
    sources = exported_sources(job, plan)
    expected = expected_render_duration(plan)
    for source in sources:
        info = wav_info(Path(source["path"]))
        if abs(info["duration"] - expected) > 1.5 / info["sample_rate"]:
            raise SyncError("Export duration differs from the requested range. Check Live's export settings.")
    return _publish_revision(exchange, project_id, state_path, project_name=plan["name"],
                             sources=sources, bpm=plan["bpm"], markers=plan["markers"],
                             numerator=plan.get("numerator", 4), denominator=plan.get("denominator", 4),
                             content_end_seconds=plan.get("content_end_seconds"),
                             original_set_hash=plan["source_hash"])


def _publish_revision(exchange, project_id, state_path, **kwargs):
    state = State(state_path)
    try:
        folder = create_revision(exchange, project_id=project_id, parent_revision=state.head(project_id), **kwargs)
        m = validate(folder)
        state.register(m, folder)
        state.advance(m)
    finally:
        state.close()
    return folder


def publish_stems(source: Path, stems: Path, exchange: Path, project_id: str, *, data=DATA):
    """Publish an explicit export directory, never the raw recordings in a DAW project."""
    is_logic = source.suffix.lower() == ".logicx"
    info = logic.inspect_project(source) if is_logic else inspect_set(source)
    if is_logic and exchange.expanduser().resolve().is_relative_to(info.source):
        raise SyncError("Choose a shared folder outside the Logic project.")
    stems = stems.expanduser().resolve()
    if not stems.is_dir() or any(p.suffix.lower() == ".logicx" for p in (stems, *stems.parents)):
        raise SyncError("Choose a separate folder of exported WAV tracks outside the Logic package.")
    sources = []
    seen = set()
    daw = "logic" if is_logic else "ableton"
    for path in sorted(stems.iterdir(), key=lambda p: p.name.casefold()):
        if path.name.startswith(".") or path.suffix.lower() != ".wav":
            continue
        if path.is_symlink() or not path.is_file():
            raise SyncError(f"Expected an exported WAV file, not a link or folder: {path.name}")
        audio = wav_info(path)
        if is_logic and audio["sample_rate"] != info.sample_rate:
            raise SyncError(f"Export {path.name} at the Logic project's sample rate ({info.sample_rate} Hz).")
        key = unicodedata.normalize("NFC", path.stem).casefold()
        if key in seen:
            raise SyncError("Give each exported track a unique filename, ignoring capitalization.")
        seen.add(key)
        reference = key == "reference_main"
        tid = "reference_main" if reference else f"t_{daw}_" + hashlib.sha256(key.encode()).hexdigest()[:16]
        sources.append(dict(id=tid, name="Main mix" if reference else path.stem, path=path,
                            role="reference" if reference else "stem"))
    if not sources:
        raise SyncError("No WAV tracks found. Export all tracks over the same range starting at bar 1.")
    folder = _publish_revision(exchange, project_id, data / "state.sqlite", project_name=info.name,
                               source_daw=daw, sources=sources, bpm=info.bpm, numerator=info.numerator,
                               denominator=info.denominator, markers=[] if is_logic else info.markers,
                               original_set_hash=info.source_hash, render_policy="user-exported aligned WAV tracks")
    return {"folder": str(folder), "source_hash": info.source_hash}


def publish(source: Path, exchange: Path, project_id: str, *, use_loop=True, tail=4, data=DATA, log=lambda x: None):
    if source.suffix.lower() == ".logicx":
        raise SyncError("Logic publishing requires exported WAV tracks. Use --stems with the export folder.")
    idle_deadline = time.monotonic() + 60 * 60
    waiting = False
    while not transport_idle():
        if not waiting:
            log("Waiting for Ableton playback/recording to stop…")
            waiting = True
        if time.monotonic() > idle_deadline:
            raise SyncError("Live stayed busy for an hour. Save your set and publish again when stopped.")
        time.sleep(2)
    job = data / "jobs" / new_id()
    plan = prepare_render(source, job, tail_seconds=tail, use_loop=use_loop)
    export_set(plan, job / "renders", log)
    deadline = time.monotonic() + 60 * 60
    stable_signature, stable_at = None, 0
    while time.monotonic() < deadline:
        try:
            sources = exported_sources(job, plan)
            signature = tuple((str(s["path"]), Path(s["path"]).stat().st_size, Path(s["path"]).stat().st_mtime_ns) for s in sources)
            info = [wav_info(Path(s["path"])) for s in sources]
            expected = expected_render_duration(plan)
            if any(abs(x["duration"] - expected) > 1.5 / x["sample_rate"] for x in info):
                raise SyncError("Live is still rendering.")
            if signature != stable_signature:
                stable_signature, stable_at = signature, time.monotonic()
            if time.monotonic() - stable_at >= 3:
                break
        except (OSError, SyncError):
            stable_signature = None
        time.sleep(1)
    else:
        raise SyncError(f"Rendering did not finish. The isolated job is preserved at {job}.")
    folder = publish_completed(job, exchange, project_id, data / "state.sqlite")
    log("Published verified revision " + folder.name[:12])
    # A normal open request lets Live show its own unsaved-work prompt if
    # necessary. No save/discard confirmation is ever dismissed by DAWSync.
    subprocess.run(["open", "-a", APP, str(source)], check=True)
    return {"folder": str(folder), "source_hash": plan["source_hash"]}


def receive(folder: Path, original: Path | None, *, data=DATA, allow_branch=False, target="ableton",
            expected_project=None):
    m = validate(folder)
    state = State(data / "state.sqlite")
    try:
        if expected_project is not None and m["project_id"] != expected_project:
            raise SyncError("This revision belongs to a different project.")
        state.register(m, folder)
        existing = state.imported(m["revision_id"], target)
        if existing and existing.exists():
            return existing
        current = state.head(m["project_id"])
        if not allow_branch and current != m["parent_revision"]:
            raise SyncError("This update has a different parent. Both branches are preserved; import it explicitly to choose it.")
        if target == "logic":
            result = logic.import_revision(folder, data / "returns")
        else:
            result = import_revision(folder, data / "returns", original)
        state.advance(m, allow_branch=allow_branch)
        state.record_import(m["revision_id"], result, target)
        return result
    finally:
        state.close()
