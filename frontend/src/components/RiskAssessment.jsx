import React, { useEffect, useState } from 'react';
import { ShieldAlert, Info } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { api } from '../api/client';

const catStyle = (cat) => {
  if (cat === 'Critical') return 'bg-red-500/15 text-red-300 border-red-500/40';
  if (cat === 'High') return 'bg-orange-500/15 text-orange-300 border-orange-500/40';
  if (cat === 'Medium') return 'bg-amber-500/15 text-amber-300 border-amber-500/40';
  return 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40';
};

const barColor = (cat) => {
  if (cat === 'Critical') return '#ef4444';
  if (cat === 'High') return '#f97316';
  if (cat === 'Medium') return '#eab308';
  return '#22d3ee';
};

export default function RiskAssessment() {
  const [data, setData] = useState(null);

  useEffect(() => {
    api.getZones().then(setData);
  }, []);

  if (!data) {
    return <div className="p-6 text-sm text-slate-400">Calculating transparent disaster risk matrix...</div>;
  }

  return (
    <div className="space-y-6">
      {/* Transparent Formula Banner */}
      <div className="rounded-xl bg-[#0c1425] border border-cyan-500/30 p-4 space-y-2">
        <div className="flex items-center gap-2 text-sm font-semibold text-cyan-300">
          <ShieldAlert className="w-4 h-4" /> Transparent Multi-Factor Risk Scoring Model
        </div>
        <div className="font-mono text-xs text-slate-100 bg-slate-950 px-3 py-2 rounded-lg border border-slate-800">
          {data.formula}
        </div>
        <div className="flex items-start gap-2 text-xs text-amber-200/90">
          <Info className="w-4 h-4 shrink-0 mt-0.5 text-amber-400" />
          <span>{data.thresholds_note}</span>
        </div>
      </div>

      {/* Chart */}
      <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4">
        <h3 className="text-sm font-semibold text-slate-200 mb-3">Zone Risk Score Comparison (0–100)</h3>
        <div className="h-60">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.zones}>
              <XAxis dataKey="zone_code" stroke="#94a3b8" fontSize={11} />
              <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={11} />
              <Tooltip
                contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #1e293b', borderRadius: 8 }}
              />
              <Bar dataKey="risk_score" radius={[6, 6, 0, 0]}>
                {data.zones.map((z) => (
                  <Cell key={z.id} fill={barColor(z.risk_category)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Detailed Zone Cards */}
      <div className="space-y-4">
        {data.zones.map((z) => (
          <div key={z.id} className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs text-cyan-400">{z.zone_code}</span>
                  <h3 className="text-sm font-semibold text-slate-100">{z.zone_name}</h3>
                </div>
                <div className="text-[11px] text-slate-400 font-mono">
                  Coords: {z.center_lat.toFixed(4)}, {z.center_lon.toFixed(4)} · Priority #{z.response_priority}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-lg font-bold text-slate-100">{z.risk_score}/100</span>
                <span className={`px-2.5 py-1 rounded-lg border text-xs font-semibold ${catStyle(z.risk_category)}`}>
                  {z.risk_category}
                </span>
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
                <div className="text-slate-400">People Impact (35%)</div>
                <div className="font-mono font-bold text-slate-100">{z.people_impact}</div>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
                <div className="text-slate-400">Damage Severity (30%)</div>
                <div className="font-mono font-bold text-slate-100">{z.damage_severity}</div>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
                <div className="text-slate-400">Flood Severity (20%)</div>
                <div className="font-mono font-bold text-slate-100">{z.flood_severity}</div>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
                <div className="text-slate-400">Access Difficulty (15%)</div>
                <div className="font-mono font-bold text-slate-100">{z.access_difficulty}</div>
              </div>
            </div>

            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-300">
              <b>Classification Rationale:</b> {z.explanation}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
