import React, { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Bell,
  Bot,
  LayoutDashboard,
  LogOut,
  Menu,
  PackageCheck,
  SearchCheck,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const Navbar: React.FC = () => {
  const { user, aiMode, unreadCount, logout, toast, clearToast } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navLinks = user
    ? [
        { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { to: '/matches', label: 'AI Matches', icon: SearchCheck },
        { to: '/verification', label: 'Verification', icon: ShieldCheck },
        { to: '/recovery', label: 'Recovery', icon: PackageCheck },
        { to: '/notifications', label: 'Alerts', icon: Bell, badge: unreadCount },
        ...(user.role === 'admin' ? [{ to: '/admin', label: 'Admin', icon: ShieldAlert }] : []),
      ]
    : [
        { to: '/matches', label: 'Live Matches', icon: SearchCheck },
      ];

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-white/10 bg-[#050816]/85 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-violet-600 flex items-center justify-center shadow-glow group-hover:scale-105 transition-transform">
              <Bot className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="font-display font-bold text-lg tracking-tight text-white leading-none flex items-center gap-2">
                FindIt <span className="text-electric-400">AI</span>
                <span className="hidden sm:inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-violet-500/20 text-violet-300 border border-violet-500/30">
                  <Sparkles className="w-2.5 h-2.5" />
                  {aiMode === 'live' ? 'Live AI' : 'Simulated AI Mode'}
                </span>
              </div>
              <p className="text-[10px] text-slate-400 hidden sm:block">Autonomous Lost & Found Network</p>
            </div>
          </Link>

          <nav className="hidden lg:flex items-center gap-1">
            {navLinks.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `relative px-3 py-2 rounded-xl text-xs font-medium flex items-center gap-1.5 transition-colors ${
                      isActive
                        ? 'bg-electric-500/20 text-electric-400 border border-electric-500/35'
                        : 'text-slate-300 hover:text-white hover:bg-white/5'
                    }`
                  }
                >
                  <Icon className="w-4 h-4" />
                  <span>{item.label}</span>
                  {item.badge ? (
                    <span className="ml-0.5 px-1.5 py-0.2 rounded-full bg-rose-500 text-white text-[10px] font-bold">
                      {item.badge}
                    </span>
                  ) : null}
                </NavLink>
              );
            })}
          </nav>

          <div className="hidden lg:flex items-center gap-2.5">
            <Link
              to="/report/lost"
              className="px-3 py-1.5 rounded-xl text-xs font-medium bg-rose-500/15 text-rose-300 border border-rose-500/30 hover:bg-rose-500/25 transition-colors"
            >
              + Report Lost
            </Link>
            <Link
              to="/report/found"
              className="px-3 py-1.5 rounded-xl text-xs font-medium bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 hover:bg-emerald-500/25 transition-colors"
            >
              + Report Found
            </Link>

            {user ? (
              <div className="flex items-center gap-2 pl-2 border-l border-white/10">
                <div className="text-right">
                  <div className="text-xs font-semibold text-white leading-tight">{user.name}</div>
                  <div className="text-[10px] text-slate-400 uppercase">{user.role}</div>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    logout();
                    navigate('/');
                  }}
                  title="Sign out"
                  className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-white/10 transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>
            ) : (
              <Link to="/auth" className="glow-gradient-btn px-4 py-2 rounded-xl text-xs font-semibold text-white">
                Sign In / Register
              </Link>
            )}
          </div>

          <button
            type="button"
            className="lg:hidden p-2 rounded-xl text-slate-300 hover:bg-white/10"
            onClick={() => setMobileOpen((o) => !o)}
          >
            {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {mobileOpen && (
          <div className="lg:hidden border-t border-white/10 bg-navy-950/95 px-4 py-3 space-y-2">
            {navLinks.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className="block px-3 py-2 rounded-xl text-sm text-slate-200 hover:bg-white/10"
              >
                {item.label} {item.badge ? `(${item.badge})` : ''}
              </Link>
            ))}
            <div className="flex gap-2 pt-2">
              <Link
                to="/report/lost"
                onClick={() => setMobileOpen(false)}
                className="flex-1 text-center py-2 rounded-xl text-xs font-medium bg-rose-500/20 text-rose-300"
              >
                Report Lost
              </Link>
              <Link
                to="/report/found"
                onClick={() => setMobileOpen(false)}
                className="flex-1 text-center py-2 rounded-xl text-xs font-medium bg-emerald-500/20 text-emerald-300"
              >
                Report Found
              </Link>
            </div>
            {user ? (
              <button
                type="button"
                onClick={() => {
                  logout();
                  setMobileOpen(false);
                  navigate('/');
                }}
                className="w-full py-2 rounded-xl text-xs text-slate-300 bg-white/5"
              >
                Sign Out ({user.email})
              </button>
            ) : (
              <Link
                to="/auth"
                onClick={() => setMobileOpen(false)}
                className="block w-full text-center glow-gradient-btn py-2 rounded-xl text-xs font-semibold text-white"
              >
                Sign In / Register
              </Link>
            )}
          </div>
        )}
      </header>

      {/* Real-time WebSocket Toast */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 max-w-sm glass-card rounded-2xl p-4 border-electric-400/50 shadow-glow animate-bounce-once">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-center gap-2 text-electric-400 text-xs font-semibold">
              <Bell className="w-4 h-4" />
              <span>{toast.title}</span>
            </div>
            <button type="button" onClick={clearToast} className="text-slate-400 hover:text-white text-xs">
              ✕
            </button>
          </div>
          <p className="mt-1 text-xs text-slate-200">{toast.message}</p>
          <Link
            to="/notifications"
            onClick={clearToast}
            className="inline-block mt-2 text-[11px] font-medium text-electric-400 hover:underline"
          >
            View Notifications →
          </Link>
        </div>
      )}
    </>
  );
};
