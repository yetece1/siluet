"""Uygulama ve paket simgelerini amblem SVG'sinden üretir.

Kullanım: python tools/make_icons.py
Gerekenler: rsvg-convert (librsvg). Üretilenler (adlar paketlemenin beklediği gibi kalır):
  siluet/ui/assets/icon.png   512 px, pencere simgesi
  packaging/linux/siluet.png  256 px, .desktop simgesi
  packaging/icon.ico          16–256 px, Windows (PNG sıkıştırmalı ICO girdileri)
"""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "packaging" / "emblem-dark.svg"
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)


def render(size: int, out: Path) -> None:
    subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), str(SOURCE), "-o", str(out)], check=True)


def write_ico(pngs: list[tuple[int, bytes]], out: Path) -> None:
    header = struct.pack("<HHH", 0, 1, len(pngs))
    offset = 6 + 16 * len(pngs)
    entries, blobs = b"", b""
    for size, data in pngs:
        dim = 0 if size >= 256 else size  # 0 = 256 px
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset + len(blobs))
        blobs += data
    out.write_bytes(header + entries + blobs)


def main() -> int:
    if shutil.which("rsvg-convert") is None:
        print("rsvg-convert bulunamadı (librsvg).", file=sys.stderr)
        return 1
    render(512, ROOT / "siluet" / "ui" / "assets" / "icon.png")
    render(256, ROOT / "packaging" / "linux" / "siluet.png")
    with tempfile.TemporaryDirectory() as tmp:
        pngs = []
        for size in ICO_SIZES:
            path = Path(tmp) / f"{size}.png"
            render(size, path)
            pngs.append((size, path.read_bytes()))
        write_ico(pngs, ROOT / "packaging" / "icon.ico")
    print("Simgeler üretildi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
