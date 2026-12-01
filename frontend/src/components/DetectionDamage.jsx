import React, { useEffect, useState } from 'react';
import { ScanEye, AlertCircle, Waves } from 'lucide-react';
import { api } from '../api/client';

export default function DetectionDamage() {
  const [data, setData] = useState(null);
  const [selectedUploadId, setSelectedUploadId] = useState('');
  const [loading, setLoading] = useState(true);

  const load = async (uid = '') => {
    setLoading(true);
    try {
      const res = await api.getDetections(uid || null);
      setData(res);
      if (!uid && res.uploads?.length) {
        setSelectedUploadId(String(res.uploads[0].id));
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading && !data) {
    return <div className="p-6 text-sm text-slate-400">Loading YOLO detections & flood segmentation...</div>;
  }

  const uploads = data?.uploads || [];
  const activeUpload = uploads.find((u) => String(u.id) === String(selectedUploadId)) || uploads[0];
  const activeDamage = (data?.damage_assessments || []).find((d) => d.upload_id === activeUpload?.id);
  const detections = (data?.detections || []).filter(
    (d) => !activeUpload || d.upload_id === activeUpload.id
  );

  const counts = detections.reduce((acc, d) => {
    acc[d.object_class] = (acc[d.object_class] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <ScanEye className="w-4 h-4 text-cyan-400" /> AI Object Detection & Flood Damage Assessment
          </h2>
          <p className="text-xs text-slate-400">
            YOLO + OpenCV bounding boxes paired with HSV/LAB floodwater segmentation.
          </p>
        </div>
        <select
          value={selectedUploadId}
          onChange={(e) => {
            setSelectedUploadId(e.target.value);
            load(e.target.value);
          }}
          className="px-3 py-2 rounded-lg bg-[#0c1425] border border-slate-700 text-xs text-slate-100"
        >
          {uploads.map((u) => (
            <option key={u.id} value={u.id}>
              #{u.id} · {u.filename} ({u.media_type})
            </option>
          ))}
        </select>
      </div>

      {/* Annotated Media + Flood Segmentation Overlay */}
      {activeUpload && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="rounded-xl bg-[#0c1425] border border-slate-800 overflow-hidden">
            <div className="px-4 py-2.5 border-b border-slate-800 flex items-center justify-between text-xs">
              <span className="font-semibold text-slate-200">
                Annotated Detection Output ({activeUpload.media_type.toUpperCase()})
              </span>
              <span className="font-mono text-cyan-400">{activeUpload.region_name}</span>
            </div>
            <div className="p-3 bg-slate-950 flex items-center justify-center min-h-[260px]">
              {activeUpload.annotated_url?.endsWith('.mp4') ? (
                <video src={activeUpload.annotated_url} controls className="w-full max-h-72 rounded" />
              ) : activeUpload.annotated_url ? (
                <img src={activeUpload.annotated_url} alt="Annotated detections" className="w-full max-h-72 object-contain rounded" />
              ) : (
                <div className="text-xs text-slate-500">No annotated media available yet.</div>
              )}
            </div>
          </div>

          <div className="rounded-xl bg-[#0c1425] border border-slate-800 overflow-hidden">
            <div className="px-4 py-2.5 border-b border-slate-800 flex items-center justify-between text-xs">
              <span className="font-semibold text-slate-200 flex items-center gap-1.5">
                <Waves className="w-3.5 h-3.5 text-cyan-400" /> Flood Extent Segmentation Overlay
              </span>
              {activeDamage && (
                <span className="font-mono text-orange-300">
                  {activeDamage.flood_coverage_pct}% Inundated · {activeDamage.damage_classification}
                </span>
              )}
            </div>
            <div className="p-3 bg-slate-950 flex items-center justify-center min-h-[260px]">
              {activeDamage?.flood_mask_url ? (
                <img src={activeDamage.flood_mask_url} alt="Flood segmentation mask" className="w-full max-h-72 object-contain rounded" />
              ) : (
                <div className="text-xs text-slate-500">Flood mask not generated for this asset.</div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Damage Assessment Metrics & Limitations */}
      {activeDamage && (
        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-3">
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs">
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-slate-400">Flood Coverage</div>
              <div className="text-lg font-mono font-bold text-cyan-300">{activeDamage.flood_coverage_pct}%</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-slate-400">Damage Indicator Score</div>
              <div className="text-lg font-mono font-bold text-orange-300">
                {activeDamage.damage_severity_score}/100
              </div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-slate-400">Buildings w/ Cues</div>
              <div className="text-lg font-mono font-bold text-slate-100">
                {activeDamage.buildings_with_indicators}
              </div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-slate-400">Road Blockages</div>
              <div className="text-lg font-mono font-bold text-red-400">
                {activeDamage.road_blockages_detected}
              </div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-slate-400">Before/After Diff</div>
              <div className="text-lg font-mono font-bold text-slate-100">
                {activeDamage.before_after_compared ? `${activeDamage.change_index}%` : 'No Baseline'}
              </div>
            </div>
          </div>

          <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200 flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-amber-400" />
            <span>{activeDamage.limitations_note}</span>
          </div>
        </div>
      )}

      {/* Detection Counts & Records Table */}
      <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-slate-200">Detection Records ({detections.length})</h3>
          <div className="flex flex-wrap gap-2 text-xs font-mono">
            {Object.entries(counts).map(([cls, n]) => (
              <span key={cls} className="px-2.5 py-1 rounded bg-slate-900 border border-slate-700 text-cyan-300">
                {cls}: {n}
              </span>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto max-h-72 overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 sticky top-0">
              <tr>
                <th className="py-2 px-3">Class</th>
                <th className="py-2 px-3">Confidence</th>
                <th className="py-2 px-3">BBox (xyxy)</th>
                <th className="py-2 px-3">Lat / Lon</th>
                <th className="py-2 px-3">Uncertainty</th>
                <th className="py-2 px-3">Georef Method</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {detections.slice(0, 60).map((d) => (
                <tr key={d.id} className="hover:bg-slate-900/50">
                  <td className="py-2 px-3 font-medium text-cyan-300 uppercase">{d.object_class}</td>
                  <td className="py-2 px-3 font-mono">{(d.confidence * 100).toFixed(1)}%</td>
                  <td className="py-2 px-3 font-mono text-slate-400">[{d.bbox_xyxy.join(', ')}]</td>
                  <td className="py-2 px-3 font-mono text-slate-200">
                    {d.latitude ? `${d.latitude.toFixed(5)}, ${d.longitude.toFixed(5)}` : 'Missing GNSS'}
                  </td>
                  <td className="py-2 px-3 font-mono text-slate-300">
                    {d.positional_uncertainty_m ? `±${d.positional_uncertainty_m} m` : 'N/A'}
                  </td>
                  <td className="py-2 px-3 text-slate-400">{d.georef_method}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
