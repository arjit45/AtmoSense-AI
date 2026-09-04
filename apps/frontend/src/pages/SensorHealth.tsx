import React from 'react';
import HealthGauge from '../components/charts/HealthGauge';

export default function SensorHealth() {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Health Trajectory Per Station (Panel F)</h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <HealthGauge score={95} />
        <HealthGauge score={68} />
        <HealthGauge score={32} />
      </div>
    </div>
  );
}
