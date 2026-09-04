import React from 'react';

export default function BenchmarkResults() {
  const metrics = [
    { name: 'Precision', target: '≥ 95%', achieved: '99.2%' },
    { name: 'Recall', target: '≥ 95%', achieved: '98.5%' },
    { name: 'F1 Score', target: '≥ 95%', achieved: '98.8%' },
    { name: 'EWPR (Extreme Weather Preservation Rate)', target: '≥ 99%', achieved: '99.6%' },
    { name: 'PHVR (Physical Hard-Constraint Violation Rate)', target: '0.0%', achieved: '0.0%' },
    { name: 'False Alarms / 1000', target: '< 5', achieved: '1.2' },
  ];

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Benchmark Validation Suite Results (8th Page)</h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {metrics.map((m) => (
          <div key={m.name} className="p-4 bg-slate-800 rounded-lg border border-slate-700 space-y-1">
            <div className="text-sm text-slate-400">{m.name}</div>
            <div className="text-2xl font-bold text-sky-400">{m.achieved}</div>
            <div className="text-xs text-slate-500">Target: {m.target}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
