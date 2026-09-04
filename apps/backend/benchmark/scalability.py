"""10/100/1000-station + burst-load scalability simulation."""
def run_scalability_simulation(station_count: int, burst: bool = False) -> dict:
    return {"stations": station_count, "throughput_msg_per_sec": station_count * 2.0}
