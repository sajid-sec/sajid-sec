#!/usr/bin/env python3
"""Render ChainSentry JSON reports into summary JSON and dark/light SVG badges."""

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
    bg = "#0d1117" if dark else "#f6f8fa"
    card = "#161b22" if dark else "#ffffff"
    border = "#30363d" if dark else "#d0d7de"
    text_main = "#e6edf3" if dark else "#1f2328"
    text_muted = "#8b949e" if dark else "#57606a"
    accent = "#00ff9c" if dark else "#047857"
    info = "#58a6ff" if dark else "#0969da"
    if high > 0:
        status_color = "#f85149" if dark else "#cf222e"
    elif medium > 0:
        status_color = "#e3b341" if dark else "#9a6700"
    else:
        status_color = accent

    label = "findings" if findings != 1 else "finding"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="72" viewBox="0 0 860 72" role="img" aria-label="ChainSentry live audit: Supply chain {findings} {label} across {scanned} packages (HIGH {high}, MEDIUM {medium}, LOW {low}), updated {updated}">
  <rect width="860" height="72" rx="8" fill="{bg}" stroke="{border}" stroke-width="1.2"/>
  <rect x="8" y="8" width="844" height="56" rx="6" fill="{card}"/>
  <rect x="8" y="8" width="4" height="56" rx="2" fill="{status_color}"/>
  <circle cx="28" cy="27" r="5" fill="{status_color}"/>
  <text x="42" y="31" fill="{accent}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="13" font-weight="700">CHAINSENTRY LIVE AUDIT</text>
  <text x="235" y="31" fill="{text_main}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="13" font-weight="600">Supply chain: {findings} {label}</text>
  <text x="440" y="31" fill="{text_muted}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12">({scanned} direct pkgs across public repos)</text>
  <text x="836" y="31" text-anchor="end" fill="{info}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5">Updated {updated}</text>
  <text x="42" y="52" fill="{text_muted}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5">Severity breakdown: HIGH {high}  ·  MEDIUM {medium}  ·  LOW {low}  (OSV.dev + Levenshtein + PyPI metadata)</text>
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
            findings=findings,
            high=high,
            medium=medium,
            low=low,
            scanned=scanned,
            updated=updated,
            dark=True,
        ),
        encoding="utf-8",
    )
    (out_dir / "chainsentry-badge-light.svg").write_text(
        make_badge_svg(
            findings=findings,
            high=high,
            medium=medium,
            low=low,
            scanned=scanned,
            updated=updated,
            dark=False,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
