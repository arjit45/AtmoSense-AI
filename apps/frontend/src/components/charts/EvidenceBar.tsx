import React from 'react';

interface EvidenceBarProps {
  label: string;
  score: number;
}

export default function EvidenceBar({ label, score }: EvidenceBarProps) {
  const percentage = Math.min(100, Math.max(0, score * 100));
  return (
    <div className="my-2">
      <div className="flex justify-between text-xs mb-1 font-medium text-slate-300">
        <span>{label}</span>
        <span>{(score * 100).toFixed(0)}%</span>
      </div>
      <div className="w-full h-2 bg-slate-700 rounded overflow-hidden">
        <div
          className="h-full bg-sky-500 transition-all duration-300"
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}
