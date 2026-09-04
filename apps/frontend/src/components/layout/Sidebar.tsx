import React from 'react';
import { NavLink } from 'react-router-dom';

export default function Sidebar() {
  const links = [
    { to: '/network', label: 'Network Health' },
    { to: '/weather', label: 'Live Weather & Map' },
    { to: '/anomalies', label: 'Anomaly Feed' },
    { to: '/evidence', label: 'Evidence Detail' },
    { to: '/healing', label: 'Healing Audit' },
    { to: '/health', label: 'Sensor Health' },
    { to: '/energy', label: 'Energy Dashboard' },
    { to: '/benchmarks', label: 'Benchmark Results' },
  ];

  return (
    <aside className="w-64 bg-slate-800 border-r border-slate-700 p-4">
      <h1 className="text-xl font-bold text-sky-400 mb-6">AtmoSense AI</h1>
      <nav className="space-y-2">
        {links.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            className={({ isActive }) =>
              `block px-3 py-2 rounded text-sm font-medium transition ${
                isActive ? 'bg-sky-600 text-white' : 'text-slate-300 hover:bg-slate-700'
              }`
            }
          >
            {link.label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}
