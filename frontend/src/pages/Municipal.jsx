import React, { useEffect, useMemo, useState } from 'react';
import { ArrowUpDown, ClipboardCheck, Filter, TrendingUp, Wrench } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import RiskBadge from '../components/RiskBadge';
import RiskTrendChart from '../components/RiskTrendChart';
import SensorStatusBadge from '../components/SensorStatusBadge';
import { EmptyState, ErrorState, LoadingSkeleton } from '../components/StateFeedback';
import { useApiQuery } from '../hooks/useApi';
import { extractApiError, strideApi } from '../services/api';
import { formatConfidence } from '../utils/formatters';

export default function Municipal({ refreshTrigger = 0 }) {
  const {
    data: priorityData,
    loading,
    error,
    refetch,
  } = useApiQuery(() => strideApi.getRepairPriority(), [refreshTrigger]);

  const [filterLevel, setFilterLevel] = useState('ALL');
  const [sortBy, setSortBy] = useState('rank');
  const [selectedRoadId, setSelectedRoadId] = useState(null);

  const [roadDetail, setRoadDetail] = useState(null);
  const [roadHistory, setRoadHistory] = useState([]);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState(null);

  useEffect(() => {
    if (priorityData?.priorities?.length && !selectedRoadId) {
      setSelectedRoadId(priorityData.priorities[0].road_id);
    }
  }, [priorityData, selectedRoadId]);

  useEffect(() => {
    if (!selectedRoadId) return;
    let cancelled = false;
    setDetailLoading(true);
    setDetailError(null);
    Promise.all([
      strideApi.getRoadAnalysis(selectedRoadId),
      strideApi.getSensorHistory(selectedRoadId, 30),
    ])
      .then(([analysis, history]) => {
        if (cancelled) return;
        setRoadDetail(analysis);
        setRoadHistory(history);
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

  const filteredRows = useMemo(() => {
    const list = priorityData?.priorities || [];
    const filtered =
      filterLevel === 'ALL' ? list : list.filter((item) => item.priority_level === filterLevel);
    return [...filtered].sort((a, b) => {
      if (sortBy === 'priority_score') return b.priority_score - a.priority_score;
      if (sortBy === 'hazard_score') return b.hazard_score - a.hazard_score;
      if (sortBy === 'confidence') return a.sensor_confidence - b.sensor_confidence;
      return a.rank - b.rank;
    });
  }, [priorityData, filterLevel, sortBy]);

  if (loading && !priorityData) {
    return (
      <div>
        <PageHeader title="Municipal Intelligence" subtitle="Repair prioritisation & erosion monitoring" />
        <LoadingSkeleton rows={5} />
      </div>
    );
  }

  if (error && !priorityData) {
    return (
      <div>
        <PageHeader title="Municipal Intelligence" subtitle="Repair prioritisation & erosion monitoring" />
        <ErrorState message={error} onRetry={refetch} />
      </div>
    );
  }

  if (!priorityData || priorityData.priorities.length === 0) {
    return (
      <div>
        <PageHeader title="Municipal Intelligence" subtitle="Repair prioritisation & erosion monitoring" />
        <EmptyState title="No repair priority records available" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Municipal Intelligence"
        subtitle="Inspection & repair prioritisation, sensor reliability audits, and progressive erosion monitoring"
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1.5 rounded-lg border border-stride-border bg-stride-card px-2.5 py-1.5 text-xs">
              <Filter className="h-3.5 w-3.5 text-slate-400" />
              <select
                value={filterLevel}
                onChange={(e) => setFilterLevel(e.target.value)}
                className="bg-transparent text-slate-200 focus:outline-none"
              >
                <option value="ALL" className="bg-stride-surface">All Priorities</option>
                <option value="CRITICAL" className="bg-stride-surface">CRITICAL</option>
                <option value="HIGH" className="bg-stride-surface">HIGH</option>
                <option value="MEDIUM" className="bg-stride-surface">MEDIUM</option>
                <option value="LOW" className="bg-stride-surface">LOW</option>
              </select>
            </div>
            <div className="flex items-center gap-1.5 rounded-lg border border-stride-border bg-stride-card px-2.5 py-1.5 text-xs">
              <ArrowUpDown className="h-3.5 w-3.5 text-slate-400" />
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="bg-transparent text-slate-200 focus:outline-none"
              >
                <option value="rank" className="bg-stride-surface">Sort by Rank</option>
                <option value="priority_score" className="bg-stride-surface">Priority Score</option>
                <option value="hazard_score" className="bg-stride-surface">Hazard Score</option>
                <option value="confidence" className="bg-stride-surface">Lowest Confidence</option>
              </select>
            </div>
          </div>
        }
      />

      {/* Repair Priority Table */}
      <div className="overflow-hidden rounded-xl border border-stride-border bg-stride-card">
        <div className="flex items-center justify-between border-b border-stride-border px-4 py-3">
          <div className="flex items-center gap-2">
            <Wrench className="h-4 w-4 text-stride-gold" />
            <h3 className="text-sm font-semibold text-slate-100">Repair Priority Ranking</h3>
          </div>
          <span className="text-xs text-slate-400">
            Missing sensor readings never reduce priority
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-stride-gold/30 bg-stride-gold/15 text-stride-gold-light">
              <tr>
                <th className="px-4 py-3 font-medium">Rank</th>
                <th className="px-4 py-3 font-medium">Road</th>
                <th className="px-4 py-3 font-medium">Priority</th>
                <th className="px-4 py-3 font-medium">Risk / Trust</th>
                <th className="px-4 py-3 font-medium">Main Reason</th>
                <th className="px-4 py-3 font-medium">Suggested Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stride-border">
              {filteredRows.map((row) => (
                <tr
                  key={row.road_id}
                  onClick={() => setSelectedRoadId(row.road_id)}
                  className={`cursor-pointer transition hover:bg-stride-navy/60 ${
                    selectedRoadId === row.road_id ? 'bg-stride-gold/15' : ''
                  }`}
                >
                  <td className="px-4 py-3 font-semibold text-slate-200">#{row.rank}</td>
                  <td className="px-4 py-3">
                    <div className="font-semibold text-slate-100">{row.road_id}</div>
                    <div className="text-[11px] text-slate-400">{row.road_name}</div>
                  </td>
                  <td className="px-4 py-3">
                    <RiskBadge level={row.priority_level} />
                  </td>
                  <td className="px-4 py-3 text-slate-300">
                    <div>Hazard: {row.hazard_score} ({row.hazard_level})</div>
                    <div className="text-[11px] text-slate-400">
                      Trust: {formatConfidence(row.sensor_confidence)}
                    </div>
                  </td>
                  <td className="max-w-xs px-4 py-3 text-slate-300">{row.main_reason}</td>
                  <td className="max-w-xs px-4 py-3 text-stride-gold-light">{row.suggested_action}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Selected Road Deterioration & Reliability */}
      {selectedRoadId && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="rounded-xl border border-stride-border bg-stride-card p-4 lg:col-span-2">
            <div className="mb-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-stride-gold" />
                <h3 className="text-sm font-semibold text-slate-100">
                  Measured Observations — {selectedRoadId}
                </h3>
              </div>
              <span className="text-[11px] text-slate-400">
                Actual SQLite measurements only
              </span>
            </div>

            {detailLoading ? <LoadingSkeleton rows={2} /> : <RiskTrendChart readings={roadHistory} />}

            {roadDetail?.forecast && (
              <div className="mt-4 rounded-lg border border-stride-border bg-stride-bg/80 p-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-stride-gold-light">
                    Simulated Forecast Estimate (Separate from Observations)
                  </span>
                  <span className="rounded-md border border-slate-700 bg-slate-800 px-2 py-0.5 text-xs font-medium text-slate-200">
                    {roadDetail.forecast.status}
                  </span>
                </div>

                {roadDetail.forecast.status === 'INSUFFICIENT HISTORICAL DATA' ? (
                  <p className="mt-2 text-xs text-slate-400">
                    INSUFFICIENT HISTORICAL DATA ({roadDetail.forecast.data_points_available} points
                    available). More readings are required before estimating deterioration trends.
                  </p>
                ) : (
                  <div className="mt-3 grid grid-cols-1 gap-2.5 text-xs sm:grid-cols-3">
                    <div className="rounded-md border border-stride-border/70 bg-stride-card/60 p-2.5">
                      <div className="text-[11px] text-slate-400">Water Trend</div>
                      <div className="mt-0.5 font-medium text-slate-200">
                        {roadDetail.forecast.observed_water_trend || 'N/A'}
                      </div>
                    </div>
                    <div className="rounded-md border border-stride-border/70 bg-stride-card/60 p-2.5">
                      <div className="text-[11px] text-slate-400">Probe Trend</div>
                      <div className="mt-0.5 font-medium text-slate-200">
                        {roadDetail.forecast.observed_probe_trend || 'N/A'}
                      </div>
                    </div>
                    <div className="rounded-md border border-stride-border/70 bg-stride-card/60 p-2.5">
                      <div className="text-[11px] text-slate-400">Simulated Next Hazard</div>
                      <div className="mt-0.5 font-semibold text-stride-gold-light">
                        {roadDetail.forecast.simulated_next_hazard_estimate ?? 'N/A'}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-stride-border bg-stride-card p-4">
            <div className="mb-3 flex items-center gap-2">
              <ClipboardCheck className="h-4 w-4 text-stride-gold" />
              <h3 className="text-sm font-semibold text-slate-100">
                Sensor Reliability & Inspection
              </h3>
            </div>

            {detailError && <ErrorState message={detailError} />}
            {roadDetail && !detailLoading && (
              <div className="space-y-3 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Sensor Status</span>
                  <SensorStatusBadge status={roadDetail.sensor_trust.status} />
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-400">Confidence Score</span>
                  <span className="font-semibold text-slate-100">
                    {formatConfidence(roadDetail.sensor_trust.confidence)}
                  </span>
                </div>
                <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3 text-slate-300">
                  {roadDetail.sensor_trust.fault_explanation}
                </div>
                {roadDetail.missing_or_suspicious?.length > 0 && (
                  <div>
                    <div className="mb-1 font-medium text-amber-300">
                      Missing / Suspicious Readings
                    </div>
                    <ul className="list-disc space-y-1 pl-4 text-slate-300">
                      {roadDetail.missing_or_suspicious.map((m, idx) => (
                        <li key={idx}>{m}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
