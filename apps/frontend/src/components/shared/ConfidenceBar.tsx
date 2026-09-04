import React from 'react';

export default function ConfidenceBar({ value }: { value: number }) {
  const percentage = Math.min(100, Math.max(0, value * 100));
  return (
    <div className="w-full bg-slate-700 h-2 rounded overflow-hidden">
      <div className="bg-sky-400 h-full" style={{ width: `${percentage}%` }} />
    </div>
  );
}
