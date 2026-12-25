import React, { useMemo, useState } from 'react';
import { AlertTriangle, CheckCircle2, Navigation, Route, ShieldAlert } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import RoadNetworkGraph from '../components/RoadNetworkGraph';
import { EmptyState, ErrorState, LoadingSkeleton } from '../components/StateFeedback';
import { useApiQuery } from '../hooks/useApi';
import { extractApiError, strideApi } from '../services/api';

const VEHICLE_OPTIONS = [
  { value: 'two_wheeler', label: 'Two-wheeler' },
  { value: 'car', label: 'Car' },
  { value: 'heavy_vehicle', label: 'Heavy vehicle' },
  { value: 'ambulance', label: 'Ambulance' },
];

export default function Routing({ refreshTrigger = 0 }) {
  const {
    data: roads,
    loading: roadsLoading,
    error: roadsError,
    refetch,
  } = useApiQuery(() => strideApi.getRoads(), [refreshTrigger]);

  const nodes = useMemo(() => {
    if (!roads) return [];
    const set = new Set();
    roads.forEach((r) => {
      set.add(r.start_node);
      set.add(r.end_node);
    });
    return [...set].sort();
  }, [roads]);

  const [startNode, setStartNode] = useState('N1');
  const [endNode, setEndNode] = useState('N7');
  const [vehicleType, setVehicleType] = useState('car');
  const [preferLowestRisk, setPreferLowestRisk] = useState(true);

  const [routeResult, setRouteResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState(null);

  const handleCalculate = async (e) => {
    e.preventDefault();
    if (startNode === endNode) {
      setRouteResult(null);
      setSubmitError('Start node and destination node must be different.');
      return;
    }
    setSubmitting(true);
    setSubmitError(null);
    try {
      const res = await strideApi.calculateRoute({
        start_node: startNode,
        end_node: endNode,
        vehicle_type: vehicleType,
        prefer_lowest_risk: preferLowestRisk,
      });
      setRouteResult(res);
    } catch (err) {
      setSubmitError(extractApiError(err));
      setRouteResult(null);
    } finally {
      setSubmitting(false);
    }
  };

  if (roadsLoading && !roads) {
    return (
      <div>
        <PageHeader title="Intelligent Routing" subtitle="Risk-aware NetworkX path planning" />
        <LoadingSkeleton rows={4} />
      </div>
    );
  }

  if (roadsError && !roads) {
    return (
      <div>
        <PageHeader title="Intelligent Routing" subtitle="Risk-aware NetworkX path planning" />
        <ErrorState message={roadsError} onRetry={refetch} />
      </div>
    );
  }

  if (!roads || roads.length === 0) {
    return (
      <div>
        <PageHeader title="Intelligent Routing" subtitle="Risk-aware NetworkX path planning" />
        <EmptyState title="No road network segments available" />
      </div>
    );
  }

  const highlightedRoads = routeResult?.selected_route?.road_ids || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Intelligent Routing"
        subtitle="Compare shortest-distance vs risk-aware NetworkX routes across simulated road segments"
      />

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        {/* Route Planner Form */}
        <form
          onSubmit={handleCalculate}
          className="space-y-4 rounded-xl border border-stride-border bg-stride-card p-5"
        >
          <div className="flex items-center gap-2 border-b border-stride-border pb-3">
            <Navigation className="h-4 w-4 text-stride-gold" />
            <h3 className="text-sm font-semibold text-slate-100">Route Parameters</h3>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="start-node" className="mb-1 block text-xs font-medium text-slate-300">
                Start Node
              </label>
              <select
                id="start-node"
                value={startNode}
                onChange={(e) => setStartNode(e.target.value)}
                className="w-full rounded-lg border border-stride-border bg-stride-bg px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
              >
                {nodes.map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="end-node" className="mb-1 block text-xs font-medium text-slate-300">
                Destination Node
              </label>
              <select
                id="end-node"
                value={endNode}
                onChange={(e) => setEndNode(e.target.value)}
                className="w-full rounded-lg border border-stride-border bg-stride-bg px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
              >
                {nodes.map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label htmlFor="vehicle-type" className="mb-1 block text-xs font-medium text-slate-300">
              Vehicle Type
            </label>
            <select
              id="vehicle-type"
              value={vehicleType}
              onChange={(e) => setVehicleType(e.target.value)}
              className="w-full rounded-lg border border-stride-border bg-stride-bg px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
            >
              {VEHICLE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">
              Routing Preference
            </label>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setPreferLowestRisk(true)}
                className={`rounded-lg border px-3 py-2 text-xs font-medium transition ${
                  preferLowestRisk
                    ? 'border-stride-gold/60 bg-stride-gold/15 text-stride-gold-light'
                    : 'border-stride-border bg-stride-bg text-slate-300 hover:border-slate-500'
                }`}
              >
                Lowest Risk
              </button>
              <button
                type="button"
                onClick={() => setPreferLowestRisk(false)}
                className={`rounded-lg border px-3 py-2 text-xs font-medium transition ${
                  !preferLowestRisk
                    ? 'border-stride-gold/60 bg-stride-gold/15 text-stride-gold-light'
                    : 'border-stride-border bg-stride-bg text-slate-300 hover:border-slate-500'
                }`}
              >
                Shortest Distance
              </button>
            </div>
          </div>

          {vehicleType === 'ambulance' && (
            <div className="rounded-lg border border-blue-500/30 bg-blue-500/10 p-3 text-xs text-blue-200">
              <strong>Ambulance Conservative Policy:</strong> Avoids DANGER, high-risk, and UNKNOWN
              road segments whenever a safe alternative exists.
            </div>
          )}

          {submitError && (
            <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-300">
              {submitError}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-stride-gold px-4 py-2.5 text-sm font-semibold text-stride-bg transition hover:bg-stride-gold-light disabled:opacity-60"
          >
            <Route className="h-4 w-4" />
            {submitting ? 'Calculating Route...' : 'Calculate Route'}
          </button>
        </form>

        {/* Schematic Graph */}
        <div className="xl:col-span-2">
          <RoadNetworkGraph roads={roads} highlightedRoadIds={highlightedRoads} />
        </div>
      </div>

      {/* Route Results */}
      {routeResult && (
        <div className="space-y-4">
          <div className="rounded-xl border border-stride-gold/50 bg-stride-card p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stride-border pb-3">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-stride-gold" />
                <h3 className="text-base font-semibold text-slate-100">
                  Selected Route ({routeResult.start_node} → {routeResult.end_node})
                </h3>
              </div>
              <span className="rounded-full border border-stride-gold/40 bg-stride-gold/15 px-3 py-0.5 text-xs font-medium text-stride-gold-light capitalize">
                {routeResult.vehicle_type.replace('_', ' ')}
              </span>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
              <div>
                <div className="text-xs text-slate-400">Path Nodes</div>
                <div className="mt-1 text-sm font-semibold text-slate-100">
                  {routeResult.selected_route.nodes.join(' → ')}
                </div>
              </div>
              <div>
                <div className="text-xs text-slate-400">Road Segments</div>
                <div className="mt-1 text-sm font-semibold text-stride-gold-light">
                  {routeResult.selected_route.road_ids.join(', ')}
                </div>
              </div>
              <div>
                <div className="text-xs text-slate-400">Distance / Est. Time</div>
                <div className="mt-1 text-sm font-semibold text-slate-100">
                  {routeResult.selected_route.total_distance_km} km ·{' '}
                  {routeResult.selected_route.estimated_travel_time_min} min
                </div>
              </div>
              <div>
                <div className="text-xs text-slate-400">Aggregate / Max Risk</div>
                <div className="mt-1 text-sm font-semibold text-slate-100">
                  {routeResult.selected_route.aggregate_risk} /{' '}
                  {routeResult.selected_route.max_segment_risk}
                </div>
              </div>
            </div>

            <p className="mt-4 rounded-lg border border-stride-border bg-stride-bg/70 p-3 text-xs text-slate-300">
              <strong>Selection Reason:</strong> {routeResult.selected_route.reason}
            </p>

            {routeResult.vehicle_type === 'ambulance' && (
              <div className="mt-3 flex items-center gap-2 text-xs text-blue-300">
                <ShieldAlert className="h-4 w-4 shrink-0" />
                <span>
                  {routeResult.selected_route.contains_unknown_roads
                    ? 'Warning: No fully monitored safe alternative existed; route includes UNKNOWN segments.'
                    : 'Conservative ambulance policy satisfied: route avoids all high-risk and UNKNOWN segments.'}
                </span>
              </div>
            )}
          </div>

          {/* Comparison Cards */}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {routeResult.shortest_distance_route && (
              <div className="rounded-xl border border-stride-border bg-stride-card p-4">
                <h4 className="text-sm font-semibold text-slate-100">Shortest-Distance Route</h4>
                <p className="mt-1 text-xs text-slate-400">
                  {routeResult.shortest_distance_route.nodes.join(' → ')} (
                  {routeResult.shortest_distance_route.road_ids.join(', ')})
                </p>
                <div className="mt-3 flex gap-4 text-xs text-slate-300">
                  <span>Distance: {routeResult.shortest_distance_route.total_distance_km} km</span>
                  <span>Agg Risk: {routeResult.shortest_distance_route.aggregate_risk}</span>
                </div>
              </div>
            )}

            {routeResult.lowest_risk_route && (
              <div className="rounded-xl border border-stride-border bg-stride-card p-4">
                <h4 className="text-sm font-semibold text-slate-100">Lowest-Risk Route</h4>
                <p className="mt-1 text-xs text-slate-400">
                  {routeResult.lowest_risk_route.nodes.join(' → ')} (
                  {routeResult.lowest_risk_route.road_ids.join(', ')})
                </p>
                <div className="mt-3 flex gap-4 text-xs text-slate-300">
                  <span>Distance: {routeResult.lowest_risk_route.total_distance_km} km</span>
                  <span>Agg Risk: {routeResult.lowest_risk_route.aggregate_risk}</span>
                </div>
              </div>
            )}
          </div>

          {(routeResult.blocked_roads_avoided.length > 0 ||
            routeResult.unknown_roads_present.length > 0) && (
            <div className="flex flex-wrap items-center gap-4 rounded-xl border border-amber-500/30 bg-amber-500/5 p-4 text-xs text-amber-200">
              <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" />
              {routeResult.blocked_roads_avoided.length > 0 && (
                <span>
                  <strong>Blocked roads avoided:</strong>{' '}
                  {routeResult.blocked_roads_avoided.join(', ')}
                </span>
              )}
              {routeResult.unknown_roads_present.length > 0 && (
                <span>
                  <strong>Unknown-status roads in network:</strong>{' '}
                  {routeResult.unknown_roads_present.join(', ')}
                </span>
              )}
            </div>
          )}

          <p className="text-[11px] text-slate-500">{routeResult.simulation_note}</p>
        </div>
      )}
    </div>
  );
}
