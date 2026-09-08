export default function ConfidenceBar({ value }: { value: number }) {
  const percentage = Math.min(100, Math.max(0, Math.round(value * 100)));

  // Color by confidence range: green (high), blue (medium), orange (low)
  const barColor =
    percentage >= 90 ? '#10b981' :  // green
    percentage >= 70 ? '#3b82f6' :  // blue
    percentage >= 50 ? '#f59e0b' :  // amber
    '#ef4444';                       // red

  return (
    <div className="flex items-center gap-2 font-mono text-xs">
      <div className="flex-1 h-2 bg-[#cecac8]/40 rounded-full overflow-hidden border border-[#cecac8]">
        <div
          className="h-full transition-all duration-300 rounded-full"
          style={{ width: `${percentage}%`, backgroundColor: barColor }}
        />
      </div>
      <span className="text-[11px] text-[#4e4d4d] w-10 text-right font-medium">
        {percentage}%
      </span>
    </div>
  );
}
