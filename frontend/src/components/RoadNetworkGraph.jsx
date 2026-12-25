import React, { useMemo } from 'react';
import { HAZARD_COLORS } from '../utils/formatters';

// Schematic layout coordinates for known NetworkX nodes (abstract topology, not GPS)
const SCHEMATIC_POSITIONS = {
  N1: { x: 80, y: 170 },
  N2: { x: 230, y: 95 },
  N3: { x: 230, y: 245 },
  N4: { x: 410, y: 145 },
  N5: { x: 380, y: 45 },
  N6: { x: 560, y: 225 },
  N7: { x: 690, y: 145 },
};

export default function RoadNetworkGraph({
  roads = [],
  selectedRoadId = null,
  highlightedRoadIds = [],
  onSelectRoad,
}) {
  const { nodePositions, edges } = useMemo(() => {
    const positions = { ...SCHEMATIC_POSITIONS };
    const extraNodes = [];
    roads.forEach((r) => {
      if (!positions[r.start_node]) extraNodes.push(r.start_node);
      if (!positions[r.end_node]) extraNodes.push(r.end_node);
    });
    const uniqueExtra = [...new Set(extraNodes)];
    uniqueExtra.forEach((nodeId, idx) => {
      positions[nodeId] = { x: 110 + (idx % 5) * 140, y: 310 + Math.floor(idx / 5) * 50 };
    });

    const mappedEdges = roads
      .map((r) => {
        const p1 = positions[r.start_node];
        const p2 = positions[r.end_node];
        if (!p1 || !p2) return null;
        return { ...r, p1, p2 };
      })
      .filter(Boolean);

    return { nodePositions: positions, edges: mappedEdges };
  }, [roads]);

  const activeNodes = useMemo(() => {
    const set = new Set();
    edges.forEach((e) => {
      set.add(e.start_node);
      set.add(e.end_node);
    });
    return [...set];
  }, [edges]);

  const highlightSet = useMemo(() => new Set(highlightedRoadIds), [highlightedRoadIds]);

  return (
    <div className="rounded-xl border border-stride-border bg-stride-card p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">
            Schematic Road Network Topology
          </h3>
          <p className="text-xs text-slate-400">
            Abstract NetworkX graph (non-geographical). Click any road segment to inspect.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-xs text-slate-300">
          {['SAFE', 'WARNING', 'DANGER', 'UNKNOWN'].map((lvl) => (
            <span key={lvl} className="inline-flex items-center gap-1.5">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: HAZARD_COLORS[lvl].hex }}
              />
              {lvl}
            </span>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto rounded-lg border border-stride-border/80 bg-stride-bg/70 p-2">
        <svg viewBox="0 0 770 320" className="h-72 w-full min-w-[540px]">
          {edges.map((edge) => {
            const level = edge.hazard?.level || 'UNKNOWN';
            const color = HAZARD_COLORS[level]?.hex || HAZARD_COLORS.UNKNOWN.hex;
            const isHighlighted = highlightSet.has(edge.road_id);
            const isSelected = selectedRoadId === edge.road_id;
            const midX = (edge.p1.x + edge.p2.x) / 2;
            const midY = (edge.p1.y + edge.p2.y) / 2;

            return (
              <g
                key={edge.road_id}
                className="cursor-pointer"
                onClick={() => onSelectRoad && onSelectRoad(edge)}
              >
                {isHighlighted && (
                  <line
                    x1={edge.p1.x}
                    y1={edge.p1.y}
                    x2={edge.p2.x}
                    y2={edge.p2.y}
                    stroke="#bfa58a"
                    strokeWidth={10}
                    strokeOpacity={0.35}
                    strokeLinecap="round"
                  />
                )}
                <line
                  x1={edge.p1.x}
                  y1={edge.p1.y}
                  x2={edge.p2.x}
                  y2={edge.p2.y}
                  stroke={isHighlighted ? '#bfa58a' : color}
                  strokeWidth={isSelected || isHighlighted ? 5 : 3.5}
                  strokeDasharray={level === 'UNKNOWN' ? '6 4' : undefined}
                  strokeLinecap="round"
                />
                <rect
                  x={midX - 24}
                  y={midY - 11}
                  width={48}
                  height={22}
                  rx={5}
                  fill="#1c120e"
                  stroke={isSelected ? '#bfa58a' : color}
                  strokeWidth={isSelected ? 1.8 : 1}
                />
                <text
                  x={midX}
                  y={midY + 4}
                  textAnchor="middle"
                  className="fill-slate-100 text-[10px] font-semibold"
                >
                  {edge.road_id}
                </text>
              </g>
            );
          })}

          {activeNodes.map((nodeId) => {
            const pos = nodePositions[nodeId];
            if (!pos) return null;
            return (
              <g key={nodeId}>
                <circle
                  cx={pos.x}
                  cy={pos.y}
                  r={16}
                  fill="#261a14"
                  stroke="#bfa58a"
                  strokeWidth={2}
                />
                <text
                  x={pos.x}
                  y={pos.y + 4}
                  textAnchor="middle"
                  className="fill-stone-100 text-[11px] font-bold"
                >
                  {nodeId}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
