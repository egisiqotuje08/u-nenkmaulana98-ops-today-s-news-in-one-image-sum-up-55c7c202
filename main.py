#!/usr/bin/env python3
"""Entry point: renders the Monday 7 December 2026 front page to /output/entry.png."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from render_std import render

OUT = "/output/entry.png"


def run():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    page = render()
    n = page.save_png(OUT)
    print(f"wrote {OUT} {n} bytes {page.w}x{page.h}")


if __name__ == "__main__":
    run()
