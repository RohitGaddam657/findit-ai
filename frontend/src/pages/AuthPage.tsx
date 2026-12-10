import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { KeyRound, Lock, Mail, Shield, UserCheck, UserPlus } from 'lucide-react';
import { apiFetch } from '../api';
import { useAuth } from '../context/AuthContext';
import { User } from '../types';

export const AuthPage: React.FC = () => {
  const [mode, setMode] = useState<'login' | 'register' | 'forgot'>('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [demoTokenHint, setDemoTokenHint] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const { loginSuccess } = useAuth();
  const navigate = useNavigate();

  const doAuth = async (targetEmail: string, targetPass: string) => {
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<{ access_token: string; user: User }>('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email: targetEmail, password: targetPass }),
      });
      loginSuccess(res.access_token, res.user);
      navigate(res.user.role === 'admin' ? '/admin' : '/dashboard');
    } catch (err: any) {
      setError(err.message || 'Authentication failed');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await doAuth(email, password);
        return;
      }
      if (mode === 'register') {
        const res = await apiFetch<{ access_token: string; user: User }>('/api/auth/register', {
          method: 'POST',
          body: JSON.stringify({ name, email, password }),
        });
        loginSuccess(res.access_token, res.user);
        navigate('/dashboard');
        return;
      }
      if (mode === 'forgot') {
        if (!demoTokenHint) {
          const res = await apiFetch<{ message: string; demo_reset_token?: string }>('/api/auth/forgot-password', {
            method: 'POST',
            body: JSON.stringify({ email }),
          });
          setInfo(res.message);
          if (res.demo_reset_token) {
            setDemoTokenHint(res.demo_reset_token);
            setResetToken(res.demo_reset_token);
          }
        } else {
          const res = await apiFetch<{ message: string }>('/api/auth/reset-password', {
            method: 'POST',
            body: JSON.stringify({ email, reset_token: resetToken, new_password: password }),
          });
          setInfo(res.message);
          setDemoTokenHint(null);
          setMode('login');
        }
      }
    } catch (err: any) {
      setError(err.message || 'Operation failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-12 grid grid-cols-1 md:grid-cols-12 gap-8 items-start">
      <div className="md:col-span-7 glass-card rounded-3xl p-7">
        <div className="flex gap-2 mb-6 p-1 rounded-xl bg-navy-950/80 border border-white/10">
          {[
            { id: 'login', label: 'Sign In' },
            { id: 'register', label: 'Create Account' },
            { id: 'forgot', label: 'Reset Password' },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => {
                setMode(tab.id as any);
                setError(null);
                setInfo(null);
              }}
              className={`flex-1 py-2 rounded-lg text-xs font-semibold transition-colors ${
                mode === tab.id ? 'bg-electric-500/25 text-electric-400 border border-electric-500/40' : 'text-slate-400 hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <h1 className="font-display text-2xl font-bold text-white">
          {mode === 'login' ? 'Welcome Back to FindIt AI' : mode === 'register' ? 'Join FindIt AI Network' : 'Recover Account Access'}
        </h1>
        <p className="text-xs text-slate-400 mt-1 mb-6">
          Role-based JWT authentication with encrypted verification safeguards.
        </p>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-200">{error}</div>
        )}
        {info && (
          <div className="mb-4 p-3 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-xs text-emerald-200">{info}</div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'register' && (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Full Name</label>
              <div className="relative">
                <UserPlus className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Alex Rivera"
                  className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
                />
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Email Address</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@university.edu"
                className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
              />
            </div>
          </div>

          {mode === 'forgot' && demoTokenHint && (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Reset Token <span className="text-electric-400">(Demo: {demoTokenHint})</span>
              </label>
              <div className="relative">
                <KeyRound className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="text"
                  required
                  value={resetToken}
                  onChange={(e) => setResetToken(e.target.value)}
                  className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
                />
              </div>
            </div>
          )}

          {(mode !== 'forgot' || demoTokenHint) && (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                {mode === 'forgot' ? 'New Password' : 'Password'}
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                <input
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-navy-950/90 border border-white/15 text-sm text-white focus:outline-none focus:border-electric-400"
                />
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full glow-gradient-btn py-3 rounded-xl text-sm font-semibold text-white disabled:opacity-60"
          >
            {submitting
              ? 'Processing...'
              : mode === 'login'
              ? 'Sign In'
              : mode === 'register'
              ? 'Register Account'
              : demoTokenHint
              ? 'Confirm New Password'
              : 'Send Reset Token'}
          </button>
        </form>
      </div>

      {/* Instant Role-Based Demo Access */}
      <div className="md:col-span-5 glass-card rounded-3xl p-6 space-y-4">
        <div className="flex items-center gap-2 text-electric-400 text-xs font-semibold uppercase tracking-wider">
          <Shield className="w-4 h-4" />
          <span>Demo Accounts (One-Click)</span>
        </div>
        <p className="text-xs text-slate-400 leading-relaxed">
          Explore the full end-to-end autonomous recovery workflow using pre-populated fictional accounts:
        </p>

        <div className="space-y-3">
          <button
            type="button"
            disabled={submitting}
            onClick={() => doAuth('alex@findit.demo', 'DemoUser123!')}
            className="w-full text-left p-3.5 rounded-2xl bg-navy-950/80 border border-sky-500/30 hover:border-sky-400 transition-colors"
          >
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-white flex items-center gap-1.5">
                <UserCheck className="w-4 h-4 text-sky-400" />
                Alex Rivera (Lost Owner)
              </span>
              <span className="text-[10px] px-2 py-0.5 rounded bg-sky-500/20 text-sky-300">USER</span>
            </div>
            <p className="text-[11px] text-slate-400 mt-1">alex@findit.demo • Has Samsung Galaxy & Bottle matches</p>
          </button>

          <button
            type="button"
            disabled={submitting}
            onClick={() => doAuth('maya@findit.demo', 'DemoUser123!')}
            className="w-full text-left p-3.5 rounded-2xl bg-navy-950/80 border border-emerald-500/30 hover:border-emerald-400 transition-colors"
          >
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-white flex items-center gap-1.5">
                <UserCheck className="w-4 h-4 text-emerald-400" />
                Maya Chen (Finder)
              </span>
              <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300">USER</span>
            </div>
            <p className="text-[11px] text-slate-400 mt-1">maya@findit.demo • Found Android phone & scheduled wallet handoff</p>
          </button>

          <button
            type="button"
            disabled={submitting}
            onClick={() => doAuth('admin@findit.demo', 'AdminFindIt123!')}
            className="w-full text-left p-3.5 rounded-2xl bg-navy-950/80 border border-violet-500/30 hover:border-violet-400 transition-colors"
          >
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-white flex items-center gap-1.5">
                <Shield className="w-4 h-4 text-violet-400" />
                Dr. Elena Vance (Admin)
              </span>
              <span className="text-[10px] px-2 py-0.5 rounded bg-violet-500/20 text-violet-300">ADMIN</span>
            </div>
            <p className="text-[11px] text-slate-400 mt-1">admin@findit.demo • Full monitoring, fraud & weights console</p>
          </button>
        </div>
      </div>
    </div>
  );
};
