"""10/100/1000-station + burst-load scalability simulation engine."""

import asyncio
import time
from datetime import datetime, timezone
from typing import Any, Dict, List

import numpy as np


async def _run_station_workload(
    station_id: str,
    packets_per_station: int,
    burst: bool,
    dispatcher,
) -> List[float]:
    latencies = []
    base_temp = 20.0

    for i in range(packets_per_station):
        # In burst mode, inject rapid telemetry spikes
        interval = 0.001 if burst else 0.01
        await asyncio.sleep(interval)

        packet = {
            "obs_id": i + 1,
            "station_id": station_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "temperature_c": base_temp + (i * 0.1),
            "pressure_hpa": 1013.25,
            "humidity_rh": 50.0,
            "edge_state": "SUSPICIOUS" if (i % 10 == 0 or burst) else "NORMAL",
        }

        t_start = time.perf_counter()
        if packet["edge_state"] != "NORMAL" and dispatcher:
            await dispatcher.put(packet["edge_state"], packet)
        t_elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        latencies.append(t_elapsed_ms)

    return latencies


async def run_scalability_simulation_async(
    station_count: int = 100,
    packets_per_station: int = 10,
    burst: bool = False,
) -> Dict[str, Any]:
    """Runs a concurrent multi-station benchmark measuring real throughput and
    latency percentiles.
    """
    try:
        from app.workers.qc_dispatcher import QCDispatcher

        dispatcher = QCDispatcher(critical_maxsize=2000, suspicious_maxsize=10000)
    except Exception:
        dispatcher = None

    t_start = time.perf_counter()

    # Launch concurrent tasks for station_count simulated stations
    tasks = [
        _run_station_workload(
            station_id=f"ST_SIM_{i:04d}",
            packets_per_station=packets_per_station,
            burst=burst,
            dispatcher=dispatcher,
        )
        for i in range(station_count)
    ]

    all_latencies_nested = await asyncio.gather(*tasks)
    t_total_s = time.perf_counter() - t_start

    # Flatten latencies and compute ingestion throughput
    all_latencies = [lat for station_lats in all_latencies_nested for lat in station_lats]
    total_packets = len(all_latencies)
    throughput = total_packets / max(0.001, t_total_s)

    p50 = float(np.percentile(all_latencies, 50)) if all_latencies else 0.0
    p95 = float(np.percentile(all_latencies, 95)) if all_latencies else 0.0
    p99 = float(np.percentile(all_latencies, 99)) if all_latencies else 0.0

    # 1. Real Bounded QC Pipeline Drain Phase
    #    (measures actual process_observation completion rate)
    qc_throughput = 0.0
    queue_drain_throughput = 0.0

    if dispatcher:
        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

        from app.models.raw_observation import Base
        from app.pipeline.ingestion.raw_store import store_raw_observation
        from app.pipeline.orchestrator import process_observation

        qc_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
        async with qc_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        QCSession = async_sessionmaker(qc_engine, expire_on_commit=False)

        # Sample up to 25 queued packets to execute through the real 7-layer pipeline
        sampled_qc_count = 0
        qc_time_start = time.perf_counter()
        async with QCSession() as db:
            for _ in range(25):
                pkt = None
                if not dispatcher.critical_queue.empty():
                    pkt = dispatcher.critical_queue.get_nowait()
                elif not dispatcher.suspicious_queue.empty():
                    pkt = dispatcher.suspicious_queue.get_nowait()
                if pkt is None:
                    break
                try:
                    ts = pkt.get("timestamp")
                    if isinstance(ts, str):
                        ts_dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    else:
                        ts_dt = ts or datetime.now(timezone.utc)
                    clean_pkt = {
                        "station_id": pkt.get("station_id", "ST_01"),
                        "timestamp": ts_dt,
                        "temperature_c": pkt.get("temperature_c", 20.0),
                        "pressure_hpa": pkt.get("pressure_hpa", 1013.25),
                        "humidity_rh": pkt.get("humidity_rh", 50.0),
                        "edge_state": pkt.get("edge_state", "NORMAL"),
                    }
                    raw_obs = await store_raw_observation(db, clean_pkt)
                    clean_pkt["obs_id"] = raw_obs.id
                    await process_observation(clean_pkt, db)
                    sampled_qc_count += 1
                except Exception:
                    pass
        qc_time_elapsed = time.perf_counter() - qc_time_start
        qc_throughput = (
            sampled_qc_count / max(0.0001, qc_time_elapsed) if sampled_qc_count > 0 else 0.0
        )

        # 2. Raw Queue Pop Speed (measures in-memory queue drain capacity)
        pop_start = time.perf_counter()
        popped_count = sampled_qc_count
        while not dispatcher.critical_queue.empty() or not dispatcher.suspicious_queue.empty():
            try:
                if not dispatcher.critical_queue.empty():
                    _ = dispatcher.critical_queue.get_nowait()
                    popped_count += 1
                elif not dispatcher.suspicious_queue.empty():
                    _ = dispatcher.suspicious_queue.get_nowait()
                    popped_count += 1
            except Exception:
                break
        pop_time_elapsed = time.perf_counter() - pop_start
        queue_drain_throughput = (
            popped_count / max(0.0001, pop_time_elapsed) if popped_count > 0 else 0.0
        )

        await qc_engine.dispose()

    stats = dispatcher.get_stats() if dispatcher else {}

    return {
        "station_count": station_count,
        "burst_mode": burst,
        "total_packets": total_packets,
        "duration_seconds": round(t_total_s, 3),
        "ingestion_dispatch_msg_per_sec": round(throughput, 2),
        "queue_drain_msg_per_sec": round(queue_drain_throughput, 2),
        "end_to_end_qc_msg_per_sec": round(qc_throughput, 2),
        "throughput_msg_per_sec": round(throughput, 2),  # Backward compatibility alias
        "latency_p50_ms": round(p50, 3),
        "latency_p95_ms": round(p95, 3),
        "latency_p99_ms": round(p99, 3),
        "dispatcher_stats": stats,
    }


def run_scalability_simulation(station_count: int = 100, burst: bool = False) -> Dict[str, Any]:
    """Synchronous entry point for scalability benchmark simulation."""
    return asyncio.run(
        run_scalability_simulation_async(
            station_count=station_count,
            packets_per_station=10,
            burst=burst,
        )
    )
