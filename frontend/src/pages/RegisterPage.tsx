import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { SeedsLogo } from '../components/SeedsLogo';
import { apiRequest, setToken } from '../lib/api';
import { useAuth, getHomeRouteForRole } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export function RegisterPage() {
  const [meta, setMeta] = useState<{
    departments: Array<{ id: number; code: string; name: string }>;
    registerable_roles: Array<{ name: string; display_name: string }>;
    require_institutional_email: boolean;
    institutional_domains: string[];
  } | null>(null);

  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    phone: '',
    role_name: 'STUDENT',
    department_id: '',
    roll_number: '',
    employee_id: '',
    organization_name: '',
    industry_sector: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const { refreshUser } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  useEffect(() => {
    apiRequest('/auth/meta').then(setMeta).catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const payload: any = {
        full_name: form.full_name,
        email: form.email,
        password: form.password,
        phone: form.phone,
        role_name: form.role_name,
        department_id: form.department_id ? Number(form.department_id) : null,
      };
      if (form.role_name === 'STUDENT') payload.roll_number = form.roll_number || undefined;
      if (form.role_name === 'FACULTY') payload.employee_id = form.employee_id || undefined;
      if (form.role_name === 'MSME_PARTNER' || form.role_name === 'NGO_PARTNER') {
        payload.organization_name = form.organization_name;
        payload.partner_type = form.role_name === 'NGO_PARTNER' ? 'NGO' : 'MSME';
        payload.industry_sector = form.industry_sector;
      }

      const res = await apiRequest<any>('/auth/register', {
        method: 'POST',
        body: JSON.stringify(payload),
      });

      if (res.requires_approval) {
        showToast(res.message, 'info');
        navigate('/login');
      } else if (res.access_token) {
        setToken(res.access_token);
        await refreshUser();
        showToast('Account registered successfully!', 'success');
        navigate(getHomeRouteForRole(res.user.role_name));
      }
    } catch (err: any) {
      showToast(err.message || 'Registration failed', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const isPartner = form.role_name === 'MSME_PARTNER' || form.role_name === 'NGO_PARTNER';

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F7F9F6] p-4 py-10">
      <div className="w-full max-w-lg space-y-6">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-block">
            <SeedsLogo />
          </Link>
          <h1 className="text-2xl font-extrabold text-slate-900">Create Your SEEDS Account</h1>
          <p className="text-sm text-slate-600">
            Join V.R. Siddhartha Campus Innovation &amp; Incubation Ecosystem
          </p>
        </div>

        <form onSubmit={handleSubmit} className="seeds-card p-6 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="seeds-label">Role</label>
              <select
                value={form.role_name}
                onChange={(e) => setForm({ ...form, role_name: e.target.value })}
                className="seeds-input"
              >
                {(meta?.registerable_roles || [
                  { name: 'STUDENT', display_name: 'Student Innovator' },
                  { name: 'FACULTY', display_name: 'Faculty Reviewer & Mentor' },
                  { name: 'MSME_PARTNER', display_name: 'MSME Industry Partner' },
                  { name: 'NGO_PARTNER', display_name: 'NGO Social Partner' },
                ]).map((r) => (
                  <option key={r.name} value={r.name}>{r.display_name}</option>
                ))}
              </select>
            </div>

            {!isPartner && (
              <div>
                <label className="seeds-label">Department</label>
                <select
                  value={form.department_id}
                  onChange={(e) => setForm({ ...form, department_id: e.target.value })}
                  className="seeds-input"
                  required
                >
                  <option value="">Select Department</option>
                  {(meta?.departments || []).map((d) => (
                    <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
                  ))}
                </select>
              </div>
            )}
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="seeds-label">Full Name</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                placeholder="Your full name"
                className="seeds-input"
              />
            </div>
            <div>
              <label className="seeds-label">Phone Number</label>
              <input
                type="text"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                placeholder="+91-98480-XXXXX"
                className="seeds-input"
              />
            </div>
          </div>

          <div>
            <label className="seeds-label">Email Address</label>
            <input
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              placeholder={
                form.role_name === 'STUDENT' && meta?.require_institutional_email
                  ? `name@${meta.institutional_domains[0] || 'vrsiddhartha.ac.in'}`
                  : 'email@example.com'
              }
              className="seeds-input"
            />
            {form.role_name === 'STUDENT' && meta?.require_institutional_email && (
              <p className="text-xs text-amber-700 mt-1">
                Institutional email required ({meta.institutional_domains.join(', ')}).
              </p>
            )}
          </div>

          {form.role_name === 'STUDENT' && (
            <div>
              <label className="seeds-label">Roll Number</label>
              <input
                type="text"
                value={form.roll_number}
                onChange={(e) => setForm({ ...form, roll_number: e.target.value })}
                placeholder="e.g. 248W1A0501"
                className="seeds-input"
              />
            </div>
          )}

          {form.role_name === 'FACULTY' && (
            <div>
              <label className="seeds-label">Employee ID</label>
              <input
                type="text"
                value={form.employee_id}
                onChange={(e) => setForm({ ...form, employee_id: e.target.value })}
                placeholder="e.g. VRS-CSE-209"
                className="seeds-input"
              />
            </div>
          )}

          {isPartner && (
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="seeds-label">Organization Name</label>
                <input
                  type="text"
                  required
                  value={form.organization_name}
                  onChange={(e) => setForm({ ...form, organization_name: e.target.value })}
                  placeholder="MSME / NGO Name"
                  className="seeds-input"
                />
              </div>
              <div>
                <label className="seeds-label">Sector / Focus Area</label>
                <input
                  type="text"
                  value={form.industry_sector}
                  onChange={(e) => setForm({ ...form, industry_sector: e.target.value })}
                  placeholder="CleanTech, Agri, Healthcare"
                  className="seeds-input"
                />
              </div>
            </div>
          )}

          <div>
            <label className="seeds-label">Password (min 6 characters)</label>
            <input
              type="password"
              required
              minLength={6}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="seeds-input"
            />
          </div>

          {isPartner && (
            <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
              External MSME and NGO partner accounts undergo verification by the Incubation Cell Admin before portal access is enabled.
            </div>
          )}

          <button type="submit" disabled={submitting} className="seeds-btn-primary w-full">
            {submitting ? 'Creating Account...' : 'Create Account'}
          </button>
        </form>

        <p className="text-center text-sm text-slate-600">
          Already registered?{' '}
          <Link to="/login" className="font-semibold text-[#16865B] hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
