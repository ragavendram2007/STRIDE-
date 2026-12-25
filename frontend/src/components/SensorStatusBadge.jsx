import React from 'react';
import { SENSOR_STATUS_COLORS } from '../utils/formatters';

export default function SensorStatusBadge({ status = 'UNKNOWN' }) {
  const normalized = String(status || 'UNKNOWN').toUpperCase();
  const classes = SENSOR_STATUS_COLORS[normalized] || SENSOR_STATUS_COLORS.UNKNOWN;

  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium tracking-wide ${classes}`}
    >
      {normalized}
    </span>
  );
}
