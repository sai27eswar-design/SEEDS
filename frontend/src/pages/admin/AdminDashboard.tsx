import React, { useEffect, useState } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { Download, ShieldCheck, CheckCircle2, XCircle, Building2, ScrollText, Settings } from 'lucide-react';
import { apiRequest, downloadProtectedFile } from '../../lib/api';
import { Department, Project, User } from '../../types';
import { StatusBadge } from '../../components/StatusBadge';
import { useToast } from '../../context/ToastContext';

const CHART_COLORS = ['#124734', '#16865B', '#F59E0B', '#0EA5E9', '#64748B'];

export function AdminDashboard({
  mode = 'overview',
}: {
  mode?: 'overview' | 'projects' | 'partners' | 'users' | 'departments' | 'audit-logs' | 'settings';
}) {
  const [analytics, setAnalytics] = useState<any>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [sysSettings, setSysSettings] = useState<any>(null);
  const [deptForm, setDeptForm] = useState({ code: '', name: '', head_name: '', building: '' });
  const { showToast } = useToast();

  const load = async () => {
    const [anaRes, projRes, deptRes, logRes] = await Promise.all([
      apiRequest<any>('/admin/analytics'),
      apiRequest<{ items: Project[] }>('/projects'),
      apiRequest<Department[]>('/admin/departments'),
      apiRequest<any[]>('/admin/audit-logs'),
    ]);
    setAnalytics(anaRes);
    setProjects(projRes.items || []);
    setDepartments(deptRes || []);
    setAuditLogs(logRes || []);

    try {
      const [uRes, sRes] = await Promise.all([
        apiRequest<User[]>('/admin/users'),
        apiRequest<any>('/admin/settings'),
      ]);
      setUsers(uRes || []);
      setSysSettings(sRes);
    } catch {
      // faculty reports mode may not call admin-only user endpoints
    }
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const verifyPartner = async (userId: number, decision: 'approved' | 'rejected') => {
    try {
      await apiRequest(`/admin/users/${userId}/approve?decision=${decision}`, { method: 'POST' });
      showToast(`Partner account ${decision}.`, 'success');
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const toggleUserActive = async (userId: number) => {
    try {
      await apiRequest(`/admin/users/${userId}/toggle-active`, { method: 'POST' });
      showToast('User status updated.', 'success');
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const addDepartment = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/admin/departments', {
        method: 'POST',
        body: JSON.stringify(deptForm),
      });
      showToast('Department added.', 'success');
      setDeptForm({ code: '', name: '', head_name: '', building: '' });
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const toggleInstitutionalEmail = async () => {
    if (!sysSettings) return;
    const next = !sysSettings.require_institutional_email;
    try {
      await apiRequest(`/admin/settings?require_institutional_email=${next}`, { method: 'PUT' });
      setSysSettings({ ...sysSettings, require_institutional_email: next });
      showToast(`Institutional email enforcement set to ${next}.`, 'success');
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const kpis = analytics?.kpis;
  const pendingPartners = users.filter((u) => u.approval_status === 'pending');

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">
            {mode === 'partners'
              ? 'External Partner Verification'
              : mode === 'users'
              ? 'User & Faculty Management'
              : mode === 'departments'
              ? 'Department Management'
              : mode === 'audit-logs'
              ? 'Governance Audit Logs'
              : mode === 'settings'
              ? 'System Configuration'
              : 'Campus Incubation Analytics & Administration'}
          </h1>
          <p className="text-sm text-slate-600">
            V.R. Siddhartha Deemed to be University &bull; Institutional Innovation Metrics, Exports &amp; Governance
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => downloadProtectedFile('/admin/export/csv', 'seeds_campus_projects_report.csv')}
            className="seeds-btn-secondary text-xs"
          >
            <Download className="h-3.5 w-3.5" /> Export CSV
          </button>
          <button
            onClick={() => downloadProtectedFile('/admin/export/pdf', 'seeds_campus_incubation_report.pdf')}
            className="seeds-btn-primary text-xs"
          >
            <Download className="h-3.5 w-3.5" /> Export PDF Report
          </button>
        </div>
      </div>

      {mode === 'overview' && kpis && (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { label: 'Total Innovations', val: kpis.total_projects },
              { label: 'Approved / In Labs', val: kpis.approved_projects },
              { label: 'Prototype Ready + Harvest', val: kpis.prototype_ready },
              { label: 'Lab Utilization', val: `${kpis.lab_utilization_percent}%` },
              { label: 'Active Collaborations', val: kpis.active_collaborations },
              { label: 'Partner Evaluations', val: kpis.total_evaluations },
              { label: 'Available Lab Units', val: `${kpis.available_equipment_units}/${kpis.total_equipment_units}` },
              { label: 'Pending Partner Approvals', val: kpis.pending_partner_approvals },
            ].map((item) => (
              <div key={item.label} className="seeds-card p-4">
                <div className="text-xs font-semibold text-slate-500">{item.label}</div>
                <div className="text-2xl font-extrabold text-[#124734] mt-1">{item.val}</div>
              </div>
            ))}
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="seeds-card p-5 space-y-3">
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-600">Projects by Department</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.charts.by_department}>
                    <XAxis dataKey="department" fontSize={12} />
                    <YAxis allowDecimals={false} fontSize={12} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#16865B" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="seeds-card p-5 space-y-3">
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-600">Innovation Lifecycle Funnel</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={analytics.charts.by_stage}
                      dataKey="count"
                      nameKey="stage"
                      cx="50%"
                      cy="50%"
                      outerRadius={85}
                      label={(entry) => `${entry.stage} (${entry.count})`}
                    >
                      {analytics.charts.by_stage.map((_: any, index: number) => (
                        <Cell key={index} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}

      {(mode === 'overview' || mode === 'projects') && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 font-bold text-slate-900">
            Institutional Innovation Registry ({projects.length})
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Ref ID</th>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Dept</th>
                  <th className="px-4 py-3">Stage</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {projects.map((p) => (
                  <tr key={p.id}>
                    <td className="px-4 py-2.5 font-mono text-xs font-bold text-[#124734]">{p.reference_id}</td>
                    <td className="px-4 py-2.5 font-semibold text-slate-900">{p.title}</td>
                    <td className="px-4 py-2.5 text-xs">{p.department_code}</td>
                    <td className="px-4 py-2.5 text-xs font-bold">{p.lifecycle_stage}</td>
                    <td className="px-4 py-2.5"><StatusBadge status={p.status} /></td>
                    <td className="px-4 py-2.5 text-xs">
                      <span className={`rounded px-2 py-0.5 font-semibold ${p.is_demo_seed ? 'bg-amber-50 text-amber-800' : 'bg-emerald-50 text-emerald-800'}`}>
                        {p.is_demo_seed ? 'Seed Demo' : 'Institutional'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {mode === 'partners' && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2 font-bold text-slate-900">
            <ShieldCheck className="h-5 w-5 text-[#16865B]" /> External MSME / NGO Partner Verification ({pendingPartners.length} pending)
          </div>
          <div className="divide-y divide-slate-100">
            {users
              .filter((u) => u.role_name === 'MSME_PARTNER' || u.role_name === 'NGO_PARTNER')
              .map((u) => (
                <div key={u.id} className="p-4 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="font-bold text-slate-900 text-sm">
                      {u.profile_details?.organization_name || u.full_name} ({u.role_display})
                    </div>
                    <div className="text-xs text-slate-500">
                      Contact: {u.full_name} &bull; {u.email} &bull; Status: <strong>{u.approval_status.toUpperCase()}</strong>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    {u.approval_status !== 'approved' && (
                      <button onClick={() => verifyPartner(u.id, 'approved')} className="seeds-btn-primary text-xs py-1.5 px-3">
                        <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                      </button>
                    )}
                    {u.approval_status !== 'rejected' && (
                      <button onClick={() => verifyPartner(u.id, 'rejected')} className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700">
                        <XCircle className="h-3.5 w-3.5 inline mr-1" /> Reject
                      </button>
                    )}
                  </div>
                </div>
              ))}
          </div>
        </div>
      )}

      {mode === 'users' && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 font-bold text-slate-900">All Portal Accounts ({users.length})</div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Approval</th>
                  <th className="px-4 py-3">Active</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="px-4 py-2.5 font-semibold text-slate-900">{u.full_name}</td>
                    <td className="px-4 py-2.5 text-xs text-slate-600">{u.email}</td>
                    <td className="px-4 py-2.5 text-xs font-semibold text-[#124734]">{u.role_display}</td>
                    <td className="px-4 py-2.5 text-xs">{u.approval_status}</td>
                    <td className="px-4 py-2.5 text-xs">{u.is_active ? 'Active' : 'Disabled'}</td>
                    <td className="px-4 py-2.5 text-right">
                      <button onClick={() => toggleUserActive(u.id)} className="text-xs font-semibold text-[#16865B] hover:underline">
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {mode === 'departments' && (
        <div className="grid lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 seeds-card overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2 font-bold text-slate-900">
              <Building2 className="h-4 w-4 text-[#16865B]" /> Academic Departments
            </div>
            <div className="divide-y divide-slate-100">
              {departments.map((d) => (
                <div key={d.id} className="p-4 flex items-center justify-between">
                  <div>
                    <div className="font-bold text-sm text-slate-900">{d.code} &mdash; {d.name}</div>
                    <div className="text-xs text-slate-500">HOD: {d.head_name || 'Assigned'} &bull; {d.building}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <form onSubmit={addDepartment} className="lg:col-span-5 seeds-card p-5 space-y-3">
            <h3 className="font-bold text-slate-900">Add Department</h3>
            <input required placeholder="Code (e.g. BIOTECH)" value={deptForm.code} onChange={(e) => setDeptForm({ ...deptForm, code: e.target.value })} className="seeds-input" />
            <input required placeholder="Department Name" value={deptForm.name} onChange={(e) => setDeptForm({ ...deptForm, name: e.target.value })} className="seeds-input" />
            <input placeholder="Head of Department" value={deptForm.head_name} onChange={(e) => setDeptForm({ ...deptForm, head_name: e.target.value })} className="seeds-input" />
            <input placeholder="Building" value={deptForm.building} onChange={(e) => setDeptForm({ ...deptForm, building: e.target.value })} className="seeds-input" />
            <button type="submit" className="seeds-btn-primary w-full">Create Department</button>
          </form>
        </div>
      )}

      {mode === 'audit-logs' && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2 font-bold text-slate-900">
            <ScrollText className="h-4 w-4 text-[#16865B]" /> Immutable Institutional Audit Log
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Actor</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Entity</th>
                  <th className="px-4 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {auditLogs.map((log) => (
                  <tr key={log.id}>
                    <td className="px-4 py-2.5 text-slate-500 whitespace-nowrap">{new Date(log.created_at).toLocaleString()}</td>
                    <td className="px-4 py-2.5 font-semibold">{log.actor_email} ({log.actor_role})</td>
                    <td className="px-4 py-2.5 font-mono font-bold text-[#124734]">{log.action}</td>
                    <td className="px-4 py-2.5">{log.entity_type} #{log.entity_id}</td>
                    <td className="px-4 py-2.5 text-slate-600">{log.details}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {mode === 'settings' && sysSettings && (
        <div className="seeds-card p-6 space-y-4 max-w-2xl">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <Settings className="h-5 w-5 text-[#16865B]" /> Platform Configuration
          </div>
          <div className="flex items-center justify-between border border-slate-200 rounded-xl p-4">
            <div>
              <div className="font-bold text-sm text-slate-900">Require Institutional Email for Student Registration</div>
              <div className="text-xs text-slate-500">When enabled, student signups must end with @vrsec.ac.in or @vrsiddhartha.ac.in</div>
            </div>
            <button onClick={toggleInstitutionalEmail} className={sysSettings.require_institutional_email ? 'seeds-btn-primary text-xs' : 'seeds-btn-secondary text-xs'}>
              {sysSettings.require_institutional_email ? 'Enabled' : 'Disabled (Open Demo)'}
            </button>
          </div>
          <div className="grid sm:grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl border border-slate-200 p-4">
              <div className="font-bold text-slate-900">Gemini AI Integration</div>
              <div className="text-slate-600 mt-1">
                {sysSettings.gemini_configured ? 'Active (GEMINI_API_KEY configured)' : 'Transparent Local Fallback Mode (set GEMINI_API_KEY in .env to enable live Gemini)'}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 p-4">
              <div className="font-bold text-slate-900">SMTP Email Service</div>
              <div className="text-slate-600 mt-1">
                {sysSettings.smtp_configured ? 'Live SMTP Configured' : 'Development Email Outbox Preview Mode'}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
