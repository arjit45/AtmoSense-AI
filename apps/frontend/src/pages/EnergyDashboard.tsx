import React from 'react';
import EnergyChart from '../components/charts/EnergyChart';

export default function EnergyDashboard() {
  const data = [
    { station: 'AWS-101', baseline: 51200, atmosense: 10240 },
    { station: 'AWS-102', baseline: 51200, atmosense: 12800 },
    { station: 'AWS-103', baseline: 51200, atmosense: 9500 },
  ];

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Energy Metrics & Transmission Savings (Panel G)</h2>
      <EnergyChart data={data} />
    </div>
  );
}
