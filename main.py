#!/usr/bin/env python3
"""Entry program: writes /output/entry.png (Monday 7 December 2026 front page)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from render import render


def main():
    out = "/output/entry.png"
    os.makedirs("/output", exist_ok=True)
    img = render("a")
    img.save(out, "PNG", optimize=True)
    print(f"wrote {out} {os.path.getsize(out)} bytes {img.size}")


if __name__ == "__main__":
    main()
