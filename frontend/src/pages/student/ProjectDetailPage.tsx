import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, Download, Sparkles, Edit3, CheckCircle2 } from 'lucide-react';
import { apiRequest, downloadProtectedFile } from '../../lib/api';
import { Project } from '../../types';
import { LifecycleTracker } from '../../components/LifecycleTracker';
import { StatusBadge } from '../../components/StatusBadge';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';

export function ProjectDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { showToast } = useToast();
  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [editTitle, setEditTitle] = useState('');
  const [editSolution, setEditSolution] = useState('');
  const [aiBusy, setAiBusy] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const data = await apiRequest<Project>(`/projects/${id}`);
      setProject(data);
      setEditTitle(data.title);
      setEditSolution(data.proposed_solution);
    } catch (err: any) {
      showToast(err.message || 'Could not load project', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const handleSaveEdit = async (resubmit = false) => {
    if (!project) return;
    try {
      const updated = await apiRequest<Project>(`/projects/${project.id}`, {
        method: 'PUT',
        body: JSON.stringify({ title: editTitle, proposed_solution: editSolution, resubmit }),
      });
      setProject(updated);
      setEditing(false);
      showToast(resubmit ? 'Proposal updated and resubmitted!' : 'Proposal saved.', 'success');
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const refreshSummary = async () => {
    if (!project) return;
    setAiBusy(true);
    try {
      await apiRequest(`/ai/projects/${project.id}/summarize`, { method: 'POST' });
      await load();
      showToast('AI Executive Brief refreshed.', 'success');
    } catch (err: any) {
      showToast(err.message, 'error');
    } finally {
      setAiBusy(false);
    }
  };

  if (loading) {
    return <div className="seeds-card h-80 animate-pulse bg-slate-100" />;
  }
  if (!project) return null;

  const canStudentEdit =
    user?.role_name === 'STUDENT' &&
    project.owner_id === user.id &&
    ['DRAFT', 'MODIFICATION_REQUESTED'].includes(project.status);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <Link to={user?.role_name === 'STUDENT' ? '/student/projects' : '/faculty/projects'} className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#16865B] hover:underline">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Projects
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="font-mono text-sm font-bold text-[#124734] bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 rounded-lg">
              {project.reference_id}
            </span>
            {project.approval_reference_id && (
              <span className="font-mono text-xs font-bold text-emerald-800 bg-emerald-100 px-2.5 py-0.5 rounded-lg">
                Approval: {project.approval_reference_id}
              </span>
            )}
            <StatusBadge status={project.status} />
          </div>
          <h1 className="text-2xl font-extrabold text-slate-900">{project.title}</h1>
          <div className="text-xs text-slate-500">
            {project.department_name} ({project.department_code}) &bull; {project.category_name} &bull; Team: <strong>{project.team_name}</strong>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {canStudentEdit && (
            <button onClick={() => setEditing(!editing)} className="seeds-btn-secondary">
              <Edit3 className="h-4 w-4" /> Edit Proposal
            </button>
          )}
          <button onClick={refreshSummary} disabled={aiBusy} className="seeds-btn-secondary">
            <Sparkles className="h-4 w-4 text-[#F59E0B]" />
            <span>{aiBusy ? 'Summarizing...' : 'AI Executive Brief'}</span>
          </button>
        </div>
      </div>

      {/* 4-Stage Visual Lifecycle Tracker */}
      <div className="seeds-card p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-600">
            4-Stage Innovation Lifecycle ({project.completion_percentage}% Complete)
          </h2>
          <span className="text-xs text-slate-500">
            Mentor: <strong>{project.mentor_name || 'Pending Assignment'}</strong>
          </span>
        </div>
        <LifecycleTracker currentStage={project.lifecycle_stage} />
      </div>

      {editing && (
        <div className="seeds-card p-5 space-y-4 border-amber-300">
          <h3 className="text-base font-bold text-slate-900">Edit &amp; Resubmit Proposal</h3>
          <div>
            <label className="seeds-label">Project Title</label>
            <input value={editTitle} onChange={(e) => setEditTitle(e.target.value)} className="seeds-input" />
          </div>
          <div>
            <label className="seeds-label">Proposed Solution</label>
            <textarea rows={4} value={editSolution} onChange={(e) => setEditSolution(e.target.value)} className="seeds-input" />
          </div>
          <div className="flex gap-2">
            <button onClick={() => handleSaveEdit(false)} className="seeds-btn-secondary">Save Changes</button>
            <button onClick={() => handleSaveEdit(true)} className="seeds-btn-primary">
              <CheckCircle2 className="h-4 w-4" /> Save &amp; Resubmit for Review
            </button>
          </div>
        </div>
      )}

      {project.rejection_reason && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-900">
          <strong>Rejection Reason:</strong> {project.rejection_reason}
        </div>
      )}

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 space-y-6">
          <div className="seeds-card p-6 space-y-4">
            <h2 className="text-lg font-bold text-slate-900">Technical Proposal</h2>
            <div>
              <div className="text-xs font-bold uppercase text-slate-500">Description</div>
              <p className="text-sm text-slate-700 mt-1 whitespace-pre-line">{project.description}</p>
            </div>
            <div>
              <div className="text-xs font-bold uppercase text-slate-500">Problem Statement</div>
              <p className="text-sm text-slate-700 mt-1 whitespace-pre-line">{project.problem_statement}</p>
            </div>
            <div>
              <div className="text-xs font-bold uppercase text-slate-500">Proposed Solution</div>
              <p className="text-sm text-slate-700 mt-1 whitespace-pre-line">{project.proposed_solution}</p>
            </div>
            <div className="grid sm:grid-cols-2 gap-4 pt-2 border-t border-slate-100 text-sm">
              <div><strong>Technologies:</strong> {project.technologies_used || '-'}</div>
              <div><strong>Estimated Budget:</strong> ₹{project.estimated_budget.toLocaleString()}</div>
              <div><strong>Expected Impact:</strong> {project.expected_impact || '-'}</div>
              <div><strong>Preferred Lab:</strong> {project.preferred_lab_name || '-'}</div>
            </div>
          </div>

          {/* AI Executive Brief */}
          {project.ai_summary && (
            <div className="seeds-card p-6 space-y-3 border-emerald-200 bg-emerald-50/30">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-[#124734] flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-[#F59E0B]" /> Executive AI Brief
                </h2>
                <span className="text-[11px] font-semibold text-slate-500">
                  Provider: {project.ai_summary.provider || 'SEEDS AI'}
                </span>
              </div>
              <div className="grid sm:grid-cols-2 gap-3 text-xs">
                <div className="bg-white rounded-lg p-3 border border-slate-200"><strong>Problem:</strong> {project.ai_summary.problem}</div>
                <div className="bg-white rounded-lg p-3 border border-slate-200"><strong>Solution:</strong> {project.ai_summary.proposed_solution}</div>
                <div className="bg-white rounded-lg p-3 border border-slate-200"><strong>Technology:</strong> {project.ai_summary.technology}</div>
                <div className="bg-white rounded-lg p-3 border border-slate-200"><strong>Equipment:</strong> {project.ai_summary.equipment_requirements}</div>
              </div>
            </div>
          )}

          {/* Lab Allocations */}
          <div className="seeds-card p-6 space-y-3">
            <h2 className="text-lg font-bold text-slate-900">Laboratory Allocations &amp; Permissions</h2>
            {project.lab_requests.length === 0 ? (
              <p className="text-sm text-slate-500">No laboratory allocations recorded for this project yet.</p>
            ) : (
              project.lab_requests.map((lr) => (
                <div key={lr.id} className="rounded-xl border border-slate-200 p-4 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-bold text-sm text-slate-900">
                      {lr.laboratory_name} {lr.permission_id && <span className="ml-2 font-mono text-xs text-[#16865B]">({lr.permission_id})</span>}
                    </div>
                    <StatusBadge status={lr.status} />
                  </div>
                  <div className="text-xs text-slate-600">
                    Duration: {lr.usage_duration} {lr.scheduled_slot && `• Slot: ${lr.scheduled_slot}`}
                  </div>
                  <div className="flex flex-wrap gap-2 pt-1">
                    {lr.allocations.map((al) => (
                      <span key={al.id} className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700">
                        {al.equipment_name} &times;{al.quantity} ({al.status})
                      </span>
                    ))}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="lg:col-span-4 space-y-6">
          {/* Team */}
          <div className="seeds-card p-5 space-y-3">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-600">Team Members</h3>
            <ul className="space-y-2 text-sm">
              {project.members.map((m) => (
                <li key={m.id} className="flex items-center justify-between border-b border-slate-100 pb-2 last:border-0">
                  <div>
                    <div className="font-semibold text-slate-900">{m.name}</div>
                    <div className="text-xs text-slate-500">{m.roll_number}</div>
                  </div>
                  <span className="text-xs font-medium text-[#16865B]">{m.role_in_team}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Attachments */}
          <div className="seeds-card p-5 space-y-3">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-600">Documents &amp; Attachments</h3>
            {project.attachments.length === 0 ? (
              <p className="text-xs text-slate-500">No files attached.</p>
            ) : (
              <ul className="space-y-2">
                {project.attachments.map((att) => (
                  <li key={att.id} className="flex items-center justify-between text-xs bg-slate-50 rounded-lg px-3 py-2 border border-slate-200">
                    <span className="truncate font-medium text-slate-700">{att.file_name}</span>
                    <button
                      onClick={() => downloadProtectedFile(`/projects/${project.id}/attachments/${att.id}/download`, att.file_name)}
                      className="text-[#16865B] font-bold inline-flex items-center gap-1 shrink-0 ml-2"
                    >
                      <Download className="h-3.5 w-3.5" /> Download
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Partner Evaluations */}
          {project.evaluations.length > 0 && (
            <div className="seeds-card p-5 space-y-3">
              <h3 className="text-sm font-bold uppercase tracking-wider text-slate-600">Partner Evaluations</h3>
              {project.evaluations.map((ev) => (
                <div key={ev.id} className="rounded-lg bg-emerald-50/60 border border-emerald-200 p-3 text-xs space-y-1">
                  <div className="font-bold text-[#124734]">{ev.organization_name} &bull; {ev.overall_score}/10</div>
                  <div className="text-slate-600">
                    Feasibility {ev.feasibility_score} &bull; Impact {ev.social_impact_score} &bull; Market {ev.market_potential_score}
                  </div>
                  {ev.technical_feedback && <p className="text-slate-700 italic">"{ev.technical_feedback}"</p>}
                </div>
              ))}
            </div>
          )}

          {/* Approval History */}
          <div className="seeds-card p-5 space-y-3">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-600">Status History</h3>
            <div className="space-y-3">
              {project.status_history.map((h) => (
                <div key={h.id} className="border-l-2 border-[#16865B] pl-3 text-xs space-y-0.5">
                  <div className="font-bold text-slate-900">{h.to_stage} &bull; {h.to_status}</div>
                  <div className="text-slate-600">{h.note}</div>
                  <div className="text-[11px] text-slate-400">
                    {h.changed_by_name} &bull; {new Date(h.created_at).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
