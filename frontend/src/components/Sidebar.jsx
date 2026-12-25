import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  Building2,
  Cpu,
  Navigation,
  ShieldAlert,
  ShieldCheck,
  X,
} from 'lucide-react';

const NAV_ITEMS = [
  { to: '/', label: 'Command Center', icon: Activity },
  { to: '/routing', label: 'Intelligent Routing', icon: Navigation },
  { to: '/municipal', label: 'Municipal Intelligence', icon: Building2 },
  { to: '/rider', label: 'Rider Safety', icon: ShieldAlert },
  { to: '/sensors', label: 'Sensor Intelligence', icon: Cpu },
];

export default function Sidebar({ open, onClose, connected, version }) {
  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-stride-border bg-stride-surface transition-transform duration-200 lg:sticky lg:top-0 lg:h-screen lg:shrink-0 lg:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between border-b border-stride-border px-4 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-stride-gold/50 bg-stride-gold/15 text-stride-gold-light">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <div className="text-base font-bold tracking-wider text-stride-gold-light">STRIDE</div>
              <div className="text-[10px] leading-tight text-slate-300">
                Road Integrity Platform
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-semibold transition-colors ${
                  isActive
                    ? 'bg-stride-gold text-stride-bg shadow-sm'
                    : 'text-stone-300 hover:bg-stride-navy hover:text-stride-gold-light'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-stride-border bg-stride-gold/10 p-4 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-slate-400">Backend API</span>
            <span
              className={`inline-flex items-center gap-1.5 font-medium ${
                connected ? 'text-emerald-400' : 'text-red-400'
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  connected ? 'bg-emerald-400' : 'bg-red-400'
                }`}
              />
              {connected ? 'Connected' : 'Offline'}
            </span>
          </div>
          <div className="mt-2 flex items-center justify-between text-slate-400">
            <span>System Mode</span>
            <span className="text-slate-200">Simulation</span>
          </div>
          <div className="mt-2 flex items-center justify-between text-slate-500">
            <span>Version</span>
            <span>v{version}</span>
          </div>
        </div>
      </aside>
    </>
  );
}
