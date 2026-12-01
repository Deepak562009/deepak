import React, { useEffect, useState } from 'react';
import { Cpu, CheckCircle2, Clock, RefreshCw } from 'lucide-react';
import { api } from '../api/client';

export default function AgenticAICentre() {
  const [data, setData] = useState(null);
  const [selectedRun, setSelectedRun] = useState('');
  const [loading, setLoading] = useState(true);

  const load = async (runId = '') => {
    setLoading(true);
    try {
      const res = await api.getAgentsStatus(runId || null);
      setData(res);
      if (res.run_id) setSelectedRun(res.run_id);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading && !data) {
    return <div className="p-6 text-sm text-slate-400">Loading LangGraph orchestrator records...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <Cpu className="w-4 h-4 text-cyan-400" /> Agentic AI Orchestration Centre
          </h2>
          <p className="text-xs text-slate-400">
            {data?.framework || 'LangGraph StateGraph'} · Deterministic safety constraints & full execution audit trail.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={selectedRun}
            onChange={(e) => {
              setSelectedRun(e.target.value);
              load(e.target.value);
            }}
            className="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs font-mono text-cyan-300"
          >
            {(data?.recent_runs || []).map((r) => (
              <option key={r.run_id} value={r.run_id}>
                {r.run_id}
              </option>
            ))}
          </select>
          <button
            onClick={() => load(selectedRun)}
            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 flex items-center gap-1"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
        </div>
      </div>

      {/* 6 Specialized Agents Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {(data?.agents || []).map((agent) => (
          <div key={agent.agent_number} className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <span className="h-7 w-7 rounded-lg bg-cyan-500/15 border border-cyan-500/40 text-cyan-300 font-mono text-xs flex items-center justify-center font-bold">
                  A{agent.agent_number}
                </span>
                <div>
                  <h3 className="text-sm font-semibold text-slate-100">{agent.agent_name}</h3>
                  <div className="text-[11px] text-slate-400 flex items-center gap-2">
                    <span className="flex items-center gap-1 text-emerald-400">
                      <CheckCircle2 className="w-3 h-3" /> {agent.status}
                    </span>
                    <span className="flex items-center gap-1 font-mono">
                      <Clock className="w-3 h-3" /> {agent.duration_ms} ms
                    </span>
                  </div>
                </div>
              </div>
              <span className="font-mono text-xs text-cyan-300">{agent.progress_pct}%</span>
            </div>

            <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
              <div className="h-full bg-cyan-400" style={{ width: `${agent.progress_pct}%` }} />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-[11px]">
              <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                <div className="font-semibold text-slate-400 mb-1 uppercase text-[10px]">Input State</div>
                <pre className="text-slate-300 whitespace-pre-wrap break-all font-mono">
                  {JSON.stringify(agent.input_summary, null, 2)}
                </pre>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                <div className="font-semibold text-cyan-400 mb-1 uppercase text-[10px]">Output Result</div>
                <pre className="text-slate-200 whitespace-pre-wrap break-all font-mono">
                  {JSON.stringify(agent.output_summary, null, 2)}
                </pre>
              </div>
            </div>

            <div className="p-2.5 rounded-lg bg-slate-900/70 border border-slate-800/80 space-y-1">
              <div className="text-[10px] font-semibold uppercase text-slate-400">Execution Logs</div>
              {(agent.logs || []).map((line, i) => (
                <div key={i} className="text-[11px] font-mono text-slate-300 leading-relaxed">
                  &gt; {line}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
