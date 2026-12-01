import React, { useState } from 'react';
import { UploadCloud, Play, CheckCircle2, AlertTriangle, Film, Image as ImageIcon } from 'lucide-react';
import { api } from '../api/client';

export default function DroneUpload({ user, onEnsureAuth, onAnalysisComplete }) {
  const [file, setFile] = useState(null);
  const [beforeFile, setBeforeFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [disasterType, setDisasterType] = useState('flood');
  const [regionName, setRegionName] = useState('Kankarbagh Sector, Patna, Bihar');
  const [latitude, setLatitude] = useState('25.5945');
  const [longitude, setLongitude] = useState('85.1530');
  const [altitudeM, setAltitudeM] = useState('85');
  const [gimbalPitch, setGimbalPitch] = useState('-75');
  const [headingDeg, setHeadingDeg] = useState('15');
  const [constellation, setConstellation] = useState('NavIC+Multi-GNSS');
  const [receiverModel, setReceiverModel] = useState('Accord NavIC+GNSS L5+S Rover');
  const [rawNmea, setRawNmea] = useState('$GIGGA,061200.00,2535.6700,N,08509.1800,E,1,09,1.1,72.0,M,-52.0,M,,*6B');

  const [statusMsg, setStatusMsg] = useState('');
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [uploadedInfo, setUploadedInfo] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [busy, setBusy] = useState(false);

  const validateAndSelectFile = (f) => {
    if (!f) return;
    const ext = f.name.toLowerCase().slice(f.name.lastIndexOf('.'));
    if (!['.jpg', '.jpeg', '.png', '.mp4'].includes(ext)) {
      setError('Unsupported file format. Upload .jpg, .png images or .mp4 drone videos.');
      return;
    }
    setError('');
    setFile(f);
    setPreviewUrl(URL.createObjectURL(f));
    setUploadedInfo(null);
    setAnalysisResult(null);
  };

  const ensureSession = async () => {
    if (user) return true;
    await onEnsureAuth();
    return true;
  };

  const handleLoadSample = async (mediaKind) => {
    setBusy(true);
    setError('');
    setStatusMsg(`Loading Patna Flood sample ${mediaKind}...`);
    setProgress(25);
    try {
      await ensureSession();
      const res = await api.loadSampleUpload(mediaKind);
      setUploadedInfo(res);
      setPreviewUrl(res.preview_url);
      setProgress(50);
      setStatusMsg(`Sample ${mediaKind} staged (Upload ID #${res.upload_id}). Running 6-agent AI pipeline...`);
      const analysis = await api.analyzeUpload({
        upload_id: res.upload_id,
        disaster_type: disasterType,
        region_name: res.region_name,
      });
      setProgress(100);
      setAnalysisResult(analysis);
      setStatusMsg(`Analysis complete! Run ${analysis.run_id} generated detections, flood mask, and risk score.`);
      onAnalysisComplete?.(analysis);
    } catch (e) {
      setError(e.message);
      setProgress(0);
    } finally {
      setBusy(false);
    }
  };

  const handleUploadAndAnalyze = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Select a drone JPG/PNG image or MP4 video first, or use Load Sample Drone Data.');
      return;
    }
    setBusy(true);
    setError('');
    setProgress(20);
    setStatusMsg('Validating & uploading drone media + positioning telemetry...');

    try {
      await ensureSession();
      const fd = new FormData();
      fd.append('file', file);
      if (beforeFile) fd.append('before_file', beforeFile);
      fd.append('disaster_type', disasterType);
      fd.append('region_name', regionName);
      if (latitude) fd.append('latitude', latitude);
      if (longitude) fd.append('longitude', longitude);
      if (altitudeM) fd.append('altitude_m', altitudeM);
      if (gimbalPitch) fd.append('gimbal_pitch_deg', gimbalPitch);
      if (headingDeg) fd.append('heading_deg', headingDeg);
      if (constellation) fd.append('constellation', constellation);
      if (receiverModel) fd.append('receiver_model', receiverModel);
      if (rawNmea) fd.append('raw_nmea', rawNmea);

      const up = await api.uploadDroneMedia(fd);
      setUploadedInfo(up);
      setProgress(55);
      setStatusMsg(`Uploaded #${up.upload_id}. Coordinating 6 LangGraph AI agents...`);

      const analysis = await api.analyzeUpload({
        upload_id: up.upload_id,
        disaster_type: disasterType,
        region_name: regionName,
      });
      setProgress(100);
      setAnalysisResult(analysis);
      setStatusMsg(`Complete! Run ${analysis.run_id} finished.`);
      onAnalysisComplete?.(analysis);
    } catch (e2) {
      setError(e2.message);
      setProgress(0);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Quick Demonstration Trigger */}
      <div className="rounded-xl bg-[#0c1425] border border-cyan-500/30 p-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-semibold text-cyan-300">End-to-End Drone & Telemetry Pipeline</h2>
          <p className="text-xs text-slate-400">
            Upload real JPG/PNG/MP4 drone data with NavIC/GNSS metadata, or test immediately with our realistic Patna Flood sample drone footage.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => handleLoadSample('video')}
            className="px-3 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-xs font-medium text-white flex items-center gap-1.5"
          >
            <Film className="w-3.5 h-3.5" /> Run Sample Patna Flood MP4
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => handleLoadSample('image')}
            className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-xs text-slate-200 flex items-center gap-1.5"
          >
            <ImageIcon className="w-3.5 h-3.5" /> Run Sample Before/After PNG
          </button>
        </div>
      </div>

      <form onSubmit={handleUploadAndAnalyze} className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Dropzone & Preview */}
        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-5 space-y-4">
          <h3 className="text-sm font-semibold text-slate-200">1. Drone Media & Optional Pre-Disaster Baseline</h3>

          <label
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              validateAndSelectFile(e.dataTransfer.files?.[0]);
            }}
            className="flex flex-col items-center justify-center border-2 border-dashed border-slate-700 hover:border-cyan-500/60 rounded-xl p-6 cursor-pointer bg-slate-950/60 transition"
          >
            <UploadCloud className="w-8 h-8 text-cyan-400 mb-2" />
            <span className="text-xs font-medium text-slate-200">
              {file ? file.name : 'Drag & drop drone JPG, PNG, or MP4 video here'}
            </span>
            <span className="text-[11px] text-slate-400 mt-1">Max 150 MB · Strict format validation</span>
            <input
              type="file"
              accept=".jpg,.jpeg,.png,.mp4"
              className="hidden"
              onChange={(e) => validateAndSelectFile(e.target.files?.[0])}
            />
          </label>

          <div className="text-xs">
            <label className="block text-slate-400 mb-1">Optional Pre-Disaster Reference Image (JPG/PNG)</label>
            <input
              type="file"
              accept=".jpg,.jpeg,.png"
              onChange={(e) => setBeforeFile(e.target.files?.[0] || null)}
              className="w-full text-xs text-slate-300 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:bg-slate-800 file:text-slate-200"
            />
          </div>

          {previewUrl && (
            <div className="rounded-lg overflow-hidden border border-slate-800 bg-slate-950">
              {previewUrl.endsWith('.mp4') || file?.type === 'video/mp4' ? (
                <video src={previewUrl} controls className="w-full max-h-56 object-contain" />
              ) : (
                <img src={previewUrl} alt="Upload preview" className="w-full max-h-56 object-contain" />
              )}
            </div>
          )}
        </div>

        {/* Metadata & Telemetry */}
        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-5 space-y-4">
          <h3 className="text-sm font-semibold text-slate-200">2. Disaster Context & NavIC/GNSS Telemetry</h3>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">Disaster Type</label>
              <select
                value={disasterType}
                onChange={(e) => setDisasterType(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
              >
                <option value="flood">Flood (Primary)</option>
                <option value="cyclone">Cyclone</option>
                <option value="earthquake">Earthquake</option>
                <option value="landslide">Landslide</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Geographic Region</label>
              <input
                value={regionName}
                onChange={(e) => setRegionName(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
              />
            </div>

            <div>
              <label className="block text-slate-400 mb-1">Latitude (WGS84)</label>
              <input
                value={latitude}
                onChange={(e) => setLatitude(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Longitude (WGS84)</label>
              <input
                value={longitude}
                onChange={(e) => setLongitude(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono"
              />
            </div>

            <div>
              <label className="block text-slate-400 mb-1">Altitude AGL (m) / Gimbal Pitch (°)</label>
              <div className="grid grid-cols-2 gap-2">
                <input
                  value={altitudeM}
                  onChange={(e) => setAltitudeM(e.target.value)}
                  placeholder="Alt m"
                  className="px-2.5 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono"
                />
                <input
                  value={gimbalPitch}
                  onChange={(e) => setGimbalPitch(e.target.value)}
                  placeholder="Pitch deg"
                  className="px-2.5 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono"
                />
              </div>
            </div>
            <div>
              <label className="block text-slate-400 mb-1">GNSS Constellation</label>
              <select
                value={constellation}
                onChange={(e) => setConstellation(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
              >
                <option value="NavIC+Multi-GNSS">NavIC + Multi-GNSS (Requires GI/HW Proof)</option>
                <option value="GPS">Standard GPS (GP)</option>
                <option value="Multi-GNSS">Multi-Constellation GNSS (Non-NavIC)</option>
              </select>
            </div>
          </div>

          <div className="text-xs">
            <label className="block text-slate-400 mb-1">Receiver Model</label>
            <input
              value={receiverModel}
              onChange={(e) => setReceiverModel(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
            />
          </div>

          <div className="text-xs">
            <label className="block text-slate-400 mb-1">NMEA-0183 Sentence (Optional, e.g. $GIGGA for NavIC)</label>
            <input
              value={rawNmea}
              onChange={(e) => setRawNmea(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono text-[11px]"
            />
          </div>

          <button
            type="submit"
            disabled={busy}
            className="w-full py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-sm font-semibold text-white flex items-center justify-center gap-2 transition"
          >
            <Play className="w-4 h-4" /> {busy ? 'Processing AI Pipeline...' : 'Start Analysis'}
          </button>

          {progress > 0 && (
            <div className="space-y-1.5">
              <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
                <div className="h-full bg-cyan-400 transition-all duration-300" style={{ width: `${progress}%` }} />
              </div>
              <div className="text-xs text-cyan-300">{statusMsg}</div>
            </div>
          )}

          {error && (
            <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-xs text-red-300 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" /> {error}
            </div>
          )}
        </div>
      </form>

      {/* Instant Result Summary */}
      {analysisResult && (
        <div className="rounded-xl bg-emerald-950/20 border border-emerald-500/30 p-4 space-y-2 text-xs">
          <div className="flex items-center gap-2 text-emerald-300 font-semibold text-sm">
            <CheckCircle2 className="w-4 h-4" /> Analysis Completed · Run {analysisResult.run_id}
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 pt-1">
            <div className="p-2.5 rounded bg-slate-900/90 border border-slate-800">
              <div className="text-slate-400">Risk Score</div>
              <div className="text-base font-mono font-bold text-slate-100">
                {analysisResult.risk.risk_score}/100 ({analysisResult.risk.risk_category})
              </div>
            </div>
            <div className="p-2.5 rounded bg-slate-900/90 border border-slate-800">
              <div className="text-slate-400">Flood Coverage</div>
              <div className="text-base font-mono font-bold text-cyan-300">
                {analysisResult.damage.flood_coverage_pct}%
              </div>
            </div>
            <div className="p-2.5 rounded bg-slate-900/90 border border-slate-800">
              <div className="text-slate-400">NavIC Provenance</div>
              <div className="text-sm font-mono text-slate-100">
                {analysisResult.georeferencing.navic_verified ? 'Verified NavIC' : analysisResult.georeferencing.constellation}
              </div>
            </div>
            <div className="p-2.5 rounded bg-slate-900/90 border border-slate-800">
              <div className="text-slate-400">Mean Uncertainty</div>
              <div className="text-base font-mono text-slate-100">
                ±{analysisResult.georeferencing.mean_uncertainty_m ?? 'N/A'} m
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
