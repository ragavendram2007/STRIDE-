import React, { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  Cpu,
  HelpCircle,
  Map as MapIcon,
  ShieldCheck,
  X,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import PageHeader from '../components/PageHeader';
import RecentAlerts from '../components/RecentAlerts';
import RiskBadge from '../components/RiskBadge';
import RoadNetworkGraph from '../components/RoadNetworkGraph';
import SensorStatusBadge from '../components/SensorStatusBadge';
import StatCard from '../components/StatCard';
import { EmptyState, ErrorState, LoadingSkeleton } from '../components/StateFeedback';
import { useApiQuery } from '../hooks/useApi';
import { extractApiError, strideApi } from '../services/api';
import { formatConfidence, formatTimestamp, HAZARD_COLORS } from '../utils/formatters';

export default function Dashboard({ refreshTrigger = 0, onAlertCountChange }) {
  const {
    data: bundle,
    loading,
    error,
    lastUpdated,
    refetch,
  } = useApiQuery(
    async () => {
      const [summary, roads, latestSensors] = await Promise.all([
        strideApi.getDashboardSummary(),
        strideApi.getRoads(),
        strideApi.getLatestSensors(),
      ]);
      return { summary, roads, latestSensors };
    },
    [refreshTrigger],
    { pollIntervalMs: 30000 }
  );

  const [selectedRoadId, setSelectedRoadId] = useState(null);
  const [selectedAnalysis, setSelectedAnalysis] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState(null);

  const openRoadDetails = async (roadOrId) => {
    const roadId = typeof roadOrId === 'string' ? roadOrId : roadOrId?.road_id;
    if (!roadId) return;
    setSelectedRoadId(roadId);
    setDetailLoading(true);
    setDetailError(null);
    try {
      const analysis = await strideApi.getRoadAnalysis(roadId);
      setSelectedAnalysis(analysis);
    } catch (err) {
      setDetailError(extractApiError(err));
      setSelectedAnalysis(null);
    } finally {
      setDetailLoading(false);
    }
  };

  const derived = useMemo(() => {
    if (!bundle) return null;
    const { summary, roads, latestSensors } = bundle;
    const counts = summary.counts_by_hazard_level || {};

    let activeCount = 0;
    let faultyCount = 0;
    let offlineCount = 0;
    let lowBatteryCount = 0;

    const latestMap = new Map(latestSensors.map((s) => [s.road_id, s]));

    roads.forEach((road) => {
      const trustStatus = road.sensor_trust?.status;
      const sensor = latestMap.get(road.road_id);
      if (!sensor || trustStatus === 'OFFLINE') {
        offlineCount += 1;
      } else if (trustStatus === 'FAULTY' || sensor.sensor_status === 'FAULT') {
        faultyCount += 1;
      } else {
        activeCount += 1;
      }
      if (sensor?.battery_percent !== null && sensor?.battery_percent !== undefined && sensor.battery_percent < 20) {
        lowBatteryCount += 1;
      }
    });

    const chartData = ['SAFE', 'WARNING', 'DANGER', 'UNKNOWN'].map((lvl) => ({
      level: lvl,
      count: counts[lvl] || 0,
      color: HAZARD_COLORS[lvl].hex,
    }));

    const priorityMap = new Map(
      (summary.top_priority_repairs || []).map((p) => [p.road_id, p.main_reason])
    );

    const alerts = roads
      .filter((r) => r.hazard?.level !== 'SAFE')
      .map((r) => {
        const sensor = latestMap.get(r.road_id);
        return {
          road_id: r.road_id,
          road_name: r.name,
          severity: r.hazard?.level || 'UNKNOWN',
          timestamp: sensor?.timestamp || null,
          reason:
            priorityMap.get(r.road_id) ||
            (r.hazard?.level === 'UNKNOWN'
              ? 'Monitoring unavailable or sensor confidence too low to confirm SAFE.'
              : `Hazard score ${r.hazard?.score} (${r.hazard?.level}).`),
        };
      });

    const highestRiskRoads = [...roads]
      .sort((a, b) => (b.hazard?.score || 0) - (a.hazard?.score || 0))
      .slice(0, 6);

    return {
      counts,
      activeCount,
      faultyCount,
      offlineCount,
      lowBatteryCount,
      chartData,
      alerts,
      highestRiskRoads,
    };
  }, [bundle]);

  useEffect(() => {
    if (onAlertCountChange && derived) {
      onAlertCountChange(derived.alerts.length);
    }
  }, [derived, onAlertCountChange]);

  if (loading && !bundle) {
    return (
      <div>
        <PageHeader
          title="Command Center"
          subtitle="Live road integrity, sensor trust, and hazard overview"
        />
        <LoadingSkeleton rows={5} />
      </div>
    );
  }

  if (error && !bundle) {
    return (
      <div>
        <PageHeader
          title="Command Center"
          subtitle="Live road integrity, sensor trust, and hazard overview"
        />
        <ErrorState message={error} onRetry={refetch} />
      </div>
    );
  }

  if (!bundle || bundle.roads.length === 0) {
    return (
      <div>
        <PageHeader title="Command Center" subtitle="Road integrity overview" />
        <EmptyState
          title="No monitored road segments found"
          description="Verify that the backend has seeded the simulated road network."
        />
      </div>
    );
  }

  const { summary, roads } = bundle;

  return (
    <div className="space-y-6">
      <PageHeader
        title="STRIDE Command Center"
        subtitle="Sensor-trust-aware road integrity & subsurface hazard intelligence (auto-refresh every 30s)"
        actions={
          lastUpdated && (
            <span className="rounded-lg border border-stride-border bg-stride-card px-3 py-1.5 text-xs text-slate-400">
              Last synced: {lastUpdated.toLocaleTimeString()}
            </span>
          )
        }
      />

      {error && <ErrorState message={error} onRetry={refetch} />}

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <StatCard
          title="Monitored Roads"
          value={summary.total_roads}
          subtitle="Simulated segments"
          icon={MapIcon}
          accent="cyan"
          featured
        />
        <StatCard
          title="Safe"
          value={derived.counts.SAFE || 0}
          subtitle="Verified nominal"
          icon={ShieldCheck}
          accent="safe"
        />
        <StatCard
          title="Warning"
          value={derived.counts.WARNING || 0}
          subtitle="Elevated caution"
          icon={AlertTriangle}
          accent="warning"
        />
        <StatCard
          title="Dangerous"
          value={derived.counts.DANGER || 0}
          subtitle="High hazard"
          icon={AlertOctagon}
          accent="danger"
        />
        <StatCard
          title="Unknown"
          value={derived.counts.UNKNOWN || 0}
          subtitle="Unmonitored / low trust"
          icon={HelpCircle}
          accent="unknown"
        />
        <StatCard
          title="Active Sensors"
          value={derived.activeCount}
          subtitle={`Avg trust ${formatConfidence(summary.average_sensor_confidence)}`}
          icon={Cpu}
          accent="blue"
          featured
        />
      </div>

      {/* Main Grid: Network Graph + Hazard Distribution */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <RoadNetworkGraph
            roads={roads}
            selectedRoadId={selectedRoadId}
            onSelectRoad={openRoadDetails}
          />
        </div>

        <div className="rounded-xl border border-stride-gold/40 bg-stride-gold/10 p-4">
          <h3 className="text-sm font-semibold text-slate-100">Hazard Distribution</h3>
          <p className="mb-3 text-xs text-slate-400">
            Segment count by sensor-trust-aware classification
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={derived.chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#453126" />
                <XAxis dataKey="level" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1c120e',
                    borderColor: '#453126',
                    borderRadius: '8px',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="count" radius={[6, 6, 0, 0]} isAnimationActive={false}>
                  {derived.chartData.map((entry) => (
                    <Cell key={entry.level} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Secondary Grid: Alerts, Sensor Health, Highest-Risk Roads */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <RecentAlerts alerts={derived.alerts} onSelectRoad={openRoadDetails} />

        <div className="flex flex-col justify-between rounded-xl border border-stride-border bg-stride-card p-4">
          <div>
            <div className="mb-3 flex items-center gap-2">
              <Activity className="h-4 w-4 text-stride-gold" />
              <h3 className="text-sm font-semibold text-slate-100">Sensor Health Overview</h3>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3">
                <div className="text-xs text-slate-400">Active / Partial</div>
                <div className="mt-1 text-xl font-semibold text-emerald-400">
                  {derived.activeCount}
                </div>
              </div>
              <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3">
                <div className="text-xs text-slate-400">Faulty Nodes</div>
                <div className="mt-1 text-xl font-semibold text-red-400">
                  {derived.faultyCount}
                </div>
              </div>
              <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3">
                <div className="text-xs text-slate-400">Offline / Unseen</div>
                <div className="mt-1 text-xl font-semibold text-slate-300">
                  {derived.offlineCount}
                </div>
              </div>
              <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3">
                <div className="text-xs text-slate-400">Low Battery (&lt;20%)</div>
                <div className="mt-1 text-xl font-semibold text-amber-400">
                  {derived.lowBatteryCount}
                </div>
              </div>
            </div>
          </div>

          <div className="mt-4 rounded-lg border border-stride-border bg-stride-bg/50 p-3">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-400">Average Network Confidence</span>
              <span className="font-semibold text-stride-gold-light">
                {formatConfidence(summary.average_sensor_confidence)}
              </span>
            </div>
            <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-stride-bg">
              <div
                className="h-full rounded-full bg-stride-gold transition-all"
                style={{ width: `${Math.round((summary.average_sensor_confidence || 0) * 100)}%` }}
              />
            </div>
            <p className="mt-2 text-[11px] text-slate-400">
              Roads with offline or faulty sensors are never silently marked SAFE.
            </p>
          </div>
        </div>

        <div className="rounded-xl border border-stride-gold/40 bg-stride-gold/10 p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-100">Highest-Risk Roads</h3>
          <div className="space-y-2">
            {derived.highestRiskRoads.map((road) => (
              <button
                key={road.road_id}
                type="button"
                onClick={() => openRoadDetails(road)}
                className="flex w-full items-center justify-between rounded-lg border border-stride-border bg-stride-bg/70 px-3 py-2.5 text-left transition hover:border-stride-gold/50"
              >
                <div>
                  <div className="text-xs font-semibold text-slate-100">
                    {road.road_id} · {road.name}
                  </div>
                  <div className="mt-0.5 text-[11px] text-slate-400">
                    {road.start_node} → {road.end_node} · Trust{' '}
                    {formatConfidence(road.sensor_trust?.confidence)}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold text-slate-200">
                    {road.hazard?.score ?? '—'}
                  </span>
                  <RiskBadge level={road.hazard?.level} />
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Inline Selected Road Analysis Panel */}
      {selectedRoadId && (
        <div className="rounded-xl border border-stride-gold/50 bg-stride-card p-5">
          <div className="mb-4 flex items-center justify-between border-b border-stride-border pb-3">
            <div>
              <h3 className="text-base font-semibold text-slate-100">
                Road Segment Analysis: {selectedRoadId}
                {selectedAnalysis?.road_name ? ` — ${selectedAnalysis.road_name}` : ''}
              </h3>
              <p className="text-xs text-slate-400">
                {selectedAnalysis?.timestamp
                  ? `Latest reading: ${formatTimestamp(selectedAnalysis.timestamp)}`
                  : 'No telemetry timestamp available'}
              </p>
            </div>
            <button
              type="button"
              onClick={() => setSelectedRoadId(null)}
              className="rounded-lg border border-stride-border p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
              aria-label="Close road details"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {detailLoading && <LoadingSkeleton rows={2} />}
          {detailError && <ErrorState message={detailError} />}

          {selectedAnalysis && !detailLoading && (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3.5">
                <div className="text-xs text-slate-400">Hazard & Sensor Trust</div>
                <div className="mt-2 flex items-center gap-2">
                  <RiskBadge level={selectedAnalysis.hazard.level} size="lg" />
                  <span className="text-lg font-bold text-slate-100">
                    {selectedAnalysis.hazard.score}/100
                  </span>
                </div>
                <div className="mt-2 flex items-center gap-2 text-xs text-slate-300">
                  <span>Trust: {formatConfidence(selectedAnalysis.sensor_trust.confidence)}</span>
                  <SensorStatusBadge status={selectedAnalysis.sensor_trust.status} />
                </div>
                <p className="mt-2 text-xs text-slate-400">
                  {selectedAnalysis.sensor_trust.fault_explanation}
                </p>
              </div>

              <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3.5">
                <div className="text-xs text-slate-400">Vehicle Risk & Speed Advisory</div>
                <div className="mt-2 space-y-1.5 text-xs">
                  {Object.entries(selectedAnalysis.vehicle_risk || {}).map(([veh, risk]) => {
                    const spd = selectedAnalysis.speed_advisory?.[`${veh}_kmph`];
                    return (
                      <div key={veh} className="flex items-center justify-between">
                        <span className="capitalize text-slate-300">{veh.replace('_', ' ')}</span>
                        <div className="flex items-center gap-2">
                          <span className="text-slate-400">
                            {spd !== null && spd !== undefined ? `${spd} km/h` : 'Unknown'}
                          </span>
                          <RiskBadge level={risk} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3.5">
                <div className="text-xs text-slate-400">Explanation & Forecast</div>
                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-300">
                  {(selectedAnalysis.explanation || []).map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
                <div className="mt-3 border-t border-stride-border pt-2 text-xs text-stride-gold-light">
                  Forecast: {selectedAnalysis.forecast?.status}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
