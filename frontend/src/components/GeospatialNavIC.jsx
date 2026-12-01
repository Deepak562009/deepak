import React, { useEffect, useState } from 'react';
import {
  MapContainer,
  TileLayer,
  WMSTileLayer,
  Polygon,
  Polyline,
  CircleMarker,
  Popup,
} from 'react-leaflet';
import { MapPinned, Navigation, Target, CheckCircle2, AlertTriangle } from 'lucide-react';
import { api } from '../api/client';

export default function GeospatialNavIC({ user, onEnsureAuth }) {
  const [mapData, setMapData] = useState(null);
  const [showBhuvanWms, setShowBhuvanWms] = useState(false);
  const [layers, setLayers] = useState({
    zones: true,
    detections: true,
    facilities: true,
    resources: true,
    routes: true,
  });

  // NavIC ingestion form
  const [nmeaInput, setNmeaInput] = useState(
    '$GIGGA,063000.00,2535.6700,N,08509.1800,E,1,10,0.9,70.5,M,-52.0,M,,*6D'
  );
  const [receiverModel, setReceiverModel] = useState('Accord NavIC+GNSS L5+S Rover');
  const [constellation, setConstellation] = useState('NavIC+Multi-GNSS');
  const [navicResult, setNavicResult] = useState(null);
  const [navicError, setNavicError] = useState('');

  // 10m Georef Accuracy Evaluator
  const [evalResult, setEvalResult] = useState(null);

  const loadMap = async () => {
    const res = await api.getMapData();
    setMapData(res);
  };

  useEffect(() => {
    loadMap();
  }, []);

  const handleNavicSubmit = async (e) => {
    e.preventDefault();
    setNavicError('');
    try {
      if (!user) await onEnsureAuth();
      const res = await api.submitNavicTelemetry({
        constellation,
        receiver_model: receiverModel,
        raw_nmea: nmeaInput,
      });
      setNavicResult(res);
      loadMap();
    } catch (err) {
      setNavicError(err.message);
    }
  };

  const handleRunAccuracyEval = async () => {
    const res = await api.evaluateGeorefAccuracy({
      drone_lat: 25.5945,
      drone_lon: 85.153,
      altitude_m: 85.0,
      gimbal_pitch_deg: -75.0,
      heading_deg: 0.0,
      image_width: 1280,
      image_height: 720,
      gcp_pairs: [],
    });
    setEvalResult(res);
  };

  const zoneColor = (cat) => {
    if (cat === 'Critical') return '#ef4444';
    if (cat === 'High') return '#f97316';
    if (cat === 'Medium') return '#eab308';
    return '#22d3ee';
  };

  return (
    <div className="space-y-6">
      {/* Controls & Layer Toggles */}
      <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <MapPinned className="w-4 h-4 text-cyan-400" /> Interactive GIS Map & NavIC Positioning
          </h2>
          <p className="text-xs text-slate-400">
            OpenStreetMap roads, optional ISRO Bhuvan Hazard WMS overlay, flood boundaries, hospitals, shelters & NavIC fixes.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          {Object.entries(layers).map(([key, val]) => (
            <label
              key={key}
              className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-800 cursor-pointer capitalize"
            >
              <input
                type="checkbox"
                checked={val}
                onChange={(e) => setLayers((prev) => ({ ...prev, [key]: e.target.checked }))}
                className="accent-cyan-500"
              />
              {key}
            </label>
          ))}
          <label className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-cyan-950/40 border border-cyan-500/40 text-cyan-200 cursor-pointer">
            <input
              type="checkbox"
              checked={showBhuvanWms}
              onChange={(e) => setShowBhuvanWms(e.target.checked)}
              className="accent-cyan-400"
            />
            Bhuvan WMS (`as_hz`)
          </label>
        </div>
      </div>

      {/* Leaflet GIS Map */}
      <div className="rounded-xl overflow-hidden border border-slate-800 h-[440px] relative z-10">
        <MapContainer center={[25.598, 85.154]} zoom={12} className="h-full w-full">
          <TileLayer
            attribution="&copy; OpenStreetMap contributors"
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {showBhuvanWms && (
            <WMSTileLayer
              url="https://bhuvan-ras2.nrsc.gov.in/cgi-bin/hazard.exe"
              layers="as_hz"
              format="image/png"
              transparent={true}
              opacity={0.55}
            />
          )}

          {layers.zones &&
            (mapData?.risk_zones || []).map((z) => {
              const ring = z.polygon_geojson?.coordinates?.[0] || [];
              const latLngs = ring.map(([lon, lat]) => [lat, lon]);
              const col = zoneColor(z.risk_category);
              return (
                <Polygon
                  key={z.id}
                  positions={latLngs}
                  pathOptions={{ color: col, fillColor: col, fillOpacity: 0.25, weight: 2 }}
                >
                  <Popup>
                    <div className="text-xs space-y-1">
                      <div className="font-bold">{z.zone_name}</div>
                      <div>
                        Risk: <b>{z.risk_score}/100</b> ({z.risk_category})
                      </div>
                    </div>
                  </Popup>
                </Polygon>
              );
            })}

          {layers.routes &&
            (mapData?.routes || []).map((r) => {
              const coords = (r.geojson?.coordinates || []).map(([lon, lat]) => [lat, lon]);
              return (
                <Polyline
                  key={r.id}
                  positions={coords}
                  pathOptions={{ color: '#22d3ee', weight: 4, dashArray: '6 6' }}
                >
                  <Popup>
                    <div className="text-xs">Recommended Route ({r.route_status})</div>
                  </Popup>
                </Polyline>
              );
            })}

          {layers.facilities &&
            (mapData?.facilities || []).map((f) => (
              <CircleMarker
                key={`fac-${f.id}`}
                center={[f.latitude, f.longitude]}
                radius={8}
                pathOptions={{
                  color: f.facility_type === 'hospital' ? '#ef4444' : f.facility_type === 'shelter' ? '#10b981' : '#f59e0b',
                  fillOpacity: 0.85,
                }}
              >
                <Popup>
                  <div className="text-xs space-y-1">
                    <div className="font-bold">{f.name}</div>
                    <div className="capitalize">Type: {f.facility_type.replace('_', ' ')}</div>
                    <div>Available Beds/Cap: {f.available_beds}/{f.capacity}</div>
                    <div>Road Accessible: {f.accessible_by_road ? 'Yes' : 'Flooded / Restricted'}</div>
                  </div>
                </Popup>
              </CircleMarker>
            ))}

          {layers.detections &&
            (mapData?.detections || []).map((d) => (
              <CircleMarker
                key={`det-${d.id}`}
                center={[d.latitude, d.longitude]}
                radius={5}
                pathOptions={{ color: '#38bdf8', fillColor: '#22d3ee', fillOpacity: 0.9 }}
              >
                <Popup>
                  <div className="text-xs space-y-1">
                    <div className="font-bold uppercase">{d.object_class}</div>
                    <div>Confidence: {(d.confidence * 100).toFixed(1)}%</div>
                    <div>Uncertainty: ±{d.positional_uncertainty_m} m</div>
                    <div className="text-[10px] text-slate-400">{d.georef_method}</div>
                  </div>
                </Popup>
              </CircleMarker>
            ))}

          {layers.resources &&
            (mapData?.rescue_resources || []).map((res) => (
              <CircleMarker
                key={`res-${res.id}`}
                center={[res.latitude, res.longitude]}
                radius={6}
                pathOptions={{ color: '#a855f7', fillColor: '#c084fc', fillOpacity: 0.8 }}
              >
                <Popup>
                  <div className="text-xs">
                    <div className="font-bold">{res.unit_name}</div>
                    <div>Qty: {res.quantity_available} ({res.resource_type})</div>
                  </div>
                </Popup>
              </CircleMarker>
            ))}
        </MapContainer>
      </div>

      {/* NavIC Receiver Ingestion + 10m Georef Accuracy Evaluation */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <form onSubmit={handleNavicSubmit} className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
              <Navigation className="w-4 h-4 text-cyan-400" /> NavIC / Multi-GNSS Telemetry Ingestion
            </h3>
            <span className="text-[10px] font-mono text-amber-300 bg-amber-500/10 px-2 py-0.5 rounded">
              Strict GI / Hardware Proof Check
            </span>
          </div>
          <p className="text-[11px] text-slate-400">
            NavIC is a positioning constellation, not an imagery provider. Standard GPS (`$GPGGA`) is never labeled NavIC unless `$GI*` NMEA or NavIC receiver evidence is verified.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
            <input
              value={receiverModel}
              onChange={(e) => setReceiverModel(e.target.value)}
              placeholder="Receiver model"
              className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
            />
            <select
              value={constellation}
              onChange={(e) => setConstellation(e.target.value)}
              className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
            >
              <option value="NavIC+Multi-GNSS">NavIC+Multi-GNSS</option>
              <option value="GPS">Standard GPS</option>
              <option value="Multi-GNSS">Multi-Constellation GNSS</option>
            </select>
          </div>
          <textarea
            rows={2}
            value={nmeaInput}
            onChange={(e) => setNmeaInput(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100 font-mono text-[11px]"
          />
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-xs font-medium text-white"
          >
            Validate & Record GNSS Fix
          </button>

          {navicError && <div className="text-xs text-red-400">{navicError}</div>}
          {navicResult && (
            <div
              className={`p-3 rounded-lg border text-xs space-y-1 ${
                navicResult.navic_verified
                  ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-200'
                  : 'bg-amber-500/10 border-amber-500/30 text-amber-200'
              }`}
            >
              <div className="font-semibold flex items-center gap-1.5">
                {navicResult.navic_verified ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}
                {navicResult.constellation} (±{navicResult.reported_accuracy_m} m)
              </div>
              <div>{navicResult.provenance_note}</div>
            </div>
          )}
        </form>

        {/* 10m Target Georeferencing Evaluation */}
        <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
              <Target className="w-4 h-4 text-cyan-400" /> Georeferencing Error Evaluation (10m Target)
            </h3>
            <button
              onClick={handleRunAccuracyEval}
              className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-medium text-white"
            >
              Evaluate Against GCPs
            </button>
          </div>
          <p className="text-xs text-slate-400">
            Validates pinhole-camera + NavIC/GNSS ground projection against known Ground Control Point (GCP) coordinates to measure mean positional error vs the 10-metre target.
          </p>

          {evalResult ? (
            <div className="space-y-2.5 text-xs">
              <div className="grid grid-cols-3 gap-2">
                <div className="p-2.5 rounded bg-slate-900 border border-slate-800">
                  <div className="text-slate-400">Mean Error</div>
                  <div className="font-mono text-base font-bold text-emerald-300">
                    {evalResult.mean_positional_error_m} m
                  </div>
                </div>
                <div className="p-2.5 rounded bg-slate-900 border border-slate-800">
                  <div className="text-slate-400">RMSE</div>
                  <div className="font-mono text-base font-bold text-cyan-300">{evalResult.rmse_m} m</div>
                </div>
                <div className="p-2.5 rounded bg-slate-900 border border-slate-800">
                  <div className="text-slate-400">10m Target</div>
                  <div className="font-mono text-base font-bold text-slate-100">
                    {evalResult.meets_10m_target ? 'PASS' : 'EXCEEDS'}
                  </div>
                </div>
              </div>
              <div className="space-y-1">
                {evalResult.gcp_results.map((g, i) => (
                  <div key={i} className="flex justify-between px-2.5 py-1.5 rounded bg-slate-900/70 font-mono text-[11px]">
                    <span className="text-slate-300">{g.label}</span>
                    <span className={g.within_10m_target ? 'text-emerald-400' : 'text-red-400'}>
                      {g.error_m} m
                    </span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800 text-xs text-slate-400">
              Click <b>Evaluate Against GCPs</b> to compute pinhole projection error against benchmark reference coordinates.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
