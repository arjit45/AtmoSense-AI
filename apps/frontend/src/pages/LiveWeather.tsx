import { useState, useMemo } from 'react';
import { useStations, useStationHealth } from '../hooks/useStationHealth';
import StationMap from '../components/map/StationMap';
import StationDrawer from '../components/shared/StationDrawer';
import StatusBadge from '../components/shared/StatusBadge';
import { StationOut } from '../types/station';

export default function LiveWeather() {
  const { data: stations = [] } = useStations();
  const { data: stationHealthList = [] } = useStationHealth();
  const [selectedStation, setSelectedStation] = useState<StationOut | null>(null);

  // Create a map of station_id -> health data
  const healthMap = useMemo(() => {
    const map = new Map<string, any>();
    stationHealthList.forEach((sh) => {
      if (sh.station_id) {
        map.set(sh.station_id, sh);
      }
    });
    return map;
  }, [stationHealthList]);

  // Get the selected station's latest observation timestamp
  const latestTimestamp = useMemo(() => {
    if (!selectedStation) return null;
    const healthData = healthMap.get(selectedStation.station_id);
    return healthData?.timestamp || null;
  }, [selectedStation, healthMap]);

  return (
    <div className="space-y-6 font-mono max-w-[1440px] mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-serif font-normal text-2xl text-[#4b5563]">
            Live Weather Station Map
          </h2>
          <p className="text-xs text-[#797776] mt-1">
            Real-time station observations across Automatic Weather Stations (AWS) network
          </p>
        </div>

        {selectedStation && (
          <div className="text-right">
            <div className="text-[10px] text-[#797776] uppercase font-semibold">Latest Observation</div>
            <div className="text-sm font-bold text-[#4b5563]">
              {latestTimestamp ? new Date(latestTimestamp).toLocaleString() : 'No data'}
            </div>
          </div>
        )}
      </div>

      {/* Selected station info bar */}
      {selectedStation && (
        <div className="monad-card p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div>
                <div className="text-lg font-bold text-[#4b5563]">{selectedStation.station_id}</div>
                <div className="text-[11px] text-[#797776]">{selectedStation.name}</div>
              </div>
              <StatusBadge state={selectedStation.status === 'HEALTHY' ? 'VALID' : (selectedStation.status === 'WARNING' ? 'SUSPECT' : 'FAULT')} />
            </div>

            <div className="grid grid-cols-3 gap-6">
              <div className="text-center">
                <div className="text-[10px] text-[#797776] uppercase">Latitude</div>
                <div className="text-sm font-bold text-[#4b5563]">{selectedStation.latitude?.toFixed(4)}°</div>
              </div>
              <div className="text-center">
                <div className="text-[10px] text-[#797776] uppercase">Longitude</div>
                <div className="text-sm font-bold text-[#4b5563]">{selectedStation.longitude?.toFixed(4)}°</div>
              </div>
              <div className="text-center">
                <div className="text-[10px] text-[#797776] uppercase">Elevation</div>
                <div className="text-sm font-bold text-[#4b5563]">{selectedStation.elevation_m}m</div>
              </div>
            </div>
          </div>
        </div>
      )}

      <StationMap
        stations={stations}
        onSelectStation={(st) => setSelectedStation(st)}
        height="650px"
      />

      <StationDrawer
        station={selectedStation}
        onClose={() => setSelectedStation(null)}
      />
    </div>
  );
}
