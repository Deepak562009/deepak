import React from 'react';
import {
  LayoutDashboard,
  Satellite,
  UploadCloud,
  ScanEye,
  MapPinned,
  Cpu,
  ShieldAlert,
  Truck,
  FileDown,
  Menu,
  X,
} from 'lucide-react';

export const NAV_ITEMS = [
  { id: 'overview', label: 'Overview Dashboard', icon: LayoutDashboard },
  { id: 'satellite', label: 'Satellite – ISRO Bhuvan', icon: Satellite },
  { id: 'upload', label: 'Drone Data Upload', icon: UploadCloud },
  { id: 'detection', label: 'AI Detection & Damage', icon: ScanEye },
  { id: 'geospatial', label: 'Geospatial & NavIC', icon: MapPinned },
  { id: 'agents', label: 'Agentic AI Centre', icon: Cpu },
  { id: 'risk', label: 'Risk Assessment Centre', icon: ShieldAlert },
  { id: 'planning', label: 'Emergency Planning', icon: Truck },
  { id: 'reports', label: 'Reports & Downloads', icon: FileDown },
];

export default function Sidebar({ activePage, onSelect, mobileOpen, setMobileOpen }) {
  const navContent = (
    <div className="flex h-full flex-col bg-[#0a1120] border-r border-slate-800/90">
      <div className="flex items-center justify-between px-4 py-4 border-b border-slate-800/80">
        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-lg bg-cyan-500/15 border border-cyan-500/40 flex items-center justify-center">
            <Satellite className="w-5 h-5 text-cyan-400" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-wide text-slate-100">BHUVANRAKSHAK AI</div>
            <div className="text-[10px] font-mono uppercase tracking-wider text-cyan-400">
              Space to Rescue
            </div>
          </div>
        </div>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1.5 rounded-md text-slate-400 hover:text-white"
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <div className="px-3 py-3 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
        Command Modules
      </div>

      <nav className="flex-1 space-y-1 px-2.5 overflow-y-auto">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activePage === item.id;
          return (
            <button
              key={item.id}
              onClick={() => {
                onSelect(item.id);
                setMobileOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-left text-sm transition-colors ${
                active
                  ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 font-medium'
                  : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/50 border border-transparent'
              }`}
            >
              <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-cyan-400' : 'text-slate-400'}`} />
              <span className="truncate">{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="p-3 m-2.5 rounded-lg bg-slate-900/90 border border-slate-800 text-[11px] text-slate-400">
        <div className="flex items-center justify-between mb-1">
          <span className="font-semibold text-slate-300">Primary Disaster Focus</span>
          <span className="px-1.5 py-0.5 rounded bg-cyan-500/15 text-cyan-300 font-mono text-[10px]">
            FLOOD
          </span>
        </div>
        <p className="leading-relaxed text-slate-400">
          Modular architecture ready for Cyclone, Earthquake & Landslide plugins.
        </p>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block w-64 shrink-0 h-screen sticky top-0">{navContent}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-72 h-full">{navContent}</div>
          <div className="flex-1 bg-black/60" onClick={() => setMobileOpen(false)} />
        </div>
      )}
    </>
  );
}
