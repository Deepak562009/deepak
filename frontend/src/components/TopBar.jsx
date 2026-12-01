import React, { useState } from 'react';
import { Menu, ShieldCheck, LogOut, Radio, Lock } from 'lucide-react';
import { api, clearStoredAuth } from '../api/client';

export default function TopBar({ title, user, onAuthChange, onOpenMobileNav, activeDisaster, setActiveDisaster }) {
  const [showLogin, setShowLogin] = useState(false);
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('BhuvanAdmin#2026');
  const [err, setErr] = useState('');

  const handleDemoAuth = async () => {
    setErr('');
    try {
      const auth = await api.demoLogin();
      onAuthChange(auth);
      setShowLogin(false);
    } catch (e) {
      setErr(e.message);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setErr('');
    try {
      const auth = await api.login(username, password);
      onAuthChange(auth);
      setShowLogin(false);
    } catch (e2) {
      setErr(e2.message);
    }
  };

  return (
    <header className="sticky top-0 z-30 bg-[#080f1f]/95 backdrop-blur border-b border-slate-800/80 px-4 lg:px-6 py-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            onClick={onOpenMobileNav}
            className="lg:hidden p-2 rounded-lg bg-slate-900 border border-slate-800 text-slate-300"
            aria-label="Open navigation"
          >
            <Menu className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-base lg:text-lg font-semibold text-slate-100 tracking-tight">{title}</h1>
            <p className="text-xs text-slate-400">
              From Space Intelligence to Ground-Level Rescue · ISRO Bhuvan & Agentic AI EOC
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs">
            <Radio className="w-3.5 h-3.5 text-emerald-400" />
            <span className="text-slate-400">Module:</span>
            <select
              value={activeDisaster}
              onChange={(e) => setActiveDisaster(e.target.value)}
              className="bg-transparent text-cyan-300 font-medium focus:outline-none"
            >
              <option value="flood" className="bg-slate-900">Flood (Active)</option>
              <option value="cyclone" className="bg-slate-900">Cyclone (Extensible)</option>
              <option value="earthquake" className="bg-slate-900">Earthquake (Extensible)</option>
            </select>
          </div>

          {user ? (
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-xs">
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              <div className="hidden md:block">
                <span className="text-slate-200 font-medium">{user.full_name}</span>
                <span className="ml-1.5 text-emerald-400 font-mono uppercase text-[10px]">[{user.role}]</span>
              </div>
              <button
                onClick={() => {
                  clearStoredAuth();
                  onAuthChange(null);
                }}
                className="ml-1 text-slate-400 hover:text-red-400"
                title="Sign out"
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <button
                onClick={handleDemoAuth}
                className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-xs font-medium text-white transition"
              >
                Quick Demo Operator Sign-In
              </button>
              <button
                onClick={() => setShowLogin((v) => !v)}
                className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 flex items-center gap-1"
              >
                <Lock className="w-3.5 h-3.5" /> Admin
              </button>
            </div>
          )}
        </div>
      </div>

      {showLogin && !user && (
        <form
          onSubmit={handleLogin}
          className="mt-3 p-3 rounded-lg bg-slate-900 border border-slate-700 flex flex-wrap items-center gap-2 text-xs"
        >
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="Username"
            className="px-2.5 py-1.5 rounded bg-slate-950 border border-slate-700 text-slate-100"
          />
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Password"
            className="px-2.5 py-1.5 rounded bg-slate-950 border border-slate-700 text-slate-100"
          />
          <button type="submit" className="px-3 py-1.5 rounded bg-blue-600 hover:bg-blue-500 text-white font-medium">
            Authenticate
          </button>
          {err && <span className="text-red-400">{err}</span>}
        </form>
      )}
    </header>
  );
}
