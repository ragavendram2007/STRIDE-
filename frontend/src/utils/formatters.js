/**
 * Formatting and styling helpers for STRIDE risk levels, sensor states, and timestamps.
 */

export function formatTimestamp(ts) {
  if (!ts) return 'Not available';
  const date = new Date(ts);
  if (Number.isNaN(date.getTime())) return 'Invalid timestamp';
  return date.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

export function formatConfidence(conf) {
  if (conf === null || conf === undefined) return 'Not available';
  return `${Math.round(Number(conf) * 100)}%`;
}

export function formatMeasurement(value, unit = 'cm') {
  if (value === null || value === undefined) return 'Not available';
  return `${Number(value).toFixed(1)} ${unit}`;
}

export const HAZARD_COLORS = {
  SAFE: {
    bg: 'bg-emerald-500/15',
    border: 'border-emerald-500/40',
    text: 'text-emerald-400',
    dot: 'bg-emerald-400',
    hex: '#10b981',
  },
  LOW: {
    bg: 'bg-emerald-500/15',
    border: 'border-emerald-500/40',
    text: 'text-emerald-400',
    dot: 'bg-emerald-400',
    hex: '#10b981',
  },
  WARNING: {
    bg: 'bg-amber-500/15',
    border: 'border-amber-500/40',
    text: 'text-amber-400',
    dot: 'bg-amber-400',
    hex: '#f59e0b',
  },
  MEDIUM: {
    bg: 'bg-amber-500/15',
    border: 'border-amber-500/40',
    text: 'text-amber-400',
    dot: 'bg-amber-400',
    hex: '#f59e0b',
  },
  DANGER: {
    bg: 'bg-red-500/15',
    border: 'border-red-500/40',
    text: 'text-red-400',
    dot: 'bg-red-400',
    hex: '#ef4444',
  },
  HIGH: {
    bg: 'bg-red-500/15',
    border: 'border-red-500/40',
    text: 'text-red-400',
    dot: 'bg-red-400',
    hex: '#ef4444',
  },
  CRITICAL: {
    bg: 'bg-red-600/20',
    border: 'border-red-500/60',
    text: 'text-red-300',
    dot: 'bg-red-500',
    hex: '#dc2626',
  },
  UNKNOWN: {
    bg: 'bg-slate-500/15',
    border: 'border-slate-500/40',
    text: 'text-slate-300',
    dot: 'bg-slate-400',
    hex: '#64748b',
  },
};

export const SENSOR_STATUS_COLORS = {
  ACTIVE: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/40',
  TRUSTED: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/40',
  PARTIAL: 'bg-amber-500/15 text-amber-400 border-amber-500/40',
  DEGRADED: 'bg-amber-500/15 text-amber-400 border-amber-500/40',
  STALE: 'bg-amber-500/15 text-amber-400 border-amber-500/40',
  UNRELIABLE: 'bg-orange-500/15 text-orange-400 border-orange-500/40',
  FAULT: 'bg-red-500/15 text-red-400 border-red-500/40',
  FAULTY: 'bg-red-500/15 text-red-400 border-red-500/40',
  OFFLINE: 'bg-slate-500/20 text-slate-300 border-slate-500/40',
  UNKNOWN: 'bg-slate-500/20 text-slate-300 border-slate-500/40',
};
