import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  Bell,
  Bot,
  CheckCircle2,
  FilePlus2,
  SearchCheck,
  ShieldCheck,
} from 'lucide-react';
import { apiFetch } from '../api';
import { AgentEvent, Match, NotificationItem } from '../types';
import { MatchCard } from '../components/MatchCard';
import { useAuth } from '../context/AuthContext';

interface UserDashData {
  ai_mode: string;
  summary: {
    total_lost: number;
    total_found: number;
    potential_matches: number;
    pending_verifications: number;
    recovered_items: number;
  };
  recent_matches: Match[];
  recent_notifications: NotificationItem[];
  agent_events: AgentEvent[];
}

export const UserDashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<UserDashData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<UserDashData>('/api/dashboard/user')
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="max-w-7xl mx-auto px-4 py-12 text-center text-slate-400">Loading FindIt AI Dashboard...</div>;
  }
  if (error || !data) {
    return <div className="max-w-7xl mx-auto px-4 py-12 text-center text-rose-300">{error || 'Unable to load dashboard'}</div>;
  }

  const cards = [
    { label: 'Total Lost Items', value: data.summary.total_lost, color: 'text-rose-400', border: 'border-rose-500/30' },
    { label: 'Total Found Items', value: data.summary.total_found, color: 'text-emerald-400', border: 'border-emerald-500/30' },
    { label: 'Potential Matches', value: data.summary.potential_matches, color: 'text-electric-400', border: 'border-electric-500/30' },
    { label: 'Pending Verifications', value: data.summary.pending_verifications, color: 'text-amber-400', border: 'border-amber-500/30' },
    { label: 'Recovered Items', value: data.summary.recovered_items, color: 'text-violet-400', border: 'border-violet-500/30' },
  ];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white">
            Welcome back, {user?.name}
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Real-time overview of your reports, AI matches, verifications, and autonomous agent activity.
          </p>
        </div>
        <div className="flex gap-2.5">
          <Link to="/report/lost" className="glow-gradient-btn px-4 py-2.5 rounded-xl text-xs font-semibold text-white flex items-center gap-1.5">
            <FilePlus2 className="w-4 h-4" />
            Report Lost
          </Link>
          <Link
            to="/report/found"
            className="px-4 py-2.5 rounded-xl text-xs font-semibold bg-emerald-500/20 text-emerald-300 border border-emerald-500/35 hover:bg-emerald-500/30 flex items-center gap-1.5"
          >
            <FilePlus2 className="w-4 h-4" />
            Report Found
          </Link>
        </div>
      </div>

      {/* 5 Metric Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
        {cards.map((c) => (
          <div key={c.label} className={`glass-card rounded-2xl p-4 border ${c.border}`}>
            <div className={`text-3xl font-display font-bold ${c.color}`}>{c.value}</div>
            <div className="text-xs text-slate-400 mt-1">{c.label}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Potential Matches */}
        <div className="lg:col-span-8 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-lg font-semibold text-white flex items-center gap-2">
              <SearchCheck className="w-5 h-5 text-electric-400" />
              Your AI-Suggested Matches
            </h2>
            <Link to="/matches" className="text-xs text-electric-400 hover:underline">
              View All →
            </Link>
          </div>
          {data.recent_matches.length === 0 ? (
            <div className="glass-card rounded-2xl p-8 text-center text-sm text-slate-400">
              No matches yet. Submit a lost or found report and our Matching Agent will score candidates automatically.
            </div>
          ) : (
            data.recent_matches.map((m) => <MatchCard key={m.match_id} match={m} />)
          )}
        </div>

        {/* Notifications + Agent Feed */}
        <div className="lg:col-span-4 space-y-6">
          <div className="glass-card rounded-2xl p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-white text-sm flex items-center gap-2">
                <Bell className="w-4 h-4 text-electric-400" />
                Recent Notifications
              </h3>
              <Link to="/notifications" className="text-xs text-electric-400 hover:underline">
                All
              </Link>
            </div>
            <div className="space-y-2.5">
              {data.recent_notifications.length === 0 ? (
                <p className="text-xs text-slate-400">No recent alerts.</p>
              ) : (
                data.recent_notifications.map((n) => (
                  <div
                    key={n.notification_id}
                    className={`p-3 rounded-xl border text-xs ${
                      n.read_status ? 'bg-navy-950/50 border-white/5 text-slate-400' : 'bg-electric-500/10 border-electric-500/30 text-slate-200'
                    }`}
                  >
                    <div className="font-semibold text-white">{n.title}</div>
                    <p className="mt-0.5 line-clamp-2">{n.message}</p>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="glass-card rounded-2xl p-5 space-y-3">
            <h3 className="font-semibold text-white text-sm flex items-center gap-2">
              <Bot className="w-4 h-4 text-violet-400" />
              Autonomous Agent Stream
            </h3>
            <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
              {data.agent_events.map((ev) => (
                <div key={ev.event_id} className="p-2.5 rounded-xl bg-navy-950/70 border border-white/10 text-[11px]">
                  <div className="flex items-center justify-between text-violet-300 font-semibold">
                    <span className="flex items-center gap-1">
                      <Activity className="w-3 h-3" />
                      {ev.agent_name}
                    </span>
                    <span className="text-[10px] text-slate-500">
                      {new Date(ev.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  </div>
                  <p className="text-slate-300 mt-1">{ev.summary}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="glass-card rounded-2xl p-4 flex items-center justify-between text-xs">
            <div className="flex items-center gap-2 text-emerald-300">
              <ShieldCheck className="w-4 h-4" />
              <span>Encrypted Verification Active</span>
            </div>
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          </div>
        </div>
      </div>
    </div>
  );
};
