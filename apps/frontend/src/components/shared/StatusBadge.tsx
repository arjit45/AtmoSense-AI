import React from 'react';

export default function StatusBadge({ state }: { state: string }) {
  const getStyles = () => {
    switch (state) {
      case 'VALID':
        return 'bg-emerald-900/50 text-emerald-400 border-emerald-500/30';
      case 'SUSPECT':
        return 'bg-yellow-900/50 text-yellow-400 border-yellow-500/30';
      case 'FAULT':
        return 'bg-red-900/50 text-red-400 border-red-500/30';
      case 'RECONSTRUCTED':
        return 'bg-sky-900/50 text-sky-400 border-sky-500/30';
      case 'DO_NOT_HEAL':
        return 'bg-orange-900/50 text-orange-400 border-orange-500/30';
      default:
        return 'bg-slate-800 text-slate-400 border-slate-700';
    }
  };

  return (
    <span className={`px-2 py-0.5 text-xs font-semibold rounded border ${getStyles()}`}>
      {state}
    </span>
  );
}
