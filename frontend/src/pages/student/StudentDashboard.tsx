import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { PlusCircle, Search, ArrowRight, FolderKanban, Clock, CheckCircle2, Cpu, FlaskConical } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { Project, LabRequestItem } from '../../types';
import { StatusBadge } from '../../components/StatusBadge';
import { LifecycleTracker } from '../../components/LifecycleTracker';
import { EmptyState } from '../../components/EmptyState';

export function StudentDashboard({ mode = 'overview' }: { mode?: 'overview' | 'projects' | 'tracking' }) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [labRequests, setLabRequests] = useState<LabRequestItem[]>([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      apiRequest<{ items: Project[] }>('/projects'),
      apiRequest<LabRequestItem[]>('/labs/requests'),
    ])
      .then(([projRes, labRes]) => {
        setProjects(projRes.items || []);
        setLabRequests(labRes || []);
      })
      .finally(() => setLoading(false));
  }, []);

  const filtered = projects.filter((p) => {
    const q = search.toLowerCase();
    const matchesSearch =
      !q ||
      p.title.toLowerCase().includes(q) ||
      p.reference_id.toLowerCase().includes(q) ||
      p.category_name.toLowerCase().includes(q);
    const matchesStatus = !statusFilter || p.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const kpis = [
    { label: 'Total Projects', value: projects.length, icon: FolderKanban, color: 'text-[#124734] bg-emerald-50' },
    {
      label: 'Pending Reviews',
      value: projects.filter((p) => p.status === 'SUBMITTED' || p.status === 'UNDER_REVIEW' || p.status === 'MODIFICATION_REQUESTED').length,
      icon: Clock,
      color: 'text-amber-700 bg-amber-50',
    },
    {
      label: 'Approved Projects',
      value: projects.filter((p) => ['SPROUT', 'SAPLING', 'HARVEST'].includes(p.lifecycle_stage)).length,
      icon: CheckCircle2,
      color: 'text-[#16865B] bg-emerald-50',
    },
    {
      label: 'Prototype Ready',
      value: projects.filter((p) => ['SAPLING', 'HARVEST'].includes(p.lifecycle_stage)).length,
      icon: Cpu,
      color: 'text-teal-700 bg-teal-50',
    },
    {
      label: 'Active Lab Requests',
      value: labRequests.filter((l) => l.status !== 'REJECTED').length,
      icon: FlaskConical,
      color: 'text-blue-700 bg-blue-50',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">
            {mode === 'tracking' ? 'Project Lifecycle Tracking' : mode === 'projects' ? 'My Innovation Projects' : 'Student Innovator Portal'}
          </h1>
          <p className="text-sm text-slate-600">
            Track your proposals from initial Seed idea through Sprout lab access, Sapling prototype, and Harvest commercialization.
          </p>
        </div>
        <Link to="/student/submit" className="seeds-btn-primary shrink-0">
          <PlusCircle className="h-4 w-4" />
          <span>Submit New Idea</span>
        </Link>
      </div>

      {mode === 'overview' && (
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          {kpis.map((k) => {
            const Icon = k.icon;
            return (
              <div key={k.label} className="seeds-card p-4 flex items-center justify-between">
                <div>
                  <div className="text-xs font-semibold text-slate-500">{k.label}</div>
                  <div className="text-2xl font-extrabold text-slate-900 mt-1">{k.value}</div>
                </div>
                <div className={`h-10 w-10 rounded-xl flex items-center justify-center ${k.color}`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Search & Filter */}
      <div className="seeds-card p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by project title, reference ID (SEEDS-2026-...), or category..."
            className="seeds-input pl-9"
          />
        </div>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="seeds-input sm:w-56">
          <option value="">All Statuses</option>
          <option value="SUBMITTED">Submitted</option>
          <option value="MODIFICATION_REQUESTED">Modification Requested</option>
          <option value="APPROVED">Approved (Lab Access)</option>
          <option value="PROTOTYPE_READY">Prototype Ready</option>
          <option value="COLLABORATING">Collaborating</option>
          <option value="REJECTED">Rejected</option>
        </select>
      </div>

      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => <div key={i} className="seeds-card h-28 animate-pulse bg-slate-100" />)}
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No projects found"
          description="Submit your first innovation proposal to initiate faculty review and campus lab allocation."
          action={
            <Link to="/student/submit" className="seeds-btn-primary">
              <PlusCircle className="h-4 w-4" />
              <span>Submit New Idea</span>
            </Link>
          }
        />
      ) : mode === 'tracking' ? (
        <div className="space-y-5">
          {filtered.map((proj) => (
            <div key={proj.id} className="seeds-card p-5 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-[#16865B]">{proj.reference_id}</span>
                    <StatusBadge status={proj.status} />
                  </div>
                  <h3 className="text-lg font-bold text-slate-900 mt-1">{proj.title}</h3>
                  <div className="text-xs text-slate-500 mt-0.5">
                    Completion: <strong>{proj.completion_percentage}%</strong> &bull; Last Updated: {new Date(proj.updated_at).toLocaleDateString()}
                  </div>
                </div>
                <Link to={`/student/projects/${proj.id}`} className="seeds-btn-secondary">
                  <span>Full Timeline</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
              <LifecycleTracker currentStage={proj.lifecycle_stage} />
              {proj.faculty_remarks && (
                <div className="rounded-lg bg-slate-50 border border-slate-200 px-3.5 py-2.5 text-xs text-slate-700">
                  <strong>Faculty Remarks:</strong> {proj.faculty_remarks}
                </div>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="seeds-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Ref ID</th>
                  <th className="px-4 py-3">Project Title</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Stage</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Budget</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-mono text-xs font-bold text-[#124734]">{p.reference_id}</td>
                    <td className="px-4 py-3">
                      <div className="font-semibold text-slate-900">{p.title}</div>
                      <div className="text-xs text-slate-500">{p.team_name}</div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">{p.category_name}</td>
                    <td className="px-4 py-3"><LifecycleTracker currentStage={p.lifecycle_stage} compact /></td>
                    <td className="px-4 py-3"><StatusBadge status={p.status} /></td>
                    <td className="px-4 py-3 text-xs font-semibold text-slate-700">₹{p.estimated_budget.toLocaleString()}</td>
                    <td className="px-4 py-3 text-right">
                      <Link to={`/student/projects/${p.id}`} className="text-xs font-bold text-[#16865B] hover:underline">
                        View Details &rarr;
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
