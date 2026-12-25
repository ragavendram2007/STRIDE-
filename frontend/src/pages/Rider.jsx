import React, { useEffect, useMemo, useRef, useState } from 'react';
import { AlertTriangle, Gauge, ShieldAlert, Volume2, VolumeX } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import RiskBadge from '../components/RiskBadge';
import { EmptyState, ErrorState, LoadingSkeleton } from '../components/StateFeedback';
import { useApiQuery } from '../hooks/useApi';
import { strideApi } from '../services/api';
import { formatConfidence, formatMeasurement } from '../utils/formatters';

const VEHICLE_OPTIONS = [
  { value: 'two_wheeler', label: 'Two-wheeler' },
  { value: 'car', label: 'Car' },
  { value: 'heavy_vehicle', label: 'Heavy vehicle' },
  { value: 'ambulance', label: 'Ambulance' },
];

// Structured for multi-language expansion
const VOICE_TEMPLATES = {
  en: {
    DANGER: (roadId, vehicle, speed) =>
      `Alert for ${vehicle} on road ${roadId}. Hazard level is DANGER. ${
        speed ? `Recommended advisory speed ${speed} kilometers per hour.` : 'Avoid road if possible.'
      }`,
    WARNING: (roadId, vehicle, speed) =>
      `Caution for ${vehicle} on road ${roadId}. Hazard level is WARNING. ${
        speed ? `Suggested speed ${speed} kilometers per hour.` : ''
      }`,
    UNKNOWN: (roadId) =>
      `Caution on road ${roadId}. Sensor monitoring is unavailable or unreliable. Proceed carefully.`,
  },
};

