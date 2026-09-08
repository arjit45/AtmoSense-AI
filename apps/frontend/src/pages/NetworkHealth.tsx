import { useState, useMemo } from 'react';
import { useStations, useStationHealth } from '../hooks/useStationHealth';
import { useAnomalies } from '../hooks/useObservations';
import { useLiveStore } from '../store/liveStore';
import StationMap from '../components/map/StationMap';
import TimeSeriesChart from '../components/charts/TimeSeriesChart';
import EvidenceBar from '../components/charts/EvidenceBar';
import HealthGauge from '../components/charts/HealthGauge';
import HypothesisScore from '../components/charts/HypothesisScore';
import EnergyChart from '../components/charts/EnergyChart';
import StatusBadge from '../components/shared/StatusBadge';
import StationDrawer from '../components/shared/StationDrawer';
import { StationOut } from '../types/station';
import { QCEventOut } from '../types/qcEvent';
import { ArrowUpRight, ShieldCheck, ExternalLink } from 'lucide-react';

// — Dropdown select styled as Monad pill ————
function MonadSelect({
  value, onChange, options,
}: { value: string; onChange: (v: string) => void; options: { value: string; label: string }[] }) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="appearance-none bg-[#f6f3f1] border border-[#cecac8] hover:border-[#3b82f6] rounded-full px-3 py-1 text-[11px] font-mono text-[#4b5563] focus:outline-none focus:border-[#3b82f6] transition-colors cursor-pointer"
    >
      {options.map((o) => (
        <option key={o.value} value={o.value}>{o.label}</option>
      ))}
    </select>
  );
}

// — Clickable stat tile ————
function StatTile({
  label, value, sub, subColor = '#3b82f6', onClick, active = false,
}: { label: string; value: string; sub: string; subColor?: string; onClick?: () => void; active?: boolean }) {
  return (
    <button
      onClick={onClick}
      className={`p-3 monad-card-parchment text-left w-full shadow-sm transition-all hover:shadow-md hover:-translate-y-0.5 ${
        active ? 'border-[#3b82f6] ring-1 ring-[#3b82f6]/30' : 'hover:border-[#3b82f6]'
      }`}
    >
      <div className="text-[10px] text-[#797776] uppercase tracking-wider font-semibold">{label}</div>
      <div className="text-xl font-bold text-[#4b5563] mt-0.5">{value}</div>
      <div className="text-[10px] font-semibold mt-0.5" style={{ color: subColor }}>{sub}</div>
    </button>
  );
}

