import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from 'recharts';
import { EvidenceAttribution } from '../../types/qcEvent';
import { useLiveStore } from '../../store/liveStore';

interface EvidenceBarProps {
  attribution?: EvidenceAttribution;
}

export default function EvidenceBar({ attribution }: EvidenceBarProps) {
  const theme = useLiveStore((state) => state.theme);

  const defaultAttribution: EvidenceAttribution = attribution || {
    physics: 0.15,
    temporal: 0.45,
    spatial: 0.30,
    behaviour: 0.10,
  };

  const chartData = [
    { name: 'Physics', score: Math.round(defaultAttribution.physics * 100), color: '#34d399' },
    { name: 'Temporal', score: Math.round(defaultAttribution.temporal * 100), color: '#f59e0b' },
    { name: 'Spatial', score: Math.round(defaultAttribution.spatial * 100), color: '#3b82f6' },
    { name: 'Behaviour', score: Math.round(defaultAttribution.behaviour * 100), color: '#f43f5e' },
  ];

  const axisTextColor = theme === 'dark' ? '#94a3b8' : '#797776';

  return (
    <div className="p-4 monad-card bg-white space-y-3 font-mono text-xs">
      <div className="flex items-center justify-between">
        <h3 className="font-serif font-normal text-base text-[#4b5563]">
          Leave-One-Out (LOO) XAI Attribution
        </h3>
        <span className="text-[10px] bg-[#cfdaf5] text-[#3b82f6] dark:text-sky-400 px-2.5 py-0.5 rounded-full uppercase">
          Normalized Fractions
        </span>
      </div>
      <p className="text-[11px] text-[#797776]">
        Mathematical score drop attribution across the 4 QC evidence layers
      </p>

      <div className="h-40 w-full pt-2">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} layout="vertical" margin={{ top: 0, right: 30, left: 20, bottom: 0 }}>
            <XAxis type="number" domain={[0, 100]} unit="%" stroke={axisTextColor} fontSize={10} />
            <YAxis dataKey="name" type="category" stroke={axisTextColor} fontSize={11} width={75} />
            <Tooltip
              formatter={(val: any) => [`${val}%`, 'Attribution Drop']}
              contentStyle={{
                backgroundColor: theme === 'dark' ? '#0f172a' : '#f6f3f1',
                borderColor: '#cecac8',
                borderRadius: '16px',
                fontSize: '11px',
                fontFamily: 'Space Mono',
              }}
            />
            <Bar dataKey="score" radius={[0, 8, 8, 0]}>
              {chartData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
