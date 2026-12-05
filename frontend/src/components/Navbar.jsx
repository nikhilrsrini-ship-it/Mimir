import { NavLink } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';

const linkClass = ({ isActive }) =>
  `rounded-xl px-4 py-2 text-base font-semibold transition ${
    isActive ? 'bg-slate-900 text-white' : 'text-slate-700 hover:bg-slate-200'
  }`;

export default function Navbar() {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <span className="text-xl font-bold tracking-tight">Mimir</span>

        <nav className="flex items-center gap-2">
          <NavLink to="/" end className={linkClass}>
            Companion
          </NavLink>
          <NavLink to="/caregiver" className={linkClass}>
            Caregiver
          </NavLink>
        </nav>

        <span className="inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1 text-sm font-medium text-emerald-800">
          <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          100% Local &amp; Private — Offline Mode
        </span>
      </div>
    </header>
  );
}
