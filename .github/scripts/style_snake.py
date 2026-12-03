#!/usr/bin/env python3
"""Style Platane/snk SVG outputs for Soft Pastel Sakura dark and light rendering."""

import re
import sys
from pathlib import Path


def restyle(path: Path, dark: bool) -> None:
    svg = path.read_text(encoding="utf-8")
    bg = "#16121e" if dark else "#fff7fa"
    border = "#3c3152" if dark else "#f0d4e1"
    cs = "#ff9ebb" if dark else "#e05780"
    ce = "#221c30" if dark else "#ffffff"
    c1, c2, c3, c4 = (
        ("#2f2644", "#6e466f", "#ff9ebb", "#7ee8fa")
        if dark
        else ("#fce7f3", "#fbcfe8", "#e05780", "#0ea5e9")
    )

    new_vars = f"--cb:transparent;--cs:{cs};--ce:{ce};--c0:{ce};--c1:{c1};--c2:{c2};--c3:{c3};--c4:{c4}"
    svg = re.sub(r":root\{[^}]+\}", f":root{{{new_vars}}}", svg, count=1)
    svg = svg.replace("shape-rendering:geometricPrecision", "shape-rendering:crispEdges")

    frame = (
        f'<g data-sakura-bg="1">'
        f'<rect x="-16" y="-32" width="880" height="192" rx="10" fill="{bg}" stroke="{border}" stroke-width="1"/>'
        f'<rect x="0" y="-32" width="120" height="3" rx="1.5" fill="{cs}"/>'
        f'</g>'
    )

    svg = re.sub(r'<g data-kinetic-bg="1">.*?</g>', "", svg, flags=re.DOTALL)
    svg = re.sub(r'<rect data-kinetic-bg="1"[^>]*/>', "", svg)

    if 'data-sakura-bg="1"' in svg:
        svg = re.sub(r'<g data-sakura-bg="1">.*?</g>', frame, svg, count=1, flags=re.DOTALL)
    else:
        svg = re.sub(r'(<svg\b[^>]*>)', rf'\1{frame}', svg, count=1)

    path.write_text(svg, encoding="utf-8")


def main() -> None:
    assets = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("assets")
    dark_p = assets / "sakura-snake-dark.svg"
    light_p = assets / "sakura-snake-light.svg"
    if dark_p.exists():
        restyle(dark_p, True)
    if light_p.exists():
        restyle(light_p, False)


if __name__ == "__main__":
    main()
