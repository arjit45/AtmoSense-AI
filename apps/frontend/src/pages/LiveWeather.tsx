import React from 'react';
import StationMap from '../components/map/StationMap';

export default function LiveWeather() {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Live Weather & Map (Panel B)</h2>
      <StationMap />
    </div>
  );
}
