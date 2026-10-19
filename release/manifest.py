"""MOCK release manifest tool: init/extend/verify/check-live/note on a hash-chained JSON file."""
import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def sha256(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def set_pairs(doc: dict[str, Any], pairs: list[str] | None) -> None:
    for pair in pairs or []:
        key, _, value = pair.partition("=")
        *parents, leaf = key.split(".")
        node = doc
        for part in parents:
            node = node.setdefault(part, {})
        node[leaf] = value


def get_key(doc: dict[str, Any], key: str) -> Any:
    node: Any = doc
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def write(doc: dict[str, Any], out: str) -> None:
    Path(out).write_text(json.dumps(doc, indent=2))
    print(f"wrote {out} (phase={doc['phase']})")


def cmd_init(args: argparse.Namespace) -> None:
    doc: dict[str, Any] = {"phase": args.phase, "created": datetime.now(UTC).isoformat()}
    set_pairs(doc, args.set)
    write(doc, args.out)


def cmd_extend(args: argparse.Namespace) -> None:
    doc = json.loads(Path(args.in_file).read_text())
    doc["previous_phase"] = doc["phase"]
    doc["previous_sha256"] = sha256(args.in_file)
    doc["phase"] = args.phase
    doc["created"] = datetime.now(UTC).isoformat()
    doc["attachments"] = {
        name: sha256(name) if Path(name).is_file() else "missing" for name in args.attach or []
    }
    set_pairs(doc, args.set)
    write(doc, args.out)


def cmd_verify(args: argparse.Namespace) -> None:
    doc = json.loads(Path(args.file).read_text())
    if doc.get("phase") != args.phase:
        sys.exit(f"phase mismatch: {doc.get('phase')} != {args.phase}")
    for expect in args.expect or []:
        key, _, value = expect.partition("=")
        if str(get_key(doc, key)) != value:
            sys.exit(f"{key}: expected {value!r}, found {get_key(doc, key)!r}")
    print(f"{args.file} verified (phase={args.phase})")


def cmd_check_live(args: argparse.Namespace) -> None:
    doc = json.loads(Path(args.manifest).read_text())
    with urllib.request.urlopen(args.url, timeout=10) as response:
        live = json.load(response)
    if live.get("release_id") != get_key(doc, "release.id"):
        sys.exit(f"live release {live.get('release_id')} != manifest {get_key(doc, 'release.id')}")
    print("live identity matches manifest")


def cmd_note(args: argparse.Namespace) -> None:
    doc = json.loads(Path(args.file).read_text())
    doc.setdefault("notes", {})["alias_update"] = args.alias_update
    write(doc, args.file)


def main() -> None:
    parser = argparse.ArgumentParser(description="MOCK release manifest tool")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init")
    init.add_argument("--phase", required=True)
    init.add_argument("--out", required=True)
    init.add_argument("--set", action="append")
    init.set_defaults(func=cmd_init)

    extend = sub.add_parser("extend")
    extend.add_argument("--in", dest="in_file", required=True)
    extend.add_argument("--phase", required=True)
    extend.add_argument("--out", required=True)
    extend.add_argument("--set", action="append")
    extend.add_argument("--attach", nargs="+")
    extend.set_defaults(func=cmd_extend)

    verify = sub.add_parser("verify")
    verify.add_argument("file")
    verify.add_argument("--phase", required=True)
    verify.add_argument("--expect", action="append")
    verify.set_defaults(func=cmd_verify)

    live = sub.add_parser("check-live")
    live.add_argument("--manifest", required=True)
    live.add_argument("--url", required=True)
    live.set_defaults(func=cmd_check_live)

    note = sub.add_parser("note")
    note.add_argument("--file", required=True)
    note.add_argument("--alias-update", required=True)
    note.set_defaults(func=cmd_note)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
