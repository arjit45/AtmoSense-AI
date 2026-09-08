import { useLiveStore } from '../store/liveStore';
import EvidenceBar from '../components/charts/EvidenceBar';
import HypothesisScore from '../components/charts/HypothesisScore';
import StatusBadge from '../components/shared/StatusBadge';

export default function EvidenceDetail() {
  const selectedEvent = useLiveStore((state) => state.selectedEvent);

  // If no event selected, show empty state
  if (!selectedEvent) {
    return (
      <div className="space-y-6 font-mono max-w-[1440px] mx-auto text-xs">
        <div>
          <h2 className="font-serif font-normal text-2xl text-[#4b5563]">
            Per-Observation Evidence Panel (XAI Inspector)
          </h2>
          <p className="text-xs text-[#797776] mt-1">
            Leave-One-Out mathematical evidence score drop attributions and weather vs fault diagnosis
          </p>
        </div>

        <div className="p-12 monad-card text-center">
          <div className="text-[#797776] text-sm">
            Select an anomaly from the Anomaly Feed to view its evidence chain
          </div>
          <div className="text-[10px] text-[#797776]/60 mt-2">
            Click "Evidence →" on any observation to inspect the physics, temporal, spatial, and behavioural evidence
          </div>
        </div>
      </div>
    );
  }

  const ev = selectedEvent;

  // Extract attribution from the event data (backend stores these as separate evidence objects)
  const attribution = {
    physics: (ev.physics_evidence as any)?.contribution ?? 0.25,
    temporal: (ev.temporal_evidence as any)?.contribution ?? 0.25,
    spatial: (ev.spatial_evidence as any)?.contribution ?? 0.25,
    behaviour: (ev.behaviour_evidence as any)?.contribution ?? 0.25,
  };

  return (
    <div className="space-y-6 font-mono max-w-[1440px] mx-auto text-xs">
      <div>
        <h2 className="font-serif font-normal text-2xl text-[#4b5563]">
          Per-Observation Evidence Panel (XAI Inspector)
        </h2>
        <p className="text-xs text-[#797776] mt-1">
          Leave-One-Out mathematical evidence score drop attributions and weather vs fault diagnosis
        </p>
      </div>

      <div className="p-5 monad-card space-y-4">
        <div className="flex items-center justify-between border-b border-[#cecac8] pb-3">
          <div>
            <div className="text-lg font-bold text-[#4b5563]">{ev.station_id}</div>
            <div className="text-[11px] text-[#797776]">{new Date(ev.timestamp).toLocaleString()}</div>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge state={ev.observation_state} />
            {ev.corroboration_ambiguous && <StatusBadge state="AMBIGUOUS" />}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <EvidenceBar attribution={attribution} />
          <HypothesisScore
            weatherScore={ev.observation_state === 'VALID' ? (ev.confidence || 0.95) : (1 - (ev.confidence || 0.90))}
            faultScore={ev.observation_state === 'VALID' ? (1 - (ev.confidence || 0.95)) : (ev.confidence || 0.90)}
            confidence={ev.confidence || 0.90}
            rootCause={ev.root_cause || 'UNSPECIFIED'}
          />
        </div>

        {/* Detailed Evidence Vector Breakdown */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 pt-2">
          <div className="p-4 rounded-2xl bg-white/70/80 border border-[#cecac8]">
            <div className="font-bold text-[#065f46] dark:text-emerald-400 mb-1">Layer 1: Physics Engine</div>
            <div className="text-[11px] text-[#4e4d4d] dark:text-slate-300">
              Magnus Vapor Saturation: {(ev.physics_evidence as any)?.valid ? 'Valid' : 'Invalid'}
            </div>
            <div className="text-[10px] text-[#797776] mt-1">
              {(ev.physics_evidence as any)?.violations?.length || 0} violations · 
              Score: {((ev.physics_evidence as any)?.physics_score ?? 0.95).toFixed(3)}
            </div>
          </div>
          <div className="p-4 rounded-2xl bg-white/70/80 border border-[#cecac8]">
            <div className="font-bold text-[#92400e] dark:text-amber-400 mb-1">Layer 3: Temporal QC</div>
            <div className="text-[11px] text-[#4e4d4d] dark:text-slate-300">
              Z-Score: {((ev.temporal_evidence as any)?.z_score ?? 0).toFixed(2)} · 
              Persistence: {((ev.temporal_evidence as any)?.persistence_score ?? 0).toFixed(2)}
            </div>
            <div className="text-[10px] text-[#797776] mt-1">
              CUSUM: {((ev.temporal_evidence as any)?.cusum_sp ?? 0).toFixed(2)} · 
              Cross-channel: {((ev.temporal_evidence as any)?.cross_channel_coherence ?? 0).toFixed(2)}
            </div>
          </div>
          <div className="p-4 rounded-2xl bg-white/70/80 border border-[#cecac8]">
            <div className="font-bold text-[#3b82f6] dark:text-sky-400 mb-1">Layer 4: Spatial QC</div>
            <div className="text-[11px] text-[#4e4d4d] dark:text-slate-300">
              Kriging Score: {((ev.spatial_evidence as any)?.spatial_score ?? 0.94).toFixed(3)}
            </div>
            <div className="text-[10px] text-[#797776] mt-1">
              Neighbours: {((ev.spatial_evidence as any)?.neighbour_count ?? 0)} · 
              Residual: {((ev.spatial_evidence as any)?.spatial_residual ?? 0).toFixed(2)}°C
            </div>
          </div>
          <div className="p-4 rounded-2xl bg-white/70/80 border border-[#cecac8]">
            <div className="font-bold text-[#9f1239] dark:text-rose-400 mb-1">Layer 5: Behavioural QC</div>
            <div className="text-[11px] text-[#4e4d4d] dark:text-slate-300">
              Noise Score: {((ev.behaviour_evidence as any)?.noise_score ?? 0).toFixed(2)}
            </div>
            <div className="text-[10px] text-[#797776] mt-1">
              Freeze Flag: {((ev.behaviour_evidence as any)?.freeze_flag ?? false) ? 'DETECTED' : 'Clear'} · 
              Behaviour: {((ev.behaviour_evidence as any)?.behaviour_score ?? 1.0).toFixed(2)}
            </div>
          </div>
        </div>

        {/* Root Cause & Confidence Summary */}
        <div className="p-4 rounded-2xl bg-[#f6f3f1] border border-[#cecac8]">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[10px] text-[#797776] uppercase font-semibold">Root Cause</div>
              <div className="text-lg font-bold text-[#4b5563]">
                {ev.root_cause || 'UNSPECIFIED'}
              </div>
            </div>
            <div className="text-right">
              <div className="text-[10px] text-[#797776] uppercase font-semibold">Confidence</div>
              <div className="text-lg font-bold text-[#3b82f6]">
                {((ev.confidence || 0) * 100).toFixed(1)}%
              </div>
            </div>
          </div>
          {ev.corroboration_ambiguous && (
            <div className="mt-2 p-2 rounded-lg bg-[#f37a0a]/10 border border-[#f37a0a]/30">
              <div className="text-[10px] text-[#f37a0a] font-semibold">
                ⚠ Corroborating evidence is ambiguous — DO_NOT_HEAL recommended
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
