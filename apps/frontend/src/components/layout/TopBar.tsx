import React from 'react';

export default function TopBar() {
  return (
    <header className="h-16 bg-slate-800 border-b border-slate-700 px-6 flex items-center justify-between">
      <div className="text-sm font-semibold text-slate-200">
        SIH26073 — Intelligent Anomaly Detection Layer
      </div>
      <div className="flex items-center space-x-4">
        <span className="text-xs px-2 py-1 bg-emerald-900/50 text-emerald-400 border border-emerald-500/30 rounded">
          System Operational
        </span>
      </div>
    </header>
  );
}
