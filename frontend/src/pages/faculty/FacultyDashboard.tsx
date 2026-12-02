import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ClipboardCheck,
  CheckCircle2,
  XCircle,
  FlaskConical,
  Sparkles,
  FileBarChart,
  AlertTriangle,
  Cpu,
} from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { Project, LabRequestItem } from '../../types';
import { StatusBadge } from '../../components/StatusBadge';
import { LifecycleTracker } from '../../components/LifecycleTracker';
import { ConfirmDialog } from '../../components/ConfirmDialog';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';

export function FacultyDashboard({ mode = 'overview' }: { mode?: 'overview' | 'review-queue' | 'projects' | 'teams' }) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [labRequests, setLabRequests] = useState<LabRequestItem[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();
  const { showToast } = useToast();

  // Review / AI Brief Modal state
  const [briefProject, setBriefProject] = useState<Project | null>(null);
  const [similarData, setSimilarData] = useState<any>(null);
  const [reviewTarget, setReviewTarget] = useState<{ project: Project; decision: 'APPROVED' | 'REJECTED' | 'MODIFICATION_REQUESTED' } | null>(null);
  const [comments, setComments] = useState('');
  const [rejectionReason, setRejectionReason] = useState('');
  const [scheduledSlot, setScheduledSlot] = useState('Mon-Fri, 2:00 PM - 5:00 PM');
  const [busy, setBusy] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const canViewAdminAnalytics = mode === 'overview'
        && ['INCUBATION_ADMIN', 'SUPER_ADMIN'].includes(user?.role_name || '');
      const [projRes, labRes, anaRes] = await Promise.all([
        apiRequest<{ items: Project[] }>('/projects'),
        apiRequest<LabRequestItem[]>('/labs/requests'),
        canViewAdminAnalytics ? apiRequest<any>('/admin/analytics') : Promise.resolve(null),
      ]);
      setProjects(projRes.items || []);
      setLabRequests(labRes || []);
      setAnalytics(anaRes);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load().catch((error: unknown) => {
      showToast(error instanceof Error ? error.message : 'Unable to load the faculty dashboard.', 'error');
    });
  }, [mode, user?.role_name]);

  const openAiBrief = async (p: Project) => {
    setBriefProject(p);
    setSimilarData(null);
    try {
      const [summaryRes, simRes] = await Promise.all([
        apiRequest(`/ai/projects/${p.id}/summarize`, { method: 'POST' }),
        apiRequest('/ai/similar', {
          method: 'POST',
          body: JSON.stringify({
            title: p.title,
            description: p.description,
            problem_statement: p.problem_statement,
            project_id: p.id,
          }),
        }),
      ]);
      setBriefProject({ ...p, ai_summary: summaryRes });
      setSimilarData(simRes);
    } catch {
      // keep existing brief
    }
  };

  const submitDecision = async () => {
    if (!reviewTarget) return;
    if (reviewTarget.decision === 'REJECTED' && !rejectionReason.trim()) {
      showToast('A rejection reason is mandatory.', 'error');
      return;
    }
    setBusy(true);
    try {
      const updated = await apiRequest<Project>(`/projects/${reviewTarget.project.id}/review`, {
        method: 'POST',
        body: JSON.stringify({
          decision: reviewTarget.decision,
          comments,
          rejection_reason: rejectionReason,
          scheduled_slot: scheduledSlot,
        }),
      });
      showToast(
        reviewTarget.decision === 'APPROVED'
          ? `Approved! Ref: ${updated.approval_reference_id}. Lab access & stock updated.`
          : `Decision '${reviewTarget.decision}' recorded.`,
        'success'
      );
      setReviewTarget(null);
      setComments('');
      setRejectionReason('');
      await load();
    } catch (err: any) {
      showToast(err.message || 'Review action failed', 'error');
    } finally {
      setBusy(false);
    }
  };

  const advanceStage = async (project: Project, nextStage: 'SAPLING' | 'HARVEST', makePublic = true) => {
    try {
      await apiRequest(`/projects/${project.id}/stage`, {
        method: 'POST',
        body: JSON.stringify({
          lifecycle_stage: nextStage,
          is_public_discoverable: makePublic,
          note: `Promoted to ${nextStage} by Campus Staff.`,
        }),
      });
      showToast(`Project promoted to ${nextStage} and cleared for Partner Discovery.`, 'success');
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const reviewQueue = projects.filter((p) => ['SUBMITTED', 'UNDER_REVIEW', 'MODIFICATION_REQUESTED'].includes(p.status));
  const kpis = analytics?.kpis;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">
            {mode === 'review-queue'
              ? 'Proposal Review Queue'
              : mode === 'projects'
              ? 'Campus Project Management'
              : mode === 'teams'
              ? 'Student Innovator Teams'
              : 'Campus Staff & Lab Control Dashboard'}
          </h1>
          <p className="text-sm text-slate-600">
            Review student proposals with AI Executive Briefs, authorize laboratory equipment access, and track prototypes.
          </p>
        </div>
        <Link to="/faculty/equipment" className="seeds-btn-secondary shrink-0">
          Manage Lab Inventory
        </Link>
      </div>

      {mode === 'overview' && kpis && (
        <div className="grid grid-cols-2 lg:grid-cols-6 gap-3.5">
          {[
            { label: 'Pending Reviews', val: kpis.pending_reviews, icon: ClipboardCheck, cls: 'bg-amber-50 text-amber-700' },
            { label: 'Approved Projects', val: kpis.approved_projects, icon: CheckCircle2, cls: 'bg-emerald-50 text-[#16865B]' },
            { label: 'Rejected Projects', val: kpis.rejected_projects, icon: XCircle, cls: 'bg-red-50 text-red-700' },
            { label: 'Lab Requests', val: kpis.pending_lab_requests, icon: FlaskConical, cls: 'bg-blue-50 text-blue-700' },
            { label: 'Prototype Ready', val: kpis.prototype_ready, icon: Cpu, cls: 'bg-teal-50 text-teal-700' },
            { label: 'Lab Utilization', val: `${kpis.lab_utilization_percent}%`, icon: FileBarChart, cls: 'bg-green-100 text-[#124734]' },
          ].map((k) => {
            const Icon = k.icon;
            return (
              <div key={k.label} className="seeds-card p-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-500">{k.label}</span>
                  <div className={`h-8 w-8 rounded-lg flex items-center justify-center ${k.cls}`}>
                    <Icon className="h-4 w-4" />
                  </div>
                </div>
                <div className="text-2xl font-extrabold text-slate-900 mt-2">{k.val}</div>
              </div>
            );
          })}
        </div>
      )}

      {/* Proposal Review Queue */}
      {(mode === 'overview' || mode === 'review-queue') && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900">Pending Proposal Review Queue ({reviewQueue.length})</h2>
              <p className="text-xs text-slate-500">Approve &amp; Grant Lab Access automatically reserves requested hardware and issues a SEEDS-LAB permission ID.</p>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Ref ID</th>
                  <th className="px-4 py-3">Proposal &amp; Team</th>
                  <th className="px-4 py-3">Requested Lab Gear</th>
                  <th className="px-4 py-3">AI Brief</th>
                  <th className="px-4 py-3 text-right">Decisions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {reviewQueue.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-8 text-center text-sm text-slate-500">
                      All submitted proposals have been reviewed.
                    </td>
                  </tr>
                ) : (
                  reviewQueue.map((p) => (
                    <tr key={p.id} className="hover:bg-slate-50/70">
                      <td className="px-4 py-3 font-mono text-xs font-bold text-[#124734]">{p.reference_id}</td>
                      <td className="px-4 py-3">
                        <Link to={`/student/projects/${p.id}`} className="font-bold text-slate-900 hover:text-[#16865B]">
                          {p.title}
                        </Link>
                        <div className="text-xs text-slate-500">
                          {p.team_name} ({p.members.length || 1} members) &bull; {p.department_code} &bull; {p.category_name}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600 max-w-xs">
                        {p.lab_requests.flatMap((lr) => lr.allocations).length > 0
                          ? p.lab_requests
                              .flatMap((lr) => lr.allocations)
                              .map((a) => `${a.equipment_name} (x${a.quantity})`)
                              .join(', ')
                          : p.required_components || 'Standard Workbench'}
                      </td>
                      <td className="px-4 py-3">
                        <button
                          onClick={() => openAiBrief(p)}
                          className="inline-flex items-center gap-1 rounded-lg bg-amber-50 border border-amber-200 px-2.5 py-1.5 text-xs font-bold text-amber-900 hover:bg-amber-100"
                        >
                          <Sparkles className="h-3.5 w-3.5" /> AI Brief
                        </button>
                      </td>
                      <td className="px-4 py-3 text-right space-x-1.5 whitespace-nowrap">
                        <button
                          onClick={() => setReviewTarget({ project: p, decision: 'APPROVED' })}
                          className="rounded-lg bg-[#124734] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#16865B]"
                        >
                          Approve &amp; Grant Lab Access
                        </button>
                        <button
                          onClick={() => setReviewTarget({ project: p, decision: 'MODIFICATION_REQUESTED' })}
                          className="rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100"
                        >
                          Modify
                        </button>
                        <button
                          onClick={() => setReviewTarget({ project: p, decision: 'REJECTED' })}
                          className="rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100"
                        >
                          Reject
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* All Projects / Stage Progression */}
      {(mode === 'overview' || mode === 'projects') && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200">
            <h2 className="text-base font-bold text-slate-900">Campus Projects &amp; Prototype Clearance</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Ref ID</th>
                  <th className="px-4 py-3">Project</th>
                  <th className="px-4 py-3">Lifecycle</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Partner Visible</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {projects.map((p) => (
                  <tr key={p.id}>
                    <td className="px-4 py-3 font-mono text-xs font-bold text-[#124734]">{p.reference_id}</td>
                    <td className="px-4 py-3">
                      <Link to={`/student/projects/${p.id}`} className="font-semibold text-slate-900 hover:text-[#16865B]">{p.title}</Link>
                      <div className="text-xs text-slate-500">{p.department_code} &bull; {p.team_name}</div>
                    </td>
                    <td className="px-4 py-3"><LifecycleTracker currentStage={p.lifecycle_stage} compact /></td>
                    <td className="px-4 py-3"><StatusBadge status={p.status} /></td>
                    <td className="px-4 py-3 text-xs font-semibold">{p.is_public_discoverable ? 'Yes (Public)' : 'Private'}</td>
                    <td className="px-4 py-3 text-right space-x-2">
                      {p.lifecycle_stage === 'SPROUT' && (
                        <button
                          onClick={() => advanceStage(p, 'SAPLING', true)}
                          className="rounded-lg bg-teal-700 px-2.5 py-1 text-xs font-bold text-white hover:bg-teal-800"
                        >
                          Mark Prototype Ready
                        </button>
                      )}
                      {p.lifecycle_stage === 'SAPLING' && (
                        <button
                          onClick={() => advanceStage(p, 'HARVEST', true)}
                          className="rounded-lg bg-[#124734] px-2.5 py-1 text-xs font-bold text-white hover:bg-[#16865B]"
                        >
                          Move to Harvest
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {mode === 'teams' && (
        <div className="grid md:grid-cols-2 gap-4">
          {projects.map((p) => (
            <div key={p.id} className="seeds-card p-5 space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-900">{p.team_name}</span>
                <span className="text-xs font-mono text-[#16865B]">{p.reference_id}</span>
              </div>
              <div className="text-sm text-slate-700">{p.title}</div>
              <div className="text-xs text-slate-500">Leader: {p.team_leader_name} ({p.contact_email})</div>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {p.members.map((m) => (
                  <span key={m.id} className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-700">
                    {m.name} {m.roll_number ? `(${m.roll_number})` : ''}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* AI Executive Brief Modal */}
      {briefProject && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm">
          <div className="w-full max-w-2xl rounded-2xl bg-white shadow-2xl border border-slate-200 overflow-hidden">
            <div className="bg-[#124734] px-6 py-4 text-white flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-[#F59E0B]" />
                <div>
                  <h3 className="font-bold text-base">AI Executive Brief &bull; {briefProject.reference_id}</h3>
                  <div className="text-xs text-emerald-200">{briefProject.title}</div>
                </div>
              </div>
              <button onClick={() => setBriefProject(null)} className="text-emerald-200 hover:text-white text-sm font-bold">Close</button>
            </div>
            <div className="p-6 space-y-4 max-h-[75vh] overflow-y-auto text-sm">
              {briefProject.ai_summary ? (
                <div className="grid sm:grid-cols-2 gap-3 text-xs">
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-3"><strong>Problem:</strong> {briefProject.ai_summary.problem}</div>
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-3"><strong>Proposed Solution:</strong> {briefProject.ai_summary.proposed_solution}</div>
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-3"><strong>Technology:</strong> {briefProject.ai_summary.technology}</div>
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-3"><strong>Expected Impact:</strong> {briefProject.ai_summary.expected_impact}</div>
                  <div className="sm:col-span-2 rounded-lg bg-emerald-50 border border-emerald-200 p-3">
                    <strong>Equipment Requirements:</strong> {briefProject.ai_summary.equipment_requirements}
                  </div>
                </div>
              ) : (
                <div className="text-xs text-slate-500">Generating structured executive brief...</div>
              )}

              {similarData && (
                <div className="rounded-xl bg-amber-50 border border-amber-200 p-3.5 text-xs space-y-1.5">
                  <div className="font-bold text-amber-950 flex items-center gap-1.5">
                    <AlertTriangle className="h-4 w-4" /> Similar Existing Campus Projects ({similarData.similar_projects?.length || 0})
                  </div>
                  {(similarData.similar_projects || []).map((sp: any) => (
                    <div key={sp.project_id} className="text-slate-800">
                      &bull; <strong>{sp.reference_id}</strong> {sp.title} ({sp.similarity_score}% match)
                    </div>
                  ))}
                </div>
              )}

              <div className="text-[11px] text-slate-500 italic">
                Advisory assistant only. Human faculty members retain full authority over approval and lab allocation decisions.
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Confirmation Dialog for Approve / Reject / Modify */}
      <ConfirmDialog
        open={Boolean(reviewTarget)}
        title={
          reviewTarget?.decision === 'APPROVED'
            ? 'Confirm Project Approval & Lab Access'
            : reviewTarget?.decision === 'REJECTED'
            ? 'Confirm Proposal Rejection'
            : 'Request Proposal Modifications'
        }
        message={
          reviewTarget?.decision === 'APPROVED'
            ? `Approve '${reviewTarget.project.title}' (${reviewTarget.project.reference_id})? This will advance the project to SPROUT, reserve requested equipment from lab stock, generate a SEEDS-LAB permission ID, and notify the student.`
            : reviewTarget?.decision === 'REJECTED'
            ? `Reject '${reviewTarget?.project.title}'? Please provide a clear rejection reason for the student team.`
            : `Request modifications for '${reviewTarget?.project.title}'? The student will be allowed to edit and resubmit.`
        }
        confirmLabel={
          busy
            ? 'Processing...'
            : reviewTarget?.decision === 'APPROVED'
            ? 'Confirm & Grant Lab Access'
            : reviewTarget?.decision === 'REJECTED'
            ? 'Confirm Rejection'
            : 'Send Modification Request'
        }
        confirmVariant={reviewTarget?.decision === 'REJECTED' ? 'danger' : 'primary'}
        onCancel={() => setReviewTarget(null)}
        onConfirm={submitDecision}
      >
        <div className="space-y-3">
          {reviewTarget?.decision === 'APPROVED' && (
            <div>
              <label className="seeds-label">Assigned Lab Schedule Slot</label>
              <input value={scheduledSlot} onChange={(e) => setScheduledSlot(e.target.value)} className="seeds-input" />
            </div>
          )}
          {reviewTarget?.decision === 'REJECTED' && (
            <div>
              <label className="seeds-label">Rejection Reason (Required) *</label>
              <textarea rows={2} value={rejectionReason} onChange={(e) => setRejectionReason(e.target.value)} className="seeds-input" placeholder="State technical or safety reasons..." />
            </div>
          )}
          <div>
            <label className="seeds-label">Faculty Comments</label>
            <textarea rows={2} value={comments} onChange={(e) => setComments(e.target.value)} className="seeds-input" placeholder="Guidance or conditions for the student team..." />
          </div>
        </div>
      </ConfirmDialog>
    </div>
  );
}
