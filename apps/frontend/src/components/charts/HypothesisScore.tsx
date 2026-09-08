interface HypothesisScoreProps {
  weatherScore?: number;
  faultScore?: number;
  confidence?: number;
  rootCause?: string;
}

export default function HypothesisScore({
  weatherScore = 0.95,
  faultScore = 0.05,
  confidence = 0.90,
  rootCause = 'PRESERVED_WEATHER',
}: HypothesisScoreProps) {
  const wPct = Math.round(weatherScore * 100);
  const fPct = Math.round(faultScore * 100);
  const cPct = Math.round(confidence * 100);

  return (
    <div className="p-4 monad-card bg-white space-y-3 font-mono text-xs">
      <div className="flex items-center justify-between">
        <h4 className="font-serif font-normal text-sm text-[#4b5563]">
          Weather vs Fault Hypothesis Engine
        </h4>
        <span className="text-[10px] bg-[#cfdaf5] text-[#3b82f6] dark:text-sky-400 px-2 py-0.5 rounded-full uppercase">
          Confidence {cPct}%
        </span>
      </div>

      <div className="space-y-2">
        {/* Weather Score Bar */}
        <div>
          <div className="flex justify-between text-[11px] mb-1">
            <span className="text-[#065f46] font-semibold">Weather Preservation Score</span>
            <span className="font-bold text-[#065f46]">{wPct}%</span>
          </div>
          <div className="h-2 bg-[#cecac8]/40 rounded-full overflow-hidden">
            <div className="h-full bg-[#10b981] rounded-full transition-all duration-300" style={{ width: `${wPct}%` }} />
          </div>
        </div>

        {/* Fault Score Bar */}
        <div>
          <div className="flex justify-between text-[11px] mb-1">
            <span className="text-[#9f1239] font-semibold">Sensor Fault Score</span>
            <span className="font-bold text-[#9f1239]">{fPct}%</span>
          </div>
          <div className="h-2 bg-[#cecac8]/40 rounded-full overflow-hidden">
            <div className="h-full bg-[#f43f5e] rounded-full transition-all duration-300" style={{ width: `${fPct}%` }} />
          </div>
        </div>
      </div>

      <div className="pt-1 flex items-center justify-between text-[10px] text-[#797776]">
        <span>Diagnosed Root Cause:</span>
        <span className="font-bold text-[#4b5563] uppercase">{rootCause}</span>
      </div>
    </div>
  );
}
