import React, { useEffect, useState } from 'react';
import {
  Search,
  Star,
  Bookmark,
  Award,
  Handshake,
  MessageSquare,
  Send,
  Shield,
  Sparkles,
} from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { Project, ProjectCategory } from '../../types';
import { LifecycleTracker } from '../../components/LifecycleTracker';
import { StatusBadge } from '../../components/StatusBadge';
import { EmptyState } from '../../components/EmptyState';
import { useToast } from '../../context/ToastContext';

export function PartnerDashboard({
  mode = 'explore',
}: {
  mode?: 'overview' | 'explore' | 'featured' | 'saved' | 'evaluations' | 'collaborations' | 'mentorship' | 'messages';
}) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [savedIds, setSavedIds] = useState<Set<number>>(new Set());
  const [evaluations, setEvaluations] = useState<any[]>([]);
  const [collaborations, setCollaborations] = useState<any[]>([]);
  const [messages, setMessages] = useState<any[]>([]);
  const [mentorships, setMentorships] = useState<any[]>([]);
  const [categories, setCategories] = useState<ProjectCategory[]>([]);
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState('');
  const [stageFilter, setStageFilter] = useState('');
  const [loading, setLoading] = useState(true);

  // Modals
  const [evalProject, setEvalProject] = useState<Project | null>(null);
  const [collabProject, setCollabProject] = useState<Project | null>(null);
  const [msgProject, setMsgProject] = useState<Project | null>(null);

  const [scores, setScores] = useState({
    feasibility_score: 9,
    innovation_score: 9,
    social_impact_score: 9,
    market_potential_score: 8.5,
    scalability_score: 8.5,
    technical_feedback: '',
    suggested_improvements: '',
    deployment_interest: true,
  });

  const [collabForm, setCollabForm] = useState({
    collaboration_type: 'Pilot Deployment',
    proposal_message: '',
    proposed_support: '',
  });

  const [msgForm, setMsgForm] = useState({ subject: '', body: '' });
  const { showToast } = useToast();

  const load = async () => {
    setLoading(true);
    try {
      const [projRes, savedRes, evalRes, colRes, msgRes, mentRes, catRes] = await Promise.all([
        apiRequest<{ items: Project[] }>('/projects'),
        apiRequest<Project[]>('/partners/saved'),
        apiRequest<any[]>('/partners/evaluations'),
        apiRequest<any[]>('/partners/collaborations'),
        apiRequest<any[]>('/partners/messages'),
        apiRequest<any[]>('/partners/mentorship'),
        apiRequest<ProjectCategory[]>('/projects/categories'),
      ]);
      setProjects(projRes.items || []);
      setSavedIds(new Set((savedRes || []).map((s) => s.id)));
      setEvaluations(evalRes || []);
      setCollaborations(colRes || []);
      setMessages(msgRes || []);
      setMentorships(mentRes || []);
      setCategories(catRes || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const toggleSave = async (projectId: number) => {
    try {
      const res = await apiRequest<{ saved: boolean }>(`/partners/saved/${projectId}`, { method: 'POST' });
      setSavedIds((prev) => {
        const next = new Set(prev);
        if (res.saved) next.add(projectId);
        else next.delete(projectId);
        return next;
      });
      showToast(res.saved ? 'Project saved to your watchlist.' : 'Removed from saved projects.', 'info');
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const submitEvaluation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!evalProject) return;
    try {
      await apiRequest(`/partners/projects/${evalProject.id}/evaluate`, {
        method: 'POST',
        body: JSON.stringify(scores),
      });
      showToast('Prototype evaluation recorded!', 'success');
      setEvalProject(null);
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const submitCollaboration = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!collabProject) return;
    try {
      await apiRequest('/partners/collaborations', {
        method: 'POST',
        body: JSON.stringify({ project_id: collabProject.id, ...collabForm }),
      });
      showToast('Collaboration request submitted to team and Incubation Cell!', 'success');
      setCollabProject(null);
      setCollabForm({ collaboration_type: 'Pilot Deployment', proposal_message: '', proposed_support: '' });
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const submitMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!msgProject) return;
    try {
      await apiRequest('/partners/messages', {
        method: 'POST',
        body: JSON.stringify({
          project_id: msgProject.id,
          recipient_id: msgProject.owner_id,
          subject: msgForm.subject || `Inquiry regarding ${msgProject.title}`,
          body: msgForm.body,
        }),
      });
      showToast('Message delivered via internal SEEDS channel.', 'success');
      setMsgProject(null);
      setMsgForm({ subject: '', body: '' });
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const visibleProjects = projects.filter((p) => {
    if (mode === 'featured' && !p.is_featured) return false;
    if (mode === 'saved' && !savedIds.has(p.id)) return false;
    const q = search.toLowerCase();
    if (
      q &&
      !p.title.toLowerCase().includes(q) &&
      !p.technologies_used.toLowerCase().includes(q) &&
      !p.problem_statement.toLowerCase().includes(q)
    ) {
      return false;
    }
    if (catFilter && String(p.category_id) !== catFilter) return false;
    if (stageFilter && p.lifecycle_stage !== stageFilter) return false;
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">MSME &amp; NGO Industry Partner Portal</h1>
          <p className="text-sm text-slate-600">
            Discover V.R. Siddhartha prototype-ready innovations, score technical feasibility, and initiate pilot collaborations.
          </p>
        </div>
        <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1.5 text-xs font-semibold text-[#124734]">
          <Shield className="h-3.5 w-3.5 text-[#16865B]" />
          <span>IP-Protected Discovery (Sapling &amp; Harvest Only)</span>
        </div>
      </div>

      {mode === 'overview' && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: 'Cleared Prototypes', val: projects.length },
            { label: 'Saved Watchlist', val: savedIds.size },
            { label: 'Evaluations Submitted', val: evaluations.length },
            { label: 'Active Collaborations', val: collaborations.length },
          ].map((k) => (
            <div key={k.label} className="seeds-card p-4">
              <div className="text-xs font-semibold text-slate-500">{k.label}</div>
              <div className="text-2xl font-extrabold text-[#124734] mt-1">{k.val}</div>
            </div>
          ))}
        </div>
      )}

      {(mode === 'overview' || mode === 'explore' || mode === 'featured' || mode === 'saved') && (
        <>
          <div className="seeds-card p-4 grid sm:grid-cols-4 gap-3">
            <div className="sm:col-span-2 relative">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search prototypes by title, technology, or impact..."
                className="seeds-input pl-9"
              />
            </div>
            <select value={catFilter} onChange={(e) => setCatFilter(e.target.value)} className="seeds-input">
              <option value="">All Categories</option>
              {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <select value={stageFilter} onChange={(e) => setStageFilter(e.target.value)} className="seeds-input">
              <option value="">Sapling &amp; Harvest</option>
              <option value="SAPLING">Sapling (Prototype Ready)</option>
              <option value="HARVEST">Harvest (Collaborating)</option>
            </select>
          </div>

          {loading ? (
            <div className="grid md:grid-cols-2 gap-5">
              {[1, 2].map((i) => <div key={i} className="seeds-card h-64 animate-pulse bg-slate-100" />)}
            </div>
          ) : visibleProjects.length === 0 ? (
            <EmptyState title="No prototypes match your filters" description="Try clearing filters or explore all cleared campus prototypes." />
          ) : (
            <div className="grid md:grid-cols-2 gap-5">
              {visibleProjects.map((p) => {
                const isSaved = savedIds.has(p.id);
                return (
                  <div key={p.id} className="seeds-card p-5 flex flex-col justify-between space-y-4">
                    <div className="space-y-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-xs font-bold text-[#16865B]">{p.reference_id}</span>
                        <div className="flex items-center gap-2">
                          {p.is_featured && (
                            <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 border border-amber-200 px-2 py-0.5 text-[11px] font-bold text-amber-800">
                              <Star className="h-3 w-3 fill-amber-500 text-amber-500" /> Featured
                            </span>
                          )}
                          <button onClick={() => toggleSave(p.id)} className="text-slate-400 hover:text-[#16865B]" title="Save Project">
                            <Bookmark className={`h-4 w-4 ${isSaved ? 'fill-[#16865B] text-[#16865B]' : ''}`} />
                          </button>
                        </div>
                      </div>

                      <div>
                        <h3 className="text-lg font-bold text-slate-900">{p.title}</h3>
                        <div className="text-xs text-slate-500 mt-0.5">
                          {p.department_code} &bull; {p.category_name} &bull; Team: {p.team_name}
                        </div>
                      </div>

                      <p className="text-sm text-slate-700">{p.description}</p>
                      <div className="text-xs text-slate-600 bg-slate-50 rounded-lg p-3 space-y-1 border border-slate-100">
                        <div><strong>Tech Stack:</strong> {p.technologies_used}</div>
                        <div><strong>Expected Impact:</strong> {p.expected_impact}</div>
                      </div>

                      {p.average_evaluation && (
                        <div className="flex flex-wrap gap-2 text-xs font-semibold text-[#124734] bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
                          <span>Avg Score: {p.average_evaluation.overall}/10</span>
                          <span>&bull; Feasibility {p.average_evaluation.feasibility}</span>
                          <span>&bull; Impact {p.average_evaluation.social_impact}</span>
                          <span>&bull; Market {p.average_evaluation.market_potential}</span>
                        </div>
                      )}
                    </div>

                    <div className="space-y-3 pt-3 border-t border-slate-100">
                      <LifecycleTracker currentStage={p.lifecycle_stage} compact />
                      <div className="flex flex-wrap gap-2">
                        <button onClick={() => setEvalProject(p)} className="seeds-btn-secondary text-xs py-2 px-3">
                          <Award className="h-3.5 w-3.5 text-[#F59E0B]" /> Evaluate Prototype
                        </button>
                        <button onClick={() => setCollabProject(p)} className="seeds-btn-primary text-xs py-2 px-3">
                          <Handshake className="h-3.5 w-3.5" /> Contact Team to Collaborate
                        </button>
                        <button onClick={() => setMsgProject(p)} className="seeds-btn-secondary text-xs py-2 px-3">
                          <MessageSquare className="h-3.5 w-3.5" /> Message
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}

      {mode === 'evaluations' && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 font-bold text-slate-900">Submitted Prototype Evaluations</div>
          <div className="divide-y divide-slate-100">
            {evaluations.length === 0 ? (
              <div className="p-8 text-center text-sm text-slate-500">No evaluations submitted yet.</div>
            ) : (
              evaluations.map((ev) => (
                <div key={ev.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <div className="font-bold text-slate-900 text-sm">{ev.project_title} ({ev.project_reference_id})</div>
                    <div className="text-xs text-slate-600 mt-0.5">
                      Feasibility {ev.feasibility_score} &bull; Innovation {ev.innovation_score} &bull; Impact {ev.social_impact_score} &bull; Market {ev.market_potential_score} &bull; Scalability {ev.scalability_score}
                    </div>
                    {ev.technical_feedback && <div className="text-xs text-slate-700 mt-1">"{ev.technical_feedback}"</div>}
                  </div>
                  <div className="text-lg font-extrabold text-[#124734] shrink-0">{ev.overall_score}/10</div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {mode === 'collaborations' && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 font-bold text-slate-900">Collaboration &amp; Deployment Proposals</div>
          <div className="divide-y divide-slate-100">
            {collaborations.length === 0 ? (
              <div className="p-8 text-center text-sm text-slate-500">No collaboration requests yet.</div>
            ) : (
              collaborations.map((c) => (
                <div key={c.id} className="p-4 flex items-start justify-between gap-3">
                  <div>
                    <div className="font-bold text-sm text-slate-900">{c.project_title} ({c.project_reference_id})</div>
                    <div className="text-xs font-semibold text-[#16865B]">{c.collaboration_type}</div>
                    <p className="text-xs text-slate-600 mt-1">{c.proposal_message}</p>
                    {c.proposed_support && <div className="text-xs text-slate-700 mt-1"><strong>Support:</strong> {c.proposed_support}</div>}
                  </div>
                  <StatusBadge status={c.status} />
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {mode === 'mentorship' && (
        <div className="seeds-card p-6 space-y-3">
          <h2 className="text-base font-bold text-slate-900">Industry Mentorship Engagements ({mentorships.length})</h2>
          {mentorships.length === 0 ? (
            <p className="text-sm text-slate-500">Use "Explore Innovations" to connect with student teams for mentorship.</p>
          ) : (
            mentorships.map((m) => (
              <div key={m.id} className="border border-slate-200 rounded-lg p-3 flex items-center justify-between text-sm">
                <div>
                  <div className="font-bold">{m.topic}</div>
                  <div className="text-xs text-slate-500">{m.project_title}</div>
                </div>
                <StatusBadge status={m.status} />
              </div>
            ))
          )}
        </div>
      )}

      {mode === 'messages' && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 font-bold text-slate-900">Internal SEEDS Messages (Privacy-Preserving)</div>
          <div className="divide-y divide-slate-100">
            {messages.length === 0 ? (
              <div className="p-8 text-center text-sm text-slate-500">No messages yet.</div>
            ) : (
              messages.map((m) => (
                <div key={m.id} className="p-4 space-y-1">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span>From: <strong>{m.sender_name}</strong> &rarr; {m.recipient_name}</span>
                    <span>{new Date(m.created_at).toLocaleString()}</span>
                  </div>
                  <div className="font-bold text-sm text-slate-900">{m.subject}</div>
                  <p className="text-xs text-slate-700">{m.body}</p>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Evaluation Modal */}
      {evalProject && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm">
          <form onSubmit={submitEvaluation} className="w-full max-w-lg rounded-2xl bg-white shadow-2xl border border-slate-200 overflow-hidden">
            <div className="bg-[#124734] px-6 py-4 text-white">
              <h3 className="font-bold text-base">Evaluate Prototype: {evalProject.title}</h3>
              <p className="text-xs text-emerald-200">10-point institutional evaluation rubric</p>
            </div>
            <div className="p-5 space-y-3 max-h-[70vh] overflow-y-auto">
              {[
                ['feasibility_score', 'Technical Feasibility (1-10)'],
                ['innovation_score', 'Innovation (1-10)'],
                ['social_impact_score', 'Social / Environmental Impact (1-10)'],
                ['market_potential_score', 'Market Potential (1-10)'],
                ['scalability_score', 'Scalability (1-10)'],
              ].map(([key, label]) => (
                <div key={key} className="flex items-center justify-between gap-4">
                  <label className="text-xs font-semibold text-slate-700">{label}</label>
                  <input
                    type="number"
                    min={1}
                    max={10}
                    step={0.1}
                    value={(scores as any)[key]}
                    onChange={(e) => setScores({ ...scores, [key]: Number(e.target.value) })}
                    className="w-20 rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm font-bold text-center"
                  />
                </div>
              ))}
              <div>
                <label className="seeds-label">Technical Feedback</label>
                <textarea rows={2} value={scores.technical_feedback} onChange={(e) => setScores({ ...scores, technical_feedback: e.target.value })} className="seeds-input" />
              </div>
              <div>
                <label className="seeds-label">Suggested Improvements</label>
                <textarea rows={2} value={scores.suggested_improvements} onChange={(e) => setScores({ ...scores, suggested_improvements: e.target.value })} className="seeds-input" />
              </div>
              <label className="flex items-center gap-2 text-xs font-semibold text-slate-700">
                <input type="checkbox" checked={scores.deployment_interest} onChange={(e) => setScores({ ...scores, deployment_interest: e.target.checked })} />
                Express interest in pilot deployment
              </label>
            </div>
            <div className="bg-slate-50 px-5 py-3.5 flex justify-end gap-2 border-t border-slate-100">
              <button type="button" onClick={() => setEvalProject(null)} className="seeds-btn-secondary">Cancel</button>
              <button type="submit" className="seeds-btn-primary">Submit Evaluation</button>
            </div>
          </form>
        </div>
      )}

      {/* Collaborate Modal */}
      {collabProject && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm">
          <form onSubmit={submitCollaboration} className="w-full max-w-lg rounded-2xl bg-white shadow-2xl border border-slate-200 overflow-hidden">
            <div className="bg-[#124734] px-6 py-4 text-white">
              <h3 className="font-bold text-base">Collaborate on {collabProject.title}</h3>
              <p className="text-xs text-emerald-200">Advances project to HARVEST &amp; notifies student team + Incubation Cell</p>
            </div>
            <div className="p-5 space-y-3">
              <div>
                <label className="seeds-label">Collaboration Type</label>
                <select value={collabForm.collaboration_type} onChange={(e) => setCollabForm({ ...collabForm, collaboration_type: e.target.value })} className="seeds-input">
                  <option>Pilot Deployment</option>
                  <option>Funding / Seed Grant</option>
                  <option>Co-Development</option>
                  <option>Industry Mentorship</option>
                  <option>Commercial Licensing</option>
                </select>
              </div>
              <div>
                <label className="seeds-label">Proposed Support / Scope</label>
                <input value={collabForm.proposed_support} onChange={(e) => setCollabForm({ ...collabForm, proposed_support: e.target.value })} placeholder="e.g. Field trial across 10 farms + ₹50,000 hardware grant" className="seeds-input" />
              </div>
              <div>
                <label className="seeds-label">Proposal Message *</label>
                <textarea required rows={3} value={collabForm.proposal_message} onChange={(e) => setCollabForm({ ...collabForm, proposal_message: e.target.value })} className="seeds-input" />
              </div>
            </div>
            <div className="bg-slate-50 px-5 py-3.5 flex justify-end gap-2 border-t border-slate-100">
              <button type="button" onClick={() => setCollabProject(null)} className="seeds-btn-secondary">Cancel</button>
              <button type="submit" className="seeds-btn-primary">Send Collaboration Request</button>
            </div>
          </form>
        </div>
      )}

      {/* Message Modal */}
      {msgProject && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm">
          <form onSubmit={submitMessage} className="w-full max-w-md rounded-2xl bg-white shadow-2xl border border-slate-200 overflow-hidden">
            <div className="bg-[#124734] px-6 py-4 text-white">
              <h3 className="font-bold text-base">Message Team: {msgProject.team_name}</h3>
            </div>
            <div className="p-5 space-y-3">
              <div>
                <label className="seeds-label">Subject</label>
                <input value={msgForm.subject} onChange={(e) => setMsgForm({ ...msgForm, subject: e.target.value })} placeholder={`Regarding ${msgProject.title}`} className="seeds-input" />
              </div>
              <div>
                <label className="seeds-label">Message *</label>
                <textarea required rows={3} value={msgForm.body} onChange={(e) => setMsgForm({ ...msgForm, body: e.target.value })} className="seeds-input" />
              </div>
            </div>
            <div className="bg-slate-50 px-5 py-3.5 flex justify-end gap-2 border-t border-slate-100">
              <button type="button" onClick={() => setMsgProject(null)} className="seeds-btn-secondary">Cancel</button>
              <button type="submit" className="seeds-btn-primary"><Send className="h-3.5 w-3.5" /> Send</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
