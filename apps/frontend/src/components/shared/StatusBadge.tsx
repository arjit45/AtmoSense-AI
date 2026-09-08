export default function StatusBadge({ state }: { state: string }) {
  const getStyles = () => {
    switch (state) {
      case 'VALID':
        return 'bg-[#a7fccd] text-[#065f46] border-[#34d399]';
      case 'SUSPECT':
        return 'bg-[#ecda98] text-[#92400e] border-[#facc15]';
      case 'FAULT':
        return 'bg-[#ff9473] text-[#9f1239] border-[#f87171]';
      case 'RECONSTRUCTED':
        return 'bg-[#cfdaf5] text-[#3b82f6] border-[#93c5fd]';
      case 'DO_NOT_HEAL':
        return 'bg-[#f37a0a]/20 text-[#c2410c] border-[#fb923c]';
      case 'AMBIGUOUS':
        return 'bg-[#e9d5ff] text-[#6b21a8] border-[#c084fc]';
      default:
        return 'bg-[#cecac8]/30 text-[#4e4d4d] border-[#cecac8]';
    }
  };

  return (
    <span className={`inline-flex items-center gap-1.5 px-3 py-0.5 text-[11px] font-mono uppercase tracking-wider rounded-full border ${getStyles()}`}>
      <span className="w-1.5 h-1.5 rounded-full bg-current opacity-80" />
      {state}
    </span>
  );
}
