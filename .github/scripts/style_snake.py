#!/usr/bin/env python3
"""Style Platane/snk SVG outputs for Soft Pastel Sakura dark and light rendering."""

import re
import sys
from pathlib import Path


def _compress_path(points: list[tuple[int, int]], start_step: int, total_steps: int) -> list[tuple[float, int, int]]:
    """Keep only corner/hold keyframes while preserving exact discrete step timing."""
    # Each element in points corresponds to step k = start_step .. total_steps - 1
    if not points:
        return []
    keep: list[tuple[int, int, int]] = [(start_step, points[0][0], points[0][1])]
    for idx in range(1, len(points) - 1):
        ax, ay = points[idx - 1]
        ux, uy = points[idx]
        bx, by = points[idx + 1]
        if not (abs((ax + bx) / 2.0 - ux) < 0.01 and abs((ay + by) / 2.0 - uy) < 0.01):
            keep.append((start_step + idx, ux, uy))
    if len(points) > 1:
        keep.append((start_step + len(points) - 1, points[-1][0], points[-1][1]))
    return [(step * 100.0 / total_steps, x, y) for step, x, y in keep]


def _extract_head_path(svg: str, total_steps: int) -> list[tuple[int, int]] | None:
    """Reconstruct exact per-step (x, y) coordinates in px from Platane/snk @keyframes s0."""
    m = re.search(r"@keyframes s0\{", svg)
    if not m:
        return None
    start = m.end()
    depth = 1
    idx = start
    while depth and idx < len(svg):
        if svg[idx] == "{":
            depth += 1
        elif svg[idx] == "}":
            depth -= 1
        idx += 1
    s0_body = svg[start : idx - 1]

    kfs: list[tuple[float, float, float]] = []
    for part in s0_body.split("}"):
        if not part.strip():
            continue
        pcts_str, style = part.split("{", 1)
        xm = re.search(r"translate\((-?\d+(?:\.\d+)?)px,(-?\d+(?:\.\d+)?)px\)", style)
        if not xm:
            continue
        x, y = float(xm.group(1)), float(xm.group(2))
        for pct in pcts_str.split(","):
            kfs.append((float(pct.rstrip("%")), x, y))
    if not kfs:
        return None
    kfs.sort()

    path: list[tuple[int, int]] = []
    for k in range(total_steps):
        t = k * 100.0 / total_steps
        pos: tuple[int, int] | None = None
        for j in range(len(kfs) - 1):
            t0, x0, y0 = kfs[j]
            t1, x1, y1 = kfs[j + 1]
            if t0 - 1e-6 <= t <= t1 + 1e-6:
                alpha = 0.0 if abs(t1 - t0) < 1e-9 else (t - t0) / (t1 - t0)
                px = round((x0 + (x1 - x0) * alpha) / 16.0) * 16
                py = round((y0 + (y1 - y0) * alpha) / 16.0) * 16
                pos = (px, py)
                break
        if pos is None:
            pos = (round(kfs[-1][1] / 16.0) * 16, round(kfs[-1][2] / 16.0) * 16)
        path.append(pos)
    return path


def _strip_keyframes(svg: str, name_pattern: str) -> str:
    """Remove complete balanced-brace @keyframes blocks matching name_pattern."""
    out: list[str] = []
    pos = 0
    pat = re.compile(rf"@keyframes (?:{name_pattern})\{{")
    while True:
        m = pat.search(svg, pos)
        if not m:
            out.append(svg[pos:])
            break
        out.append(svg[pos : m.start()])
        i = m.end()
        depth = 1
        while depth and i < len(svg):
            if svg[i] == "{":
                depth += 1
            elif svg[i] == "}":
                depth -= 1
            i += 1
        pos = i
    return "".join(out)


