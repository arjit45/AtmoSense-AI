import React from 'react';

interface GaugeProps {
  score: number;
}

export default function HealthGauge({ score }: GaugeProps) {
  const getColour = () => {
    if (score >= 80) return 'text-emerald-400';
    if (score >= 60) return 'text-yellow-400';
    return 'text-red-400';
  };

  return (
    <div className="flex flex-col items-center justify-center p-4 bg-slate-800 rounded-lg border border-slate-700">
      <div className={`text-4xl font-bold ${getColour()}`}>{score.toFixed(0)} / 100</div>
      <div className="text-xs text-slate-400 mt-1">Sensor Health Trajectory</div>
    </div>
  );
}
