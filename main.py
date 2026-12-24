#!/usr/bin/env python3
"""Re-Gifting the Turkey: write the bundled picture to /output/entry.png.

The picture shows a golden retriever caught beside the ruined Christmas
dinner, desperately re-wrapping the half-eaten turkey in red paper with a
gold bow and a "FROM SANTA" tag, tape in one paw, gravy on its muzzle,
cranberry pawprints across the tablecloth, doing its best innocent face.

This program validates the bundled JPEG against the contest gate (a whole
JPEG, at most 1 MiB and 1024 by 1024 pixels), copies it to
/output/entry.png, and verifies the copy byte for byte by sha256.
Standard library only, no network, deterministic.
"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "dog.jpg")
TARGET = "/output/entry.png"
MAX_BYTES = 1024 * 1024
MAX_SIDE = 1024


def jpeg_size(data):
    """Return (width, height) from the JPEG start-of-frame segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("missing JPEG start-of-image marker")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"expected a marker at offset {pos}")
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            raise ValueError("truncated JPEG segment")
        # SOF0-SOF15 carry the frame size, except DHT, JPG and DAC.
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(
                ">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:
            break
        pos += 2 + length
    raise ValueError("no start-of-frame segment found")


def check_gate(data):
    if len(data) > MAX_BYTES:
        raise ValueError(f"{len(data)} bytes is over the 1 MiB gate")
    if not data.endswith(b"\xff\xd9"):
        raise ValueError("missing JPEG end-of-image marker")
    width, height = jpeg_size(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"{width}x{height} is over the 1024x1024 gate")
    return width, height


def main():
    with open(SOURCE, "rb") as handle:
        data = handle.read()
    try:
        width, height = check_gate(data)
    except ValueError as error:
        sys.exit(f"dog.jpg fails the gate: {error}")
    os.makedirs(os.path.dirname(TARGET), exist_ok=True)
    staging = TARGET + ".tmp"
    with open(staging, "wb") as handle:
        handle.write(data)
    os.replace(staging, TARGET)
    with open(TARGET, "rb") as handle:
        written = handle.read()
    digest = hashlib.sha256(data).hexdigest()
    if hashlib.sha256(written).hexdigest() != digest:
        sys.exit("the copy at /output/entry.png does not match dog.jpg")
    print(f"wrote {TARGET}: {width}x{height} JPEG, {len(data)} bytes, "
          f"sha256 {digest}")


if __name__ == "__main__":
    main()
