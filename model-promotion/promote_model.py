"""MOCK registry operations: register-candidate and set-alias."""
import argparse
import json
from pathlib import Path


def register_candidate(args: argparse.Namespace) -> None:
    registration = {"mock": True, "run_id": "mock-run", "model_version": "1"}
    Path(args.out).write_text(json.dumps(registration))
    print("MOCK register-candidate: wrote", args.out)


def set_alias(args: argparse.Namespace) -> None:
    print(f"MOCK set-alias: {args.alias} -> version {args.version}")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    register = sub.add_parser("register-candidate")
    register.add_argument("--out", required=True)
    register.set_defaults(func=register_candidate)

    alias = sub.add_parser("set-alias")
    alias.add_argument("--alias", required=True)
    alias.add_argument("--version", required=True)
    alias.set_defaults(func=set_alias)

    args, _ = parser.parse_known_args()
    args.func(args)


if __name__ == "__main__":
    main()
