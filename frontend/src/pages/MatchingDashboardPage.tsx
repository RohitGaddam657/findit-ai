import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Filter, Search, SearchCheck, SlidersHorizontal } from 'lucide-react';
import { apiFetch } from '../api';
import { Match } from '../types';
import { MatchCard } from '../components/MatchCard';
import { useAuth } from '../context/AuthContext';

export const MatchingDashboardPage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [matches, setMatches] = useState<Match[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [minScore, setMinScore] = useState(0);
  const [statusFilter, setStatusFilter] = useState('All');
  const [onlyMine, setOnlyMine] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadMatches = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (minScore > 0) params.set('min_score', String(minScore));
      if (statusFilter !== 'All') params.set('match_status', statusFilter);
      if (onlyMine && user) params.set('mine', 'true');
      if (search.trim()) params.set('q', search.trim());
      const res = await apiFetch<Match[]>(`/api/matches?${params.toString()}`);
      setMatches(res);
    } catch (err: any) {
      setError(err.message || 'Failed to load matches');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMatches();
  }, [minScore, statusFilter, onlyMine]);

  const handleInitiate = async (matchId: number) => {
    if (!user) {
      navigate('/auth');
      return;
    }
    try {
      await apiFetch(`/api/matches/${matchId}/verify/initiate`, { method: 'POST' });
      navigate(`/verification/${matchId}`);
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white flex items-center gap-2.5">
            <SearchCheck className="w-7 h-7 text-electric-400" />
            AI Matching Dashboard
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Weighted confidence scoring: Image (35%) + NLP Description (30%) + Location (20%) + Time (15%). Scores are investigative guidance, not proof of ownership.
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="glass-card rounded-2xl p-4 grid grid-cols-1 md:grid-cols-12 gap-3 items-center">
        <div className="md:col-span-5 relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadMatches()}
            placeholder="Search item name, description, or location..."
            className="w-full pl-9 pr-3 py-2 rounded-xl bg-navy-950/90 border border-white/15 text-xs text-white focus:outline-none focus:border-electric-400"
          />
        </div>

        <div className="md:col-span-3 flex items-center gap-2 text-xs text-slate-300">
          <SlidersHorizontal className="w-4 h-4 text-violet-400 shrink-0" />
          <span className="whitespace-nowrap">Min Score: {minScore}%</span>
          <input
            type="range"
            min={0}
            max={90}
            step={5}
            value={minScore}
            onChange={(e) => setMinScore(Number(e.target.value))}
            className="w-full accent-electric-500"
          />
        </div>

        <div className="md:col-span-2 flex items-center gap-2">
          <Filter className="w-4 h-4 text-slate-400 shrink-0" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="w-full px-2.5 py-2 rounded-xl bg-navy-950/90 border border-white/15 text-xs text-white"
          >
            <option value="All">All Statuses</option>
            <option value="pending">Pending</option>
            <option value="verification_requested">Verifying</option>
            <option value="verified">Verified</option>
            <option value="escalated">Escalated</option>
            <option value="recovered">Recovered</option>
          </select>
        </div>

        <div className="md:col-span-2 flex items-center justify-between gap-2">
          {user && (
            <label className="flex items-center gap-1.5 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={onlyMine}
                onChange={(e) => setOnlyMine(e.target.checked)}
                className="accent-electric-500"
              />
              My Reports
            </label>
          )}
          <button
            type="button"
            onClick={loadMatches}
            className="px-3 py-2 rounded-xl bg-electric-500/20 text-electric-400 text-xs font-semibold hover:bg-electric-500/30"
          >
            Search
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-200">{error}</div>
      )}

      {loading ? (
        <div className="glass-card rounded-2xl p-12 text-center text-sm text-slate-400">Scanning AI Match Index...</div>
      ) : matches.length === 0 ? (
        <div className="glass-card rounded-2xl p-12 text-center text-sm text-slate-400">
          No matches found for the current filters.
        </div>
      ) : (
        <div className="space-y-4">
          {matches.map((m) => (
            <MatchCard key={m.match_id} match={m} onInitiateVerification={handleInitiate} />
          ))}
        </div>
      )}
    </div>
  );
};
