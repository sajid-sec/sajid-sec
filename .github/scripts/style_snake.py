#!/usr/bin/env python3
"""Style Platane/snk SVG outputs for Soft Pastel Sakura dark and light rendering."""

import re
import sys
from pathlib import Path


def _apply_snake_growth(svg: str) -> str:
    """Wrap snake segments and step scale up smoothly each time a contribution block is eaten."""
    # Remove any prior growth style block so styling stays idempotent.
    svg = re.sub(r"/\*sakura-growth\*/.*?/\*end-sakura-growth\*/", "", svg, flags=re.DOTALL)

    dur_match = re.search(r"\.s\{[^}]*animation:[^;]*\s(\d+ms)\s+infinite", svg)
    duration = dur_match.group(1) if dur_match else "25000ms"

    eat_times = sorted(float(t) for t in re.findall(r"@keyframes c[0-9a-z]+\{([0-9.]+)%", svg))
    if not eat_times:
        return svg

    # Wrap raw <rect class="s s{i}" .../> once into centered <g class="s s{i}"><g transform="translate(8,8)"><rect class="sb sb{i}" .../></g></g>.
    def wrap_rect(match: re.Match[str]) -> str:
        attrs = dict(re.findall(r'([a-zA-Z0-9_-]+)="([^"]*)"', match.group(0)))
        cls = attrs.get("class", "")
        idx_m = re.search(r"\bs(\d+)\b", cls)
        if not idx_m:
            return match.group(0)
        idx = idx_m.group(1)
        w = float(attrs.get("width", "14.4"))
        h_val = float(attrs.get("height", "14.4"))
        rx = attrs.get("rx", "4.0")
        ry = attrs.get("ry", rx)
        return (
            f'<g class="s s{idx}"><g transform="translate(8,8)">'
            f'<rect class="sb sb{idx}" x="{-w / 2:.2f}" y="{-h_val / 2:.2f}" '
            f'width="{w:.1f}" height="{h_val:.1f}" rx="{rx}" ry="{ry}"/>'
            f"</g></g>"
        )

    svg = re.sub(r'<rect class="s s\d+"[^>]*/>', wrap_rect, svg)

    seg_indices = sorted({int(m) for m in re.findall(r'<rect class="sb sb(\d+)"', svg)})
    if not seg_indices:
        return svg

    start_scales = [0.36, 0.28, 0.20, 0.14]
    end_scales = [1.14, 1.11, 1.07, 1.03]

    css_parts = [f"/*sakura-growth*/.sb{{shape-rendering:crispEdges;animation:none linear {duration} infinite}}"]
    n_eats = len(eat_times)

    for idx in seg_indices:
        s0 = start_scales[idx] if idx < len(start_scales) else 0.14
        s1 = end_scales[idx] if idx < len(end_scales) else 1.00
        frames = [f"0%{{transform:scale({s0:.3f})}}"]
        prev_scale = s0
        prev_end = 0.0

        for step_i, eat_t in enumerate(eat_times):
            next_t = eat_times[step_i + 1] if step_i + 1 < n_eats else 99.5
            dt = min(0.22, max(0.05, (next_t - eat_t) * 0.5))
            new_scale = s0 + (s1 - s0) * ((step_i + 1) / n_eats)
            if eat_t > prev_end + 0.005:
                frames.append(f"{eat_t:.2f}%{{transform:scale({prev_scale:.3f})}}")
            stop_t = min(99.55, eat_t + dt)
            frames.append(f"{stop_t:.2f}%{{transform:scale({new_scale:.3f})}}")
            prev_scale = new_scale
            prev_end = stop_t

        hold_t = max(prev_end + 0.02, 99.65)
        if hold_t < 99.95:
            frames.append(f"{hold_t:.2f}%{{transform:scale({prev_scale:.3f})}}")
        frames.append(f"100%{{transform:scale({s0:.3f})}}")

        css_parts.append(f"@keyframes sb{idx}{{{''.join(frames)}}}")
        css_parts.append(f".sb.sb{idx}{{transform:scale({s0:.3f});animation-name:sb{idx}}}")

    css_parts.append("/*end-sakura-growth*/")
    growth_css = "".join(css_parts)
    svg = svg.replace("</style>", f"{growth_css}</style>", 1)
    return svg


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

    svg = _apply_snake_growth(svg)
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
