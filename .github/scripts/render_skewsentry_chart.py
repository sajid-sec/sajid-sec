#!/usr/bin/env python3
"""Run SkewSentry's real parser/window/alerter on a sample log and plot a dark-theme chart matching KINETIC INK."""

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skewsentry-dir", required=True)
    ap.add_argument("--logfile", required=True)
    ap.add_argument("--outfile", required=True)
    ap.add_argument("--window", type=int, default=30)
    ap.add_argument("--threshold", type=float, default=1.5)
    args = ap.parse_args()

    sys.path.insert(0, str(Path(args.skewsentry_dir).resolve()))
    from parser import parse_log
    from window import run_window_engine
    from alerter import process_alerts
    from visualizer import extract_series

    events = parse_log(args.logfile, fmt="apache")
    if not events:
        raise SystemExit("No events parsed from sample log")
    window_results = run_window_engine(events, bucket_minutes=1, window_size=args.window, step_size=1)
    alerts = process_alerts(window_results, threshold=args.threshold)
    times, counts_mean, skewness_values, overall_mean, overall_median = extract_series(window_results)
    if not times:
        raise SystemExit("No window results to plot")

    bg = "#101014"
    surface = "#1B1B20"
    primary = "#D6D0C4"
    highlight = "#E8E0D2"
    accent = "#B83A45"
    secondary = "#687C80"
    grid_c = "#2D2E35"

    plt.rcParams.update({
        "figure.facecolor": bg,
        "axes.facecolor": surface,
        "axes.edgecolor": grid_c,
        "axes.labelcolor": primary,
        "xtick.color": secondary,
        "ytick.color": secondary,
        "text.color": highlight,
    })

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(10.5, 5.2), sharex=True, gridspec_kw={"height_ratios": [1.8, 1.1]}
    )
    fig.suptitle(
        "SkewSentry — Bundled sample Apache log (120 min, not live traffic)",
        fontsize=11.5, fontweight="bold", color=highlight, y=0.97,
    )

    # Top panel: events/min
    ax1.plot(times, counts_mean, color=highlight, linewidth=1.6, label="Events/min (window mean)")
    ax1.axhline(overall_mean, color=accent, linewidth=1.0, linestyle="--", alpha=0.85, label=f"Mean ({overall_mean:.1f})")
    ax1.axhline(overall_median, color=secondary, linewidth=1.0, linestyle=":", alpha=0.9, label=f"Median ({overall_median:.1f})")
    seen = set()
    for a in alerts:
        ts = a.get("timestamp")
        sev = a.get("severity", "INFO")
        if ts is None:
            continue
        lbl = f"{sev} alert" if sev not in seen else None
        seen.add(sev)
        c = accent if sev in ("CRITICAL", "WARNING") else secondary
        ax1.axvline(ts, color=c, linewidth=1.1, linestyle="--", alpha=0.75, label=lbl)
    ax1.set_ylabel("Events / min", fontsize=9)
    ax1.grid(True, color=grid_c, alpha=0.7, linewidth=0.7)
    ax1.legend(loc="upper left", fontsize=7.5, facecolor=bg, edgecolor=grid_c, labelcolor=primary)

    # Bottom panel: Pearson skewness
    ax2.plot(times, skewness_values, color=accent, linewidth=1.6, label="Pearson skewness")
    ax2.axhline(0, color=secondary, linewidth=0.6, alpha=0.6)
    ax2.axhline(1.5, color=highlight, linewidth=0.9, linestyle=":", alpha=0.65, label="WARNING (±1.5)")
    ax2.axhline(-1.5, color=highlight, linewidth=0.9, linestyle=":", alpha=0.65)
    ax2.axhline(2.5, color=accent, linewidth=0.9, linestyle=":", alpha=0.85, label="CRITICAL (±2.5)")
    ax2.axhline(-2.5, color=accent, linewidth=0.9, linestyle=":", alpha=0.85)
    ax2.fill_between(times, 1.5, 3.2, alpha=0.10, color=accent)
    ax2.fill_between(times, -3.2, -1.5, alpha=0.10, color=accent)
    for a in alerts:
        ts = a.get("timestamp")
        if ts is not None:
            ax2.axvline(ts, color=accent, linewidth=1.0, linestyle="--", alpha=0.65)
    ax2.set_ylabel("Skewness", fontsize=9)
    ax2.set_xlabel("Sample Timeline (UTC)", fontsize=9)
    ax2.set_ylim(-3.2, 3.2)
    ax2.grid(True, color=grid_c, alpha=0.7, linewidth=0.7)
    ax2.legend(loc="upper left", fontsize=7.5, facecolor=bg, edgecolor=grid_c, labelcolor=primary)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax2.xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.setp(ax2.xaxis.get_majorticklabels(), rotation=20, ha="right")

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = Path(args.outfile)
    out.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out, dpi=140, format="png", facecolor=bg)
    plt.close(fig)
    print(f"Wrote dark SkewSentry chart to {out} ({len(alerts)} alerts)")


if __name__ == "__main__":
    main()
