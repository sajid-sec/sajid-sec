#!/usr/bin/env python3
"""Render ChainSentry JSON reports into summary JSON and Samurai Ink HUD dark/light SVG badges."""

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
    bg = "#0a0a0c" if dark else "#faf7f2"
    card = "#121217" if dark else "#ffffff"
    border = "#2a2228" if dark else "#d6cfc7"
    text_main = "#f8fafc" if dark else "#111827"
    text_muted = "#a1a1aa" if dark else "#4b5563"
    accent = "#ef233c" if dark else "#c1121f"
    ember = "#ff758f" if dark else "#e63946"
    seal_text = "#f8fafc" if dark else "#faf7f2"

    label = "findings" if findings != 1 else "finding"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="84" viewBox="0 0 860 84" role="img" aria-label="ChainSentry live audit: Supply chain {findings} {label} across {scanned} packages (HIGH {high}, MEDIUM {medium}, LOW {low}), updated {updated}">
  <rect width="860" height="84" rx="10" fill="{bg}" stroke="{border}" stroke-width="1.4"/>
  <rect x="10" y="10" width="840" height="64" rx="8" fill="{card}" stroke="{border}" stroke-width="1"/>
  <rect x="10" y="10" width="5" height="64" rx="2" fill="{accent}"/>
  <rect x="26" y="22" width="40" height="40" rx="5" fill="{accent}"/>
  <text x="46" y="48" text-anchor="middle" fill="{seal_text}" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif" font-size="16" font-weight="800">防</text>
  <text x="80" y="36" fill="{accent}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12.5" font-weight="700">CHAINSENTRY // LIVE AUDIT HUD</text>
  <text x="330" y="36" fill="{text_main}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="13.5" font-weight="700">Supply chain: {findings} {label}</text>
  <text x="530" y="36" fill="{text_muted}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12">({scanned} pkgs scanned)</text>
  <text x="832" y="36" text-anchor="end" fill="{ember}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" font-weight="700">{updated}</text>
  <text x="80" y="59" fill="{text_muted}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5">RISK MATRIX: HIGH {high}  ·  MEDIUM {medium}  ·  LOW {low}  [OSV.dev + Levenshtein + PyPI]</text>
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
