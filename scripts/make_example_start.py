#!/usr/bin/env python3
"""Generate the synthetic placeholder start frame for the Quick start example.

The committed ``examples/example_start.png`` is a generated placeholder, not a
real video frame: a rain-lit doorway with a lone traveler silhouette, drawn
with only the Python standard library so it can be regenerated anywhere.

Usage:
    python3 scripts/make_example_start.py [--output examples/example_start.png]
"""

from __future__ import annotations

import argparse
import struct
import zlib
from pathlib import Path

WIDTH = 384
HEIGHT = 576


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    chunk = struct.pack(">I", len(data)) + chunk_type + data
    return chunk + struct.pack(">I", zlib.crc32(chunk_type + data) & 0xFFFFFFFF)


def _lerp(a: int, b: int, t: float) -> int:
    return round(a + (b - a) * t)


def _pixel(x: int, y: int) -> tuple[int, int, int]:
    """Rain-lit doorway scene: dark blue-grey gradient, warm lit doorway,
    dark traveler silhouette in front of it."""
    t = y / (HEIGHT - 1)
    # Sky / wall gradient: dusky blue-grey at the top, warmer near the floor.
    r, g, b = _lerp(38, 74, t), _lerp(48, 66, t), _lerp(66, 58, t)
    # Warm doorway rectangle, centre of frame.
    if 138 <= x < 246 and 150 <= y < 460:
        glow = 1.0 - abs(x - 192) / 54
        r = _lerp(r, 214, 0.55 + 0.25 * glow)
        g = _lerp(g, 164, 0.55 + 0.25 * glow)
        b = _lerp(b, 92, 0.55 + 0.25 * glow)
    # Traveler silhouette: head circle + body, standing in the doorway.
    dx, dy = x - 192, y - 300
    if dx * dx + dy * dy <= 26 * 26:
        r, g, b = 24, 24, 30
    elif 168 <= x < 216 and 326 <= y < 470:
        # Cloak: wider at the bottom.
        spread = (y - 326) / 144 * 22
        if 192 - 24 - spread <= x < 192 + 24 + spread:
            r, g, b = 24, 24, 30
    return r, g, b


def write_placeholder_png(path: Path) -> None:
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)  # filter: none
        for x in range(WIDTH):
            raw.extend(_pixel(x, y))
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), level=9))
        + _png_chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)
    print(f"wrote {path} ({WIDTH}x{HEIGHT})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("examples/example_start.png"))
    args = parser.parse_args()
    write_placeholder_png(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
