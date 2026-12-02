#!/usr/bin/env python3
"""Render GitHub contribution calendar JSON into Samurai Ink animated dark/light SVGs."""

import argparse
import json
from pathlib import Path


def render_calendar(data: dict, dark: bool) -> str:
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    total = cal["totalContributions"]
    weeks = cal["weeks"][-36:]  # Last 36 weeks fits 860px cleanly on mobile & desktop

    all_days = [d for w in weeks for d in w["contributionDays"]]
    active_days = sum(1 for d in all_days if d["contributionCount"] > 0)
    max_day = max((d["contributionCount"] for d in all_days), default=0)

    # Longest streak within the window
    best_streak = 0
    cur_streak = 0
    for d in all_days:
        if d["contributionCount"] > 0:
            cur_streak += 1
            best_streak = max(best_streak, cur_streak)
        else:
            cur_streak = 0

    bg = "#0a0a0c" if dark else "#faf7f2"
    surface = "#121217" if dark else "#ffffff"
    border = "#2a2228" if dark else "#d6cfc7"
    text = "#f8fafc" if dark else "#111827"
    muted = "#a1a1aa" if dark else "#4b5563"
    accent = "#ef233c" if dark else "#c1121f"
    ember = "#ff758f" if dark else "#e63946"
    levels = (
        ["#1a1a22", "#4a1c26", "#800f2f", "#ef233c", "#ff758f"]
        if dark
        else ["#ebe4dc", "#ffccd5", "#ff758f", "#ef233c", "#9b111e"]
    )

    def pick_color(c: int) -> str:
        if c == 0:
            return levels[0]
        if c <= 2:
            return levels[1]
        if c <= 5:
            return levels[2]
        if c <= 9:
            return levels[3]
        return levels[4]

    cells = []
    start_x = 34
    start_y = 66
    step = 22
    size = 16
    for wi, week in enumerate(weeks):
        delay = f"{wi * 0.02:.2f}s"
        for di, day in enumerate(week["contributionDays"]):
            cnt = day["contributionCount"]
            x = start_x + wi * step
            y = start_y + di * step
            fill = pick_color(cnt)
            cls = ' class="cell-hi"' if cnt >= 6 else ' class="cell"'
            cells.append(
                f'<rect{cls} style="animation-delay:{delay}" x="{x}" y="{y}" '
                f'width="{size}" height="{size}" rx="3" fill="{fill}">'
                f'<title>{day["date"]}: {cnt} contributions</title></rect>'
            )
    cells_svg = "\n    ".join(cells)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="248" viewBox="0 0 860 248" role="img" aria-label="Samurai Ink Contribution Calendar for sajid-sec: {total} contributions in the last year, {active_days} active days in the last 36 weeks, best streak {best_streak} days">
  <defs>
    <style>
      .mono {{ font-family: ui-monospace, "SFMono-Regular", Menlo, Monaco, Consolas, monospace; }}
      @media (prefers-reduced-motion: no-preference) {{
        @keyframes cellIn {{
          0% {{ opacity: 0.25; transform: scale(0.7); }}
          100% {{ opacity: 1; transform: scale(1); }}
        }}
        @keyframes emberGlow {{
          0%, 100% {{ opacity: 1; }}
          50% {{ opacity: 0.72; }}
        }}
        .cell {{ transform-box: fill-box; transform-origin: center; animation: cellIn 0.45s cubic-bezier(0.22, 1.28, 0.36, 1) both; }}
        .cell-hi {{ transform-box: fill-box; transform-origin: center; animation: cellIn 0.45s cubic-bezier(0.22, 1.28, 0.36, 1) both, emberGlow 3.2s ease-in-out infinite; }}
      }}
    </style>
  </defs>

  <rect width="860" height="248" rx="12" fill="{bg}" stroke="{border}" stroke-width="1.4"/>
  <rect x="16" y="14" width="828" height="36" rx="6" fill="{surface}" stroke="{border}"/>
  <text x="30" y="37" fill="{accent}" font-size="12.5" font-weight="700" class="mono">CONTRIBUTION TELEMETRY (36W)</text>
  <text x="315" y="37" fill="{text}" font-size="12" font-weight="700" class="mono">TOTAL (1Y): {total}</text>
  <text x="465" y="37" fill="{text}" font-size="12" class="mono">ACTIVE DAYS: {active_days}</text>
  <text x="830" y="37" text-anchor="end" fill="{ember}" font-size="12" font-weight="700" class="mono">MAX/DAY: {max_day} · STREAK: {best_streak}d</text>

  <rect x="16" y="56" width="828" height="176" rx="8" fill="{surface}" stroke="{border}"/>
  <g>
    {cells_svg}
  </g>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--out-dir", default="assets")
    args = parser.parse_args()

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "contrib-dark.svg").write_text(render_calendar(data, dark=True), encoding="utf-8")
    (out_dir / "contrib-light.svg").write_text(render_calendar(data, dark=False), encoding="utf-8")


if __name__ == "__main__":
    main()
