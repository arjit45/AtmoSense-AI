import StatusBadge from '../shared/StatusBadge';
import ConfidenceBar from '../shared/ConfidenceBar';

interface HealingRowProps {
  row: {
    station_id: string;
    timestamp: string;
    channel: string;
    raw_value?: number | null;
    trusted_value?: number | null;
    delta?: number | null;
    method: string;
    confidence: number;
  };
}

export default function HealingRow({ row }: HealingRowProps) {
  return (
    <tr className="hover:bg-[#cfdaf5]/30 transition-colors font-mono text-xs">
      <td className="py-3.5 px-4 font-bold text-[#4b5563]">{row.station_id}</td>
      <td className="py-3.5 px-4 text-[#797776]">{new Date(row.timestamp).toLocaleTimeString()}</td>
      <td className="py-3.5 px-4 text-[#4e4d4d] dark:text-slate-300">{row.channel}</td>
      <td className="py-3.5 px-4 font-bold text-[#9f1239]">{row.raw_value}</td>
      <td className="py-3.5 px-4 font-bold text-[#3b82f6] dark:text-sky-400">{row.trusted_value}</td>
      <td className="py-3.5 px-4 font-semibold">{row.delta}</td>
      <td className="py-3.5 px-4"><StatusBadge state={row.method} /></td>
      <td className="py-3.5 px-4 w-36"><ConfidenceBar value={row.confidence} /></td>
    </tr>
  );
}
