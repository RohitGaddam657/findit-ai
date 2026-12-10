import React, { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  ShieldAlert,
  Sliders,
  Users,
} from 'lucide-react';
import { apiFetch } from '../api';
import { AgentEvent, Item, User } from '../types';

interface AdminOverview {
  ai_mode: string;
  metrics: {
    total_users: number;
    lost_reports: number;
    found_reports: number;
    ai_matches: number;
    verified_claims: number;
    recovered_items: number;
    suspicious_activities: number;
    high_confidence_rate: number;
  };
  category_breakdown: Array<{ category: string; count: number }>;
  flagged_items: Item[];
  escalated_verifications: Array<{
    verification_id: number;
    match_id: number;
    item_name: string;
    claimant_email: string;
    evaluation_score?: number;
    attempts: number;
    ai_reasoning?: string;
    admin_notes?: string;
  }>;
  audit_logs: Array<{
    log_id: number;
    user_id?: number;
    action: string;
    details: string;
    severity: string;
    timestamp: string;
  }>;
  agent_events: AgentEvent[];
  config: {
    image_weight: number;
    description_weight: number;
    location_weight: number;
    time_weight: number;
    very_strong_threshold: number;
    high_threshold: number;
    possible_threshold: number;
  };
}

export const AdminDashboardPage: React.FC = () => {
  const [data, setData] = useState<AdminOverview | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [cfg, setCfg] = useState<AdminOverview['config'] | null>(null);
  const [noteByVer, setNoteByVer] = useState<Record<number, string>>({});
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [ov, us] = await Promise.all([
        apiFetch<AdminOverview>('/api/admin/overview'),
        apiFetch<User[]>('/api/admin/users'),
      ]);
      setData(ov);
      setCfg(ov.config);
      setUsers(us);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleResolveDispute = async (verificationId: number, decision: 'approve' | 'reject') => {
    setError(null);
    setStatusMsg(null);
    try {
      await apiFetch(`/api/admin/verifications/${verificationId}/resolve`, {
        method: 'POST',
        body: JSON.stringify({
          decision,
          admin_notes: noteByVer[verificationId] || `Administrator ${decision}d claim after manual inspection.`,
        }),
      });
      setStatusMsg(`Verification #${verificationId} ${decision}d.`);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleUnflagItem = async (itemId: number) => {
    await apiFetch(`/api/admin/items/${itemId}/unflag`, { method: 'POST' });
    setStatusMsg(`Cleared fraud flag on Item #${itemId}.`);
    load();
  };

  const handleToggleUser = async (userId: number) => {
    try {
      await apiFetch(`/api/admin/users/${userId}/toggle-active`, { method: 'PATCH' });
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!cfg) return;
    setError(null);
    setStatusMsg(null);
    try {
      await apiFetch('/api/admin/config', {
        method: 'PUT',
        body: JSON.stringify(cfg),
      });
      setStatusMsg('AI matching weights & thresholds updated and matches recalculated.');
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  if (!data || !cfg) {
    return <div className="max-w-7xl mx-auto px-4 py-12 text-center text-slate-400">{error || 'Loading Admin Console...'}</div>;
  }

  const maxCat = Math.max(...data.category_breakdown.map((c) => c.count), 1);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold text-white flex items-center gap-2.5">
          <ShieldAlert className="w-7 h-7 text-violet-400" />
          Administrator Command Console
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Real-time database telemetry, Fraud Detection escalations, user governance, and configurable AI weights.
        </p>
      </div>

      {statusMsg && (
        <div className="p-3 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-xs text-emerald-200">{statusMsg}</div>
      )}
      {error && (
        <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-200">{error}</div>
      )}

      {/* KPI Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3">
        {[
          { label: 'Users', val: data.metrics.total_users, color: 'text-white' },
          { label: 'Lost Reports', val: data.metrics.lost_reports, color: 'text-rose-400' },
          { label: 'Found Reports', val: data.metrics.found_reports, color: 'text-emerald-400' },
          { label: 'AI Matches', val: data.metrics.ai_matches, color: 'text-electric-400' },
          { label: 'Verified Claims', val: data.metrics.verified_claims, color: 'text-sky-300' },
          { label: 'Recovered', val: data.metrics.recovered_items, color: 'text-violet-400' },
          { label: 'Suspicious', val: data.metrics.suspicious_activities, color: 'text-amber-400' },
          { label: 'High Conf. %', val: `${data.metrics.high_confidence_rate}%`, color: 'text-emerald-300' },
        ].map((k) => (
          <div key={k.label} className="glass-card rounded-2xl p-3.5">
            <div className={`text-xl font-display font-bold ${k.color}`}>{k.val}</div>
            <div className="text-[11px] text-slate-400 mt-0.5">{k.label}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Escalated Verification Disputes */}
        <div className="lg:col-span-7 glass-card rounded-3xl p-6 space-y-4">
          <h2 className="font-semibold text-white flex items-center gap-2 text-sm">
            <AlertTriangle className="w-4 h-4 text-amber-400" />
            Escalated Ownership Disputes & Fraud Queue ({data.escalated_verifications.length + data.flagged_items.length})
          </h2>

          {data.escalated_verifications.length === 0 && data.flagged_items.length === 0 ? (
            <div className="p-6 rounded-2xl bg-navy-950/60 text-xs text-slate-400 text-center">
              All claims and reports are currently clear.
            </div>
          ) : (
            <div className="space-y-3">
              {data.escalated_verifications.map((ev) => (
                <div key={ev.verification_id} className="p-4 rounded-2xl bg-navy-950/80 border border-amber-500/35 space-y-3">
                  <div className="flex flex-wrap justify-between gap-2 text-xs">
                    <span className="font-semibold text-white">
                      Verification #{ev.verification_id} — {ev.item_name} (Match #{ev.match_id})
                    </span>
                    <span className="text-amber-300">
                      Claimant: {ev.claimant_email} • Score: {ev.evaluation_score ?? 0}% • Attempts: {ev.attempts}
                    </span>
                  </div>
                  {ev.ai_reasoning && <p className="text-[11px] text-slate-300">{ev.ai_reasoning}</p>}
                  <input
                    type="text"
                    value={noteByVer[ev.verification_id] || ''}
                    onChange={(e) => setNoteByVer((p) => ({ ...p, [ev.verification_id]: e.target.value }))}
                    placeholder="Admin resolution notes..."
                    className="w-full px-3 py-2 rounded-xl bg-navy-900 border border-white/15 text-xs text-white"
                  />
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => handleResolveDispute(ev.verification_id, 'approve')}
                      className="px-3.5 py-1.5 rounded-xl bg-emerald-500/20 text-emerald-300 text-xs font-semibold hover:bg-emerald-500/30"
                    >
                      Approve Ownership
                    </button>
                    <button
                      type="button"
                      onClick={() => handleResolveDispute(ev.verification_id, 'reject')}
                      className="px-3.5 py-1.5 rounded-xl bg-rose-500/20 text-rose-300 text-xs font-semibold hover:bg-rose-500/30"
                    >
                      Reject Claim
                    </button>
                  </div>
                </div>
              ))}

              {data.flagged_items.map((it) => (
                <div key={it.item_id} className="p-4 rounded-2xl bg-navy-950/80 border border-rose-500/35 flex items-center justify-between gap-3">
                  <div className="text-xs">
                    <div className="font-semibold text-rose-300">Flagged Report #{it.item_id}: {it.item_name}</div>
                    <p className="text-slate-400 mt-0.5">{it.flag_reason}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleUnflagItem(it.item_id)}
                    className="px-3 py-1.5 rounded-xl bg-white/10 text-xs text-white hover:bg-white/15 shrink-0"
                  >
                    Clear Flag
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Category Analytics + AI Weights Config */}
        <div className="lg:col-span-5 space-y-6">
          <div className="glass-card rounded-3xl p-6 space-y-4">
            <h2 className="font-semibold text-white flex items-center gap-2 text-sm">
              <BarChart3 className="w-4 h-4 text-electric-400" />
              Report Distribution by Category
            </h2>
            <div className="space-y-2.5">
              {data.category_breakdown.map((c) => (
                <div key={c.category} className="text-xs">
                  <div className="flex justify-between text-slate-300 mb-1">
                    <span>{c.category}</span>
                    <span className="font-semibold text-white">{c.count}</span>
                  </div>
                  <div className="h-2 rounded-full bg-white/10 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-blue-500 to-violet-500"
                      style={{ width: `${(c.count / maxCat) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <form onSubmit={handleSaveConfig} className="glass-card rounded-3xl p-6 space-y-3">
            <h2 className="font-semibold text-white flex items-center gap-2 text-sm">
              <Sliders className="w-4 h-4 text-violet-400" />
              Configurable AI Match Weights & Thresholds
            </h2>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="text-slate-400 block mb-1">Image Weight</label>
                <input
                  type="number"
                  step="0.05"
                  value={cfg.image_weight}
                  onChange={(e) => setCfg({ ...cfg, image_weight: Number(e.target.value) })}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-navy-950 border border-white/15 text-white"
                />
              </div>
              <div>
                <label className="text-slate-400 block mb-1">Description Weight</label>
                <input
                  type="number"
                  step="0.05"
                  value={cfg.description_weight}
                  onChange={(e) => setCfg({ ...cfg, description_weight: Number(e.target.value) })}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-navy-950 border border-white/15 text-white"
                />
              </div>
              <div>
                <label className="text-slate-400 block mb-1">Location Weight</label>
                <input
                  type="number"
                  step="0.05"
                  value={cfg.location_weight}
                  onChange={(e) => setCfg({ ...cfg, location_weight: Number(e.target.value) })}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-navy-950 border border-white/15 text-white"
                />
              </div>
              <div>
                <label className="text-slate-400 block mb-1">Time Weight</label>
                <input
                  type="number"
                  step="0.05"
                  value={cfg.time_weight}
                  onChange={(e) => setCfg({ ...cfg, time_weight: Number(e.target.value) })}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-navy-950 border border-white/15 text-white"
                />
              </div>
            </div>
            <button type="submit" className="w-full glow-gradient-btn py-2.5 rounded-xl text-xs font-semibold text-white">
              Save Weights & Recalculate Matches
            </button>
          </form>
        </div>
      </div>

      {/* User Management & Audit Logs */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 glass-card rounded-3xl p-6 space-y-3">
          <h2 className="font-semibold text-white flex items-center gap-2 text-sm">
            <Users className="w-4 h-4 text-electric-400" />
            Registered Users ({users.length})
          </h2>
          <div className="space-y-2 max-h-72 overflow-y-auto">
            {users.map((u) => (
              <div key={u.user_id} className="p-3 rounded-xl bg-navy-950/70 border border-white/10 flex items-center justify-between text-xs">
                <div>
                  <div className="font-semibold text-white">
                    {u.name} <span className="text-[10px] text-violet-300 uppercase ml-1">({u.role})</span>
                  </div>
                  <div className="text-slate-400">{u.email}</div>
                </div>
                {u.role !== 'admin' ? (
                  <button
                    type="button"
                    onClick={() => handleToggleUser(u.user_id)}
                    className={`px-3 py-1 rounded-lg text-[11px] font-semibold ${
                      u.is_active ? 'bg-emerald-500/20 text-emerald-300' : 'bg-rose-500/20 text-rose-300'
                    }`}
                  >
                    {u.is_active ? 'Active' : 'Suspended'}
                  </button>
                ) : (
                  <CheckCircle2 className="w-4 h-4 text-violet-400" />
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-6 glass-card rounded-3xl p-6 space-y-3">
          <h2 className="font-semibold text-white flex items-center gap-2 text-sm">
            <Activity className="w-4 h-4 text-emerald-400" />
            Security Audit Logs
          </h2>
          <div className="space-y-2 max-h-72 overflow-y-auto">
            {data.audit_logs.map((l) => (
              <div key={l.log_id} className="p-2.5 rounded-xl bg-navy-950/70 border border-white/10 text-[11px]">
                <div className="flex justify-between text-electric-400 font-semibold">
                  <span>{l.action}</span>
                  <span className="text-slate-500">{new Date(l.timestamp).toLocaleString()}</span>
                </div>
                <p className="text-slate-300 mt-0.5">{l.details}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
