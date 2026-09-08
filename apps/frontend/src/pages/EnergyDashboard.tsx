import { useQuery } from '@tanstack/react-query';
import EnergyChart from '../components/charts/EnergyChart';
import { fetchEnergyMetrics } from '../api/energy';
import type { EnergyMetricsOut } from '../types/energy';

export default function EnergyDashboard() {
  const { data: energyMetrics, isLoading } = useQuery({
    queryKey: ['energyMetrics'],
    queryFn: () => fetchEnergyMetrics(),
    refetchInterval: 10000,
  });

  const raw = energyMetrics?.[0];
  const m = raw as EnergyMetricsOut | undefined;
  const d = m ?? {
    total_observations: 0,
    heartbeat_packets: 0,
    escalated_packets: 0,
    estimated_transmitted_bytes: 0,
    baseline_bytes: 0,
    estimated_energy_joules: 0,
    baseline_energy_joules: 0,
    energy_savings_pct: 0,
    transmission_reduction_pct: 0,
  };

  const totalObs = d.total_observations;
  const heartbeatPkt = d.heartbeat_packets;
  const escalatedPkt = d.escalated_packets;
  const transmittedKB = ((d.estimated_transmitted_bytes ?? 0) / 1024).toFixed(2);
  const baselineKB = ((d.baseline_bytes ?? 0) / 1024).toFixed(2);
  const energyJ = d.estimated_energy_joules;
  const baselineJ = d.baseline_energy_joules;
  const savingsPct = d.energy_savings_pct;
  const pwrSavingPct = d.transmission_reduction_pct;

  return (
    <div className="space-y-6 font-mono max-w-[1440px] mx-auto text-xs">
      <div>
        <h2 className="font-serif font-normal text-2xl text-[#4b5563]">
          Edge Energy & Bandwidth Optimization Dashboard
        </h2>
        <p className="text-xs text-[#797776] mt-1">
          ESP32 Fixed-point Ring Buffer Triage: 64-byte Heartbeats vs 512-byte Escalated Packets
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-2">
          <EnergyChart />
        </div>

        <div className="p-5 monad-card space-y-4">
          <h3 className="font-serif font-normal text-lg text-[#4b5563]">
            Edge Triage Summary
          </h3>

          {isLoading ? (
            <div className="py-8 text-center text-[#797776]">Loading energy metrics...</div>
          ) : totalObs === 0 ? (
            <div className="py-8 text-center text-[#797776]">
              <div className="text-sm">No observations in pipeline yet</div>
              <div className="text-[10px] text-[#797776] mt-1">
                Analysis will appear once sensor data is ingested
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              <div className="p-3 rounded-2xl bg-white/70 border border-[#cecac8]">
                <div className="text-[10px] text-[#797776] uppercase">Total Observations</div>
                <div className="text-xl font-bold text-[#4b5563] mt-0.5">
                  {totalObs.toLocaleString()}
                </div>
                <div className="text-[10px] text-[#797776] mt-0.5">
                  Fleet-wide | from raw_observation table
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="p-3 rounded-2xl bg-[#cfdaf5]/40 border border-[#a0b5eb]">
                  <div className="text-[10px] text-[#3b82f6] uppercase font-bold">Heartbeats</div>
                  <div className="text-xl font-bold text-[#4b5563] mt-0.5">
                    {heartbeatPkt.toLocaleString()}
                  </div>
                  <div className="text-[10px] text-[#797776] mt-0.5">
                    64B each · Normal observations
                  </div>
                </div>
                <div className="p-3 rounded-2xl bg-[#ff9473]/30 border border-[#f87171]">
                  <div className="text-[10px] text-[#9f1239] uppercase font-bold">Escalations</div>
                  <div className="text-xl font-bold text-[#4b5563] mt-0.5">
                    {escalatedPkt.toLocaleString()}
                  </div>
                  <div className="text-[10px] text-[#797776] mt-0.5">
                    512B each · Anomaly alerts
                  </div>
                </div>
              </div>

              <div className="p-3 rounded-2xl bg-white/70 border border-[#cecac8]">
                <div className="text-[10px] text-[#797776] uppercase">Estimated Transmitted</div>
                <div className="text-xl font-bold text-[#4b5563] mt-0.5">
                  {transmittedKB} KB
                </div>
                <div className="text-[10px] text-[#797776] mt-0.5">
                  vs Baseline: {baselineKB} KB
                </div>
              </div>

              <div className="p-3 rounded-2xl bg-white/70 border border-[#cecac8]">
                <div className="text-[10px] text-[#797776] uppercase">Estimated Energy</div>
                <div className="text-lg font-bold text-[#4b5563] mt-0.5">
                  {(energyJ).toFixed(4)} J
                </div>
                <div className="text-[10px] text-[#797776] mt-0.5">
                  Baseline: {(baselineJ).toFixed(4)} J
                </div>
                <div className="text-[10px] text-[#797776] mt-0.5">
                  {((energyJ/baselineJ)*100).toFixed(1)}% of baseline · LTE-M
                </div>
              </div>

              <div className="p-3 rounded-2xl bg-[#a7fccd]/40 border border-[#34d399]">
                <div className="text-[10px] text-[#065f46] uppercase font-bold">Energy Savings</div>
                <div className="text-2xl font-bold text-[#065f46] mt-0.5">
                  {savingsPct.toFixed(2)}%
                </div>
                <div className="text-[10px] text-[#065f46]/90 mt-0.5">
                  Transmission Reduction: {pwrSavingPct.toFixed(2)}%
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
