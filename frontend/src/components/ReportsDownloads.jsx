import React, { useEffect, useState } from 'react';
import { FileDown, FileSpreadsheet, Globe, FileText, Film } from 'lucide-react';
import { api } from '../api/client';

export default function ReportsDownloads() {
  const [preview, setPreview] = useState(null);

  useEffect(() => {
    api.getReportPreview('disaster').then(setPreview);
  }, []);

  const exportItems = [
    {
      title: 'Detection Records (CSV)',
      desc: 'All detected people, vehicles, buildings with bounding boxes, confidence, lat/lon, uncertainty & timestamps.',
      href: '/api/export/csv',
      icon: FileSpreadsheet,
      btn: 'Download CSV',
    },
    {
      title: 'Geospatial Layers (GeoJSON)',
      desc: 'RFC-7946 GeoJSON FeatureCollection containing risk zones, georeferenced detections, hospitals & shelters.',
      href: '/api/export/geojson',
      icon: Globe,
      btn: 'Download GeoJSON',
    },
    {
      title: 'Disaster Assessment Report (PDF)',
      desc: 'Comprehensive PDF briefing with CV detection summary, risk zones & ISRO Bhuvan attribution.',
      href: '/api/reports?report_type=disaster&format=pdf',
      icon: FileText,
      btn: 'Download Disaster PDF',
    },
    {
      title: 'Risk Assessment Report (PDF)',
      desc: 'Transparent 0–100 multi-factor risk scores, weights, and zone classification rationale.',
      href: '/api/reports?report_type=risk&format=pdf',
      icon: FileText,
      btn: 'Download Risk PDF',
    },
    {
      title: 'Emergency Response Plan (PDF)',
      desc: 'Prioritised rescue resource plans, accessible route metrics, and human verification audit status.',
      href: '/api/reports?report_type=response&format=pdf',
      icon: FileText,
      btn: 'Download Response PDF',
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
          <FileDown className="w-4 h-4 text-cyan-400" /> Reports, GIS Exports & Annotated Video Downloads
        </h2>
        <p className="text-xs text-slate-400">
          Export verified operational data with source attribution, coordinates, and positional uncertainty.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {exportItems.map((item) => {
          const Icon = item.icon;
          return (
            <div key={item.title} className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 flex flex-col justify-between gap-4">
              <div className="space-y-1.5">
                <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
                  <Icon className="w-4 h-4 text-cyan-400" /> {item.title}
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">{item.desc}</p>
              </div>
              <a
                href={item.href}
                download
                className="inline-flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-xs font-medium text-white transition"
              >
                <FileDown className="w-3.5 h-3.5" /> {item.btn}
              </a>
            </div>
          );
        })}
      </div>

      {/* Annotated MP4 Videos */}
      <div className="rounded-xl bg-[#0c1425] border border-slate-800 p-4 space-y-3">
        <h3 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
          <Film className="w-4 h-4 text-cyan-400" /> Annotated Drone Videos (MP4)
        </h3>
        {preview?.annotated_videos?.length ? (
          <div className="space-y-2">
            {preview.annotated_videos.map((v) => (
              <div
                key={v.upload_id}
                className="flex flex-wrap items-center justify-between gap-2 px-3 py-2.5 rounded-lg bg-slate-900 border border-slate-800 text-xs"
              >
                <span className="font-mono text-slate-200">
                  Upload #{v.upload_id} · {v.filename}
                </span>
                <a
                  href={v.annotated_url}
                  download
                  className="px-3 py-1.5 rounded bg-blue-600 hover:bg-blue-500 text-white font-medium"
                >
                  Download Annotated MP4
                </a>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-400">
            No MP4 drone video has been analyzed yet. Upload an MP4 or click <b>Run Sample Patna Flood MP4</b> in the Drone Data Upload tab to generate an annotated MP4 export.
          </p>
        )}
      </div>
    </div>
  );
}
