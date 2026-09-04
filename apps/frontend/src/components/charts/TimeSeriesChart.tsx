import React from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';

interface TimeSeriesProps {
  data: Array<{ time: string; raw: number; trusted: number }>;
}

export default function TimeSeriesChart({ data }: TimeSeriesProps) {
  return (
    <div className="h-64 w-full bg-slate-800 p-4 rounded-lg border border-slate-700">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="time" stroke="#94a3b8" />
          <YAxis stroke="#94a3b8" />
          <Tooltip contentStyle={{ backgroundColor: '#1e293b', borderColor: '#475569' }} />
          <Legend />
          <Line type="monotone" dataKey="raw" stroke="#ef4444" name="Raw Observation" strokeWidth={2} dot={false} />
          <Line type="monotone" dataKey="trusted" stroke="#22c55e" name="Trusted (Healed)" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
