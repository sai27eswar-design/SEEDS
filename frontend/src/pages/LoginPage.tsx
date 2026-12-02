import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Lock, Mail, ArrowRight } from 'lucide-react';
import { SeedsLogo } from '../components/SeedsLogo';
import { useAuth, getHomeRouteForRole } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const user = await login(email, password);
      showToast(`Welcome back, ${user.full_name}`, 'success');
      navigate(getHomeRouteForRole(user.role_name));
    } catch (err: any) {
      showToast(err.message || 'Login failed', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F7F9F6] p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-block">
            <SeedsLogo />
          </Link>
          <h1 className="text-2xl font-extrabold text-slate-900">Sign in to SEEDS Portal</h1>
          <p className="text-sm text-slate-600">
            V.R. Siddhartha Deemed to be University &bull; Campus Incubation
          </p>
        </div>

        <form onSubmit={handleSubmit} className="seeds-card p-6 space-y-4">
          <div>
            <label className="seeds-label">Email Address</label>
            <div className="relative">
              <Mail className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="student@vrsiddhartha.ac.in"
                className="seeds-input pl-9"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold uppercase tracking-wider text-slate-600">Password</label>
              <Link to="/forgot-password" className="text-xs font-semibold text-[#16865B] hover:underline">
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <Lock className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="seeds-input pl-9"
              />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="seeds-btn-primary w-full">
            <span>{submitting ? 'Signing in...' : 'Sign In'}</span>
            <ArrowRight className="h-4 w-4" />
          </button>

          <div className="rounded-lg bg-emerald-50/70 border border-emerald-200 p-3 text-xs text-emerald-950 space-y-1">
            <div className="font-bold">Demo Credentials (Password: <code>Seeds@2026</code>)</div>
            <div>Student: <code>student@vrsiddhartha.ac.in</code></div>
            <div>Faculty: <code>faculty@vrsiddhartha.ac.in</code></div>
            <div>Lab Admin: <code>labadmin@vrsiddhartha.ac.in</code></div>
            <div>MSME Partner: <code>msme@vrsiddhartha.ac.in</code></div>
            <div>Incubation Admin: <code>incubation@vrsiddhartha.ac.in</code></div>
          </div>
        </form>

        <p className="text-center text-sm text-slate-600">
          Don&apos;t have an account?{' '}
          <Link to="/register" className="font-semibold text-[#16865B] hover:underline">
            Register here
          </Link>
        </p>
      </div>
    </div>
  );
}
