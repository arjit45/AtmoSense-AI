import React from 'react';

interface HealingRowProps {
  channel: string;
  rawValue: number | null;
  trustedValue: number | null;
  method: string;
  confidence: number;
}

export default function HealingRow({ channel, rawValue, trustedValue, method, confidence }: HealingRowProps) {
  const delta = rawValue !== null && trustedValue !== null ? (trustedValue - rawValue).toFixed(2) : 'N/A';

  return (
    <tr className="border-b border-slate-700 text-sm">
      <td className="py-2 px-3 font-medium text-slate-300">{channel}</td>
      <td className="py-2 px-3 text-red-400">{rawValue ?? 'N/A'}</td>
      <td className="py-2 px-3 text-emerald-400 font-semibold">{trustedValue ?? 'N/A'}</td>
      <td className="py-2 px-3 text-slate-400">{delta}</td>
      <td className="py-2 px-3 text-sky-400 font-mono text-xs">{method}</td>
      <td className="py-2 px-3 text-slate-300">{(confidence * 100).toFixed(0)}%</td>
    </tr>
  );
}
