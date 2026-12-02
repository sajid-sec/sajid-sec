#!/usr/bin/env python3
"""Render ChainSentry JSON reports into summary JSON and KINETIC INK dark/light SVG badges."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def make_badge_svg(
    *,
    findings: int,
    high: int,
    medium: int,
    low: int,
    scanned: int,
    updated: str,
    dark: bool,
) -> str:
    bg = "#101014" if dark else "#F0EDE5"
    surface = "#1B1B20" if dark else "#E5E0D6"
    border = "#2D2E35" if dark else "#CFC9BD"
    primary = "#D6D0C4" if dark else "#171719"
    highlight = "#E8E0D2" if dark else "#FFFFFF"
    text_hi = "#E8E0D2" if dark else "#171719"
    accent = "#B83A45" if dark else "#A52D3A"
    secondary = "#687C80" if dark else "#64777A"

    label = "findings" if findings != 1 else "finding"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="80" viewBox="0 0 860 80" role="img" aria-label="ChainSentry live audit: Supply chain {findings} {label} across {scanned} packages (HIGH {high}, MEDIUM {medium}, LOW {low}), updated {updated}">
  <rect width="860" height="80" rx="5" fill="{bg}" stroke="{border}" stroke-width="1"/>
  <rect x="8" y="8" width="844" height="64" rx="4" fill="{surface}" stroke="{border}" stroke-width="1"/>
  <rect x="8" y="8" width="4" height="64" fill="{accent}"/>
  <text x="28" y="34" fill="{accent}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" font-weight="700" letter-spacing="1.2">CHAINSENTRY // LIVE AUDIT</text>
  <text x="270" y="34" fill="{text_hi}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="13" font-weight="700">Supply chain: {findings} {label}</text>
  <text x="462" y="34" fill="{secondary}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5">({scanned} direct pkgs across public repos)</text>
  <text x="836" y="34" text-anchor="end" fill="{secondary}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11">{updated}</text>
  <text x="28" y="56" fill="{primary}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5">HIGH {high}  ·  MEDIUM {medium}  ·  LOW {low}  (OSV.dev API + Levenshtein + PyPI metadata)</text>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reports", nargs="+", required=True)
    parser.add_argument("--out-dir", default="assets")
    args = parser.parse_args()

    all_entries = []
    for report_path in args.reports:
        p = Path(report_path)
        if not p.exists():
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, list):
            all_entries.extend(data)

    if not all_entries:
        raise SystemExit("No ChainSentry entries found in reports")

    high = sum(1 for item in all_entries if item.get("risk") == "HIGH")
    medium = sum(1 for item in all_entries if item.get("risk") == "MEDIUM")
    low = sum(1 for item in all_entries if item.get("risk") == "LOW")
    findings = high + medium
    scanned = len(all_entries)
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = {
        "updated_utc": updated,
        "packages_scanned": scanned,
        "findings": findings,
        "high": high,
        "medium": medium,
        "low": low,
    }
    (out_dir / "chainsentry-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "chainsentry-badge.svg").write_text(
        make_badge_svg(
            findings=findings, high=high, medium=medium, low=low,
            scanned=scanned, updated=updated, dark=True,
        ),
        encoding="utf-8",
    )
    (out_dir / "chainsentry-badge-light.svg").write_text(
        make_badge_svg(
            findings=findings, high=high, medium=medium, low=low,
            scanned=scanned, updated=updated, dark=False,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
