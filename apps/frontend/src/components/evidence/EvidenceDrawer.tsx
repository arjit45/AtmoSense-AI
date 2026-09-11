import React, { useEffect, useRef } from 'react';
import { X, FileText, AlertTriangle, ShieldCheck, Cpu, Info, CheckCircle2, AlertCircle, HelpCircle } from 'lucide-react';
import StatusBadge from '../shared/StatusBadge';
import EvidenceBar from '../charts/EvidenceBar';
import HypothesisScore from '../charts/HypothesisScore';
import { useLiveStore } from '../../store/liveStore';

export default function EvidenceDrawer() {
  const isOpen = useLiveStore((state) => state.isEvidenceDrawerOpen);
  const setIsOpen = useLiveStore((state) => state.setIsEvidenceDrawerOpen);
  const selectedEvent = useLiveStore((state) => state.selectedEvent);
  const closeButtonRef = useRef<HTMLButtonElement>(null);

  const defaultSampleEvent: any = {
    id: 1,
    station_id: 'aws-01',
    timestamp: new Date().toISOString(),
    observation_state: 'FAULT',
    severity: 'CRITICAL',
    anomaly_score: 0.942,
    root_cause: 'FREEZE (Sensor Stuck Flatline)',
    confidence: 0.965,
    corroboration_ambiguous: false,
    physics_evidence: { valid: false, violations: ['Magnus Dewpoint Humidity Constraint'], physics_score: 0.21, contribution: 0.25 },
    temporal_evidence: { z_score: 4.82, persistence_score: 0.98, cusum_sp: 5.12, cross_channel_coherence: 0.12, contribution: 0.35 },
    spatial_evidence: { spatial_score: 0.15, neighbour_count: 8, spatial_residual: 4.8, contribution: 0.25 },
    behaviour_evidence: { noise_score: 0.88, freeze_flag: true, behaviour_score: 0.10, contribution: 0.15 },
  };

  const ev = selectedEvent || defaultSampleEvent;

  const attribution = ev.attribution || {
    physics: (ev.physics_evidence as any)?.contribution ?? 0.25,
    temporal: (ev.temporal_evidence as any)?.contribution ?? 0.35,
    spatial: (ev.spatial_evidence as any)?.contribution ?? 0.25,
    behaviour: (ev.behaviour_evidence as any)?.contribution ?? 0.15,
  };

  const onClose = () => setIsOpen(false);

  // Keyboard accessibility: ESC key handler & initial focus trap
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    if (isOpen) {
      window.addEventListener('keydown', handleKeyDown);
      setTimeout(() => closeButtonRef.current?.focus(), 50);
    }
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen]);

  if (!isOpen) return null;

  // Generate plain-English explanation of why this decision was reached
  const getPlainEnglishExplanation = () => {
    const state = (ev.observation_state || 'VALID').toUpperCase();
    const cause = ev.root_cause || 'UNSPECIFIED';

    if (state === 'VALID') {
      return {
        title: 'Preserved Real Extreme Weather Event',
        summary: `Station ${ev.station_id} measured extreme weather conditions, but surrounding stations and physical laws confirm this is genuine weather (e.g. cold wave or storm front), NOT a hardware fault.`,
        action: 'No sensor maintenance needed. Data passed into climate archives untouched.',
        badgeColor: 'bg-[#065f46]/10 text-[#065f46] border-[#065f46]/30',
      };
    } else if (state === 'FAULT') {
      return {
        title: 'Hardware / Communication Failure Detected',
        summary: `The pipeline flagged a sensor fault (${cause}). The reading violates physical constraints or failed spatial corroboration with nearby stations.`,
        action: 'Self-healing algorithm has isolated this reading. Field team dispatch recommended.',
        badgeColor: 'bg-[#9f1239]/10 text-[#9f1239] border-[#9f1239]/30',
      };
    } else if (state === 'RECONSTRUCTED') {
      return {
        title: 'Auto-Healed Telemetry Point',
        summary: 'A faulty reading was intercepted and reconstructed using 3D Spatial Kriging interpolation from surrounding trusted stations.',
        action: 'Telemetry restored for downstream forecasting models.',
        badgeColor: 'bg-[#3b82f6]/10 text-[#3b82f6] border-[#3b82f6]/30',
      };
    } else if (state === 'SUSPECT') {
      return {
        title: 'Suspect Telemetry (Under Review)',
        summary: 'The reading exhibits minor deviation (elevated CUSUM drift or noise). It is kept under observation before final state assignment.',
        action: 'Monitoring temporal drift over the next 6-hour window.',
        badgeColor: 'bg-[#92400e]/10 text-[#92400e] border-[#92400e]/30',
      };
    } else {
      return {
        title: 'Observation Quality Control Analysis',
        summary: `Multi-layered evaluation for ${ev.station_id} at ${new Date(ev.timestamp).toLocaleTimeString()}.`,
        action: 'Pipeline continuous inspection active.',
        badgeColor: 'bg-[#797776]/10 text-[#4b5563] border-[#cecac8]',
      };
    }
  };

  const explanation = getPlainEnglishExplanation();

  return (
    <div
      className="fixed inset-0 z-50 overflow-hidden bg-black/40 backdrop-blur-xs flex justify-end transition-opacity font-mono"
      role="dialog"
      aria-modal="true"
      aria-labelledby="evidence-drawer-title"
    >
      <div className="w-full max-w-2xl bg-[#faf7f2] dark:bg-[#ebe6de] border-l border-[#cecac8] h-full shadow-2xl overflow-y-auto flex flex-col p-6 space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[#cecac8] pb-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-[#3b82f6]/10 text-[#3b82f6]">
              <FileText className="w-5 h-5" />
            </div>
            <div>
              <h2 id="evidence-drawer-title" className="font-serif text-xl font-normal text-[#4b5563]">
                XAI Evidence Inspector
              </h2>
              <p className="text-[11px] text-[#797776]">
                Station {ev.station_id} · {new Date(ev.timestamp).toLocaleString()}
              </p>
            </div>
          </div>
          <button
            ref={closeButtonRef}
            onClick={onClose}
            aria-label="Close evidence inspector"
            className="p-2 rounded-full hover:bg-[#cecac8]/30 transition-colors focus:ring-2 focus:ring-[#3b82f6] cursor-pointer"
          >
            <X className="w-5 h-5 text-[#4b5563]" />
          </button>
        </div>

        {/* State Badges */}
        <div className="flex items-center justify-between p-4 rounded-2xl bg-white/70 border border-[#cecac8]">
          <div className="space-y-1">
            <div className="text-[10px] uppercase tracking-wider text-[#797776]">Observation State</div>
            <div className="flex items-center gap-2">
              <StatusBadge state={ev.observation_state} />
              {ev.corroboration_ambiguous && <StatusBadge state="AMBIGUOUS" />}
            </div>
          </div>
          <div className="text-right">
            <div className="text-[10px] uppercase tracking-wider text-[#797776]">Anomaly Score</div>
            <div className="text-lg font-bold text-[#9f1239]">
              {((ev.anomaly_score ?? ev.overall_score ?? 0.942) * 100).toFixed(1)}%
            </div>
          </div>
        </div>

        {/* Plain-English Explained Evidence Box */}
        <div className={`p-4 rounded-2xl border ${explanation.badgeColor} space-y-2`}>
          <div className="flex items-center gap-2 font-bold text-sm">
            <Info className="w-4 h-4 shrink-0" />
            <span>{explanation.title}</span>
          </div>
          <p className="text-[11px] leading-relaxed text-[#4b5563]">
            {explanation.summary}
          </p>
          <div className="pt-2 border-t border-current/20 flex items-center justify-between text-[10px] font-semibold">
            <span>Recommended Action:</span>
            <span className="underline">{explanation.action}</span>
          </div>
        </div>

        {/* Attribution & Hypothesis Charts */}
        <div className="space-y-6">
          <EvidenceBar attribution={attribution} />
          <HypothesisScore
            weatherScore={ev.observation_state === 'VALID' ? (ev.confidence || 0.95) : (1 - (ev.confidence || 0.90))}
            faultScore={ev.observation_state === 'VALID' ? (1 - (ev.confidence || 0.95)) : (ev.confidence || 0.90)}
            confidence={ev.confidence || 0.90}
            rootCause={ev.root_cause || 'UNSPECIFIED'}
          />
        </div>

        {/* Detailed QC Layers with Plain Explanations */}
        <div className="space-y-3">
          <div className="text-xs font-bold text-[#4b5563] uppercase tracking-wider flex items-center gap-1.5">
            <HelpCircle className="w-3.5 h-3.5 text-[#3b82f6]" />
            <span>4-Layer QC Evidence Breakdown</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="p-4 rounded-2xl bg-white/70 border border-[#cecac8] space-y-1">
              <div className="font-bold text-[#065f46] flex items-center justify-between">
                <span>Layer 1: Physics Engine</span>
                <span className="text-[10px] bg-[#065f46]/10 px-2 py-0.5 rounded-full">
                  {(ev.physics_evidence as any)?.valid ? 'PASSED' : 'VIOLATION'}
                </span>
              </div>
              <p className="text-[10px] text-[#797776] leading-tight">
                Checks thermodynamic relations (Magnus vapor pressure & barometric limits).
              </p>
              <div className="text-[11px] font-semibold text-[#4e4d4d] pt-1">
                Score: {((ev.physics_evidence as any)?.physics_score ?? 0.95).toFixed(3)}
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-white/70 border border-[#cecac8] space-y-1">
              <div className="font-bold text-[#92400e] flex items-center justify-between">
                <span>Layer 3: Temporal QC</span>
                <span className="text-[10px] bg-[#92400e]/10 px-2 py-0.5 rounded-full">
                  Z = {((ev.temporal_evidence as any)?.z_score ?? 0).toFixed(1)}
                </span>
              </div>
              <p className="text-[10px] text-[#797776] leading-tight">
                Evaluates time-series z-score persistence and positive/negative CUSUM calibration drift.
              </p>
              <div className="text-[11px] font-semibold text-[#4e4d4d] pt-1">
                CUSUM Accumulator: {((ev.temporal_evidence as any)?.cusum_sp ?? 0).toFixed(2)}
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-white/70 border border-[#cecac8] space-y-1">
              <div className="font-bold text-[#3b82f6] flex items-center justify-between">
                <span>Layer 4: 3D Spatial QC</span>
                <span className="text-[10px] bg-[#3b82f6]/10 px-2 py-0.5 rounded-full">
                  {(ev.spatial_evidence as any)?.neighbour_count ?? 8} AWS
                </span>
              </div>
              <p className="text-[10px] text-[#797776] leading-tight">
                Compares temperature/pressure with neighbors using lapse-rate 3D Kriging interpolation.
              </p>
              <div className="text-[11px] font-semibold text-[#4e4d4d] pt-1">
                Spatial Residual: {((ev.spatial_evidence as any)?.spatial_residual ?? 0).toFixed(2)}°C
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-white/70 border border-[#cecac8] space-y-1">
              <div className="font-bold text-[#9f1239] flex items-center justify-between">
                <span>Layer 5: Behavioural QC</span>
                <span className="text-[10px] bg-[#9f1239]/10 px-2 py-0.5 rounded-full">
                  {(ev.behaviour_evidence as any)?.freeze_flag ? 'FREEZE DETECTED' : 'CLEAR'}
                </span>
              </div>
              <p className="text-[10px] text-[#797776] leading-tight">
                Monitors zero-variance flatline freezes and high-frequency electronic noise spikes.
              </p>
              <div className="text-[11px] font-semibold text-[#4e4d4d] pt-1">
                Noise Score: {((ev.behaviour_evidence as any)?.noise_score ?? 0).toFixed(2)}
              </div>
            </div>
          </div>
        </div>

        {/* Footer actions */}
        <div className="pt-4 mt-auto border-t border-[#cecac8]">
          <button
            onClick={onClose}
            className="w-full bg-[#3b82f6] text-white py-3 rounded-full font-bold uppercase tracking-wider hover:bg-[#2563eb] transition-colors focus:ring-2 focus:ring-[#3b82f6] cursor-pointer"
          >
            Done Inspecting Evidence
          </button>
        </div>
      </div>
    </div>
  );
}
