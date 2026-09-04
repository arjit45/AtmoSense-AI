import React from 'react';
import { QCEventOut } from '../../types/qcEvent';
import StatusBadge from '../shared/StatusBadge';

export default function AnomalyCard({ event }: { event: QCEventOut }) {
  return (
    <div className="p-4 bg-slate-800 rounded-lg border border-slate-700 space-y-2">
      <div className="flex justify-between items-center">
        <span className="font-semibold text-slate-200">{event.station_id}</span>
        <StatusBadge state={event.observation_state} />
      </div>
      <div className="text-xs text-slate-400">
        Timestamp: {new Date(event.timestamp).toLocaleString()}
      </div>
      {event.fault_class && (
        <div className="text-xs text-red-400 font-medium">Fault: {event.fault_class}</div>
      )}
    </div>
  );
}
