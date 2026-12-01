import React, { useEffect, useState } from 'react';
import { Satellite, Lock, CheckCircle2, AlertCircle, Search, Layers } from 'lucide-react';
import { api } from '../api/client';

export default function SatelliteBhuvan() {
  const [satData, setSatData] = useState(null);
  const [regionFilter, setRegionFilter] = useState('');
  const [includeLive, setIncludeLive] = useState(true);
  const [loading, setLoading] = useState(true);
  const [selectedLayer, setSelectedLayer] = useState(null);
  const [error, setError] = useState('');

  const fetchLayers = async (reg = regionFilter, live = includeLive) => {
    setLoading(true);
    setError('');
    try {
      const res = await api.getSatelliteLayers(reg, live);
      setSatData(res);
      if (res.layers?.length) {
        setSelectedLayer(res.layers[0]);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLayers('', true);
  }, []);

  return (
    <div className="space-y-6">
      {/* Integrity & NDEM Banner */}
      <div className="rounded-xl bg-blue-950/30 border border-cyan-500/30 p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-sm font-semibold text-cyan-300">
            <Satellite className="w-4 h-4" />
            ISRO Bhuvan & NRSC Disaster Intelligence Integration
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">
            {satData?.ndem_authorization_notice ||
              'Queries official NRSC Bhuvan OGC WMS endpoints (flood.exe & hazard.exe) with transparent separation between live WMS layers, restricted NDEM feeds, and clearly labeled sample demonstration datasets.'}
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <label className="flex items-center gap-2 text-xs text-slate-300 bg-slate-900 px-3 py-2 rounded-lg border border-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={includeLive}
              onChange={(e) => {
                setIncludeLive(e.target.checked);
                fetchLayers(regionFilter, e.target.checked);
              }}
              className="accent-cyan-500"
            />
            Query Live Bhuvan WMS
          </label>
        </div>
      </div>

      {/* Area Search & Endpoint Status */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 rounded-xl bg-[#0c1425] border border-slate-800 p-4 flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              value={regionFilter}
              onChange={(e) => setRegionFilter(e.target.value)}
              placeholder="Filter region or Bhuvan layer (e.g. Patna, Assam, br_fld)..."
              className="w-full pl-9 pr-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-100"
            />
          </div>
          <button
            onClick={() => fetchLayers(regionFilter, includeLive)}
            className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-xs font-medium text-white"
          >
            Apply Geographical Filter
          </button>
        </div>

        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 text-xs space-y-1.5">
          <div className="font-semibold text-slate-200 flex items-center justify-between">
            <span>NRSC Endpoint Probe</span>
            <span className="font-mono text-cyan-400">{satData?.live_wms_count ?? 0} live layers</span>
          </div>
          {(satData?.endpoint_statuses || []).map((st, idx) => (
            <div key={idx} className="flex items-center justify-between text-[11px]">
              <span className="text-slate-400 truncate max-w-[190px]">{st.service}</span>
              <span
                className={`font-mono flex items-center gap-1 ${
                  st.status === 'reachable' ? 'text-emerald-400' : 'text-amber-400'
                }`}
              >
                {st.status === 'reachable' ? <CheckCircle2 className="w-3 h-3" /> : <AlertCircle className="w-3 h-3" />}
                {st.status}
              </span>
            </div>
          ))}
        </div>
      </div>

      {error && <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-xs text-red-300">{error}</div>}

      {/* Layers Table + Inspector */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 rounded-xl bg-[#0c1425] border border-slate-800 p-4">
          <h3 className="text-sm font-semibold text-slate-200 mb-3 flex items-center gap-2">
            <Layers className="w-4 h-4 text-cyan-400" />
            Available Bhuvan & Supplementary Satellite Datasets
          </h3>
          {loading ? (
            <div className="py-8 text-xs text-slate-400">Querying Bhuvan OGC WMS capabilities...</div>
          ) : (
            <div className="space-y-2.5 max-h-[430px] overflow-y-auto pr-1">
              {(satData?.layers || []).map((layer) => {
                const active = selectedLayer?.id === layer.id;
                return (
                  <button
                    key={layer.id}
                    onClick={() => setSelectedLayer(layer)}
                    className={`w-full text-left p-3 rounded-lg border transition ${
                      active
                        ? 'bg-cyan-500/10 border-cyan-500/50'
                        : 'bg-slate-900/80 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-slate-100">{layer.source_name}</span>
                      <div className="flex items-center gap-1.5">
                        {layer.requires_auth && (
                          <span className="px-2 py-0.5 rounded bg-red-500/15 border border-red-500/30 text-red-300 text-[10px] flex items-center gap-1">
                            <Lock className="w-3 h-3" /> Auth Required
                          </span>
                        )}
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-mono uppercase ${
                            layer.data_origin === 'live_bhuvan_wms'
                              ? 'bg-emerald-500/15 text-emerald-300'
                              : layer.data_origin === 'authorization_required'
                              ? 'bg-red-500/15 text-red-300'
                              : 'bg-amber-500/15 text-amber-300'
                          }`}
                        >
                          {layer.data_origin}
                        </span>
                      </div>
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-4 text-[11px] text-slate-400">
                      <span>
                        Layer: <code className="text-cyan-300">{layer.layer_name}</code>
                      </span>
                      <span>Date: {layer.acquisition_date}</span>
                      <span>Region: {layer.region}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Selected Layer Metadata */}
        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200">Layer Extent & Metadata</h3>
          {selectedLayer ? (
            <div className="space-y-2.5 text-xs">
              <div className="p-3 rounded-lg bg-slate-900 border border-slate-800 space-y-1.5">
                <div className="text-slate-400">Source Platform</div>
                <div className="text-slate-100 font-medium">{selectedLayer.source_name}</div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
                  <div className="text-[11px] text-slate-400">Layer ID</div>
                  <div className="font-mono text-cyan-300 truncate">{selectedLayer.layer_name}</div>
                </div>
                <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
                  <div className="text-[11px] text-slate-400">Acquisition</div>
                  <div className="text-slate-200">{selectedLayer.acquisition_date}</div>
                </div>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
                <div className="text-[11px] text-slate-400">Geographical Extent (BBox EPSG:4326)</div>
                <div className="font-mono text-[11px] text-slate-200 mt-0.5">
                  [{selectedLayer.bbox?.join(', ')}]
                </div>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
                <div className="text-[11px] text-slate-400">Service Endpoint</div>
                <div className="font-mono text-[11px] text-sky-300 break-all mt-0.5">
                  {selectedLayer.service_url}
                </div>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 text-[11px] text-slate-300">
                {selectedLayer.auth_note || selectedLayer.summary}
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-400">Select a dataset to inspect extent and attribution.</p>
          )}
        </div>
      </div>

      {/* Pre vs Post Disaster Comparison */}
      {satData?.pre_post_comparison && (
        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-slate-200">
                Pre-Disaster vs Post-Disaster Imagery Comparison (Sample Demonstration Mode)
              </h3>
              <p className="text-xs text-slate-400">{satData.pre_post_comparison.limitation}</p>
            </div>
            <div className="flex items-center gap-3 text-xs font-mono">
              <span className="px-2.5 py-1 rounded bg-slate-900 border border-slate-700 text-slate-300">
                Pre-Water: {satData.pre_post_comparison.pre_water_pct}%
              </span>
              <span className="px-2.5 py-1 rounded bg-cyan-500/15 border border-cyan-500/30 text-cyan-300">
                Post-Water: {satData.pre_post_comparison.post_water_pct}% (+{satData.pre_post_comparison.newly_inundated_pct}%)
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[
              { title: 'Pre-Disaster Reference', url: satData.pre_post_comparison.pre_image_url },
              { title: 'Post-Disaster Inundation', url: satData.pre_post_comparison.post_image_url },
              { title: 'Newly Flooded Change Mask (Cyan)', url: satData.pre_post_comparison.diff_overlay_url },
            ].map((panel) => (
              <div key={panel.title} className="rounded-lg bg-slate-950 border border-slate-800 overflow-hidden">
                <div className="px-3 py-2 text-xs font-medium text-slate-300 border-b border-slate-800">
                  {panel.title}
                </div>
                <img src={panel.url} alt={panel.title} className="w-full h-48 object-cover" />
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
