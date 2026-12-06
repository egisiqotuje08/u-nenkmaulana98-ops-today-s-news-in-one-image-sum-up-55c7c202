#!/usr/bin/env python3
"""Entry point: renders the Monday 7 December 2026 front page to /output/entry.png."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from render import render

OUT = "/output/entry.png"


def run():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    page = render()
    page.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT} {os.path.getsize(OUT)} bytes {page.size}")


if __name__ == "__main__":
    run()
