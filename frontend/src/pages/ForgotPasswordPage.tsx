import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { SeedsLogo } from '../components/SeedsLogo';
import { apiRequest } from '../lib/api';
import { useToast } from '../context/ToastContext';

export function ForgotPasswordPage() {
  const [params] = useSearchParams();
  const [email, setEmail] = useState('');
  const [token, setToken] = useState(params.get('token') || '');
  const [newPassword, setNewPassword] = useState('');
  const [step, setStep] = useState<'request' | 'reset'>(params.get('token') ? 'reset' : 'request');
  const [busy, setBusy] = useState(false);
  const { showToast } = useToast();

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await apiRequest<{ message: string }>('/auth/forgot-password', {
        method: 'POST',
        body: JSON.stringify({ email }),
      });
      showToast(res.message, 'info');
      setStep('reset');
    } catch (err: any) {
      showToast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await apiRequest<{ message: string }>('/auth/reset-password', {
        method: 'POST',
        body: JSON.stringify({ token, new_password: newPassword }),
      });
      showToast(res.message, 'success');
    } catch (err: any) {
      showToast(err.message, 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F7F9F6] p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-block">
            <SeedsLogo />
          </Link>
          <h1 className="text-2xl font-extrabold text-slate-900">Password Recovery</h1>
        </div>

        {step === 'request' ? (
          <form onSubmit={handleRequest} className="seeds-card p-6 space-y-4">
            <p className="text-sm text-slate-600">
              Enter your registered email to receive a password reset token (captured in the Dev Email Outbox when SMTP is not configured).
            </p>
            <div>
              <label className="seeds-label">Email</label>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="seeds-input" />
            </div>
            <button type="submit" disabled={busy} className="seeds-btn-primary w-full">
              {busy ? 'Sending...' : 'Send Reset Instructions'}
            </button>
            <button type="button" onClick={() => setStep('reset')} className="seeds-btn-secondary w-full">
              I already have a reset token
            </button>
          </form>
        ) : (
          <form onSubmit={handleReset} className="seeds-card p-6 space-y-4">
            <div>
              <label className="seeds-label">Reset Token</label>
              <input type="text" required value={token} onChange={(e) => setToken(e.target.value)} className="seeds-input" />
            </div>
            <div>
              <label className="seeds-label">New Password</label>
              <input type="password" required minLength={6} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="seeds-input" />
            </div>
            <button type="submit" disabled={busy} className="seeds-btn-primary w-full">
              {busy ? 'Resetting...' : 'Reset Password'}
            </button>
          </form>
        )}

        <p className="text-center text-sm">
          <Link to="/login" className="font-semibold text-[#16865B] hover:underline">Back to Sign In</Link>
        </p>
      </div>
    </div>
  );
}
