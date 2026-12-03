#!/usr/bin/env python3
"""Style Platane/snk SVG outputs for crisp KINETIC INK dark and light rendering at all viewport widths."""

import re
import sys
from pathlib import Path


def restyle(path: Path, dark: bool) -> None:
    svg = path.read_text(encoding="utf-8")
    bg = "#101014" if dark else "#F0EDE5"
    border = "#2D2E35" if dark else "#CFC9BD"
    cs = "#B83A45" if dark else "#A52D3A"
    ce = "#1B1B20" if dark else "#E5E0D6"
    secondary = "#687C80" if dark else "#64777A"
    c1, c2, c3, c4 = (
        ("#4A2429", "#7D2F37", "#B83A45", "#E8E0D2")
        if dark
        else ("#D8B6B4", "#C27D82", "#A52D3A", "#171719")
    )

    new_vars = f"--cb:transparent;--cs:{cs};--ce:{ce};--c0:{ce};--c1:{c1};--c2:{c2};--c3:{c3};--c4:{c4}"
    svg = re.sub(r":root\{[^}]+\}", f":root{{{new_vars}}}", svg, count=1)
    svg = svg.replace("shape-rendering:geometricPrecision", "shape-rendering:crispEdges")

    frame = (
        f'<g data-kinetic-bg="1">'
        f'<rect x="-16" y="-32" width="880" height="192" rx="6" fill="{bg}" stroke="{border}" stroke-width="1"/>'
        f'<rect x="-16" y="-32" width="120" height="3" fill="{cs}">'
        f'<animate attributeName="width" values="90;156;120;90" dur="10s" repeatCount="indefinite"/>'
        f'</rect>'
        f'<path d="M 852 -22 L 852 -10 M 840 -22 L 852 -22" fill="none" stroke="{secondary}" stroke-width="1" opacity="0.6"/>'
        f'<path d="M -4 148 L -4 136 M -4 148 L 8 148" fill="none" stroke="{secondary}" stroke-width="1" opacity="0.6"/>'
        f'</g>'
    )

    # Replace any existing data-kinetic-bg block/rect, or insert right after <svg ...>
    if 'data-kinetic-bg="1"' in svg:
        svg = re.sub(r'<g data-kinetic-bg="1">.*?</g>', frame, svg, count=1, flags=re.DOTALL)
        svg = re.sub(r'<rect data-kinetic-bg="1"[^>]*/>', frame, svg, count=1)
    else:
        svg = re.sub(r'(<svg\b[^>]*>)', rf'\1{frame}', svg, count=1)

    path.write_text(svg, encoding="utf-8")


def main() -> None:
    assets = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("assets")
    dark_p = assets / "snake-dark.svg"
    light_p = assets / "snake-light.svg"
    if dark_p.exists():
        restyle(dark_p, True)
    if light_p.exists():
        restyle(light_p, False)


if __name__ == "__main__":
    main()
