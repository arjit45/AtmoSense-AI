import React from 'react';
import EvidenceBar from '../charts/EvidenceBar';
import HypothesisScore from '../charts/HypothesisScore';

export default function EvidencePanel({ evidence }: { evidence: any }) {
  return (
    <div className="p-4 bg-slate-800 rounded-lg border border-slate-700 space-y-4">
      <h3 className="text-md font-bold text-slate-200">Evidence Chain & Attribution</h3>
      <EvidenceBar label="Physics Consistency" score={evidence?.quality_p ?? 0.9} />
      <EvidenceBar label="Temporal Behavior" score={evidence?.quality_t ?? 0.85} />
      <EvidenceBar label="Spatial Corroboration" score={evidence?.quality_s ?? 0.95} />
      <EvidenceBar label="Domain/Behavior" score={evidence?.quality_d ?? 0.9} />
      <HypothesisScore weatherScore={0.92} faultScore={0.08} />
    </div>
  );
}