def _apply_snake_growth(svg: str) -> str:
    """Start with a small 2-segment snake and add a connected segment per eaten contribution block."""
    # Strip any prior growth styles/elements cleanly while preserving @keyframes s0 and .s.
    svg = re.sub(r"/\*sakura-growth\*/.*?/\*end-sakura-growth\*/", "", svg, flags=re.DOTALL)
    svg = _strip_keyframes(svg, r"s[1-9]\d*|sb\d+")
    svg = re.sub(r"\.s\.s(?:[1-9]\d*)\{[^}]*\}", "", svg)
    svg = re.sub(r'<g class="s s\d+">.*?</g></g>', "", svg)
    svg = re.sub(r'<rect class="s s\d+"[^>]*/>', "", svg)

    dur_match = re.search(r"\.s\{[^}]*animation:[^;]*\s(\d+)ms\s+infinite", svg)
    duration_ms = int(dur_match.group(1)) if dur_match else 25000
    duration = f"{duration_ms}ms"
    total_steps = max(1, round(duration_ms / 100.0))

    head_path = _extract_head_path(svg, total_steps)
    eat_times = sorted(float(t) for t in re.findall(r"@keyframes c[0-9a-z]+\{([0-9.]+)%", svg))
    if not head_path or not eat_times:
        return svg

    eat_steps: list[int] = []
    for t in eat_times:
        step = max(2, min(total_steps - 6, round(t / 100.0 * total_steps)))
        if not eat_steps or step != eat_steps[-1]:
            eat_steps.append(step)

    start_len = 2
    total_len = start_len + len(eat_steps)
    n_eats = len(eat_steps)

    extra_css: list[str] = ["/*sakura-growth*/"]
    extra_css.append(f".sb{{shape-rendering:crispEdges;animation:none linear {duration} infinite}}")

    # Helper to compute position of segment i at step k along head_path
    def seg_pos(k: int, seg_i: int) -> tuple[int, int]:
        src = k - seg_i
        if src >= 0:
            return head_path[src]
        return (seg_i * 16, -16)

    elements: list[str] = []

    for seg_i in range(total_len):
        # 1. Position keyframes (s0 already exists untouched in <style>; generate s1..s{total_len-1})
        if seg_i == 0:
            w, h_val, rx = 15.4, 15.4, 4.8
        else:
            w, h_val, rx = 15.0, 15.0, 4.4

        if seg_i >= 1:
            if seg_i < start_len:
                pts = [seg_pos(k, seg_i) for k in range(total_steps)]
                compressed = _compress_path(pts, 0, total_steps)
                # Ensure clean 0% and wrap match at 99.61% -> 0%
                kf_str = "".join(f"{t:.2f}%{{transform:translate({x}px,{y}px)}}" for t, x, y in compressed)
                sx, sy = pts[0]
            else:
                spawn_step = eat_steps[seg_i - start_len]
                pts = [seg_pos(k, seg_i) for k in range(spawn_step, total_steps)]
                compressed = _compress_path(pts, spawn_step, total_steps)
                sx, sy = pts[0]
                kf_entries = [f"0%{{transform:translate({sx}px,{sy}px)}}"]
                kf_entries.extend(f"{t:.2f}%{{transform:translate({x}px,{y}px)}}" for t, x, y in compressed)
                kf_str = "".join(kf_entries)

            extra_css.append(f"@keyframes s{seg_i}{{{kf_str}}}")
            extra_css.append(f".s.s{seg_i}{{transform:translate({sx}px,{sy}px);animation-name:s{seg_i}}}")

        # 2. Visibility + size keyframes on inner <rect class="sb sb{seg_i}">
        if seg_i == 0:
            s_min, s_max = 0.72, 1.02
            frames = [f"0%{{opacity:1;transform:scale({s_min:.3f})}}"]
            prev_s = s_min
            prev_t = 0.0
            for b_idx, et in enumerate(eat_times):
                next_t = eat_times[b_idx + 1] if b_idx + 1 < n_eats else 99.0
                dt = min(0.22, max(0.05, (next_t - et) * 0.5))
                new_s = s_min + (s_max - s_min) * ((b_idx + 1) / n_eats)
                if et > prev_t + 0.005:
                    frames.append(f"{et:.2f}%{{opacity:1;transform:scale({prev_s:.3f})}}")
                stop_t = min(99.2, et + dt)
                frames.append(f"{stop_t:.2f}%{{opacity:1;transform:scale({new_s:.3f})}}")
                prev_s = new_s
                prev_t = stop_t
            frames.append(f"99.55%{{opacity:1;transform:scale({prev_s:.3f})}}")
            frames.append(f"99.90%,100%{{opacity:1;transform:scale({s_min:.3f})}}")
            init_scale, init_opacity = s_min, 1
        elif seg_i == 1:
            s_min, s_max = 0.62, 0.99
            frames = [f"0%{{opacity:1;transform:scale({s_min:.3f})}}"]
            prev_s = s_min
            prev_t = 0.0
            for b_idx, et in enumerate(eat_times):
                next_t = eat_times[b_idx + 1] if b_idx + 1 < n_eats else 99.0
                dt = min(0.22, max(0.05, (next_t - et) * 0.5))
                new_s = s_min + (s_max - s_min) * ((b_idx + 1) / n_eats)
                if et > prev_t + 0.005:
                    frames.append(f"{et:.2f}%{{opacity:1;transform:scale({prev_s:.3f})}}")
                stop_t = min(99.2, et + dt)
                frames.append(f"{stop_t:.2f}%{{opacity:1;transform:scale({new_s:.3f})}}")
                prev_s = new_s
                prev_t = stop_t
            frames.append(f"99.55%{{opacity:1;transform:scale({prev_s:.3f})}}")
            frames.append(f"99.90%,100%{{opacity:1;transform:scale({s_min:.3f})}}")
            init_scale, init_opacity = s_min, 1
        else:
            b_idx = seg_i - start_len
            spawn_step = eat_steps[b_idx]
            spawn_t = spawn_step * 100.0 / total_steps
            appear_t = min(98.0, spawn_t + 0.25)
            # Taper softly when it is the newest tail tip (0.84), then fill out (0.97) once another segment grows behind it
            tip_scale = 0.84
            body_scale = 0.98
            frames = [f"0%,{max(0.0, spawn_t - 0.02):.2f}%{{opacity:0;transform:scale(0)}}"]
            if b_idx + 1 < n_eats:
                next_spawn_t = eat_steps[b_idx + 1] * 100.0 / total_steps
                grow_t = min(98.2, next_spawn_t + 0.25)
                frames.append(f"{appear_t:.2f}%{{opacity:1;transform:scale({tip_scale:.3f})}}")
                if next_spawn_t > appear_t + 0.02:
                    frames.append(f"{next_spawn_t:.2f}%{{opacity:1;transform:scale({tip_scale:.3f})}}")
                frames.append(f"{grow_t:.2f}%{{opacity:1;transform:scale({body_scale:.3f})}}")
                end_s = body_scale
            else:
                frames.append(f"{appear_t:.2f}%{{opacity:1;transform:scale({tip_scale:.3f})}}")
                end_s = tip_scale

            # Clean tail-first retraction as the head leaves the top border (98.44% -> 99.61%)
            # Stagger from tail tip (total_len-1) at 98.45% to seg 2 at 99.30%
            frac = (total_len - 1 - seg_i) / max(1, total_len - start_len)
            fade_start = 98.45 + frac * 0.75
            fade_end = min(99.58, fade_start + 0.26)
            frames.append(f"{fade_start:.2f}%{{opacity:1;transform:scale({end_s:.3f})}}")
            frames.append(f"{fade_end:.2f}%,100%{{opacity:0;transform:scale(0)}}")
            init_scale, init_opacity = 0, 0

        extra_css.append(f"@keyframes sb{seg_i}{{{''.join(frames)}}}")
        extra_css.append(
            f".sb.sb{seg_i}{{opacity:{init_opacity};transform:scale({init_scale:.3f});animation-name:sb{seg_i}}}"
        )

        elements.append(
            f'<g class="s s{seg_i}"><g transform="translate(8,8)">'
            f'<rect class="sb sb{seg_i}" x="{-w / 2:.2f}" y="{-h_val / 2:.2f}" '
            f'width="{w:.1f}" height="{h_val:.1f}" rx="{rx:.1f}" ry="{rx:.1f}"/>'
            f"</g></g>"
        )

    extra_css.append("/*end-sakura-growth*/")
    svg = svg.replace("</style>", f"{''.join(extra_css)}</style>", 1)
    svg = svg.replace("</svg>", f"{''.join(elements)}</svg>", 1)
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
