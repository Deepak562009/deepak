import React, { useEffect, useState } from 'react';
import {
  Users,
  Car,
  Building2,
  Waves,
  AlertTriangle,
  Cpu,
  Satellite,
  RefreshCw,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { api } from '../api/client';

const SEVERITY_COLORS = {
  Critical: '#ef4444',
  High: '#f97316',
  Medium: '#eab308',
  Low: '#22d3ee',
};

export default function OverviewDashboard({ onNavigate }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.getOverview();
      setData(res);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) {
    return <div className="p-8 text-sm text-slate-400">Loading emergency command telemetry...</div>;
  }
  if (error) {
    return (
      <div className="p-6 rounded-xl bg-red-500/10 border border-red-500/30 text-sm text-red-300">
        Failed to load dashboard overview: {error}
      </div>
    );
  }

  const k = data.kpis;
  const kpiCards = [
    { label: 'Detected People', value: k.detected_people, icon: Users, accent: 'text-cyan-400 border-cyan-500/30' },
    { label: 'Detected Vehicles', value: k.detected_vehicles, icon: Car, accent: 'text-sky-400 border-sky-500/30' },
    { label: 'Buildings w/ Damage Cues', value: k.buildings_with_damage_indicators, icon: Building2, accent: 'text-orange-400 border-orange-500/30' },
    { label: 'Flood-Affected Zones', value: k.flood_affected_zones, icon: Waves, accent: 'text-blue-400 border-blue-500/30' },
    { label: 'Critical / High Risk Zones', value: k.critical_risk_locations, icon: AlertTriangle, accent: 'text-red-400 border-red-500/30' },
  ];

  const classChartData = Object.entries(data.counts_by_class || {}).map(([name, count]) => ({
    name: name.toUpperCase(),
    count,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-100">Bihar / Ganga–Punpun Flood Command Overview</h2>
          <p className="text-xs text-slate-400">
            Real-time decision support combining ISRO Bhuvan datasets, drone CV detections, and LangGraph agent runs.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => onNavigate('upload')}
            className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-xs font-medium text-white transition"
          >
            + Upload Drone Footage
          </button>
          <button
            onClick={load}
            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 flex items-center gap-1.5"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        {kpiCards.map((c) => {
          const Icon = c.icon;
          return (
            <div
              key={c.label}
              className={`rounded-xl bg-[#0c1425] border ${c.accent} p-4 flex items-center justify-between`}
            >
              <div>
                <div className="text-xs text-slate-400">{c.label}</div>
                <div className="text-2xl font-bold font-mono text-slate-100 mt-1">{c.value}</div>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-900/90 border border-slate-800">
                <Icon className={`w-5 h-5 ${c.accent.split(' ')[0]}`} />
              </div>
            </div>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-slate-200">AI Object Detections by Class</h3>
            <span className="text-[11px] font-mono text-cyan-400">TOTAL: {k.total_detections}</span>
          </div>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={classChartData}>
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #1e293b', borderRadius: 8 }}
                />
                <Bar dataKey="count" fill="#22d3ee" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-slate-200">Disaster Zone Severity Distribution</h3>
            <span className="text-[11px] text-slate-400">Demo Thresholds</span>
          </div>
          <div className="h-60 flex items-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.severity_distribution}
                  dataKey="count"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={4}
                >
                  {data.severity_distribution.map((entry) => (
                    <Cell key={entry.category} fill={SEVERITY_COLORS[entry.category] || '#38bdf8'} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #1e293b', borderRadius: 8 }}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="space-y-2 pr-4 text-xs">
              {data.severity_distribution.map((s) => (
                <div key={s.category} className="flex items-center gap-2">
                  <span
                    className="w-2.5 h-2.5 rounded-full"
                    style={{ backgroundColor: SEVERITY_COLORS[s.category] }}
                  />
                  <span className="text-slate-300 w-16">{s.category}</span>
                  <span className="font-mono text-slate-100 font-semibold">{s.count}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Row: Agents + Recent Analyses + Satellite Info */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
              <Cpu className="w-4 h-4 text-cyan-400" /> Active AI Agents (LangGraph)
            </h3>
            <button onClick={() => onNavigate('agents')} className="text-xs text-cyan-400 hover:underline">
              Inspect Logs
            </button>
          </div>
          <div className="space-y-2">
            {(data.active_agents || []).map((a) => (
              <div
                key={a.agent_number}
                className="flex items-center justify-between px-3 py-2 rounded-lg bg-slate-900/80 border border-slate-800/80 text-xs"
              >
                <div>
                  <span className="font-mono text-cyan-400 mr-2">A{a.agent_number}</span>
                  <span className="text-slate-200">{a.agent_name}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[11px] text-slate-400">{a.duration_ms}ms</span>
                  <span className="px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-300 text-[10px] uppercase">
                    {a.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-slate-200">Recent AI Drone Analyses</h3>
            <button onClick={() => onNavigate('detection')} className="text-xs text-cyan-400 hover:underline">
              View All
            </button>
          </div>
          <div className="space-y-2">
            {(data.recent_analyses || []).map((u) => (
              <div
                key={u.upload_id}
                className="px-3 py-2 rounded-lg bg-slate-900/80 border border-slate-800/80 text-xs space-y-1"
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium text-slate-200 truncate">{u.filename}</span>
                  <span className="px-1.5 py-0.5 rounded bg-cyan-500/15 text-cyan-300 font-mono text-[10px]">
                    {u.status}
                  </span>
                </div>
                <div className="text-[11px] text-slate-400 flex items-center justify-between">
                  <span className="truncate">{u.region_name}</span>
                  <span className="font-mono text-[10px]">
                    {u.navic_verified ? 'NavIC Verified' : u.positioning_source}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
              <Satellite className="w-4 h-4 text-cyan-400" /> Latest Satellite Feeds
            </h3>
            <button onClick={() => onNavigate('satellite')} className="text-xs text-cyan-400 hover:underline">
              Bhuvan Portal
            </button>
          </div>
          <div className="space-y-2">
            {(data.latest_satellite || []).map((s) => (
              <div
                key={s.id}
                className="px-3 py-2 rounded-lg bg-slate-900/80 border border-slate-800/80 text-xs space-y-1"
              >
                <div className="font-medium text-slate-200 truncate">{s.source_name}</div>
                <div className="flex items-center justify-between text-[11px] text-slate-400">
                  <span className="font-mono text-cyan-300">{s.layer_name}</span>
                  <span>{s.acquisition_date}</span>
                </div>
                <div className="text-[10px] font-mono text-amber-300/90 uppercase">Origin: {s.data_origin}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
