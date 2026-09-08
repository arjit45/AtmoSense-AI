#!/usr/bin/env python
"""Convenience runner: execute the benchmark evaluator against an in-memory SQLite DB.

Usage:
    python scripts/run_benchmark.py [--samples N] [--no-save]

Defaults:
    --samples 100   (use 500+ for a production-quality run)
    Report saved to benchmark/results/benchmark_report_<timestamp>.json

The script creates a fresh in-memory SQLite database, runs all Alembic
migrations in-process, then calls evaluate_benchmark_accuracy().
No Supabase or network connection required.
"""
import argparse
import asyncio
import json
import os
import sys

# ── Make sure the backend app is importable ────────────────────────────────
_BACKEND_ROOT = os.path.join(os.path.dirname(__file__), "..", "apps", "backend")
sys.path.insert(0, _BACKEND_ROOT)

os.environ.setdefault("ENV", "testing")   # Suppress JWT_SECRET_KEY fail-fast
os.environ.setdefault("JWT_SECRET_KEY", "benchmark_run_not_for_auth_x1y2z3w4a5b6c7d8")
os.environ.setdefault(
    "DATABASE_URL", "sqlite+aiosqlite:///:memory:"
)

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.models.raw_observation import Base as AppBase
from app.models import raw_observation, trusted_observation, qc_event  # noqa: F401
from app.models import sensor_health, station, model_version, device_token, user  # noqa: F401
from app.benchmark.evaluator import evaluate_benchmark_accuracy


async def run(num_samples: int, save: bool, seed: int = 42) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)

    # Create all tables in-memory
    async with engine.begin() as conn:
        await conn.run_sync(AppBase.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    print(f"\n{'='*60}")
    print(f"  AtmoSense AI Benchmark Evaluator")
    print(f"  Samples: {num_samples}  |  DB: in-memory SQLite")
    print(f"{'='*60}\n")

    async with Session() as db:
        report = await evaluate_benchmark_accuracy(db, num_samples=num_samples, seed=seed, run_ablation=True)

    # Pretty print summary
    print(f"  F1 Score          : {report['f1_score']:.4f}  "
          f"{'[PASS]' if report['targets_met']['f1_score_target_met'] else '[FAIL]'} (target >= 0.90)")
    print(f"  Precision / Recall: {report['precision']:.4f} / {report['recall']:.4f}")
    print(f"  MCC               : {report.get('mcc', 0.0):.4f}")
    print(f"  False Alarms/1,000: {report.get('false_alarms_per_1000', 0.0):.2f}")
    print(f"  Preservation Rate : {report['extreme_weather_preservation_rate']:.4f}  "
          f"{'[PASS]' if report['targets_met']['preservation_rate_target_met'] else '[FAIL]'} (target >= 0.95)")
    print(f"  Avg Latency       : {report['avg_latency_ms']:.2f} ms  "
          f"{'[PASS]' if report['targets_met']['latency_target_met'] else '[FAIL]'} (target < 50 ms)")
    print(f"  Latency P50/P95/P99: {report.get('p50_latency_ms', 0):.2f} / {report.get('p95_latency_ms', 0):.2f} / {report.get('p99_latency_ms', 0):.2f} ms")
    rmse = report.get('healing_rmse_celsius')
    if rmse is not None:
        print(f"  Healing RMSE      : {rmse:.4f} deg C  "
              f"{'[PASS]' if report['targets_met']['healing_rmse_target_met'] else '[FAIL]'} (target < 1.0 deg C)")
    else:
        print(f"  Healing RMSE      : N/A (no healed FAULT samples with kriging estimate)")
    print(f"  Energy Savings    : {report['energy_savings_pct']:.2f}%")
    print(f"  Ambiguous Corrob. : {report.get('ambiguous_corroboration_count', 0)}")
    print(f"  TP/FP/FN/TN       : {report['tp']}/{report['fp']}/{report['fn']}/{report['tn']}")
    if save and "saved_filepath" in report:
        print(f"\n  Report saved -> {report['saved_filepath']}")
    print(f"\n  Note: {report['notes']}\n")

    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="AtmoSense AI benchmark runner")
    parser.add_argument("--samples", type=int, default=100,
                        help="Number of synthetic observations to evaluate (default: 100)")
    parser.add_argument("--no-save", action="store_true",
                        help="Skip saving the JSON report to disk")
    parser.add_argument("--seed", type=int, default=42,
                        help="Stream seed (use a held-out seed to verify generalisation)")
    args = parser.parse_args()
    asyncio.run(run(args.samples, save=not args.no_save, seed=args.seed))


if __name__ == "__main__":
    main()
