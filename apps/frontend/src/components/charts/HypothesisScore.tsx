import React from 'react';

interface HypothesisProps {
  weatherScore: number;
  faultScore: number;
}

export default function HypothesisScore({ weatherScore, faultScore }: HypothesisProps) {
  const weatherPct = (weatherScore * 100).toFixed(1);
  const faultPct = (faultScore * 100).toFixed(1);

  return (
    <div className="p-4 bg-slate-800 rounded-lg border border-slate-700">
      <div className="text-sm font-semibold mb-2 text-slate-200">Weather vs Fault Competition</div>
      <div className="flex h-4 rounded overflow-hidden">
        <div className="bg-emerald-500 flex items-center justify-center text-[10px] text-white font-bold" style={{ width: `${weatherPct}%` }}>
          Weather ({weatherPct}%)
        </div>
        <div className="bg-red-500 flex items-center justify-center text-[10px] text-white font-bold" style={{ width: `${faultPct}%` }}>
          Fault ({faultPct}%)
        </div>
      </div>
    </div>
  );
}
