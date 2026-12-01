import React, { useEffect, useState } from 'react';
import { Truck, CheckCircle2, XCircle, Plus, ShieldCheck } from 'lucide-react';
import { api } from '../api/client';

export default function EmergencyPlanning({ user, onEnsureAuth }) {
  const [resources, setResources] = useState([]);
  const [recs, setRecs] = useState([]);
  const [notes, setNotes] = useState({});
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const [form, setForm] = useState({
    resource_type: 'rescue_boat',
    unit_name: 'SDRF Rubber Boat Squad 04',
    quantity_available: 3,
    capacity_per_unit: 8,
    base_location: 'Gandhi Maidan Relief Staging',
    latitude: 25.619,
    longitude: 85.1415,
  });

  const loadAll = async () => {
    const [r1, r2] = await Promise.all([api.getResources(), api.getRecommendations()]);
    setResources(r1.resources || []);
    setRecs(r2.recommendations || []);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleAddResource = async (e) => {
    e.preventDefault();
    setErr('');
    setMsg('');
    try {
      if (!user) await onEnsureAuth();
      await api.addResource({
        ...form,
        quantity_available: Number(form.quantity_available),
        capacity_per_unit: Number(form.capacity_per_unit),
        latitude: Number(form.latitude),
        longitude: Number(form.longitude),
      });
      setMsg('Rescue resource added to emergency staging inventory.');
      loadAll();
    } catch (e2) {
      setErr(e2.message);
    }
  };

  const handleDecision = async (recId, decision) => {
    setErr('');
    setMsg('');
    try {
      if (!user) await onEnsureAuth();
      await api.approveRecommendation(recId, decision, notes[recId] || `Verified by command officer (${decision})`);
      setMsg(`Recommendation #${recId} marked as ${decision}.`);
      loadAll();
    } catch (e2) {
      setErr(e2.message);
    }
  };

  return (
    <div className="space-y-6">
      {/* Human-in-the-loop Banner */}
      <div className="rounded-xl bg-amber-500/10 border border-amber-500/30 p-4 flex items-start gap-3 text-xs text-amber-200">
        <ShieldCheck className="w-5 h-5 text-amber-400 shrink-0" />
        <div>
          <div className="font-semibold text-amber-300">Mandatory Human Verification Gate</div>
          <p className="mt-0.5">
            AI agents calculate resource allocations and accessible detours deterministically, but NO real-world deployment occurs without explicit human command authorization below.
          </p>
        </div>
      </div>

      {msg && <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-300">{msg}</div>}
      {err && <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-xs text-red-300">{err}</div>}

      {/* Recommendations with Human Approval */}
      <div className="space-y-4">
        <h2 className="text-base font-semibold text-slate-100">Prioritised Emergency Response Recommendations</h2>
        {recs.map((rec) => (
          <div key={rec.id} className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="font-mono text-xs text-cyan-400 mr-2">PRIORITY #{rec.priority_rank}</span>
                <span className="text-sm font-semibold text-slate-100">{rec.zone_name}</span>
                {rec.risk_score && (
                  <span className="ml-2 text-xs font-mono text-orange-300">
                    ({rec.risk_score}/100 · {rec.risk_category})
                  </span>
                )}
              </div>
              <span
                className={`px-2.5 py-1 rounded-lg text-xs font-mono uppercase ${
                  rec.human_approval_status === 'approved'
                    ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
                    : rec.human_approval_status === 'rejected'
                    ? 'bg-red-500/15 text-red-300 border border-red-500/30'
                    : 'bg-amber-500/15 text-amber-300 border border-amber-500/30'
                }`}
              >
                {rec.human_approval_status}
              </span>
            </div>

            <p className="text-xs text-slate-300 bg-slate-950 p-3 rounded-lg border border-slate-800">
              {rec.explanation}
            </p>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
              <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
                <div className="text-slate-400 mb-1">Allocated Units</div>
                <ul className="space-y-1 text-slate-200">
                  {(rec.recommended_resources || []).map((u, idx) => (
                    <li key={idx} className="font-mono text-[11px]">
                      • {u.allocated_quantity}× {u.unit_name}
                    </li>
                  ))}
                </ul>
              </div>
              <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
                <div className="text-slate-400 mb-1">Nearest Accessible Hospital</div>
                {rec.nearest_hospital ? (
                  <div className="space-y-0.5">
                    <div className="font-medium text-slate-100">{rec.nearest_hospital.name}</div>
                    <div className="font-mono text-[11px] text-cyan-300">
                      {rec.nearest_hospital.distance_km} km · ETA {rec.nearest_hospital.eta_min} min
                    </div>
                    <div className="text-[11px] text-slate-400">Route: {rec.nearest_hospital.route_status}</div>
                  </div>
                ) : (
                  <span className="text-slate-500">N/A</span>
                )}
              </div>
              <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
                <div className="text-slate-400 mb-1">Nearest Relief Shelter</div>
                {rec.nearest_shelter ? (
                  <div className="space-y-0.5">
                    <div className="font-medium text-slate-100">{rec.nearest_shelter.name}</div>
                    <div className="font-mono text-[11px] text-emerald-300">
                      {rec.nearest_shelter.distance_km} km · {rec.nearest_shelter.available_beds} beds free
                    </div>
                  </div>
                ) : (
                  <span className="text-slate-500">N/A</span>
                )}
              </div>
            </div>

            {/* Human Review Controls */}
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <input
                value={notes[rec.id] || ''}
                onChange={(e) => setNotes((p) => ({ ...p, [rec.id]: e.target.value }))}
                placeholder="Officer verification remarks..."
                className="flex-1 min-w-[200px] px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-100"
              />
              <button
                onClick={() => handleDecision(rec.id, 'approved')}
                className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-white flex items-center gap-1"
              >
                <CheckCircle2 className="w-3.5 h-3.5" /> Approve Dispatch
              </button>
              <button
                onClick={() => handleDecision(rec.id, 'rejected')}
                className="px-3 py-1.5 rounded-lg bg-red-600/80 hover:bg-red-500 text-xs font-medium text-white flex items-center gap-1"
              >
                <XCircle className="w-3.5 h-3.5" /> Reject
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Resource Inventory & Add Form */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <form onSubmit={handleAddResource} className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-3 text-xs">
          <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
            <Plus className="w-4 h-4 text-cyan-400" /> Register Available Resource
          </h3>
          <select
            value={form.resource_type}
            onChange={(e) => setForm({ ...form, resource_type: e.target.value })}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
          >
            <option value="rescue_boat">Rescue Boat</option>
            <option value="rescue_team">Rescue Team</option>
            <option value="ambulance">Ambulance</option>
            <option value="medical_team">Medical Team</option>
            <option value="emergency_supplies">Emergency Supplies</option>
          </select>
          <input
            value={form.unit_name}
            onChange={(e) => setForm({ ...form, unit_name: e.target.value })}
            placeholder="Unit name"
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
          />
          <div className="grid grid-cols-2 gap-2">
            <input
              type="number"
              value={form.quantity_available}
              onChange={(e) => setForm({ ...form, quantity_available: e.target.value })}
              placeholder="Quantity"
              className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono"
            />
            <input
              type="number"
              value={form.capacity_per_unit}
              onChange={(e) => setForm({ ...form, capacity_per_unit: e.target.value })}
              placeholder="Cap/unit"
              className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono"
            />
          </div>
          <input
            value={form.base_location}
            onChange={(e) => setForm({ ...form, base_location: e.target.value })}
            placeholder="Staging base location"
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
          />
          <button
            type="submit"
            className="w-full py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white"
          >
            Add Resource to Inventory
          </button>
        </form>

        <div className="xl:col-span-2 rounded-xl bg-[#0c1425] border border-slate-800 p-4">
          <h3 className="text-sm font-semibold text-slate-200 mb-3 flex items-center gap-2">
            <Truck className="w-4 h-4 text-cyan-400" /> Available Emergency Resource Inventory
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400">
                <tr>
                  <th className="py-2 px-3">Type</th>
                  <th className="py-2 px-3">Unit Name</th>
                  <th className="py-2 px-3">Qty</th>
                  <th className="py-2 px-3">Staging Location</th>
                  <th className="py-2 px-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {resources.map((r) => (
                  <tr key={r.id}>
                    <td className="py-2 px-3 font-mono text-cyan-300 uppercase">{r.resource_type}</td>
                    <td className="py-2 px-3 text-slate-200">{r.unit_name}</td>
                    <td className="py-2 px-3 font-mono font-bold">{r.quantity_available}</td>
                    <td className="py-2 px-3 text-slate-400">{r.base_location}</td>
                    <td className="py-2 px-3">
                      <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 font-mono text-[10px] uppercase">
                        {r.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
