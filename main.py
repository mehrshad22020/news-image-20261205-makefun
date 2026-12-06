#!/usr/bin/env python3
"""Entrypoint for the make.fun news-image-20261205 entry.

The front page is drawn ahead of time by render.py and shipped as
entry.png beside this file. This program only copies it to the output
directory, so it needs nothing but the standard library, never
touches the network, and writes the exact same bytes on every run.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import shutil
import struct
import sys
from pathlib import Path

IMAGE = "entry.png"
BYTE_CAP = 1_048_576
SIDE_CAP = 1024


def repo_image() -> Path:
    return Path(__file__).resolve().parent / IMAGE


def out_image() -> Path:
    folder = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    folder.mkdir(parents=True, exist_ok=True)
    return folder / IMAGE


def read_png_size(path: Path):
    """(width, height) from a PNG IHDR chunk, or None if not a PNG."""
    with open(path, "rb") as fh:
        head = fh.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    if head[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", head[16:24])


def refusals(path: Path):
    """One line per gate limit entry.png breaks; empty when it is fine."""
    problems = []
    nbytes = path.stat().st_size
    if nbytes > BYTE_CAP:
        problems.append(
            f"picture cap: {IMAGE} is {nbytes:,} bytes (max {BYTE_CAP:,})"
        )
    dims = read_png_size(path)
    if dims is None:
        problems.append(
            f"picture: {IMAGE} is not a PNG whose size can be read "
            "(by its first bytes)"
        )
    elif dims[0] > SIDE_CAP or dims[1] > SIDE_CAP:
        problems.append(
            f"picture cap: {IMAGE} is {dims[0]}x{dims[1]} pixels "
            f"(max {SIDE_CAP}x{SIDE_CAP})"
        )
    return problems


def main() -> int:
    src = repo_image()
    if not src.is_file():
        print(f"missing {IMAGE} next to main.py: {src}", file=sys.stderr)
        return 1
    dest = out_image()
    shutil.copyfile(src, dest)
    print(f"copied {src} -> {dest} ({dest.stat().st_size} bytes)")
    for line in refusals(src):
        print(f"main.py: {line}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