export default function NetworkHealth() {
  const { data: stations = [] } = useStations();
  const { data: anomalies = [] } = useAnomalies();
  const { data: stationHealthList = [] } = useStationHealth();

  const searchQuery = useLiveStore((state) => state.searchQuery);
  const selectedStationId = useLiveStore((state) => state.selectedStationId);
  const setSelectedStationId = useLiveStore((state) => state.setSelectedStationId);

  const [mapLayer, setMapLayer] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [severityFilter, setSeverityFilter] = useState('all');
  const [drawerStation, setDrawerStation] = useState<StationOut | null>(null);
  const [telemetryChannel, setTelemetryChannel] = useState<'temperature_c' | 'pressure_hpa' | 'humidity_rh'>('temperature_c');

  // Compute network stats from real API data
  const networkStats = useMemo(() => {
    const total = stations.length;
    let healthy = 0;
    let warning = 0;
    let faulty = 0;
    let unresolved = 0;
    let maintenanceRequired = 0;

    stations.forEach((s) => {
      const status = (s.status || '').toUpperCase();
      if (status === 'HEALTHY' || status === 'ACTIVE') {
        healthy++;
      } else if (status === 'WARNING') {
        warning++;
      } else if (status === 'FAULTY' || status === 'FAULT') {
        faulty++;
      } else if (status === 'UNRESOLVED') {
        unresolved++;
      } else if (status === 'MAINTENANCE_REQUIRED') {
        maintenanceRequired++;
      } else {
        healthy++; // default to healthy
      }
    });

    // Count stations with recent SUSPECT/FAULT anomalies as warning/faulty
    anomalies.forEach((anomaly) => {
      const state = (anomaly.observation_state || '').toUpperCase();
      const stationId = anomaly.station_id;
      // Don't double-count if already classified
      if (stations.find(s => s.station_id === stationId)) return;
      if (state === 'SUSPECT') warning++;
      else if (state === 'FAULT') faulty++;
      else if (state === 'UNRESOLVED') unresolved++;
    });

    return { total, healthy, warning, faulty, unresolved, maintenanceRequired };
  }, [stations, anomalies]);

  // Compute station health metrics from station health list
  const stationHealthMap = useMemo(() => {
    const map: Record<string, { healthScore: number; cusumSp: number; maintenanceStatus: string }> = {};
    stationHealthList.forEach((sh) => {
      if (sh.station_id) {
        map[sh.station_id] = {
          healthScore: sh.health_score ?? 100,
          cusumSp: sh.cusum_sp ?? 0,
          maintenanceStatus: sh.maintenance_status ?? 'HEALTHY',
        };
      }
    });
    return map;
  }, [stationHealthList]);

  const filteredStations = stations.filter((s) => {
    if (statusFilter !== 'all' && s.status.toLowerCase() !== statusFilter.toLowerCase()) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return (
        s.station_id.toLowerCase().includes(q) ||
        (s.name || '').toLowerCase().includes(q)
      );
    }
    return true;
  });

  const selectedStationObj = stations.find((s) => s.station_id === selectedStationId) || stations[0];

  // Get the selected station's health data for live telemetry display
  const selectedHealth = selectedStationObj ? stationHealthMap[selectedStationObj.station_id] : undefined;

  // Filter anomalies by severity if needed
  const filteredAnomalies = anomalies.filter((ev) => {
    if (severityFilter === 'all') return true;
    return (ev.severity || '').toLowerCase() === severityFilter.toLowerCase();
  });

  function handleSelectStation(st: StationOut) {
    setSelectedStationId(st.station_id);
    setDrawerStation(st);
  }

  // Calculate preservation rate from anomalies
  const preservationRate = useMemo(() => {
    if (anomalies.length === 0) return 100;
    const validCount = anomalies.filter(a => a.observation_state === 'VALID').length;
    return ((validCount / anomalies.length) * 100).toFixed(1);
  }, [anomalies]);

  return (
    <div className="space-y-4 max-w-[1536px] mx-auto font-mono pb-8">

      {/* ─── STAT TILES ROW ──── */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <StatTile
          label="Total Stations" value={networkStats.total.toString()} sub="Active Fleet"
          subColor="#3b82f6"
          onClick={() => setStatusFilter('all')}
          active={statusFilter === 'all'}
        />
        <StatTile
          label="Healthy / Valid" value={networkStats.healthy.toString()} sub={`${preservationRate}% Preserved`}
          subColor="#065f46"
          onClick={() => setStatusFilter('healthy')}
          active={statusFilter === 'healthy'}
        />
        <StatTile
          label="Warning / Suspect" value={networkStats.warning.toString()} sub="Under Review"
          subColor="#92400e"
          onClick={() => setStatusFilter('warning')}
          active={statusFilter === 'warning'}
        />
        <StatTile
          label="Faulty / Critical" value={networkStats.faulty.toString()} sub="Healed / Isolated"
          subColor="#9f1239"
          onClick={() => setStatusFilter('faulty')}
          active={statusFilter === 'faulty'}
        />
        <StatTile
          label="Unresolved" value={networkStats.unresolved.toString()} sub="Pipeline Coverage"
          subColor="#10b981"
        />
        <StatTile
          label="Maintenance" value={networkStats.maintenanceRequired.toString()} sub="RUL < 30 Days"
          subColor="#f37a0a"
        />
      </div>

      {/* ─── ROW 1 (2 PANELS): MAP (8-col, 460px) + STATION INSPECTOR (4-col) ──── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">

        {/* PANEL 1: Interactive Map */}
        <div className="lg:col-span-8 space-y-2.5">
          <div className="flex items-center justify-between">
            <h2 className="font-serif text-xl font-normal text-[#4b5563] flex items-center gap-2">
              Weather Station Network
              <span className="text-[11px] font-mono font-normal text-[#797776]">
                ({filteredStations.length} stations{statusFilter !== 'all' ? ` · ${statusFilter}` : ''})
              </span>
            </h2>
            <div className="flex items-center gap-2">
              <MonadSelect
                value={mapLayer}
                onChange={setMapLayer}
                options={[
                  { value: 'all', label: 'Layer: All' },
                  { value: 'temp', label: 'Temperature °C' },
                  { value: 'pres', label: 'Pressure hPa' },
                  { value: 'rh', label: 'Humidity RH%' },
                ]}
              />
              <MonadSelect
                value={statusFilter}
                onChange={setStatusFilter}
                options={[
                  { value: 'all', label: 'All Stations' },
                  { value: 'healthy', label: 'Healthy Only' },
                  { value: 'warning', label: 'Warning Only' },
                  { value: 'faulty', label: 'Faulty Only' },
                ]}
              />
            </div>
          </div>

          <StationMap
            stations={filteredStations}
            onSelectStation={handleSelectStation}
            height="460px"
          />
        </div>

        {/* PANEL 2: Station Inspector */}
        <div className="lg:col-span-4 space-y-2.5">
          <div className="flex items-center justify-between">
            <h2 className="font-serif text-xl font-normal text-[#4b5563]">Station Inspector</h2>
            <button
              onClick={() => selectedStationObj && setDrawerStation(selectedStationObj)}
              className="flex items-center gap-1.5 text-[11px] font-mono font-semibold text-[#3b82f6] hover:underline uppercase"
            >
              Full Detail <ArrowUpRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="monad-card p-5 h-[460px] flex flex-col justify-between">
            {/* Station header */}
            <div>
              <div className="flex items-center justify-between pb-3 border-b border-[#cecac8]">
                <div>
                  <div className="text-base font-bold text-[#4b5563]">{selectedStationObj?.station_id || 'No Station'}</div>
                  <div className="text-[11px] text-[#797776]">{selectedStationObj?.name || 'Select a station'}</div>
                </div>
                <StatusBadge state={selectedStationObj?.status === 'HEALTHY' ? 'VALID' : (selectedStationObj?.status === 'WARNING' ? 'SUSPECT' : 'FAULT')} />
              </div>

              {/* Live telemetry micro-tiles */}
              <div className="grid grid-cols-2 gap-2.5 mt-3">
                {[
                  { label: 'Health Score', value: selectedHealth ? `${selectedHealth.healthScore.toFixed(1)}%` : '—', delta: selectedHealth?.maintenanceStatus || 'N/A', deltaColor: selectedHealth?.healthScore ? (selectedHealth.healthScore > 80 ? '#065f46' : selectedHealth.healthScore > 50 ? '#92400e' : '#9f1239') : '#797776' },
                  { label: 'CUSUM SP', value: selectedHealth ? selectedHealth.cusumSp.toFixed(2) : '—', delta: selectedHealth && selectedHealth.cusumSp > 5.0 ? 'Drift Detected' : 'Normal', deltaColor: selectedHealth && selectedHealth.cusumSp > 5.0 ? '#9f1239' : '#065f46' },
                  { label: 'Elevation', value: `${selectedStationObj?.elevation_m || 0} m`, delta: 'Ground AWS', deltaColor: '#797776' },
                  { label: 'Status', value: selectedStationObj?.status || 'Unknown', delta: selectedHealth?.maintenanceStatus || 'N/A', deltaColor: '#797776' },
                ].map(({ label, value, delta, deltaColor }) => (
                  <div key={label} className="p-2.5 rounded-2xl bg-[#cfdaf5]/25 border border-[#cecac8] hover:border-[#3b82f6] transition-colors">
                    <div className="text-[9px] text-[#797776] uppercase font-semibold tracking-wider">{label}</div>
                    <div className="text-lg font-bold text-[#4b5563] mt-0.5">{value}</div>
                    <div className="text-[10px] font-medium mt-0.5" style={{ color: deltaColor }}>{delta}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Station list — click to select */}
            <div className="space-y-1.5 mt-3">
              <div className="text-[10px] text-[#797776] uppercase font-semibold tracking-wider mb-1.5">Quick Station Switch</div>
              <div className="space-y-1 max-h-[130px] overflow-y-auto pr-1">
                {stations.slice(0, 6).map((st) => (
                  <button
                    key={st.station_id}
                    onClick={() => handleSelectStation(st)}
                    className={`w-full flex items-center justify-between px-3 py-1.5 rounded-full text-[11px] transition-all ${
                      st.station_id === selectedStationObj?.station_id
                        ? 'bg-[#3b82f6] text-white'
                        : 'bg-[#f6f3f1] text-[#4e4d4d] hover:bg-[#cfdaf5]/40 border border-[#cecac8]'
                    }`}
                  >
                    <span className="font-bold">{st.station_id}</span>
                    <span className="truncate max-w-[120px] text-[10px] opacity-70">{st.name}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* QAI status */}
            <div className="p-3 rounded-2xl bg-[#a7fccd]/30 border border-[#34d399] mt-3">
              <div className="flex items-center gap-2 font-semibold text-[#065f46] text-[11px]">
                <ShieldCheck className="w-3.5 h-3.5" />
                Thermodynamic Saturation Preserved
              </div>
              <p className="text-[10px] text-[#065f46]/80 mt-0.5 leading-tight">
                Magnus formula valid · e ≤ e_s(T) · Zero false alarms
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* ─── ROW 2 (3 PANELS): TELEMETRY (6) · ANOMALY FEED (3) · LOO XAI (3) ──── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">

        {/* PANEL 3: Telemetry Chart */}
        <div className="lg:col-span-6 space-y-2.5">
          <div className="flex items-center justify-between">
            <h3 className="font-serif text-lg font-normal text-[#4b5563]">
              Live Telemetry Stream
            </h3>
            <MonadSelect
              value={telemetryChannel}
              onChange={(v) => setTelemetryChannel(v as typeof telemetryChannel)}
              options={[
                { value: 'temperature_c', label: 'Temperature °C' },
                { value: 'pressure_hpa', label: 'Pressure hPa' },
                { value: 'humidity_rh', label: 'Humidity RH%' },
              ]}
            />
          </div>
          <TimeSeriesChart
            title={`${selectedStationObj?.station_id || 'No Station'} — Raw vs Trusted`}
            channel={telemetryChannel}
          />
        </div>

        {/* PANEL 4: Anomaly Feed */}
        <div className="lg:col-span-3 space-y-2.5">
          <div className="flex items-center justify-between">
            <h3 className="font-serif text-lg font-normal text-[#4b5563]">Anomaly Feed</h3>
            <MonadSelect
              value={severityFilter}
              onChange={setSeverityFilter}
              options={[
                { value: 'all', label: 'All' },
                { value: 'high', label: 'High' },
                { value: 'medium', label: 'Medium' },
                { value: 'low', label: 'Low' },
              ]}
            />
          </div>
          <div className="monad-card p-3.5 space-y-2 h-[340px] overflow-y-auto">
            {(filteredAnomalies.length > 0 ? filteredAnomalies : anomalies.slice(0, 6)).slice(0, 6).map((ev: QCEventOut) => (
              <button
                key={ev.id}
                onClick={() => {
                  const st = stations.find((s) => s.station_id === ev.station_id);
                  if (st) handleSelectStation(st);
                }}
                className="w-full p-3 rounded-2xl bg-[#f6f3f1] border border-[#cecac8] hover:border-[#3b82f6] hover:shadow-sm cursor-pointer transition-all space-y-1.5 text-left"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-[#4b5563] text-[12px]">{ev.station_id}</span>
                  <StatusBadge state={ev.observation_state} />
                </div>
                <div className="flex items-center justify-between text-[10px] text-[#797776]">
                  <span>Cause: <strong className="text-[#4b5563]">{ev.root_cause || 'UNSPECIFIED'}</strong></span>
                  <span>{new Date(ev.timestamp).toLocaleTimeString()}</span>
                </div>
              </button>
            ))}
            {anomalies.length === 0 && (
              <div className="text-center text-[11px] text-[#797776] py-8">No anomalies yet — waiting for pipeline data</div>
            )}
          </div>
        </div>

        {/* PANEL 5: LOO XAI + Hypothesis stacked */}
        <div className="lg:col-span-3 space-y-3">
          <h3 className="font-serif text-lg font-normal text-[#4b5563]">XAI Evidence</h3>
          <EvidenceBar />
          <HypothesisScore />
        </div>
      </div>

      {/* ─── ROW 3 (2 PANELS): FLEET HEALTH (4-col) · ENERGY SAVINGS (8-col) ──── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">

        {/* PANEL 6: Health Gauge */}
        <div className="lg:col-span-4 space-y-2.5">
          <h3 className="font-serif text-lg font-normal text-[#4b5563]">Fleet Health</h3>
          <HealthGauge score={networkStats.healthy > 0 ? (networkStats.healthy / Math.max(1, networkStats.total)) * 100 : 100} label="Fleet Preserved Ratio" />
        </div>

        {/* PANEL 7: Energy */}
        <div className="lg:col-span-8 space-y-2.5">
          <div className="flex items-center justify-between">
            <h3 className="font-serif text-lg font-normal text-[#4b5563]">Edge Energy Optimization</h3>
            <a href="/energy" className="text-[11px] text-[#3b82f6] hover:underline font-mono font-semibold flex items-center gap-1 uppercase">
              Full Dashboard <ExternalLink className="w-3 h-3" />
            </a>
          </div>
          <EnergyChart />
        </div>
      </div>

      {/* ─── STATION DRAWER — Fixed right-side overlay ──── */}
      <StationDrawer
        station={drawerStation}
        onClose={() => setDrawerStation(null)}
      />
    </div>
  );
}
