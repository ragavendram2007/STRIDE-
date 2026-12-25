import React from 'react';
import { AlertTriangle, Inbox, RefreshCw } from 'lucide-react';

export function LoadingSkeleton({ rows = 3, className = '' }) {
  return (
    <div className={`space-y-3 animate-pulse ${className}`}>
      {Array.from({ length: rows }).map((_, idx) => (
        <div key={idx} className="h-14 rounded-xl border border-stride-border bg-stride-card/70" />
      ))}
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-red-500/30 bg-red-500/5 p-8 text-center">
      <div className="rounded-full bg-red-500/15 p-3 text-red-400">
        <AlertTriangle className="h-6 w-6" />
      </div>
      <h3 className="mt-3 text-sm font-semibold text-red-200">Backend Connection / Data Error</h3>
      <p className="mt-1 max-w-md text-xs text-slate-300">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 inline-flex items-center gap-2 rounded-lg border border-red-500/40 bg-red-500/15 px-3.5 py-1.5 text-xs font-medium text-red-200 transition hover:bg-red-500/25"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Retry Request
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title = 'No data available', description }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-stride-border bg-stride-card/50 p-8 text-center">
      <div className="rounded-full bg-slate-800 p-3 text-slate-400">
        <Inbox className="h-6 w-6" />
      </div>
      <h3 className="mt-3 text-sm font-semibold text-slate-200">{title}</h3>
      {description && <p className="mt-1 max-w-md text-xs text-slate-400">{description}</p>}
    </div>
  );
}
