import React from 'react';

interface KPICardProps {
  title: string;
  value: string;
  trend: string;
  trendUp: boolean;
  subtitle: string;
}

export function KPICard({ title, value, trend, trendUp, subtitle }: KPICardProps) {
  return (
    <div className="bg-[#0a0a0a] border border-[#262626] rounded-xl p-5 hover:border-zinc-700 transition-colors group relative overflow-hidden">
      <div className="absolute top-0 right-0 w-32 h-32 bg-blue-500/5 rounded-full blur-3xl -mr-10 -mt-10 group-hover:bg-blue-500/10 transition-colors"></div>
      <h3 className="text-zinc-400 text-sm font-medium mb-2 relative z-10">{title}</h3>
      <p className="text-3xl font-semibold tracking-tight text-white mb-1 relative z-10">{value}</p>
      <div className="flex items-center justify-between relative z-10 mt-3">
        <div className={`text-xs font-medium px-2 py-1 rounded-full ${trendUp ? 'bg-emerald-500/10 text-emerald-500' : 'bg-red-500/10 text-red-500'}`}>
          {trendUp ? '↑' : '↓'} {trend}
        </div>
        <span className="text-xs text-zinc-500">{subtitle}</span>
      </div>
    </div>
  );
}
