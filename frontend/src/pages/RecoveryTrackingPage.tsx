import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  Calendar,
  CheckCircle2,
  Lock,
  MapPin,
  MessageSquare,
  PackageCheck,
  Send,
  ShieldCheck,
} from 'lucide-react';
import { apiFetch } from '../api';
import { useAuth } from '../context/AuthContext';
import { RecoveryCase } from '../types';

const STAGES = [
  { key: 'match_identified', label: 'Match Identified' },
  { key: 'verification_pending', label: 'Verification Pending' },
  { key: 'ownership_verified', label: 'Ownership Verified' },
  { key: 'recovery_scheduled', label: 'Recovery Scheduled' },
  { key: 'awaiting_collection', label: 'Awaiting Collection' },
  { key: 'recovered', label: 'Successfully Recovered' },
];

export const RecoveryTrackingPage: React.FC = () => {
  const { matchId } = useParams<{ matchId?: string }>();
  const { user } = useAuth();

  const [cases, setCases] = useState<RecoveryCase[]>([]);
  const [selectedMatchId, setSelectedMatchId] = useState<number | null>(matchId ? Number(matchId) : null);
  const [activeCase, setActiveCase] = useState<RecoveryCase | null>(null);
  const [meetingLocation, setMeetingLocation] = useState('');
  const [scheduledAt, setScheduledAt] = useState(() => new Date(Date.now() + 86400000).toISOString().slice(0, 16));
  const [chatText, setChatText] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadCases = async () => {
    setLoading(true);
    try {
      const list = await apiFetch<RecoveryCase[]>('/api/recoveries');
      setCases(list);
      const targetId = selectedMatchId || (list.length > 0 ? list[0].match_id : null);
      if (targetId) {
        setSelectedMatchId(targetId);
        const detail = list.find((c) => c.match_id === targetId) || null;
        setActiveCase(detail);
        if (detail) {
          setMeetingLocation(detail.suggested_location || detail.meeting_spot_options[0] || '');
        }
      }
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCases();
  }, []);

  useEffect(() => {
    if (!selectedMatchId) return;
    const found = cases.find((c) => c.match_id === selectedMatchId);
    if (found) {
      setActiveCase(found);
      setMeetingLocation(found.suggested_location || found.meeting_spot_options[0] || '');
    }
  }, [selectedMatchId, cases]);

  const handleSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeCase) return;
    setError(null);
    try {
      const updated = await apiFetch<RecoveryCase>(`/api/recoveries/${activeCase.match_id}/schedule`, {
        method: 'POST',
        body: JSON.stringify({
          suggested_location: meetingLocation,
          scheduled_at: new Date(scheduledAt).toISOString(),
        }),
      });
      setCases((prev) => prev.map((c) => (c.match_id === updated.match_id ? updated : c)));
      setActiveCase(updated);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeCase || !chatText.trim()) return;
    setError(null);
    try {
      const updated = await apiFetch<RecoveryCase>(`/api/recoveries/${activeCase.match_id}/messages`, {
        method: 'POST',
        body: JSON.stringify({ message: chatText }),
      });
      setChatText('');
      setCases((prev) => prev.map((c) => (c.match_id === updated.match_id ? updated : c)));
      setActiveCase(updated);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleToggleConsent = async (consent: boolean) => {
    if (!activeCase) return;
    try {
      const updated = await apiFetch<RecoveryCase>(`/api/recoveries/${activeCase.match_id}/consent`, {
        method: 'POST',
        body: JSON.stringify({ consent_contact: consent }),
      });
      setCases((prev) => prev.map((c) => (c.match_id === updated.match_id ? updated : c)));
      setActiveCase(updated);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleConfirmRecovery = async () => {
    if (!activeCase) return;
    setError(null);
    try {
      const updated = await apiFetch<RecoveryCase>(`/api/recoveries/${activeCase.match_id}/confirm`, {
        method: 'POST',
      });
      setCases((prev) => prev.map((c) => (c.match_id === updated.match_id ? updated : c)));
      setActiveCase(updated);
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (loading) {
    return <div className="max-w-6xl mx-auto px-4 py-12 text-center text-slate-400">Loading Recovery Coordination...</div>;
  }

  const stageIdx = activeCase ? STAGES.findIndex((s) => s.key === activeCase.recovery_status) : 0;
  const isOwner = activeCase?.lost_item?.user_id === user?.user_id;
  const myConsent = isOwner ? activeCase?.owner_consent_contact : activeCase?.finder_consent_contact;
  const myConfirmed = isOwner ? activeCase?.owner_confirmed : activeCase?.finder_confirmed;

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold text-white flex items-center gap-2.5">
          <PackageCheck className="w-7 h-7 text-electric-400" />
          Recovery Tracking & Safe Coordination
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Coordinated by Recovery Coordination Agent. Personal contact info remains masked unless both users consent.
        </p>
      </div>

      {cases.length > 0 && (
        <div className="glass-card rounded-2xl p-4 flex flex-wrap items-center gap-3">
          <span className="text-xs font-medium text-slate-300">Active Case:</span>
          <select
            value={selectedMatchId || ''}
            onChange={(e) => setSelectedMatchId(Number(e.target.value))}
            className="flex-1 min-w-[260px] px-3 py-2 rounded-xl bg-navy-950/90 border border-white/15 text-xs text-white"
          >
            {cases.map((c) => (
              <option key={c.match_id} value={c.match_id}>
                Match #{c.match_id}: {c.lost_item?.item_name} — {c.recovery_status.replace('_', ' ').toUpperCase()}
              </option>
            ))}
          </select>
        </div>
      )}

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-200">{error}</div>
      )}

      {!activeCase ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-400">
          No recovery workflows active for your account yet.
        </div>
      ) : (
        <div className="space-y-6">
          {/* 6-Stage Progress Stepper */}
          <div className="glass-card rounded-3xl p-6">
            <h2 className="text-sm font-semibold text-white mb-5">Recovery Pipeline Progress</h2>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
              {STAGES.map((st, idx) => {
                const done = idx <= stageIdx;
                return (
                  <div
                    key={st.key}
                    className={`p-3 rounded-2xl border text-center transition-all ${
                      done
                        ? 'bg-electric-500/15 border-electric-400/50 text-white'
                        : 'bg-navy-950/60 border-white/10 text-slate-500'
                    }`}
                  >
                    <div
                      className={`w-6 h-6 rounded-full mx-auto mb-2 flex items-center justify-center text-xs font-bold ${
                        done ? 'bg-electric-500 text-white' : 'bg-white/10 text-slate-400'
                      }`}
                    >
                      {done ? '✓' : idx + 1}
                    </div>
                    <div className="text-[11px] font-medium leading-tight">{st.label}</div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Scheduling & Dual Confirmation */}
            <div className="lg:col-span-6 space-y-6">
              <form onSubmit={handleSchedule} className="glass-card rounded-3xl p-6 space-y-4">
                <h3 className="font-semibold text-white flex items-center gap-2 text-sm">
                  <MapPin className="w-4 h-4 text-electric-400" />
                  Safe Public Meetup Location & Schedule
                </h3>
                <div>
                  <label className="block text-xs text-slate-300 mb-1.5">AI-Recommended Safe Public Hub</label>
                  <select
                    value={meetingLocation}
                    onChange={(e) => setMeetingLocation(e.target.value)}
                    className="w-full px-3 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-xs text-white"
                  >
                    {activeCase.meeting_spot_options.map((spot) => (
                      <option key={spot} value={spot}>
                        {spot}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1.5">Date & Time</label>
                  <div className="relative">
                    <Calendar className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                    <input
                      type="datetime-local"
                      value={scheduledAt}
                      onChange={(e) => setScheduledAt(e.target.value)}
                      className="w-full pl-9 pr-3 py-2 rounded-xl bg-navy-950/90 border border-white/15 text-xs text-white"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  disabled={activeCase.recovery_status === 'recovered'}
                  className="w-full glow-gradient-btn py-2.5 rounded-xl text-xs font-semibold text-white disabled:opacity-50"
                >
                  Save Safe Handoff Schedule
                </button>
              </form>

              {/* Privacy Consent & Dual Confirmation */}
              <div className="glass-card rounded-3xl p-6 space-y-4">
                <h3 className="font-semibold text-white flex items-center gap-2 text-sm">
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  Privacy Consent & Handoff Confirmation
                </h3>

                <div className="p-3.5 rounded-2xl bg-navy-950/70 border border-white/10 space-y-2 text-xs">
                  <label className="flex items-center gap-2 text-slate-200 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(myConsent)}
                      onChange={(e) => handleToggleConsent(e.target.checked)}
                      className="accent-electric-500"
                    />
                    <span>I consent to reveal my contact email once the other party also consents.</span>
                  </label>
                  {activeCase.shared_contacts ? (
                    <div className="p-2.5 rounded-xl bg-emerald-500/15 border border-emerald-500/35 text-emerald-200 space-y-1">
                      <div className="font-semibold">Mutual Consent Active — Direct Contacts:</div>
                      <div>Owner: {activeCase.shared_contacts.owner_name} ({activeCase.shared_contacts.owner_email})</div>
                      <div>Finder: {activeCase.shared_contacts.finder_name} ({activeCase.shared_contacts.finder_email})</div>
                    </div>
                  ) : (
                    <div className="flex items-center gap-1.5 text-slate-400">
                      <Lock className="w-3.5 h-3.5" />
                      <span>Personal contact details remain hidden until both users consent.</span>
                    </div>
                  )}
                </div>

                <div className="flex items-center justify-between text-xs text-slate-300">
                  <span>Owner Confirmed: {activeCase.owner_confirmed ? '✅ Yes' : '⏳ Pending'}</span>
                  <span>Finder Confirmed: {activeCase.finder_confirmed ? '✅ Yes' : '⏳ Pending'}</span>
                </div>

                {activeCase.recovery_status === 'recovered' ? (
                  <div className="p-3 rounded-xl bg-emerald-500/20 border border-emerald-500/40 text-emerald-200 text-xs font-semibold flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4" />
                    Case Closed: Item Marked RECOVERED!
                  </div>
                ) : (
                  <button
                    type="button"
                    disabled={Boolean(myConfirmed)}
                    onClick={handleConfirmRecovery}
                    className="w-full py-3 rounded-xl text-xs font-semibold bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 hover:bg-emerald-500/30 disabled:opacity-50"
                  >
                    {myConfirmed ? 'You Confirmed Handoff (Waiting for Other Party)' : 'Confirm Item Successfully Recovered'}
                  </button>
                )}
              </div>
            </div>

            {/* Privacy-Preserving Relay Chat */}
            <div className="lg:col-span-6 glass-card rounded-3xl p-6 flex flex-col h-[480px]">
              <h3 className="font-semibold text-white flex items-center gap-2 text-sm pb-3 border-b border-white/10">
                <MessageSquare className="w-4 h-4 text-violet-400" />
                Anonymous Safe-Relay Communication
              </h3>

              <div className="flex-1 overflow-y-auto py-4 space-y-3">
                {activeCase.messages.length === 0 ? (
                  <p className="text-xs text-slate-400 text-center pt-10">
                    No messages yet. Coordinate meetup timing here without exposing personal phone numbers.
                  </p>
                ) : (
                  activeCase.messages.map((m, idx) => {
                    const mine = m.sender_id === user?.user_id;
                    return (
                      <div key={idx} className={`flex flex-col ${mine ? 'items-end' : 'items-start'}`}>
                        <span className="text-[10px] text-slate-400 mb-1">{m.sender_name}</span>
                        <div
                          className={`max-w-[82%] px-3.5 py-2.5 rounded-2xl text-xs ${
                            mine ? 'bg-electric-600/40 border border-electric-400/40 text-white' : 'bg-navy-950/90 border border-white/10 text-slate-200'
                          }`}
                        >
                          {m.text}
                        </div>
                      </div>
                    );
                  })
                )}
              </div>

              <form onSubmit={handleSendMessage} className="pt-3 border-t border-white/10 flex gap-2">
                <input
                  type="text"
                  value={chatText}
                  onChange={(e) => setChatText(e.target.value)}
                  placeholder="Message safely via FindIt Relay..."
                  className="flex-1 px-3.5 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-xs text-white focus:outline-none focus:border-electric-400"
                />
                <button
                  type="submit"
                  className="glow-gradient-btn px-4 py-2.5 rounded-xl text-xs font-semibold text-white flex items-center gap-1"
                >
                  <Send className="w-3.5 h-3.5" />
                  Send
                </button>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
