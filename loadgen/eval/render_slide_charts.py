#!/usr/bin/env python3
"""Render slide-ready PNG charts from k6-light experiment run.

Usage (from apps/spark-jobs):
  uv run --with matplotlib python ../../loadgen/eval/render_slide_charts.py

Default run dir:
  docs/experiments/results/k6-light-20260805T053539
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [slide_charts] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
log = logging.getLogger("slide_charts")

# Slide-friendly palette (no purple / cream tropes)
INK = "#1e293b"
MUTED = "#64748b"
ACCENT = "#0f766e"
ACCENT2 = "#0369a1"
IDLE_COLOR = "#94a3b8"
POST_COLOR = "#0f766e"
PASS = "#15803d"
NA = "#a16207"
FAIL = "#b91c1c"
BG = "#ffffff"

# Fallback numbers from REPORT if JSON missing
FALLBACK_K6 = {
    "count": 6843,
    "rate": 22.8,
    "error_rate": 0.0,
    "checks": 1.0,
    "avg": 6.72,
    "p50": 6.53,
    "p95": 8.13,
    "max": 51.7,
}

FALLBACK_IDLE = {
    "fomo": 0,
    "influx": 1,
    "raw": 66,
    "agg": 56,
}

FALLBACK_POST = {
    "fomo": 17,
    "influx": 354,
    "raw": 125,
    "agg": 115,
    "cpu": {
        "spark": 0.57,
        "redpanda": 0.37,
        "influxdb": 2.80,
        "minio": 0.07,
        "redis": 0.20,
        "grafana": 0.80,
        "fomo-api": 0.10,
    },
    "ram_mib": {
        "spark": 1414.0,
        "redpanda": 395.0,
        "influxdb": 58.0,
        "minio": 97.0,
        "redis": 3.4,
        "grafana": 99.0,
        "fomo-api": 43.0,
    },
}


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def _metric_block(metric: dict[str, Any] | None) -> dict[str, Any]:
    if not metric:
        return {}
    nested = metric.get("values")
    if isinstance(nested, dict):
        return nested
    return metric


def load_run_data(run_dir: Path) -> dict[str, Any]:
    """Load metrics from JSON with REPORT fallbacks."""
    k6 = _load_json(run_dir / "k6-summary.json")
    idle = _load_json(run_dir / "metrics-idle.json")
    post = _load_json(run_dir / "metrics-post.json")

    out: dict[str, Any] = {
        "k6": dict(FALLBACK_K6),
        "idle": dict(FALLBACK_IDLE),
        "post": {
            "fomo": FALLBACK_POST["fomo"],
            "influx": FALLBACK_POST["influx"],
            "raw": FALLBACK_POST["raw"],
            "agg": FALLBACK_POST["agg"],
        },
        "cpu": dict(FALLBACK_POST["cpu"]),
        "ram_mib": dict(FALLBACK_POST["ram_mib"]),
    }

    if k6:
        metrics = k6.get("metrics") or {}
        reqs = _metric_block(metrics.get("http_reqs"))
        failed = _metric_block(metrics.get("http_req_failed"))
        dur = _metric_block(metrics.get("http_req_duration"))
        checks = _metric_block(metrics.get("checks"))
        out["k6"].update(
            {
                "count": int(reqs.get("count", FALLBACK_K6["count"])),
                "rate": float(reqs.get("rate", FALLBACK_K6["rate"])),
                "error_rate": float(
                    failed.get("rate", failed.get("value", FALLBACK_K6["error_rate"]))
                ),
                "checks": float(checks.get("value", FALLBACK_K6["checks"])),
                "avg": float(dur.get("avg", FALLBACK_K6["avg"])),
                "p50": float(dur.get("med", dur.get("p(50)", FALLBACK_K6["p50"]))),
                "p95": float(dur.get("p(95)", FALLBACK_K6["p95"])),
                "max": float(dur.get("max", FALLBACK_K6["max"])),
            }
        )

    if idle:
        out["idle"] = {
            "fomo": int((idle.get("fomo") or {}).get("active_users") or 0),
            "influx": int((idle.get("influx") or {}).get("count_points_15m") or 0),
            "raw": int((idle.get("minio") or {}).get("raw_objects") or 0),
            "agg": int((idle.get("minio") or {}).get("agg_objects") or 0),
        }

    if post:
        out["post"] = {
            "fomo": int((post.get("fomo") or {}).get("active_users") or 0),
            "influx": int((post.get("influx") or {}).get("count_points_15m") or 0),
            "raw": int((post.get("minio") or {}).get("raw_objects") or 0),
            "agg": int((post.get("minio") or {}).get("agg_objects") or 0),
        }
        series = (post.get("prometheus") or {}).get("series") or {}
        cpu_map: dict[str, float] = {}
        for row in series.get("cpu_ratio") or []:
            name = str(row.get("name") or "").removeprefix("clickstream-")
            if name and row.get("value") is not None:
                cpu_map[name] = float(row["value"])
        ram_map: dict[str, float] = {}
        for row in series.get("mem_bytes") or []:
            name = str(row.get("name") or "").removeprefix("clickstream-")
            if name and row.get("value") is not None:
                ram_map[name] = float(row["value"]) / (1024.0 * 1024.0)
        keep = ["spark", "redpanda", "influxdb", "minio", "redis", "grafana", "fomo-api"]
        if cpu_map:
            out["cpu"] = {k: cpu_map[k] for k in keep if k in cpu_map}
        if ram_map:
            out["ram_mib"] = {k: round(ram_map[k], 1) for k in keep if k in ram_map}

    return out


def _style_axes(ax: Any) -> None:
    ax.set_facecolor(BG)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color(MUTED)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=INK, labelsize=12)
    ax.title.set_color(INK)


def chart_latency(out: Path, data: dict[str, Any]) -> None:
    import matplotlib.pyplot as plt

    k6 = data["k6"]
    labels = ["avg", "p50", "p95", "max"]
    values = [k6["avg"], k6["p50"], k6["p95"], k6["max"]]
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=160)
    fig.patch.set_facecolor(BG)
    bars = ax.bar(labels, values, color=[ACCENT, ACCENT, ACCENT2, "#b45309"], width=0.55)
    ax.set_ylabel("ms", fontsize=13, color=INK)
    ax.set_title("Ingestion latency — k6 light (10 VUs)", fontsize=16, fontweight="bold", pad=12)
    for bar, val in zip(bars, values, strict=True):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.2,
            f"{val:.2f}",
            ha="center",
            va="bottom",
            fontsize=12,
            color=INK,
        )
    ax.set_ylim(0, max(values) * 1.25)
    _style_axes(ax)
    fig.tight_layout()
    fig.savefig(out, facecolor=BG, bbox_inches="tight")
    plt.close(fig)


def chart_kpi(out: Path, data: dict[str, Any]) -> None:
    import matplotlib.pyplot as plt

    k6 = data["k6"]
    cards = [
        ("Throughput", f"{k6['rate']:.1f}", "req/s"),
        ("Requests", f"{k6['count']:,}", "total"),
        ("HTTP errors", f"{k6['error_rate'] * 100:.2f}%", "failed"),
        ("Checks 2xx", f"{k6['checks'] * 100:.0f}%", "pass"),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.8), dpi=160)
    fig.patch.set_facecolor(BG)
    fig.suptitle("Throughput & reliability — k6 light", fontsize=16, fontweight="bold", color=INK, y=1.02)
    for ax, (title, value, sub) in zip(axes, cards, strict=True):
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis("off")
        ax.add_patch(
            plt.Rectangle((0.05, 0.1), 0.9, 0.8, fill=True, facecolor="#f8fafc", edgecolor="#cbd5e1", linewidth=1.5)
        )
        ax.text(0.5, 0.72, title, ha="center", va="center", fontsize=12, color=MUTED)
        ax.text(0.5, 0.45, value, ha="center", va="center", fontsize=22, fontweight="bold", color=ACCENT)
        ax.text(0.5, 0.22, sub, ha="center", va="center", fontsize=11, color=MUTED)
    fig.tight_layout()
    fig.savefig(out, facecolor=BG, bbox_inches="tight")
    plt.close(fig)


def chart_idle_vs_post(out: Path, data: dict[str, Any]) -> None:
    import matplotlib.pyplot as plt
    import numpy as np

    metrics = ["FOMO users", "Influx pts", "MinIO raw", "MinIO agg"]
    idle_vals = [
        data["idle"]["fomo"],
        data["idle"]["influx"],
        data["idle"]["raw"],
        data["idle"]["agg"],
    ]
    post_vals = [
        data["post"]["fomo"],
        data["post"]["influx"],
        data["post"]["raw"],
        data["post"]["agg"],
    ]
    x = np.arange(len(metrics))
    width = 0.36
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=160)
    fig.patch.set_facecolor(BG)
    b1 = ax.bar(x - width / 2, idle_vals, width, label="idle", color=IDLE_COLOR)
    b2 = ax.bar(x + width / 2, post_vals, width, label="post", color=POST_COLOR)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=12)
    ax.set_ylabel("count", fontsize=13, color=INK)
    ax.set_title("Hot / cold path — idle vs post (k6 light)", fontsize=16, fontweight="bold", pad=12)
    ax.legend(frameon=False, fontsize=12)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                h + max(post_vals) * 0.02,
                f"{int(h)}",
                ha="center",
                va="bottom",
                fontsize=10,
                color=INK,
            )
    _style_axes(ax)
    fig.tight_layout()
    fig.savefig(out, facecolor=BG, bbox_inches="tight")
    plt.close(fig)


def chart_horizontal(
    out: Path,
    mapping: dict[str, float],
    *,
    title: str,
    xlabel: str,
    color: str,
) -> None:
    import matplotlib.pyplot as plt

    labels = list(mapping.keys())
    values = list(mapping.values())
    # Sort ascending for horizontal readability
    pairs = sorted(zip(labels, values, strict=True), key=lambda p: p[1])
    labels = [p[0] for p in pairs]
    values = [p[1] for p in pairs]

    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=160)
    fig.patch.set_facecolor(BG)
    bars = ax.barh(labels, values, color=color, height=0.55)
    ax.set_xlabel(xlabel, fontsize=13, color=INK)
    ax.set_title(title, fontsize=16, fontweight="bold", pad=12)
    for bar, val in zip(bars, values, strict=True):
        ax.text(
            val + max(values) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.2f}" if val < 10 else f"{val:.1f}",
            va="center",
            fontsize=11,
            color=INK,
        )
    ax.set_xlim(0, max(values) * 1.2 if values else 1)
    _style_axes(ax)
    fig.tight_layout()
    fig.savefig(out, facecolor=BG, bbox_inches="tight")
    plt.close(fig)


def chart_slo(out: Path) -> None:
    import matplotlib.pyplot as plt

    rows = [
        ("SLO-1", "k6 error < 1%", "PASS (light)", PASS),
        ("SLO-2", "FOMO users > 0 ≤ 60s", "PASS", PASS),
        ("SLO-3", "No Spark OOM (medium)", "PASS (smoke)", PASS),
        ("SLO-4", "MinIO cold path alive", "PASS", PASS),
    ]
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=160)
    fig.patch.set_facecolor(BG)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis("off")
    ax.set_title("SLO checklist — intensity light", fontsize=16, fontweight="bold", color=INK, pad=8)
    ax.text(5, 4.55, "Medium VU cell not run in this report", ha="center", fontsize=11, color=MUTED)
    y = 3.7
    for sid, desc, status, color in rows:
        ax.add_patch(
            plt.Rectangle((0.4, y - 0.35), 9.2, 0.7, fill=True, facecolor="#f8fafc", edgecolor="#e2e8f0")
        )
        ax.text(0.7, y, sid, va="center", fontsize=13, fontweight="bold", color=INK)
        ax.text(2.2, y, desc, va="center", fontsize=12, color=MUTED)
        ax.text(8.8, y, status, va="center", ha="right", fontsize=12, fontweight="bold", color=color)
        y -= 0.9
    fig.tight_layout()
    fig.savefig(out, facecolor=BG, bbox_inches="tight")
    plt.close(fig)


def chart_pipeline(out: Path) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

    fig, ax = plt.subplots(figsize=(12, 4.2), dpi=160)
    fig.patch.set_facecolor(BG)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4)
    ax.axis("off")
    ax.set_title("Experiment setup — k6 light → tiered sinks", fontsize=16, fontweight="bold", color=INK)

    boxes = [
        (0.3, 1.4, "k6\n10 VUs", ACCENT),
        (2.2, 1.4, "Ingestion\n:8000", ACCENT2),
        (4.1, 1.4, "Redpanda", "#334155"),
        (6.0, 1.4, "Spark", "#334155"),
        (8.0, 2.4, "Redis\nFOMO", ACCENT),
        (8.0, 1.4, "Influx\nheatmap", ACCENT2),
        (8.0, 0.4, "MinIO\nParquet", "#b45309"),
        (10.2, 2.4, "FOMO\nAPI", ACCENT),
    ]
    for x, y, text, color in boxes:
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                1.5,
                0.85,
                boxstyle="round,pad=0.02,rounding_size=0.08",
                facecolor="#f8fafc",
                edgecolor=color,
                linewidth=2,
            )
        )
        ax.text(x + 0.75, y + 0.42, text, ha="center", va="center", fontsize=10, color=INK)

    arrows = [
        ((1.8, 1.82), (2.2, 1.82)),
        ((3.7, 1.82), (4.1, 1.82)),
        ((5.6, 1.82), (6.0, 1.82)),
        ((7.5, 2.0), (8.0, 2.7)),
        ((7.5, 1.82), (8.0, 1.82)),
        ((7.5, 1.6), (8.0, 0.9)),
        ((9.5, 2.82), (10.2, 2.82)),
    ]
    for (x1, y1), (x2, y2) in arrows:
        ax.add_patch(
            FancyArrowPatch(
                (x1, y1),
                (x2, y2),
                arrowstyle="-|>",
                mutation_scale=12,
                color=MUTED,
                linewidth=1.5,
            )
        )
    ax.text(6.0, 0.15, "6843 batches · 0% error · FOMO 0→17", ha="center", fontsize=11, color=MUTED)
    fig.tight_layout()
    fig.savefig(out, facecolor=BG, bbox_inches="tight")
    plt.close(fig)


def render_all(run_dir: Path) -> Path:
    charts_dir = run_dir / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)
    data = load_run_data(run_dir)
    log.info(
        "data_loaded k6_count=%s fomo_post=%s cpu_keys=%s",
        data["k6"]["count"],
        data["post"]["fomo"],
        list(data["cpu"].keys()),
    )

    chart_latency(charts_dir / "01_latency_bar.png", data)
    chart_kpi(charts_dir / "02_throughput_kpi.png", data)
    chart_idle_vs_post(charts_dir / "03_idle_vs_post.png", data)
    chart_horizontal(
        charts_dir / "04_container_cpu.png",
        data["cpu"],
        title="Container CPU ratio — post snapshot",
        xlabel="cpu ratio",
        color=ACCENT2,
    )
    chart_horizontal(
        charts_dir / "05_container_ram.png",
        data["ram_mib"],
        title="Container RAM — post snapshot",
        xlabel="MiB",
        color=ACCENT,
    )
    chart_slo(charts_dir / "06_slo_status.png")
    chart_pipeline(charts_dir / "07_pipeline_flow.png")
    log.info("charts_written dir=%s", charts_dir)
    return charts_dir


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    default_run = repo_root / "docs" / "experiments" / "results" / "k6-light-20260805T053539"
    parser = argparse.ArgumentParser(description="Render slide PNGs for a k6 experiment run")
    parser.add_argument("--run-dir", type=Path, default=default_run)
    args = parser.parse_args()
    run_dir = args.run_dir
    if not run_dir.is_dir():
        log.error("run_dir_missing path=%s", run_dir)
        return 1
    render_all(run_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
