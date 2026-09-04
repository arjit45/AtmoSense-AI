import React from 'react';
import HealingRow from '../components/healing/HealingRow';

export default function HealingAudit() {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Raw vs Trusted Healing Audit (Panel E)</h2>
      <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-x-auto">
        <table className="w-full text-left">
          <thead className="bg-slate-700/50 text-xs text-slate-400">
            <tr>
              <th className="py-2 px-3">Channel</th>
              <th className="py-2 px-3">Raw Value</th>
              <th className="py-2 px-3">Trusted Value</th>
              <th className="py-2 px-3">Delta</th>
              <th className="py-2 px-3">Healing Method</th>
              <th className="py-2 px-3">Confidence</th>
            </tr>
          </thead>
          <tbody>
            <HealingRow channel="Temperature (°C)" rawValue={38.5} trustedValue={24.2} method="TIER1_KRIGING" confidence={0.94} />
            <HealingRow channel="Pressure (hPa)" rawValue={1013.2} trustedValue={1013.2} method="PRESERVED" confidence={1.0} />
          </tbody>
        </table>
      </div>
    </div>
  );
}
