import { useState } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { useLiveStore } from '../../store/liveStore';

interface TimeSeriesChartProps {
  data?: Array<{
    timestamp: string;
    raw_value: number;
    trusted_value: number;
    lower_bound?: number;
    upper_bound?: number;
  }>;
  title?: string;
  channel?: 'temperature_c' | 'pressure_hpa' | 'humidity_rh';
}

function generateDefaultSeries(channel: string) {
  const points = [];
  const baseVal = channel === 'pressure_hpa' ? 1007 : channel === 'humidity_rh' ? 56 : 24.5;
  const now = new Date();

  for (let i = 24; i >= 0; i--) {
    const t = new Date(now.getTime() - i * 15 * 60 * 1000);
    const timeStr = t.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
    const noise = (Math.sin(i / 2) * 1.5) + (Math.random() * 0.4 - 0.2);
    const isCorrupted = i >= 8 && i <= 14;
    const rawVal = isCorrupted ? baseVal + 5.2 + (Math.random() * 1.2) : baseVal + noise;
    const trustedVal = baseVal + noise;

    points.push({
      timestamp: timeStr,
      raw_value: parseFloat(rawVal.toFixed(2)),
      trusted_value: parseFloat(trustedVal.toFixed(2)),
    });
  }
  return points;
}

function CustomTooltip({ active, payload, label }: any) {
  if (active && payload && payload.length) {
    return (
      <div className="bg-white border border-[#cecac8] p-3 rounded-2xl shadow-lg font-mono text-xs text-[#4b5563]">
        <div className="font-semibold text-[#797776] mb-1">{label}</div>
        {payload.map((entry: any, index: number) => (
          <div key={index} className="flex items-center justify-between gap-4 my-0.5">
            <span style={{ color: entry.color }} className="font-medium">
              {entry.name}:
            </span>
            <span className="font-bold">{entry.value}</span>
          </div>
        ))}
      </div>
    );
  }
  return null;
}

export default function TimeSeriesChart({ data, title = 'Raw Corrupted vs Trusted Healed Telemetry', channel: defaultChannel = 'temperature_c' }: TimeSeriesChartProps) {
  const [selectedChannel, setSelectedChannel] = useState<string>(defaultChannel);
  const theme = useLiveStore((state) => state.theme);

  const chartData = data && data.length > 0 ? data : generateDefaultSeries(selectedChannel);

  const unit = selectedChannel === 'pressure_hpa' ? 'hPa' : selectedChannel === 'humidity_rh' ? '%' : 'C';
  const gridColor = theme === 'dark' ? '#334155' : '#e2e8f0';
  const axisTextColor = theme === 'dark' ? '#94a3b8' : '#797776';

  return (
    <div className="p-4 monad-card bg-white space-y-3 font-mono">
      {/* Header Controls */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="font-serif font-normal text-base text-[#4b5563]">
            {title}
          </h3>
          <p className="text-[11px] text-[#797776] font-mono mt-0.5">
            Leave-One-Out Ordinary Kriging & Spline Interpolation Stream
          </p>
        </div>

        {/* Channel Dropdown Selector */}
        <select
          value={selectedChannel}
          onChange={(e) => setSelectedChannel(e.target.value)}
          className="bg-[#f6f3f1] border border-[#cecac8] rounded-full px-3 py-1 text-xs font-mono text-[#4b5563] focus:outline-none focus:border-[#3b82f6]"
        >
          <option value="temperature_c">Temperature (°C)</option>
          <option value="pressure_hpa">Pressure (hPa)</option>
          <option value="humidity_rh">Humidity (RH%)</option>
        </select>
      </div>

      {/* Recharts Dual-Line Chart */}
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 10, right: 20, left: -10, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
            <XAxis dataKey="timestamp" stroke={axisTextColor} fontSize={10} tickLine={false} />
            <YAxis stroke={axisTextColor} fontSize={10} tickLine={false} unit={unit} domain={['auto', 'auto']} />
            <Tooltip content={<CustomTooltip />} />
            <Legend
              wrapperStyle={{ fontSize: '11px', fontFamily: 'Space Mono', paddingTop: '10px' }}
            />
            <Line
              type="monotone"
              dataKey="raw_value"
              name={`Raw Observation (${unit})`}
              stroke="#f43f5e"
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 5 }}
            />
            <Line
              type="monotone"
              dataKey="trusted_value"
              name={`Trusted Healed (${unit})`}
              stroke="#3b82f6"
              strokeWidth={2.5}
              dot={false}
              activeDot={{ r: 6 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