export default function Rider({ refreshTrigger = 0 }) {
  const {
    data: roadsBundle,
    loading: roadsLoading,
    error: roadsError,
    refetch: refetchRoads,
  } = useApiQuery(async () => {
    const [roads, latestSensors] = await Promise.all([
      strideApi.getRoads(),
      strideApi.getLatestSensors(),
    ]);
    return { roads, latestSensors };
  }, [refreshTrigger]);

  const [selectedRoadId, setSelectedRoadId] = useState('R001');
  const [vehicleType, setVehicleType] = useState('two_wheeler');
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const [language] = useState('en');
  const lastSpokenKeyRef = useRef('');

  const {
    data: analysis,
    loading: analysisLoading,
    error: analysisError,
    refetch: refetchAnalysis,
  } = useApiQuery(
    () => strideApi.getRoadAnalysis(selectedRoadId),
    [selectedRoadId, refreshTrigger],
    { pollIntervalMs: 30000 }
  );

  const latestSensor = useMemo(() => {
    if (!roadsBundle?.latestSensors) return null;
    return roadsBundle.latestSensors.find((s) => s.road_id === selectedRoadId) || null;
  }, [roadsBundle, selectedRoadId]);

  // Trigger Web Speech API alert ONLY when a meaningful hazard change occurs
  useEffect(() => {
    if (!voiceEnabled || !analysis || typeof window === 'undefined' || !('speechSynthesis' in window)) {
      return;
    }
    const level = analysis.hazard?.level;
    const speedInfo = analysis.speed_advisory_details?.[vehicleType];
    const speakKey = `${selectedRoadId}:${vehicleType}:${level}:${speedInfo?.recommended_speed_kmph ?? 'none'}`;

    if (speakKey === lastSpokenKeyRef.current) return;
    lastSpokenKeyRef.current = speakKey;

    if (level === 'SAFE') return;

    const templates = VOICE_TEMPLATES[language] || VOICE_TEMPLATES.en;
    const builder = templates[level];
    if (!builder) return;

    const message = builder(
      selectedRoadId,
      vehicleType.replace('_', ' '),
      speedInfo?.recommended_speed_kmph
    );
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(message);
    utterance.rate = 1.0;
    window.speechSynthesis.speak(utterance);
  }, [voiceEnabled, analysis, selectedRoadId, vehicleType, language]);

  if (roadsLoading && !roadsBundle) {
    return (
      <div>
        <PageHeader title="Rider Safety" subtitle="Driver-facing road hazard & speed advisory" />
        <LoadingSkeleton rows={4} />
      </div>
    );
  }

  if (roadsError && !roadsBundle) {
    return (
      <div>
        <PageHeader title="Rider Safety" subtitle="Driver-facing road hazard & speed advisory" />
        <ErrorState message={roadsError} onRetry={refetchRoads} />
      </div>
    );
  }

  const roads = roadsBundle?.roads || [];
  if (roads.length === 0) {
    return (
      <div>
        <PageHeader title="Rider Safety" subtitle="Driver-facing road hazard & speed advisory" />
        <EmptyState title="No road segments available" />
      </div>
    );
  }

  const vRisk = analysis?.vehicle_risk_details?.[vehicleType];
  const sAdvisory = analysis?.speed_advisory_details?.[vehicleType];
  const isUnknown = analysis?.hazard?.level === 'UNKNOWN' || sAdvisory?.category === 'UNKNOWN';

  return (
    <div className="space-y-6">
      <PageHeader
        title="Rider Safety Advisory"
        subtitle="Clear, vehicle-specific hazard & speed guidance for drivers and riders"
        actions={
          <button
            type="button"
            onClick={() => setVoiceEnabled((v) => !v)}
            className={`inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
              voiceEnabled
                ? 'border-stride-gold/60 bg-stride-gold/15 text-stride-gold-light'
                : 'border-stride-border bg-stride-card text-slate-300 hover:border-slate-500'
            }`}
          >
            {voiceEnabled ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
            Voice Alerts: {voiceEnabled ? 'ON' : 'OFF'}
          </button>
        }
      />

      {/* Selectors */}
      <div className="grid grid-cols-1 gap-4 rounded-xl border border-stride-border bg-stride-card p-4 sm:grid-cols-2">
        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-300">
            Select Road Segment
          </label>
          <select
            value={selectedRoadId}
            onChange={(e) => setSelectedRoadId(e.target.value)}
            className="w-full rounded-lg border border-stride-border bg-stride-bg px-3 py-2.5 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
          >
            {roads.map((r) => (
              <option key={r.road_id} value={r.road_id}>
                {r.road_id} — {r.name}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-300">
            Select Vehicle Type
          </label>
          <select
            value={vehicleType}
            onChange={(e) => setVehicleType(e.target.value)}
            className="w-full rounded-lg border border-stride-border bg-stride-bg px-3 py-2.5 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
          >
            {VEHICLE_OPTIONS.map((v) => (
              <option key={v.value} value={v.value}>
                {v.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {analysisLoading && !analysis && <LoadingSkeleton rows={3} />}
      {analysisError && <ErrorState message={analysisError} onRetry={refetchAnalysis} />}

      {analysis && (
        <div className="space-y-6">
          {/* Primary Advisory Cards */}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-stride-border bg-stride-card p-5">
              <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
                Road Hazard Level
              </div>
              <div className="mt-3 flex items-center justify-between">
                <RiskBadge level={analysis.hazard.level} size="lg" />
                <span className="text-2xl font-bold text-slate-100">
                  {analysis.hazard.score}
                  <span className="text-sm font-normal text-slate-400">/100</span>
                </span>
              </div>
              <p className="mt-3 text-xs text-slate-400">
                Sensor confidence: {formatConfidence(analysis.sensor_trust.confidence)} (
                {analysis.sensor_trust.status})
              </p>
            </div>

            <div className="rounded-xl border border-stride-border bg-stride-card p-5">
              <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
                Vehicle-Specific Risk
              </div>
              <div className="mt-3 flex items-center justify-between">
                <RiskBadge level={vRisk?.risk || 'UNKNOWN'} size="lg" />
                <span className="text-2xl font-bold text-slate-100">
                  {vRisk?.score ?? '—'}
                  <span className="text-sm font-normal text-slate-400">/100</span>
                </span>
              </div>
              <p className="mt-3 text-xs text-slate-300">
                {(vRisk?.reason || '')
                  .replaceAll('two_wheeler', 'Two-wheeler')
                  .replaceAll('heavy_vehicle', 'Heavy vehicle')}
              </p>
            </div>

            <div className="rounded-xl border border-stride-gold/45 bg-stride-card p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
                  Recommended Speed
                </span>
                <Gauge className="h-4 w-4 text-stride-gold" />
              </div>
              <div className="mt-3">
                {isUnknown || sAdvisory?.recommended_speed_kmph === null ? (
                  <div className="text-xl font-bold text-slate-200">
                    UNKNOWN — Proceed with Caution
                  </div>
                ) : sAdvisory?.avoid_road ? (
                  <div className="text-xl font-bold text-red-400">
                    AVOID ROAD (0 km/h)
                  </div>
                ) : (
                  <div className="text-3xl font-bold text-stride-gold-light">
                    {sAdvisory?.recommended_speed_kmph} <span className="text-base">km/h</span>
                  </div>
                )}
              </div>
              <p className="mt-2 text-xs text-slate-300">
                Category: <strong>{sAdvisory?.category || 'UNKNOWN'}</strong> · {sAdvisory?.reason}
              </p>
            </div>
          </div>

          {/* Measurements & Warnings */}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-stride-border bg-stride-card p-5">
              <h3 className="text-sm font-semibold text-slate-100">Available Measurements</h3>
              <div className="mt-3 grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3">
                  <div className="text-slate-400">Water Depth</div>
                  <div className="mt-1 text-base font-semibold text-slate-100">
                    {formatMeasurement(latestSensor?.water_depth_cm, 'cm')}
                  </div>
                </div>
                <div className="rounded-lg border border-stride-border bg-stride-bg/70 p-3">
                  <div className="text-slate-400">Subsurface Probe Depth</div>
                  <div className="mt-1 text-base font-semibold text-slate-100">
                    {formatMeasurement(latestSensor?.probe_depth_cm, 'cm')}
                  </div>
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-stride-border bg-stride-card p-5">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-amber-400" />
                <h3 className="text-sm font-semibold text-slate-100">Why This Rating Was Issued</h3>
              </div>
              <ul className="mt-3 list-disc space-y-1.5 pl-4 text-xs text-slate-300">
                {(analysis.explanation || []).map((line, i) => (
                  <li key={i}>{line}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="flex items-start gap-2.5 rounded-xl border border-amber-500/30 bg-amber-500/5 p-3.5 text-xs text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
            <span>
              <strong>Simulation Disclaimer:</strong> Speed recommendations and vehicle risk
              scores are experimental simulation advisories, not certified road-safety speed limits.
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
