import { useState, useMemo } from 'react';
import { useAnomalies } from '../hooks/useObservations';
import StatusBadge from '../components/shared/StatusBadge';
import ConfidenceBar from '../components/shared/ConfidenceBar';
import { useLiveStore } from '../store/liveStore';
import { QCEventOut } from '../types/qcEvent';

export default function AnomalyFeed() {
  const [stateFilter, setStateFilter] = useState<string>('all');
  const [severityFilter, setSeverityFilter] = useState<string>('all');
  const { data: rawAnomalies, isLoading } = useAnomalies(undefined, stateFilter === 'all' ? undefined : stateFilter);
  const openEvidenceDrawer = useLiveStore((state) => state.openEvidenceDrawer);

  const anomalies = useMemo(() => (Array.isArray(rawAnomalies) ? rawAnomalies : []), [rawAnomalies]);

  // Sort: non-VALID states first, then by anomaly_score DESC, then timestamp DESC
  const sortedAnomalies = useMemo(() => {
    const statePriority: Record<string, number> = {
      FAULT: 0, RECONSTRUCTED: 1, DO_NOT_HEAL: 2, SUSPECT: 3, UNRESOLVED: 4, VALID: 5,
    };
    return [...anomalies].sort((a, b) => {
      const pa = statePriority[(a.observation_state || 'VALID').toUpperCase()] ?? 5;
      const pb = statePriority[(b.observation_state || 'VALID').toUpperCase()] ?? 5;
      if (pa !== pb) return pa - pb;
      const scoreA = a.anomaly_score ?? a.overall_score ?? 0;
      const scoreB = b.anomaly_score ?? b.overall_score ?? 0;
      return scoreB - scoreA;
    });
  }, [anomalies]);

  // Filter by severity if needed
  const filteredAnomalies = sortedAnomalies.filter((ev: QCEventOut) => {
    if (severityFilter === 'all') return true;
    return (ev.severity || '').toLowerCase() === severityFilter.toLowerCase();
  });

  return (
    <div className="space-y-6 font-mono max-w-[1440px] mx-auto text-xs">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-serif font-normal text-2xl text-[#4b5563]">
            Real-Time Anomaly Feed
          </h2>
          <p className="text-xs text-[#797776] mt-1">
            Filterable observation quality control events and failure mode classifications
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            className="bg-[#f6f3f1] border border-[#cecac8] rounded-full px-4 py-2 text-xs font-mono text-[#4b5563] focus:outline-none"
          >
            <option value="all">State: All Events</option>
            <option value="VALID">VALID (Preserved Extreme Weather)</option>
            <option value="SUSPECT">SUSPECT (Warning)</option>
            <option value="FAULT">FAULT (Hardware Failure)</option>
            <option value="RECONSTRUCTED">RECONSTRUCTED (Healed)</option>
            <option value="UNRESOLVED">UNRESOLVED (Insufficient Evidence)</option>
          </select>

          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="bg-[#f6f3f1] border border-[#cecac8] rounded-full px-4 py-2 text-xs font-mono text-[#4b5563] focus:outline-none"
          >
            <option value="all">Severity: All</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
            <option value="normal">Normal</option>
          </select>
        </div>
      </div>

      <div className="monad-card p-5 space-y-4">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-[#cecac8] text-[10px] text-[#797776] uppercase">
                <th className="py-3 px-4">Station ID</th>
                <th className="py-3 px-4">Timestamp</th>
                <th className="py-3 px-4">Observation State</th>
                <th className="py-3 px-4">Severity</th>
                <th className="py-3 px-4">Anomaly Score</th>
                <th className="py-3 px-4">Root Cause</th>
                <th className="py-3 px-4">Confidence</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#cecac8]/40">
              {isLoading ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-[#797776]">Loading anomalies...</td>
                </tr>
              ) : filteredAnomalies.length > 0 ? (
                filteredAnomalies.map((ev: QCEventOut) => {
                  const score = ev.anomaly_score ?? ev.overall_score ?? 0;
                  return (
                    <tr key={ev.id} className="hover:bg-[#cfdaf5]/30 transition-colors">
                      <td className="py-3.5 px-4 font-bold text-[#4b5563]">{ev.station_id}</td>
                      <td className="py-3.5 px-4 text-[#797776]">{new Date(ev.timestamp).toLocaleString()}</td>
                      <td className="py-3.5 px-4"><StatusBadge state={ev.observation_state} /></td>
                      <td className="py-3.5 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          ev.severity === 'CRITICAL' ? 'bg-[#9f1239]/10 text-[#9f1239]' :
                          ev.severity === 'HIGH' ? 'bg-[#dc2626]/10 text-[#dc2626]' :
                          ev.severity === 'MEDIUM' ? 'bg-[#f37a0a]/10 text-[#f37a0a]' :
                          ev.severity === 'LOW' ? 'bg-[#065f46]/10 text-[#065f46]' :
                          'bg-[#797776]/10 text-[#797776]'
                        }`}>
                          {ev.severity || 'NORMAL'}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 font-mono">
                        <span className={`font-bold ${
                          score > 0.7 ? 'text-[#9f1239]' :
                          score > 0.4 ? 'text-[#f37a0a]' :
                          'text-[#065f46]'
                        }`}>
                          {score.toFixed(3)}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 font-semibold text-[#4b5563]">{ev.root_cause || 'UNSPECIFIED'}</td>
                      <td className="py-3.5 px-4 w-40"><ConfidenceBar value={ev.confidence || 0.90} /></td>
                      <td className="py-3.5 px-4 text-right">
                        <button
                          onClick={() => openEvidenceDrawer(ev)}
                          className="px-3 py-1 bg-[#3b82f6] text-white rounded-full text-[10px] uppercase font-mono tracking-wider hover:bg-[#2563eb] cursor-pointer"
                        >
                          Evidence →
                        </button>
                      </td>
                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-[#797776]">
                    {stateFilter !== 'all' || severityFilter !== 'all'
                      ? 'No anomalies match the selected filters'
                      : 'No anomalies yet — waiting for pipeline data'}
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
