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
    targets_label: str,
    updated: str,
    dark: bool,
) -> str:
    bg = "#101014" if dark else "#F0EDE5"
    surface = "#1B1B20" if dark else "#E5E0D6"
    border = "#2D2E35" if dark else "#CFC9BD"
    primary = "#D6D0C4" if dark else "#171719"
    text_hi = "#E8E0D2" if dark else "#171719"
    accent = "#B83A45" if dark else "#A52D3A"
    secondary = "#687C80" if dark else "#64777A"

    f_word = "flagged"
    line1 = f"ChainSentry scan: {targets_label}"
    line2 = f"{scanned} package entries scanned — {findings} {f_word} ({high} HIGH, {medium} MEDIUM), {low} LOW · OSV.dev + Levenshtein + PyPI"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="76" viewBox="0 0 860 76" role="img" aria-label="{line1}: {scanned} package entries scanned, {findings} flagged ({high} high, {medium} medium), {low} low, updated {updated}">
  <rect width="860" height="76" rx="5" fill="{bg}" stroke="{border}" stroke-width="1"/>
  <rect x="8" y="8" width="844" height="60" rx="4" fill="{surface}" stroke="{border}" stroke-width="1"/>
  <rect x="8" y="8" width="4" height="60" fill="{accent}"/>
  <text x="26" y="33" fill="{text_hi}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12" font-weight="700">{line1}</text>
  <text x="836" y="33" text-anchor="end" fill="{primary}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11">{updated}</text>
  <text x="26" y="54" fill="{secondary}" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="10.8">{line2}</text>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reports", nargs="+", required=True)
    parser.add_argument("--targets-label", default="ChainSentry/requirements.txt + Skewsentry/requirements.txt")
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
        "targets": args.targets_label,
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
            scanned=scanned, targets_label=args.targets_label, updated=updated, dark=True,
        ),
        encoding="utf-8",
    )
    (out_dir / "chainsentry-badge-light.svg").write_text(
        make_badge_svg(
            findings=findings, high=high, medium=medium, low=low,
            scanned=scanned, targets_label=args.targets_label, updated=updated, dark=False,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
