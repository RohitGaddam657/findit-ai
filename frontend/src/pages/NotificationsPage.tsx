import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bell, CheckCheck, Mail, Sparkles } from 'lucide-react';
import { apiFetch } from '../api';
import { NotificationItem } from '../types';
import { useAuth } from '../context/AuthContext';

export const NotificationsPage: React.FC = () => {
  const { refreshNotifications } = useAuth();
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await apiFetch<NotificationItem[]>('/api/notifications');
      setItems(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: number) => {
    await apiFetch(`/api/notifications/${id}/read`, { method: 'POST' });
    setItems((prev) => prev.map((n) => (n.notification_id === id ? { ...n, read_status: true } : n)));
    refreshNotifications();
  };

  const markAllRead = async () => {
    await apiFetch('/api/notifications/read-all', { method: 'POST' });
    setItems((prev) => prev.map((n) => ({ ...n, read_status: true })));
    refreshNotifications();
  };

  const filtered = items.filter((n) => (filter === 'all' ? true : n.notification_type === filter));

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white flex items-center gap-2.5">
            <Bell className="w-7 h-7 text-electric-400" />
            Notifications & Alerts
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Dispatched autonomously by the Notification Agent via WebSocket and simulated email/SMS channels.
          </p>
        </div>
        <button
          type="button"
          onClick={markAllRead}
          className="px-4 py-2 rounded-xl bg-white/10 hover:bg-white/15 text-xs font-semibold text-white flex items-center gap-1.5"
        >
          <CheckCheck className="w-4 h-4 text-electric-400" />
          Mark All Read
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          { id: 'all', label: 'All' },
          { id: 'new_match', label: 'New Matches' },
          { id: 'verification_required', label: 'Verification Requests' },
          { id: 'verification_result', label: 'Verification Results' },
          { id: 'recovery_update', label: 'Recovery Updates' },
          { id: 'collection_reminder', label: 'Reminders' },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setFilter(t.id)}
            className={`px-3 py-1.5 rounded-xl text-xs font-medium ${
              filter === t.id
                ? 'bg-electric-500/25 text-electric-400 border border-electric-500/40'
                : 'bg-white/5 text-slate-400 hover:text-white'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-400">Loading notifications...</div>
      ) : filtered.length === 0 ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-400">No notifications in this category.</div>
      ) : (
        <div className="space-y-3">
          {filtered.map((n) => (
            <div
              key={n.notification_id}
              className={`glass-card rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                !n.read_status ? 'border-electric-400/45' : 'opacity-80'
              }`}
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-white">
                    <Sparkles className="w-3.5 h-3.5 text-electric-400" />
                    {n.title}
                  </span>
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-white/10 text-slate-300 flex items-center gap-1">
                    <Mail className="w-2.5 h-2.5" />
                    {n.channel}
                  </span>
                  {!n.read_status && <span className="w-2 h-2 rounded-full bg-electric-400" />}
                </div>
                <p className="text-xs text-slate-300">{n.message}</p>
                <span className="block text-[10px] text-slate-500">{new Date(n.created_at).toLocaleString()}</span>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {n.related_match_id && (
                  <Link
                    to={`/verification/${n.related_match_id}`}
                    className="px-3 py-1.5 rounded-xl bg-electric-500/20 text-electric-400 text-xs font-semibold hover:bg-electric-500/30"
                  >
                    Open Match
                  </Link>
                )}
                {!n.read_status && (
                  <button
                    type="button"
                    onClick={() => markRead(n.notification_id)}
                    className="px-3 py-1.5 rounded-xl bg-white/10 text-xs text-slate-200 hover:bg-white/15"
                  >
                    Mark Read
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
