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
    c1, c2, c3, c4 = (
        ("#4A2429", "#7D2F37", "#B83A45", "#E8E0D2")
        if dark
        else ("#D8B6B4", "#C27D82", "#A52D3A", "#171719")
    )

    new_vars = f"--cb:transparent;--cs:{cs};--ce:{ce};--c0:{ce};--c1:{c1};--c2:{c2};--c3:{c3};--c4:{c4}"
    svg = re.sub(r":root\{[^}]+\}", f":root{{{new_vars}}}", svg, count=1)
    svg = svg.replace("shape-rendering:geometricPrecision", "shape-rendering:crispEdges")

    # Ensure crisp dark/light card background inside the SVG frame if not already added
    if 'data-kinetic-bg="1"' not in svg:
        svg = re.sub(
            r'(<svg\b[^>]*>)',
            rf'\1<rect data-kinetic-bg="1" x="-16" y="-32" width="880" height="192" rx="6" fill="{bg}" stroke="{border}" stroke-width="1"/>',
            svg,
            count=1,
        )
    else:
        svg = re.sub(
            r'<rect data-kinetic-bg="1"[^>]*/>',
            f'<rect data-kinetic-bg="1" x="-16" y="-32" width="880" height="192" rx="6" fill="{bg}" stroke="{border}" stroke-width="1"/>',
            svg,
            count=1,
        )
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
