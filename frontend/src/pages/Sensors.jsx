import React, { useEffect, useMemo, useState } from 'react';
import { Battery, Cpu, Info, Radio } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import RiskTrendChart from '../components/RiskTrendChart';
import SensorStatusBadge from '../components/SensorStatusBadge';
import { EmptyState, ErrorState, LoadingSkeleton } from '../components/StateFeedback';
import { useApiQuery } from '../hooks/useApi';
import { extractApiError, strideApi } from '../services/api';
import { formatConfidence, formatMeasurement, formatTimestamp } from '../utils/formatters';

export default function Sensors({ refreshTrigger = 0 }) {
  const {
    data: bundle,
    loading,
    error,
    refetch,
  } = useApiQuery(async () => {
    const [roads, latestSensors] = await Promise.all([
      strideApi.getRoads(),
      strideApi.getLatestSensors(),
    ]);
    return { roads, latestSensors };
  }, [refreshTrigger]);

  const [selectedRoadId, setSelectedRoadId] = useState('R001');
  const [riskDetail, setRiskDetail] = useState(null);
  const [history, setHistory] = useState([]);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState(null);

  useEffect(() => {
    if (!selectedRoadId) return;
    let cancelled = false;
    setDetailLoading(true);
    setDetailError(null);
    Promise.all([
      strideApi.getRoadRisk(selectedRoadId),
      strideApi.getSensorHistory(selectedRoadId, 50),
    ])
      .then(([risk, hist]) => {
        if (cancelled) return;
        setRiskDetail(risk);
        setHistory(hist);
      })
      .catch((err) => {
        if (!cancelled) setDetailError(extractApiError(err));
      })
      .finally(() => {
        if (!cancelled) setDetailLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedRoadId, refreshTrigger]);

  const latestMap = useMemo(() => {
    if (!bundle?.latestSensors) return new Map();
    return new Map(bundle.latestSensors.map((s) => [s.road_id, s]));
  }, [bundle]);

  if (loading && !bundle) {
    return (
      <div>
        <PageHeader title="Sensor Intelligence" subtitle="TerraProbe Sentinel Tile v1.0 telemetry" />
        <LoadingSkeleton rows={5} />
      </div>
    );
  }

  if (error && !bundle) {
    return (
      <div>
        <PageHeader title="Sensor Intelligence" subtitle="TerraProbe Sentinel Tile v1.0 telemetry" />
        <ErrorState message={error} onRetry={refetch} />
      </div>
    );
  }

  const roads = bundle?.roads || [];
  if (roads.length === 0) {
    return (
      <div>
        <PageHeader title="Sensor Intelligence" subtitle="TerraProbe Sentinel Tile v1.0 telemetry" />
        <EmptyState title="No sensor nodes registered" />
      </div>
    );
  }

  const currentSensor = latestMap.get(selectedRoadId);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Sensor Intelligence — TerraProbe Sentinel Tile v1.0"
        subtitle="Discrete hardware states, optional numerical telemetry, and sensor trust diagnostics"
      />

      {/* Semantics Banner */}
      <div className="flex items-start gap-2.5 rounded-xl border border-stride-gold/40 bg-stride-gold/10 p-3.5 text-xs text-stride-gold-light">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-stride-gold" />
        <span>
          <strong>TerraProbe Semantics:</strong> <code>OPEN</code> micro-switch is a valid
          operational state (not auto-fault); <code>DEEP_SLEEP</code> is a power mode (not proof of
          safety); unavailable numerical fields are shown as <em>Not available</em> rather than zero.
        </span>
      </div>

      {/* Sensor Tiles Overview Table */}
      <div className="overflow-hidden rounded-xl border border-stride-border bg-stride-card">
        <div className="flex items-center gap-2 border-b border-stride-border px-4 py-3">
          <Radio className="h-4 w-4 text-stride-gold" />
          <h3 className="text-sm font-semibold text-slate-100">All Road Sensor Nodes</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-stride-gold/30 bg-stride-gold/15 text-stride-gold-light">
              <tr>
                <th className="px-4 py-3 font-medium">Road ID</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Trench / Flood</th>
                <th className="px-4 py-3 font-medium">Plunger / Switch</th>
                <th className="px-4 py-3 font-medium">Flood Sensor</th>
                <th className="px-4 py-3 font-medium">Water / Probe</th>
                <th className="px-4 py-3 font-medium">Battery / Power</th>
                <th className="px-4 py-3 font-medium">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stride-border">
              {roads.map((road) => {
                const s = latestMap.get(road.road_id);
                const statusLabel = s ? road.sensor_trust?.status || s.sensor_status : 'OFFLINE';
                return (
                  <tr
                    key={road.road_id}
                    onClick={() => setSelectedRoadId(road.road_id)}
                    className={`cursor-pointer transition hover:bg-stride-navy/60 ${
                      selectedRoadId === road.road_id ? 'bg-stride-gold/15' : ''
                    }`}
                  >
                    <td className="px-4 py-3 font-semibold text-slate-100">{road.road_id}</td>
                    <td className="px-4 py-3">
                      <SensorStatusBadge status={statusLabel} />
                    </td>
                    <td className="px-4 py-3 text-slate-300">
                      {s
                        ? `Trench: ${s.trench_active === null ? 'N/A' : s.trench_active ? 'ON' : 'OFF'} · Rain: ${
                            s.rain_flood_active === null ? 'N/A' : s.rain_flood_active ? 'ON' : 'OFF'
                          }`
                        : 'Not available'}
                    </td>
                    <td className="px-4 py-3 text-slate-300">
                      {s
                        ? `${s.plunger_position || 'N/A'} / ${s.microswitch_state || 'N/A'}`
                        : 'Not available'}
                    </td>
                    <td className="px-4 py-3 text-slate-300">
                      {s?.flood_sensor_state || 'Not available'}
                    </td>
                    <td className="px-4 py-3 text-slate-300">
                      {s
                        ? `${formatMeasurement(s.water_depth_cm)} / ${formatMeasurement(s.probe_depth_cm)}`
                        : 'Not available'}
                    </td>
                    <td className="px-4 py-3 text-slate-300">
                      {s ? (
                        <span className="inline-flex items-center gap-1">
                          <Battery className="h-3.5 w-3.5 text-slate-400" />
                          {s.battery_percent !== null && s.battery_percent !== undefined
                            ? `${s.battery_percent}%`
                            : 'N/A'}{' '}
                          ({s.power_mode || 'N/A'})
                        </span>
                      ) : (
                        'Not available'
                      )}
                    </td>
                    <td className="px-4 py-3 text-slate-400">
                      {s ? formatTimestamp(s.timestamp) : 'Never seen'}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Selected Sensor Diagnostics + History */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-stride-border bg-stride-card p-4">
          <div className="mb-3 flex items-center gap-2">
            <Cpu className="h-4 w-4 text-stride-gold" />
            <h3 className="text-sm font-semibold text-slate-100">
              Trust Assessment — {selectedRoadId}
            </h3>
          </div>

          {detailLoading && <LoadingSkeleton rows={2} />}
          {detailError && <ErrorState message={detailError} />}

          {riskDetail && !detailLoading && (
            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Trust Status</span>
                <SensorStatusBadge status={riskDetail.sensor_trust.status} />
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Confidence</span>
                <span className="font-semibold text-slate-100">
                  {formatConfidence(riskDetail.sensor_trust.confidence)}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Reported Node Status</span>
                <span className="text-slate-200">
                  {currentSensor?.sensor_status || 'OFFLINE'}
                </span>
              </div>
              <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3 text-slate-300">
                {riskDetail.sensor_trust.fault_explanation}
              </div>
              {riskDetail.sensor_trust.missing_fields?.length > 0 && (
                <div>
                  <div className="mb-1 font-medium text-amber-300">Missing Fields</div>
                  <div className="flex flex-wrap gap-1.5">
                    {riskDetail.sensor_trust.missing_fields.map((f) => (
                      <span
                        key={f}
                        className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300"
                      >
                        {f}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-stride-border bg-stride-card p-4 lg:col-span-2">
          <h3 className="mb-3 text-sm font-semibold text-slate-100">
            Historical Telemetry — {selectedRoadId}
          </h3>
          <RiskTrendChart readings={history} />
        </div>
      </div>
    </div>
  );
}
