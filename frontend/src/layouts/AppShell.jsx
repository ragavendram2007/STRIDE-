import React, { useEffect, useState } from 'react';
import { Bell, Menu, RefreshCw } from 'lucide-react';
import { useLocation, useNavigate } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import { useBackendHealth } from '../hooks/useApi';

const ROUTE_TITLES = {
  '/': 'Command Center',
  '/routing': 'Intelligent Routing',
  '/municipal': 'Municipal Intelligence',
  '/rider': 'Rider Safety',
  '/sensors': 'Sensor Intelligence',
};

export default function AppShell({ children, onGlobalRefresh, alertCount = 0 }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [clock, setClock] = useState(() => new Date());
  const { connected, version, recheck } = useBackendHealth(30000);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const timer = setInterval(() => setClock(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const pageTitle = ROUTE_TITLES[location.pathname] || 'STRIDE Platform';

  const handleRefresh = () => {
    recheck();
    if (onGlobalRefresh) onGlobalRefresh();
  };

  return (
    <div className="flex min-h-screen bg-stride-bg text-slate-100">
      <Sidebar
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        connected={connected}
        version={version}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-stride-border bg-stride-surface/90 px-4 py-3 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-stride-border p-2 text-slate-300 hover:bg-slate-800 lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div>
              <h2 className="text-sm font-semibold text-slate-100 sm:text-base">{pageTitle}</h2>
              <p className="hidden text-[11px] text-slate-400 sm:block">
                Sub-surface Trench & Road Integrity Detection Ecosystem
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="hidden text-xs text-slate-400 md:inline">
              {clock.toLocaleDateString()} · {clock.toLocaleTimeString()}
            </span>

            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium ${
                connected
                  ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
                  : 'border-red-500/40 bg-red-500/10 text-red-300'
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  connected ? 'bg-emerald-400' : 'bg-red-400'
                }`}
              />
              <span className="hidden sm:inline">{connected ? 'Backend Online' : 'Backend Offline'}</span>
            </span>

            <button
              type="button"
              onClick={handleRefresh}
              className="inline-flex items-center gap-1.5 rounded-lg bg-stride-gold px-3 py-1.5 text-xs font-semibold text-stride-bg transition hover:bg-stride-gold-light"
              title="Refresh data"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Refresh</span>
            </button>

            <div className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen((o) => !o)}
                aria-label="Notifications"
                className="relative rounded-lg border border-stride-gold/50 bg-stride-card p-1.5 text-stride-gold-light transition hover:bg-stride-gold/15"
              >
                <Bell className="h-4 w-4" />
                {alertCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-bold text-white">
                    {alertCount}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-64 rounded-xl border border-stride-gold/50 bg-stride-surface p-3 text-xs shadow-xl">
                  <div className="font-semibold text-stride-gold-light">System Alerts</div>
                  <p className="mt-1 text-stone-300">
                    {alertCount > 0
                      ? `${alertCount} road segments currently require attention (WARNING, DANGER, or UNKNOWN).`
                      : 'All monitored segments are currently nominal.'}
                  </p>
                  <button
                    type="button"
                    onClick={() => {
                      setNotifOpen(false);
                      navigate('/');
                    }}
                    className="mt-2.5 w-full rounded-lg bg-stride-gold px-2.5 py-1.5 font-semibold text-stride-bg transition hover:bg-stride-gold-light"
                  >
                    View in Command Center
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
}
