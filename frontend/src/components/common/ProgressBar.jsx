import React from 'react';

export default function ProgressBar({
  progress = 0,
  showLabel = true,
  size = 'md',
  status = null,
  riskLevel = null
}) {
  const clamped = Math.min(100, Math.max(0, Math.round(progress)));

  let colorClass = 'bg-blue-600';
  if (clamped >= 100) {
    colorClass = 'bg-emerald-600';
  } else if (riskLevel === 'HIGH' || status === 'Delayed') {
    colorClass = 'bg-rose-500';
  } else if (riskLevel === 'MEDIUM') {
    colorClass = 'bg-amber-500';
  }

  const heightClasses = {
    sm: 'h-1.5',
    md: 'h-2.5',
    lg: 'h-3.5',
  };

  return (
    <div className="w-full">
      {showLabel && (
        <div className="flex justify-between items-center mb-1 text-xs font-medium text-slate-600">
          <span>Progress</span>
          <span className="font-bold text-slate-900">{clamped}%</span>
        </div>
      )}
      <div className={`w-full bg-slate-100 rounded-full overflow-hidden ${heightClasses[size] || heightClasses.md}`}>
        <div
          className={`h-full rounded-full transition-all duration-500 ease-out ${colorClass}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
