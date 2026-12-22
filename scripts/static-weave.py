#!/usr/bin/env python3
"""Pack a Weave broadside for a plain-text reader or restore its named readings."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from weave import broadside, crossing


def load(source, limit):
    if source == "-":
        data = sys.stdin.buffer.read(limit + 1)
    else:
        with Path(source).open("rb") as stream:
            data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("INPUT_TOO_LARGE")
    return data.decode("utf-8")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_JSON_FIELD")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("pack", "plain", "restore"))
    parser.add_argument("input", help="file path or - for stdin")
    args = parser.parse_args()
    try:
        if args.action == "restore":
            data = json.loads(load(args.input, crossing.MAX_PACKET), object_pairs_hook=unique)
            result = crossing.restore(data).encode("utf-8")
        else:
            packet = crossing.project(load(args.input, broadside.MAX_BYTES))
            result = crossing.encode(packet) if args.action == "pack" else packet["projection"].encode("utf-8")
        sys.stdout.buffer.write(result)
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")


if __name__ == "__main__":
    main()
