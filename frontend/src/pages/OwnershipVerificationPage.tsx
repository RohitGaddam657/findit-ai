import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, Lock, ShieldAlert, ShieldCheck } from 'lucide-react';
import { apiFetch } from '../api';
import { Match, Verification } from '../types';

export const OwnershipVerificationPage: React.FC = () => {
  const { matchId } = useParams<{ matchId?: string }>();
  const navigate = useNavigate();

  const [matches, setMatches] = useState<Match[]>([]);
  const [selectedMatchId, setSelectedMatchId] = useState<number | null>(matchId ? Number(matchId) : null);
  const [selectedMatch, setSelectedMatch] = useState<Match | null>(null);
  const [verification, setVerification] = useState<Verification | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<Match[]>('/api/matches')
      .then((list) => {
        setMatches(list);
        if (!selectedMatchId && list.length > 0) {
          setSelectedMatchId(list[0].match_id);
        }
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedMatchId) return;
    setError(null);
    Promise.all([
      apiFetch<Match>(`/api/matches/${selectedMatchId}`),
      apiFetch<Verification | null>(`/api/matches/${selectedMatchId}/verify`),
    ])
      .then(([m, v]) => {
        setSelectedMatch(m);
        setVerification(v);
        setAnswers({});
      })
      .catch((e) => setError(e.message));
  }, [selectedMatchId]);

  const handleInitiate = async () => {
    if (!selectedMatchId) return;
    setSubmitting(true);
    setError(null);
    try {
      const v = await apiFetch<Verification>(`/api/matches/${selectedMatchId}/verify/initiate`, { method: 'POST' });
      setVerification(v);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitAnswers = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedMatchId || !verification) return;
    setSubmitting(true);
    setError(null);
    try {
      const payload = verification.questions.map((q) => ({
        id: q.id,
        answer: answers[q.id] || '',
      }));
      const res = await apiFetch<Verification>(`/api/matches/${selectedMatchId}/verify/submit`, {
        method: 'POST',
        body: JSON.stringify({ answers: payload }),
      });
      setVerification(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleEscalate = async () => {
    if (!selectedMatchId) return;
    setSubmitting(true);
    try {
      const res = await apiFetch<Verification>(`/api/matches/${selectedMatchId}/verify/escalate`, { method: 'POST' });
      setVerification(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="max-w-5xl mx-auto px-4 py-12 text-center text-slate-400">Loading Verification Agent...</div>;
  }

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold text-white flex items-center gap-2.5">
          <ShieldCheck className="w-7 h-7 text-electric-400" />
          AI Ownership Verification
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Private verification questions evaluate hidden item attributes. Confidential reporter answers are AES/Fernet-encrypted and never revealed.
        </p>
      </div>

      {/* Match Selector */}
      <div className="glass-card rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3">
        <span className="text-xs font-medium text-slate-300">Select Match Case:</span>
        <select
          value={selectedMatchId || ''}
          onChange={(e) => setSelectedMatchId(Number(e.target.value))}
          className="flex-1 min-w-[240px] px-3 py-2 rounded-xl bg-navy-950/90 border border-white/15 text-xs text-white"
        >
          {matches.map((m) => (
            <option key={m.match_id} value={m.match_id}>
              Match #{m.match_id}: {m.lost_item.item_name} ↔ {m.found_item.item_name} ({m.overall_score}%)
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-200">{error}</div>
      )}

      {selectedMatch && (
        <div className="glass-card rounded-3xl p-6 sm:p-8 space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-white/10">
            <div>
              <span className="text-xs text-electric-400 font-semibold">Match #{selectedMatch.match_id}</span>
              <h2 className="text-lg font-bold text-white">
                {selectedMatch.lost_item.item_name} ↔ {selectedMatch.found_item.item_name}
              </h2>
            </div>
            <div className="text-right">
              <div className="text-sm font-bold text-electric-400">{selectedMatch.overall_score}% AI Match</div>
              <div className="text-[11px] text-slate-400">Encrypted Challenge Protocol</div>
            </div>
          </div>

          {!verification ? (
            <div className="text-center py-8 space-y-4">
              <Lock className="w-10 h-10 text-violet-400 mx-auto" />
              <p className="text-sm text-slate-300 max-w-md mx-auto">
                Click below to have the Ownership Verification Agent generate private security questions based on hidden details.
              </p>
              <button
                type="button"
                disabled={submitting}
                onClick={handleInitiate}
                className="glow-gradient-btn px-6 py-3 rounded-xl text-xs font-semibold text-white"
              >
                {submitting ? 'Generating Questions...' : 'Initiate Verification Challenge'}
              </button>
            </div>
          ) : (
            <div className="space-y-5">
              {/* Status Banner */}
              <div
                className={`p-4 rounded-2xl border flex flex-wrap items-center justify-between gap-3 ${
                  verification.verification_status === 'passed'
                    ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-200'
                    : verification.verification_status === 'escalated'
                    ? 'bg-amber-500/15 border-amber-500/40 text-amber-200'
                    : verification.verification_status === 'failed'
                    ? 'bg-rose-500/15 border-rose-500/40 text-rose-200'
                    : 'bg-electric-500/10 border-electric-500/35 text-slate-200'
                }`}
              >
                <div className="flex items-center gap-2.5 text-sm font-semibold">
                  {verification.verification_status === 'passed' ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                  ) : verification.verification_status === 'escalated' ? (
                    <AlertTriangle className="w-5 h-5 text-amber-400" />
                  ) : (
                    <ShieldAlert className="w-5 h-5 text-electric-400" />
                  )}
                  <span className="capitalize">Status: {verification.verification_status}</span>
                </div>
                <div className="text-xs">
                  Attempts: <strong>{verification.attempts}</strong>
                  {verification.evaluation_score !== null && verification.evaluation_score !== undefined && (
                    <span className="ml-3">
                      AI Consistency Score: <strong>{verification.evaluation_score}%</strong>
                    </span>
                  )}
                </div>
              </div>

              {verification.ai_reasoning && (
                <div className="p-3.5 rounded-xl bg-navy-950/70 border border-white/10 text-xs text-slate-300">
                  {verification.ai_reasoning}
                </div>
              )}

              {verification.verification_status === 'passed' ? (
                <div className="flex flex-wrap gap-3 pt-2">
                  <Link
                    to={`/recovery/${selectedMatch.match_id}`}
                    className="glow-gradient-btn px-6 py-3 rounded-xl text-xs font-semibold text-white"
                  >
                    Proceed to Safe Recovery Coordination →
                  </Link>
                </div>
              ) : (
                <form onSubmit={handleSubmitAnswers} className="space-y-4">
                  {verification.questions.map((q, idx) => (
                    <div key={q.id} className="p-4 rounded-2xl bg-navy-950/70 border border-white/10 space-y-2">
                      <label className="block text-sm font-medium text-white">
                        Q{idx + 1}. {q.question}
                      </label>
                      {q.hint && <p className="text-[11px] text-slate-400">Hint: {q.hint}</p>}
                      <input
                        type="text"
                        required
                        value={answers[q.id] || ''}
                        onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                        placeholder="Enter specific private details..."
                        className="w-full px-3.5 py-2.5 rounded-xl bg-navy-900/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
                      />
                    </div>
                  ))}

                  <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                    <button
                      type="submit"
                      disabled={submitting}
                      className="glow-gradient-btn px-6 py-3 rounded-xl text-xs font-semibold text-white"
                    >
                      {submitting ? 'Evaluating Answers...' : 'Submit Verification Answers'}
                    </button>

                    {verification.verification_status !== 'escalated' && (
                      <button
                        type="button"
                        onClick={handleEscalate}
                        disabled={submitting}
                        className="px-4 py-2.5 rounded-xl text-xs font-medium bg-amber-500/15 text-amber-300 border border-amber-500/35 hover:bg-amber-500/25"
                      >
                        Request Administrator Review
                      </button>
                    )}
                  </div>
                </form>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
