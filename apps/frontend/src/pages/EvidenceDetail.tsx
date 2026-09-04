import React from 'react';
import EvidencePanel from '../components/anomaly/EvidencePanel';

export default function EvidenceDetail() {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Per-Observation Evidence Panel (Panel D)</h2>
      <EvidencePanel evidence={{ quality_p: 0.95, quality_t: 0.90, quality_s: 0.98, quality_d: 0.92 }} />
    </div>
  );
}
