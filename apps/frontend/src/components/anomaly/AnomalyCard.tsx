import { QCEventOut } from '../../types/qcEvent';
import StatusBadge from '../shared/StatusBadge';

export default function AnomalyCard({ event }: { event: QCEventOut }) {
  return (
    <div className="p-4 monad-card space-y-2 font-mono text-xs">
      <div className="flex justify-between items-center">
        <span className="font-bold text-[#4b5563]">{event.station_id}</span>
        <StatusBadge state={event.observation_state} />
      </div>
      <div className="text-[11px] text-[#797776]">
        Timestamp: {new Date(event.timestamp).toLocaleString()}
      </div>
      {(event.root_cause || event.fault_class) && (
        <div className="text-[11px] text-[#9f1239] dark:text-rose-400 font-semibold">
          Fault Mode: {event.root_cause || event.fault_class}
        </div>
      )}
    </div>
  );
}
