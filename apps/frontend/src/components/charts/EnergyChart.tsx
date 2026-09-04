import React from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';

interface EnergyProps {
  data: Array<{ station: string; baseline: number; atmosense: number }>;
}

export default function EnergyChart({ data }: EnergyProps) {
  return (
    <div className="h-64 w-full bg-slate-800 p-4 rounded-lg border border-slate-700">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="station" stroke="#94a3b8" />
          <YAxis stroke="#94a3b8" />
          <Tooltip contentStyle={{ backgroundColor: '#1e293b', borderColor: '#475569' }} />
          <Legend />
          <Bar dataKey="baseline" fill="#64748b" name="Fixed-Rate Baseline (Bytes)" />
          <Bar dataKey="atmosense" fill="#38bdf8" name="AtmoSense Adaptive (Bytes)" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
