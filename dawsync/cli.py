from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from . import logic
from .ableton import inspect_set, prepare_render, import_revision
from .common import SyncError
from .engine import DATA, publish, publish_completed, publish_stems
from .package import validate


def main():
    p = argparse.ArgumentParser(description="Audio collaboration for Ableton Live, Logic Pro and REAPER")
    sub = p.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect", help="Read a Live 12 set or Logic Pro project without changing it")
    inspect.add_argument("source", type=Path)
    prepare = sub.add_parser("prepare", help="Make an isolated render copy")
    prepare.add_argument("source", type=Path)
    prepare.add_argument("job", type=Path)
    prepare.add_argument("--loop", action="store_true")
    prepare.add_argument("--tail", type=float, default=4)
    for cmd in ("publish", "publish-renders"):
        parser = sub.add_parser(cmd)
        parser.add_argument("source" if cmd == "publish" else "job", type=Path)
        parser.add_argument("exchange", type=Path)
        parser.add_argument("--project-id", required=True)
        if cmd == "publish":
            export = parser.add_mutually_exclusive_group()
            export.add_argument("--whole-timeline", action="store_true")
            export.add_argument("--stems", type=Path, help="Folder of aligned WAV exports (required for Logic)")
    check = sub.add_parser("validate")
    check.add_argument("revision", type=Path)
    receive = sub.add_parser("import")
    receive.add_argument("revision", type=Path)
    receive.add_argument("destination", type=Path)
    receive.add_argument("--original", type=Path)
    receive.add_argument("--target", choices=("ableton", "logic"), default="ableton")
    args = p.parse_args()
    try:
        if args.command == "inspect":
            reader = logic.inspect_project if args.source.suffix.lower() == ".logicx" else inspect_set
            result = asdict(reader(args.source))
        elif args.command == "prepare":
            result = prepare_render(args.source, args.job, args.tail, args.loop)
        elif args.command == "validate":
            result = validate(args.revision)
        elif args.command == "import":
            if args.target == "logic":
                if args.original:
                    raise SyncError("Logic imports always create a new FCPXML session. Omit --original.")
                result = logic.import_revision(args.revision, args.destination)
            else:
                result = import_revision(args.revision, args.destination, args.original)
        elif args.command == "publish-renders":
            result = publish_completed(args.job, args.exchange, args.project_id, DATA / "state.sqlite")
        elif args.stems:
            result = publish_stems(args.source, args.stems, args.exchange, args.project_id)
        else:
            result = publish(args.source, args.exchange, args.project_id, use_loop=not args.whole_timeline, log=print)
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    except (SyncError, OSError) as exc:
        p.exit(1, f"DAWSync: {exc}\n")


if __name__ == "__main__":
    main()
