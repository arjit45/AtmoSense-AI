import { useStations, useStationHealth } from '../hooks/useStationHealth';
import HealthGauge from '../components/charts/HealthGauge';
import StatusBadge from '../components/shared/StatusBadge';

export default function SensorHealth() {
  const { data: stations = [] } = useStations();
  const { data: stationHealthList = [] } = useStationHealth();

  // Create a map of station_id -> health data
  const healthMap = new Map<string, any>();
  stationHealthList.forEach((sh) => {
    if (sh.station_id) {
      healthMap.set(sh.station_id, {
        healthScore: sh.health_score ?? 100,
        cusumSp: sh.cusum_sp ?? 0,
        cusumSm: sh.cusum_sm ?? 0,
        maintenanceStatus: sh.maintenance_status ?? 'HEALTHY',
        maintenanceReason: sh.maintenance_reason,
        timestamp: sh.timestamp,
      });
    }
  });

  // Merge station data with health data
  const sensorList = stations.map((s) => ({
    station_id: s.station_id,
    name: s.name || s.station_id,
    status: s.status || 'HEALTHY',
    ...(healthMap.get(s.station_id) || {
      healthScore: 100,
      cusumSp: 0,
      cusumSm: 0,
      maintenanceStatus: 'HEALTHY',
      maintenanceReason: null,
    }),
  }));

  // Sort by health score (lowest first) to show most critical stations at top
  sensorList.sort((a, b) => (a.healthScore || 0) - (b.healthScore || 0));

  return (
    <div className="space-y-6 font-mono max-w-[1440px] mx-auto text-xs">
      <div>
        <h2 className="font-serif font-normal text-2xl text-[#4b5563]">
          Sensor Health & Prognostics (RUL Estimator)
        </h2>
        <p className="text-xs text-[#797776] mt-1">
          Health score degradation H(t) ∈ [0, 100], CUSUM accumulation penalties, and time-to-critical maintenance projection
        </p>
      </div>

      {stations.length === 0 ? (
        <div className="monad-card p-12 text-center">
          <div className="text-[#797776] text-sm">
            No stations registered yet — waiting for pipeline data
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {sensorList.map((s) => (
            <div key={s.station_id} className="p-4 monad-card space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <span className="font-bold text-[#4b5563]">{s.station_id}</span>
                  <div className="text-[10px] text-[#797776]">{s.name}</div>
                </div>
                <StatusBadge state={s.maintenanceStatus === 'MAINTENANCE_REQUIRED' ? 'FAULT' : s.maintenanceStatus} />
              </div>
              
              <HealthGauge score={s.healthScore} label="Health Score H(t)" />
              
              <div className="space-y-2 pt-2 border-t border-[#cecac8]">
                <div className="flex justify-between text-[11px]">
                  <span className="text-[#797776]">CUSUM SP:</span>
                  <span className={`font-bold ${s.cusumSp > 5.0 ? 'text-[#9f1239]' : s.cusumSp > 2.0 ? 'text-[#f37a0a]' : 'text-[#065f46]'}`}>
                    {s.cusumSp.toFixed(2)}
                  </span>
                </div>
                <div className="flex justify-between text-[11px]">
                  <span className="text-[#797776]">CUSUM SM:</span>
                  <span className="font-bold text-[#4b5563]">{s.cusumSm.toFixed(2)}</span>
                </div>
                <div className="flex justify-between text-[11px]">
                  <span className="text-[#797776]">Status:</span>
                  <span className="font-bold text-[#4b5563]">{s.maintenanceStatus}</span>
                </div>
                {s.maintenanceReason && (
                  <div className="mt-2 p-2 rounded-lg bg-[#f37a0a]/10 border border-[#f37a0a]/30">
                    <div className="text-[10px] text-[#f37a0a]">{s.maintenanceReason}</div>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
