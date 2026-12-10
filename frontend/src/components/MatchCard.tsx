import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, MapPin, ShieldCheck, Sparkles, Clock } from 'lucide-react';
import { Match } from '../types';
import { ConfidenceGauge } from './ConfidenceGauge';

interface MatchCardProps {
  match: Match;
  onInitiateVerification?: (matchId: number) => void;
}

export const MatchCard: React.FC<MatchCardProps> = ({ match, onInitiateVerification }) => {
  const breakdown = [
    { label: 'Image (35%)', value: match.image_similarity, color: 'bg-sky-400' },
    { label: 'NLP Desc (30%)', value: match.description_similarity, color: 'bg-violet-400' },
    { label: 'Location (20%)', value: match.location_similarity, color: 'bg-emerald-400' },
    { label: 'Time (15%)', value: match.timestamp_similarity, color: 'bg-amber-400' },
  ];

  const badgeClass =
    match.match_status === 'recovered'
      ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
      : match.match_status === 'verified'
      ? 'bg-sky-500/20 text-sky-300 border-sky-500/40'
      : match.match_status === 'escalated'
      ? 'bg-rose-500/20 text-rose-300 border-rose-500/40'
      : 'bg-violet-500/20 text-violet-300 border-violet-500/40';

  return (
    <div className="glass-card glass-card-hover rounded-2xl p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4 pb-3 border-b border-white/10">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-electric-500/15 text-electric-400 border border-electric-500/30">
            <Sparkles className="w-3.5 h-3.5" />
            {match.confidence_label}
          </span>
          <span className={`px-2.5 py-1 rounded-full text-xs font-medium border capitalize ${badgeClass}`}>
            {match.match_status.replace('_', ' ')}
          </span>
          <span className="text-[11px] text-slate-400 px-2 py-0.5 rounded bg-white/5 uppercase tracking-wider">
            {match.ai_mode} AI
          </span>
        </div>
        <span className="text-xs text-slate-400">Match #{match.match_id}</span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-center">
        {/* Lost Item */}
        <div className="lg:col-span-4 flex gap-3.5 items-start">
          <div className="w-20 h-20 rounded-xl overflow-hidden bg-navy-950 border border-white/10 shrink-0">
            {match.lost_item.image_url ? (
              <img src={match.lost_item.image_url} alt={match.lost_item.item_name} className="w-full h-full object-cover" />
            ) : (
              <div className="w-full h-full flex items-center justify-center text-xs text-slate-500">No Photo</div>
            )}
          </div>
          <div className="min-w-0">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-rose-400">Lost Report</span>
            <h4 className="font-semibold text-white truncate">{match.lost_item.item_name}</h4>
            <p className="text-xs text-slate-300 line-clamp-2 mt-0.5">{match.lost_item.description}</p>
            <div className="flex items-center gap-2 mt-1.5 text-[11px] text-slate-400">
              <MapPin className="w-3 h-3 text-rose-400 shrink-0" />
              <span className="truncate">{match.lost_item.location}</span>
            </div>
          </div>
        </div>

        {/* Center Confidence Gauge */}
        <div className="lg:col-span-2 flex flex-col items-center justify-center py-2">
          <ConfidenceGauge score={match.overall_score} label="Overall Confidence" />
        </div>

        {/* Found Item */}
        <div className="lg:col-span-4 flex gap-3.5 items-start">
          <div className="w-20 h-20 rounded-xl overflow-hidden bg-navy-950 border border-white/10 shrink-0">
            {match.found_item.image_url ? (
              <img src={match.found_item.image_url} alt={match.found_item.item_name} className="w-full h-full object-cover" />
            ) : (
              <div className="w-full h-full flex items-center justify-center text-xs text-slate-500">No Photo</div>
            )}
          </div>
          <div className="min-w-0">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-emerald-400">Found Report</span>
            <h4 className="font-semibold text-white truncate">{match.found_item.item_name}</h4>
            <p className="text-xs text-slate-300 line-clamp-2 mt-0.5">{match.found_item.description}</p>
            <div className="flex items-center gap-2 mt-1.5 text-[11px] text-slate-400">
              <MapPin className="w-3 h-3 text-emerald-400 shrink-0" />
              <span className="truncate">{match.found_item.location}</span>
            </div>
          </div>
        </div>

        {/* Action column */}
        <div className="lg:col-span-2 flex flex-col gap-2">
          {match.match_status === 'verified' || match.match_status === 'recovered' ? (
            <Link
              to={`/recovery/${match.match_id}`}
              className="glow-gradient-btn px-3.5 py-2.5 rounded-xl text-xs font-semibold text-white text-center flex items-center justify-center gap-1.5"
            >
              <span>Track Recovery</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          ) : onInitiateVerification ? (
            <button
              type="button"
              onClick={() => onInitiateVerification(match.match_id)}
              className="glow-gradient-btn px-3.5 py-2.5 rounded-xl text-xs font-semibold text-white flex items-center justify-center gap-1.5"
            >
              <ShieldCheck className="w-4 h-4" />
              <span>Verify Ownership</span>
            </button>
          ) : (
            <Link
              to={`/verification/${match.match_id}`}
              className="glow-gradient-btn px-3.5 py-2.5 rounded-xl text-xs font-semibold text-white text-center flex items-center justify-center gap-1.5"
            >
              <ShieldCheck className="w-4 h-4" />
              <span>Verify Ownership</span>
            </Link>
          )}
          <div className="flex items-center justify-center gap-1 text-[11px] text-slate-400">
            <Clock className="w-3 h-3" />
            <span>{new Date(match.lost_item.item_date).toLocaleDateString()}</span>
          </div>
        </div>
      </div>

      {/* 4-Factor Breakdown Bars */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 pt-3 border-t border-white/10">
        {breakdown.map((b) => (
          <div key={b.label}>
            <div className="flex justify-between text-[11px] mb-1">
              <span className="text-slate-400">{b.label}</span>
              <span className="font-semibold text-slate-200">{b.value.toFixed(1)}%</span>
            </div>
            <div className="h-1.5 rounded-full bg-white/10 overflow-hidden">
              <div className={`h-full rounded-full ${b.color}`} style={{ width: `${Math.min(100, b.value)}%` }} />
            </div>
          </div>
        ))}
      </div>

      {match.ai_explanation && (
        <p className="mt-3 text-xs text-slate-400 bg-navy-950/60 border border-white/5 rounded-lg px-3 py-2">
          {match.ai_explanation}
        </p>
      )}
    </div>
  );
};
