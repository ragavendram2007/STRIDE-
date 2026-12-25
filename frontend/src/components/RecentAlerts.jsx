import React from 'react';
import { Bell } from 'lucide-react';
import RiskBadge from './RiskBadge';
import { formatTimestamp } from '../utils/formatters';

export default function RecentAlerts({ alerts = [], onSelectRoad }) {
  return (
    <div className="rounded-xl border border-stride-border bg-stride-card p-4">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Bell className="h-4 w-4 text-stride-gold" />
          <h3 className="text-sm font-semibold text-slate-100">Recent Risk & Sensor Alerts</h3>
        </div>
        <span className="text-xs text-slate-400">{alerts.length} active</span>
      </div>

      {alerts.length === 0 ? (
        <p className="py-6 text-center text-xs text-slate-400">
          No active warnings, dangers, or sensor alerts reported.
        </p>
      ) : (
        <div className="max-h-72 space-y-2.5 overflow-y-auto pr-1">
          {alerts.map((alert) => (
            <button
              key={alert.road_id}
              type="button"
              onClick={() => onSelectRoad && onSelectRoad(alert.road_id)}
              className="w-full rounded-lg border border-stride-border bg-stride-bg/70 p-3 text-left transition hover:border-stride-gold/50"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-slate-100">
                  {alert.road_id} — {alert.road_name}
                </span>
                <RiskBadge level={alert.severity} />
              </div>
              <p className="mt-1.5 text-xs text-slate-300">{alert.reason}</p>
              <p className="mt-1 text-[11px] text-slate-500">
                {alert.timestamp ? formatTimestamp(alert.timestamp) : 'No telemetry timestamp'}
              </p>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
