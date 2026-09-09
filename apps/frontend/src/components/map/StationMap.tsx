import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { StationOut } from '../../types/station';
import { useLiveStore } from '../../store/liveStore';
import { useEffect } from 'react';

interface StationMapProps {
  stations: StationOut[];
  onSelectStation?: (station: StationOut) => void;
  height?: string;
}

// Custom Leaflet SVG marker factory with health color ring
function createCustomIcon(status: string, isSelected: boolean) {
  let color = '#10b981'; // Green for HEALTHY / VALID
  if (status === 'WARNING' || status === 'SUSPECT') color = '#f59e0b';
  if (status === 'FAULTY' || status === 'FAULT' || status === 'MAINTENANCE_REQUIRED') color = '#f43f5e';
  if (status === 'OFFLINE') color = '#64748b';

  const size = isSelected ? 36 : 26;
  const strokeWidth = isSelected ? 3 : 2;

  const svg = `
    <svg width="${size}" height="${size}" viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg">
      <circle cx="18" cy="18" r="14" fill="${color}" fill-opacity="0.35" stroke="${color}" stroke-width="${strokeWidth}" />
      <circle cx="18" cy="18" r="7" fill="${color}" stroke="#ffffff" stroke-width="2" />
    </svg>
  `;

  return L.divIcon({
    html: svg,
    className: 'custom-station-marker',
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    popupAnchor: [0, -size / 2],
  });
}

function MapRecenter({ center, selectedId }: { center: [number, number]; selectedId: string | null }) {
  const map = useMap();
  useEffect(() => {
    if (selectedId && center[0] && center[1]) {
      map.flyTo(center, Math.max(map.getZoom(), 8), { duration: 1.0 });
    }
  }, [center, selectedId, map]);
  return null;
}

function MapFitBounds({ stations }: { stations: StationOut[] }) {
  const map = useMap();
  useEffect(() => {
    if (stations.length > 0) {
      const validCoords = stations
        .filter((s) => typeof s.latitude === 'number' && typeof s.longitude === 'number')
        .map((s) => [s.latitude, s.longitude] as [number, number]);

      if (validCoords.length > 0) {
        const bounds = L.latLngBounds(validCoords);
        map.fitBounds(bounds, { padding: [40, 40], maxZoom: 9 });
      }
    }
  }, [stations, map]);
  return null;
}

export default function StationMap({ stations, onSelectStation, height = '450px' }: StationMapProps) {
  const selectedStationId = useLiveStore((state) => state.selectedStationId);
  const setSelectedStationId = useLiveStore((state) => state.setSelectedStationId);

  const defaultCenter: [number, number] = [18.5, 74.0]; // Regional AWS Fleet Center (Maharashtra, India)

  // Find selected station coordinates if active
  const selectedStation = stations.find((s) => s.station_id === selectedStationId);
  const mapCenter: [number, number] = selectedStation
    ? [selectedStation.latitude, selectedStation.longitude]
    : defaultCenter;

  // OpenStreetMap-based tile URLs (no API key required)
  const tileUrl = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';

  const tileAttribution =
    '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

  return (
    <div className="relative rounded-3xl overflow-hidden border border-[#cecac8]/60 shadow-sm" style={{ height }}>
      <MapContainer
        center={defaultCenter}
        zoom={7}
        scrollWheelZoom={true}
        maxBounds={[[14.0, 70.0], [22.5, 81.0]]}
        maxBoundsViscosity={0.8}
        minZoom={5}
        maxZoom={14}
        style={{ height: '100%', width: '100%' }}
        className="z-0"
      >
        <TileLayer attribution={tileAttribution} url={tileUrl} />
        <MapFitBounds stations={stations} />
        <MapRecenter center={mapCenter} selectedId={selectedStationId} />

        {stations
          .filter((st) => typeof st.latitude === 'number' && typeof st.longitude === 'number' && !isNaN(st.latitude) && !isNaN(st.longitude))
          .map((st) => {
          const isSelected = st.station_id === selectedStationId;
          const icon = createCustomIcon(st.status, isSelected);

          return (
            <Marker
              key={st.station_id}
              position={[st.latitude, st.longitude]}
              icon={icon}
              eventHandlers={{
                click: () => {
                  setSelectedStationId(st.station_id);
                  if (onSelectStation) onSelectStation(st);
                },
              }}
            >
              <Popup className="font-mono text-xs">
                <div className="p-1 space-y-1">
                  <div className="font-bold text-[#4b5563] text-sm">{st.station_id}</div>
                  <div className="text-[11px] text-[#4e4d4d]">{st.name}</div>
                  <div className="text-[10px] text-[#797776]">
                    Elev: {st.elevation_m}m • Status: <span className="font-bold">{st.status}</span>
                  </div>
                  <button
                    onClick={() => {
                      setSelectedStationId(st.station_id);
                      if (onSelectStation) onSelectStation(st);
                    }}
                    className="mt-2 w-full py-1 bg-[#3b82f6] text-white rounded-full text-[10px] uppercase font-mono tracking-wider hover:bg-[#2563eb]"
                  >
                    Inspect Station →
                  </button>
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>
    </div>
  );
}
