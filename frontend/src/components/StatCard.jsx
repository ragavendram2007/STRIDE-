import React from 'react';

export default function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = 'cyan',
  featured = false,
}) {
  const accentMap = {
    cyan: 'text-stride-bg bg-stride-gold border-stride-gold',
    safe: 'text-emerald-400 bg-emerald-500/15 border-emerald-500/30',
    warning: 'text-amber-400 bg-amber-500/15 border-amber-500/30',
    danger: 'text-red-400 bg-red-500/15 border-red-500/30',
    unknown: 'text-stone-300 bg-stone-500/15 border-stone-500/30',
    blue: 'text-stride-bg bg-stride-gold border-stride-gold',
  };

  if (featured) {
    return (
      <div className="rounded-xl border border-stride-gold bg-stride-gold p-4 text-stride-bg shadow-sm transition-transform hover:-translate-y-0.5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-stride-bg/80">{title}</p>
            <p className="mt-2 text-2xl font-bold tracking-tight text-stride-bg">{value}</p>
            {subtitle && <p className="mt-1 text-xs font-medium text-stride-bg/80">{subtitle}</p>}
          </div>
          {Icon && (
            <div className="rounded-lg bg-stride-bg/15 p-2.5 text-stride-bg">
              <Icon className="h-5 w-5" />
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-stride-border bg-stride-card p-4 transition-colors hover:border-stride-gold/60">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-stone-400">{title}</p>
          <p className="mt-2 text-2xl font-semibold tracking-tight text-stone-100">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-stone-400">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={`rounded-lg border p-2.5 ${accentMap[accent] || accentMap.cyan}`}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}
