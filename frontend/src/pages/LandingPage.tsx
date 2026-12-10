import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Activity,
  Bell,
  Bot,
  Camera,
  Clock,
  Cpu,
  FileSearch,
  MapPin,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Users,
} from 'lucide-react';
import { apiFetch } from '../api';
import { Match } from '../types';
import { MatchCard } from '../components/MatchCard';

interface PublicOverview {
  ai_mode: string;
  stats: {
    total_lost: number;
    total_found: number;
    total_matches: number;
    recovered_items: number;
    avg_match_accuracy: number;
  };
  featured_matches: Match[];
}

export const LandingPage: React.FC = () => {
  const [overview, setOverview] = useState<PublicOverview | null>(null);

  useEffect(() => {
    apiFetch<PublicOverview>('/api/public/overview')
      .then(setOverview)
      .catch(() => {});
  }, []);

  const agents = [
    {
      name: 'Report Analysis Agent',
      icon: Camera,
      desc: 'Extracts object categories, colors, brands, perceptual image hashes, and semantic embeddings.',
    },
    {
      name: 'Matching Agent',
      icon: Cpu,
      desc: 'Scores lost vs. found items across Image (35%), NLP (30%), Geo (20%), and Time (15%).',
    },
    {
      name: 'Ownership Verification Agent',
      icon: ShieldCheck,
      desc: 'Generates encrypted private ownership questions and evaluates claimant answers safely.',
    },
    {
      name: 'Notification Agent',
      icon: Bell,
      desc: 'Dispatches instant WebSocket alerts for matches, verification requests, and reminders.',
    },
    {
      name: 'Recovery Coordination Agent',
      icon: Users,
      desc: 'Suggests safe public meetup hubs, relays messages, and tracks dual-party handoff.',
    },
    {
      name: 'Fraud Detection Agent',
      icon: ShieldAlert,
      desc: 'Detects duplicate reports, inconsistent claims, and repeated failed verifications.',
    },
  ];

  const stats = overview?.stats || {
    total_lost: 5,
    total_found: 5,
    total_matches: 4,
    recovered_items: 1,
    avg_match_accuracy: 94.6,
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-16">
      {/* Hero Section */}
      <section className="relative overflow-hidden glass-card rounded-3xl p-8 sm:p-14 border-violet-500/30">
        <div className="absolute -top-24 -right-24 w-72 h-72 rounded-full bg-violet-600/20 blur-3xl pointer-events-none" />
        <div className="absolute -bottom-24 -left-24 w-72 h-72 rounded-full bg-blue-600/20 blur-3xl pointer-events-none" />

        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="relative z-10 max-w-3xl"
        >
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-electric-500/15 border border-electric-500/35 text-electric-400 text-xs font-medium mb-6">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Multi-Agent Recovery Network • {overview?.ai_mode === 'live' ? 'Live LLM/Vision' : 'Simulated AI Demo Mode'}</span>
          </div>

          <h1 className="font-display text-4xl sm:text-6xl font-bold tracking-tight text-white leading-tight">
            FindIt AI
            <span className="block bg-gradient-to-r from-sky-400 via-blue-400 to-violet-400 bg-clip-text text-transparent mt-1">
              Lost Something? Let AI Find It.
            </span>
          </h1>

          <p className="mt-5 text-base sm:text-lg text-slate-300 leading-relaxed max-w-2xl">
            Transform lost & found from manual bulletin boards into an autonomous AI investigation and recovery ecosystem—combining computer vision, semantic NLP, geolocation radar, and encrypted ownership verification.
          </p>

          <div className="mt-8 flex flex-wrap gap-4">
            <Link
              to="/report/lost"
              className="glow-gradient-btn px-6 py-3.5 rounded-2xl text-sm font-semibold text-white flex items-center gap-2"
            >
              <FileSearch className="w-4 h-4" />
              <span>Report Lost Item</span>
            </Link>
            <Link
              to="/report/found"
              className="px-6 py-3.5 rounded-2xl text-sm font-semibold text-emerald-300 bg-emerald-500/15 border border-emerald-500/35 hover:bg-emerald-500/25 transition-colors flex items-center gap-2"
            >
              <Camera className="w-4 h-4" />
              <span>Report Found Item</span>
            </Link>
            <Link
              to="/matches"
              className="px-6 py-3.5 rounded-2xl text-sm font-semibold text-slate-200 bg-white/5 border border-white/15 hover:bg-white/10 transition-colors flex items-center gap-2"
            >
              <Activity className="w-4 h-4 text-electric-400" />
              <span>Explore AI Matches</span>
            </Link>
          </div>
        </motion.div>

        {/* Live Stats Strip */}
        <div className="relative z-10 grid grid-cols-2 md:grid-cols-4 gap-4 mt-12 pt-8 border-t border-white/10">
          {[
            { label: 'Lost Reports Indexed', value: stats.total_lost, accent: 'text-rose-400' },
            { label: 'Found Items Analyzed', value: stats.total_found, accent: 'text-emerald-400' },
            { label: 'AI Matches Scored', value: stats.total_matches, accent: 'text-electric-400' },
            { label: 'Recovered & Closed', value: `${stats.recovered_items} (${stats.avg_match_accuracy}% AI Acc.)`, accent: 'text-violet-400' },
          ].map((s) => (
            <div key={s.label} className="rounded-2xl bg-navy-950/60 border border-white/10 p-4">
              <div className={`text-2xl font-display font-bold ${s.accent}`}>{s.value}</div>
              <div className="text-xs text-slate-400 mt-1">{s.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* AI Feature Highlights */}
      <section className="space-y-6">
        <div className="text-center max-w-2xl mx-auto">
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-white">4-Dimensional AI Scoring Engine</h2>
          <p className="text-sm text-slate-400 mt-2">
            Match Score = (Image × 0.35) + (NLP Description × 0.30) + (Location × 0.20) + (Timestamp × 0.15)
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {[
            {
              title: 'Computer Vision (35%)',
              icon: Camera,
              desc: 'Extracts color histograms, perceptual hashes, brands, and visible damage like cracked screens.',
            },
            {
              title: 'Semantic NLP (30%)',
              icon: Bot,
              desc: 'Understands synonyms like "water bottle" and "drinking flask" across different user phrasings.',
            },
            {
              title: 'Location Radar (20%)',
              icon: MapPin,
              desc: 'Computes Haversine GPS proximity & venue similarity across campus buildings and transit hubs.',
            },
            {
              title: 'Temporal Window (15%)',
              icon: Clock,
              desc: 'Prioritizes found items discovered within overlapping windows shortly after reported loss.',
            },
          ].map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="glass-card glass-card-hover rounded-2xl p-5">
                <div className="w-10 h-10 rounded-xl bg-electric-500/15 border border-electric-500/30 flex items-center justify-center text-electric-400 mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-white">{f.title}</h3>
                <p className="text-xs text-slate-400 mt-2 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Benchmark Demo Match Preview */}
      {overview?.featured_matches && overview.featured_matches.length > 0 && (
        <section className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-display text-2xl font-bold text-white">Live Autonomous Match Showcase</h2>
              <p className="text-xs text-slate-400 mt-1">
                Real database matches scored automatically by FindIt AI agents (scores are confidence indicators, not proof of ownership).
              </p>
            </div>
            <Link to="/matches" className="text-xs font-semibold text-electric-400 hover:underline">
              Open Full Matching Dashboard →
            </Link>
          </div>
          <MatchCard match={overview.featured_matches[0]} />
        </section>
      )}

      {/* 6 Autonomous Agents Architecture */}
      <section className="space-y-6">
        <div className="text-center max-w-2xl mx-auto">
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-white">How It Works: 6 Collaborating AI Agents</h2>
          <p className="text-sm text-slate-400 mt-2">
            From intake analysis to fraud checks, private verification, and dual-confirmed safe recovery.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {agents.map((a, idx) => {
            const Icon = a.icon;
            return (
              <div key={a.name} className="glass-card rounded-2xl p-5 flex gap-4 items-start">
                <div className="w-10 h-10 rounded-xl bg-violet-500/20 border border-violet-500/35 flex items-center justify-center text-violet-300 shrink-0">
                  <Icon className="w-5 h-5" />
                </div>
                <div>
                  <span className="text-[10px] font-semibold uppercase tracking-wider text-electric-400">
                    Agent 0{idx + 1}
                  </span>
                  <h3 className="font-semibold text-white text-sm">{a.name}</h3>
                  <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">{a.desc}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Success Stories */}
      <section className="glass-card rounded-3xl p-8 border-emerald-500/25">
        <h2 className="font-display text-xl font-bold text-white mb-4">Verified Recovery Success Stories</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          {[
            {
              item: 'Silver Chronograph Watch',
              route: 'Engineering Hall Room 204 → Security Reception',
              quote: 'Matched at 92.7% confidence within 2 hours. Private engraving question prevented false claims.',
            },
            {
              item: 'Brown Leather Bifold Wallet',
              route: 'Student Union Cafe → Campus Security Desk',
              quote: 'Embossed initials A.R. verified securely without exposing home address or phone number.',
            },
            {
              item: 'Samsung Galaxy Smartphone',
              route: 'College Library → Library Entrance',
              quote: '96.1% AI confidence match despite differing phrasing ("Samsung phone" vs "Android Smartphone").',
            },
          ].map((st) => (
            <div key={st.item} className="rounded-2xl bg-navy-950/70 border border-white/10 p-4 space-y-2">
              <div className="font-semibold text-emerald-300">{st.item}</div>
              <div className="text-[11px] text-slate-400">{st.route}</div>
              <p className="text-slate-300 leading-relaxed">"{st.quote}"</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
