import React from 'react';

export default function NetworkHealth() {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Fleet Status Overview (Panel A)</h2>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="p-4 bg-slate-800 rounded-lg border border-slate-700">
          <div className="text-sm text-slate-400">Total Stations</div>
          <div className="text-3xl font-bold text-sky-400 mt-1">1,000</div>
        </div>
        <div className="p-4 bg-slate-800 rounded-lg border border-slate-700">
          <div className="text-sm text-slate-400">Active / Healthy</div>
          <div className="text-3xl font-bold text-emerald-400 mt-1">982</div>
        </div>
        <div className="p-4 bg-slate-800 rounded-lg border border-slate-700">
          <div className="text-sm text-slate-400">Under Investigation</div>
          <div className="text-3xl font-bold text-yellow-400 mt-1">14</div>
        </div>
        <div className="p-4 bg-slate-800 rounded-lg border border-slate-700">
          <div className="text-sm text-slate-400">Offline / Critical</div>
          <div className="text-3xl font-bold text-red-400 mt-1">4</div>
        </div>
      </div>
    </div>
  );
}
