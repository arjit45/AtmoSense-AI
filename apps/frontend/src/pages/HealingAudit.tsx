import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import TimeSeriesChart from '../components/charts/TimeSeriesChart';
import StatusBadge from '../components/shared/StatusBadge';
import ConfidenceBar from '../components/shared/ConfidenceBar';
import { fetchHealingAudit } from '../api/healing';

interface HealingAuditRow {
  id: number;
  raw_obs_id?: number;
  station_id: string;
  timestamp: string;
  t_trusted: number;
  p_trusted: number;
  rh_trusted: number;
  t_source: string;
  reconstruction_reason: string;
  confidence: number;
}

export default function HealingAudit() {
  const [methodFilter, setMethodFilter] = useState<string>('all');
  const [stationFilter, setStationFilter] = useState<string>('');

  const { data: healingRows = [], isLoading } = useQuery({
    queryKey: ['healingAudit', stationFilter],
    queryFn: () => fetchHealingAudit(stationFilter || undefined, 100),
    refetchInterval: 10000,
  });

  const filteredRows = healingRows.filter((row: HealingAuditRow) => {
    if (methodFilter === 'all') return true;
    return (row.t_source || '').toUpperCase() === methodFilter.toUpperCase();
  });

  // Get unique stations from healing data
  const uniqueStations = [...new Set(healingRows.map((r: HealingAuditRow) => r.station_id))];

  return (
    <div className="space-y-6 font-mono max-w-[1440px] mx-auto text-xs">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-serif font-normal text-2xl text-[#4b5563]">
            Self-Healing Cascade Audit Log
          </h2>
          <p className="text-xs text-[#797776] mt-1">
            Imputation audit trail comparing raw corrupted values against trusted reconstructed telemetry
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={stationFilter}
            onChange={(e) => setStationFilter(e.target.value)}
            className="bg-[#f6f3f1] border border-[#cecac8] rounded-full px-4 py-2 text-xs font-mono text-[#4b5563] focus:outline-none"
          >
            <option value="">Station: All</option>
            {uniqueStations.map((st) => (
              <option key={st} value={st}>{st}</option>
            ))}
          </select>

          <select
            value={methodFilter}
            onChange={(e) => setMethodFilter(e.target.value)}
            className="bg-[#f6f3f1] border border-[#cecac8] rounded-full px-4 py-2 text-xs font-mono text-[#4b5563] focus:outline-none"
          >
            <option value="all">Method: All Imputations</option>
            <option value="KRIGING">Ordinary Kriging (Spatial)</option>
            <option value="RIDGE">Causal Ridge (Temporal)</option>
            <option value="CLIMATOLOGY">Diurnal Climatology</option>
            <option value="RAW">Raw Preserved</option>
          </select>
        </div>
      </div>

      <TimeSeriesChart title="Self-Healing Imputation Audit Stream" />

      <div className="monad-card p-5 space-y-4">
        <h3 className="font-serif font-normal text-lg text-[#4b5563]">
          Raw vs Trusted Reconstructed Telemetry Audit Table
        </h3>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[#cecac8] text-[10px] text-[#797776] uppercase">
                <th className="py-3 px-4">Station ID</th>
                <th className="py-3 px-4">Timestamp</th>
                <th className="py-3 px-4">Trusted Value</th>
                <th className="py-3 px-4">Method</th>
                <th className="py-3 px-4">Confidence</th>
                <th className="py-3 px-4">Reason</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#cecac8]/40">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-[#797776]">Loading healing audit data...</td>
                </tr>
              ) : filteredRows.length > 0 ? (
                filteredRows.map((row: HealingAuditRow) => (
                  <tr key={row.id} className="hover:bg-[#cfdaf5]/30 transition-colors">
                    <td className="py-3.5 px-4 font-bold text-[#4b5563]">{row.station_id}</td>
                    <td className="py-3.5 px-4 text-[#797776]">{new Date(row.timestamp).toLocaleString()}</td>
                    <td className="py-3.5 px-4">
                      <div className="space-y-0.5">
                        <div className="font-bold text-[#3b82f6] dark:text-sky-400">
                          T: {row.t_trusted?.toFixed(1)}°C
                        </div>
                        <div className="text-[10px] text-[#797776]">
                          P: {row.p_trusted?.toFixed(1)} hPa · RH: {row.rh_trusted?.toFixed(1)}%
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5 px-4"><StatusBadge state={row.t_source || 'RAW'} /></td>
                    <td className="py-3.5 px-4 w-36"><ConfidenceBar value={row.confidence || 0} /></td>
                    <td className="py-3.5 px-4 text-[10px] text-[#797776] max-w-[200px] truncate" title={row.reconstruction_reason}>
                      {row.reconstruction_reason || 'N/A'}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-[#797776]">
                    {methodFilter !== 'all' || stationFilter
                      ? 'No healing records match the selected filters'
                      : 'No healing records yet — waiting for fault reconstruction data'}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
