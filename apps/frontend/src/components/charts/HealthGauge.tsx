interface HealthGaugeProps {
  score?: number;
  label?: string;
}

export default function HealthGauge({ score = 98.5, label = 'Fleet Health Score' }: HealthGaugeProps) {
  const normalizedScore = Math.min(100, Math.max(0, score));
  const circumference = 251.2; // 2 * pi * r (r=40)
  const strokeDashoffset = circumference - (normalizedScore / 100) * circumference;

  let color = '#10b981'; // Emerald
  if (normalizedScore < 80) color = '#f59e0b'; // Amber
  if (normalizedScore < 50) color = '#f43f5e'; // Coral

  return (
    <div className="p-4 monad-card bg-white flex flex-col items-center justify-center font-mono">
      <div className="relative w-32 h-32 flex items-center justify-center">
        <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
          <circle
            cx="50"
            cy="50"
            r="40"
            stroke="#cecac8"
            strokeWidth="8"
            fill="transparent"
            className="opacity-30"
          />
          <circle
            cx="50"
            cy="50"
            r="40"
            stroke={color}
            strokeWidth="8"
            fill="transparent"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            className="transition-all duration-700 ease-out"
          />
        </svg>
        <div className="absolute flex flex-col items-center justify-center text-center">
          <span className="text-2xl font-bold text-[#4b5563]">{normalizedScore.toFixed(1)}</span>
          <span className="text-[9px] uppercase tracking-wider text-[#797776]">/ 100</span>
        </div>
      </div>
      <span className="text-xs font-medium text-[#4e4d4d] dark:text-slate-300 mt-2 uppercase tracking-wide">
        {label}
      </span>
    </div>
  );
}
