import React from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { formatTimestamp } from '../utils/formatters';

export default function RiskTrendChart({ readings = [] }) {
  if (!readings || readings.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-xl border border-stride-border bg-stride-bg/50 text-xs text-slate-400">
        No historical telemetry recorded for this segment yet.
      </div>
    );
  }

  const chartData = [...readings]
    .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
    .map((r) => ({
      time: formatTimestamp(r.timestamp),
      water_depth_cm: r.water_depth_cm,
      probe_depth_cm: r.probe_depth_cm,
      battery_percent: r.battery_percent,
    }));

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 10, right: 16, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e2f4d" />
          <XAxis dataKey="time" stroke="#94a3b8" tick={{ fontSize: 10 }} />
          <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
          <Tooltip
            contentStyle={{
              backgroundColor: '#1c120e',
              borderColor: '#453126',
              borderRadius: '8px',
              fontSize: '12px',
            }}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <Line
            type="monotone"
            dataKey="water_depth_cm"
            name="Water Depth (cm)"
            stroke="#bfa58a"
            strokeWidth={2}
            dot={{ r: 3 }}
            connectNulls={false}
            isAnimationActive={false}
          />
          <Line
            type="monotone"
            dataKey="probe_depth_cm"
            name="Probe Depth (cm)"
            stroke="#f59e0b"
            strokeWidth={2}
            dot={{ r: 3 }}
            connectNulls={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
