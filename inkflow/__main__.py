import argparse
import json
from typing import Any

from .graph import validate
from .runtime import trace


def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(required=True, dest="command")
    for command in ("validate", "trace"):
        sub = commands.add_parser(command)
        sub.add_argument("file")
        if command == "trace":
            sub.add_argument("--inputs", default="{}")
            sub.add_argument("--limit", type=int, default=256)
    args = parser.parse_args()
    try:
        with open(args.file, "rb") as file:
            raw = file.read(65537)
        if len(raw) > 65536:
            raise ValueError("file exceeds 64 KiB")
        data = json.loads(raw.decode(), object_pairs_hook=unique)
        if args.command == "validate":
            validate(data)
            print(json.dumps({"valid": True}))
            return 0
        if len(args.inputs) > 65536:
            raise ValueError("inputs too large")
        result = trace(
            data, json.loads(args.inputs, object_pairs_hook=unique), args.limit
        )
        print(json.dumps(result))
        return int(result["stop"] != "end")
    except (ValueError, OSError, RecursionError) as error:
        print(json.dumps({"error": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
