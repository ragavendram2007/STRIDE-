import React from 'react';
import { HAZARD_COLORS } from '../utils/formatters';

export default function RiskBadge({ level = 'UNKNOWN', size = 'sm' }) {
  const normalized = String(level || 'UNKNOWN').toUpperCase();
  const style = HAZARD_COLORS[normalized] || HAZARD_COLORS.UNKNOWN;
  const sizeClass = size === 'lg' ? 'px-3 py-1 text-sm' : 'px-2.5 py-0.5 text-xs';

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-semibold tracking-wide ${style.bg} ${style.border} ${style.text} ${sizeClass}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
      {normalized}
    </span>
  );
}
