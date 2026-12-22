"""Compile an authored broadside, or inspect anonymous offset readings of plain text."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from html import escape
import json
from pathlib import Path
import re

MAX_BYTES = 128 * 1024
LABEL = r"[a-z][a-z0-9-]{0,23}"


@dataclass(frozen=True)
class Item:
    line: int
    kind: str
    value: str


@dataclass(frozen=True)
class Broadside:
    title: str
    lines: tuple[str, ...]
    lanes: dict[str, tuple[str, ...]]


def physical_lines(source):
    if len(source.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Source exceeds 128 KiB.")
    text = source.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.removesuffix("\n").split("\n")
    if len(lines) > 4096 or any(len(line) > 512 for line in lines):
        raise ValueError("Use at most 4096 lines of up to 512 characters.")
    return lines


def read(source):
    """Parse the surface notation with line numbers; do not decide what the lanes mean."""
    items = []
    for number, raw in enumerate(physical_lines(source), 1):
        if not raw.strip():
            continue
        head = re.fullmatch(r"(title|lanes)[ \t]+(\S.*)", raw)
        row = re.fullmatch(f"({LABEL}):[ \t]+(\\S.*)", raw)
        if head:
            items.append(Item(number, *head.groups()))
        elif row:
            role, words = row.groups()
            items.append(Item(number, "row:" + role, words))
        else:
            raise ValueError(f"line {number}: expected title, lanes or lane: text")
    return tuple(items)


def inspect(source, stride):
    """A reversible projection of physical lines, not evidence of authorial intent."""
    if type(stride) is not int or not 2 <= stride <= 8:
        raise ValueError("Choose a stride between 2 and 8.")
    lines = physical_lines(source)
    return {
        "interpretation": "UNASSIGNED",
        "straight": lines,
        "stride": stride,
        "lanes": [
            {"offset": i + 1, "line_numbers": list(range(i + 1, len(lines) + 1, stride)),
             "lines": lines[i::stride]}
            for i in range(stride)
        ],
    }


def expand(items):
    """Assign structural roles, check complete rounds, and produce a round-robin reading."""
    if len(items) < 2 or items[0].kind != "title" or items[1].kind != "lanes":
        raise ValueError("Begin with a title and then a lanes declaration.")
    names = items[1].value.split()
    if (not 2 <= len(names) <= 8 or len(set(names)) != len(names)
            or any(re.fullmatch(LABEL, name) is None for name in names)):
        raise ValueError(f"line {items[1].line}: declare 2–8 distinct lowercase lane names")
    columns = {name: [] for name in names}
    for item in items[2:]:
        if not item.kind.startswith("row:"):
            raise ValueError(f"line {item.line}: only lane lines follow the declaration")
        role = item.kind.removeprefix("row:")
        if role not in columns:
            raise ValueError(f"line {item.line}: unknown lane {role!r}")
        columns[role].append(item.value)
    if len({len(lines) for lines in columns.values()}) != 1 or not columns[names[0]]:
        raise ValueError("Every lane must have the same nonzero number of lines.")
    lines = tuple(line for round_ in zip(*columns.values(), strict=True) for line in round_)
    # Verify the inverse with positions, not text equality alone: duplicate lines are valid.
    split = inspect("\n".join(lines), len(names))["lanes"]
    if (sorted(p for lane in split for p in lane["line_numbers"]) != list(range(1, len(lines) + 1))
            or any(lane["lines"] != columns[name] for name, lane in zip(names, split, strict=True))):
        raise ValueError("Round-trip verification failed.")
    return Broadside(items[0].value, lines, {name: tuple(columns[name]) for name in names})


def render_html(broadside):
    lines = "".join(f"<li>{escape(line)}</li>\n" for line in broadside.lines)
    lanes = "".join(f'<section><h3>{escape(role)}</h3><p>'
                    + "<br>\n".join(escape(line) for line in track) + "</p></section>\n"
                    for role, track in broadside.lanes.items())
    title = escape(broadside.title)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{title}</title>
<style>body{{background:#fbf6e9;color:#2a2421;font:19px/1.6 Georgia,serif;max-width:36rem;margin:3rem auto;padding:0 1rem}} li{{padding-left:.4rem}} li::marker{{color:#6d5546;font-size:.8em}} details{{margin-top:2rem;border-top:1px solid #9d897c;padding-top:1rem}} summary{{cursor:pointer}} @media print{{body{{margin:0;color:#000;background:#fff}} details{{display:none}} li{{padding-left:0}} li::marker{{color:transparent}} }}</style></head>
<body><main><h1>{title}</h1><ol>{lines}</ol>
<details><summary>Read by lane</summary>{lanes}</details></main></body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    build = sub.add_parser("build")
    build.add_argument("source", type=Path)
    build.add_argument("--format", choices=("text", "json", "html"), default="text")
    probe = sub.add_parser("inspect")
    probe.add_argument("source", type=Path)
    probe.add_argument("--stride", type=int, required=True)
    args = parser.parse_args()
    try:
        with args.source.open("rb") as f:
            data = f.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Source exceeds 128 KiB.")
        source = data.decode("utf-8")
        if args.mode == "inspect":
            print(json.dumps(inspect(source, args.stride), indent=2, ensure_ascii=False))
        else:
            result = expand(read(source))
            if args.format == "html":
                print(render_html(result), end="")
            elif args.format == "json":
                print(json.dumps({"title": result.title, "straight": result.lines,
                                  "named_lanes": result.lanes}, indent=2, ensure_ascii=False))
            else:
                print("\n".join(result.lines))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")


if __name__ == "__main__":
    main()
