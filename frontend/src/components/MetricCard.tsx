import React from 'react';

interface MetricCardProps {
  label: string;
  value: number | string;
  icon: React.ReactNode;
  subtext?: string;
  trend?: string;
  color?: 'blue' | 'emerald' | 'amber' | 'purple' | 'red' | 'slate';
}

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  icon,
  subtext,
  color = 'blue',
}) => {
  const colorMap = {
    blue: 'border-blue-500/20 bg-blue-950/10 text-blue-400',
    emerald: 'border-emerald-500/20 bg-emerald-950/10 text-emerald-400',
    amber: 'border-amber-500/20 bg-amber-950/10 text-amber-400',
    purple: 'border-purple-500/20 bg-purple-950/10 text-purple-400',
    red: 'border-red-500/20 bg-red-950/10 text-red-400',
    slate: 'border-slate-700/40 bg-slate-900/40 text-slate-300',
  };

  return (
    <div className={`p-4 rounded-xl border backdrop-blur-md transition-all duration-200 hover:border-opacity-40 shadow-lg ${colorMap[color]}`}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">{label}</span>
        <div className="p-2 rounded-lg bg-slate-800/80 text-slate-200">{icon}</div>
      </div>
      <div className="mt-2 text-2xl font-bold text-white tracking-tight">{value}</div>
      {subtext && <p className="mt-1 text-xs text-slate-400">{subtext}</p>}
    </div>
  );
};
