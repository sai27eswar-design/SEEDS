import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, Star, ArrowLeft } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { Project, ProjectCategory } from '../types';
import { SeedsLogo } from '../components/SeedsLogo';
import { LifecycleTracker } from '../components/LifecycleTracker';
import { EmptyState } from '../components/EmptyState';

export function ShowcasePage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [categories, setCategories] = useState<ProjectCategory[]>([]);
  const [search, setSearch] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [stage, setStage] = useState('');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const qs = new URLSearchParams();
      if (search) qs.set('search', search);
      if (categoryId) qs.set('category_id', categoryId);
      if (stage) qs.set('stage', stage);
      const data = await apiRequest<Project[]>(`/projects/public?${qs.toString()}`);
      setProjects(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    apiRequest<ProjectCategory[]>('/projects/categories').then(setCategories).catch(() => {});
  }, []);

  useEffect(() => {
    load();
  }, [categoryId, stage]);

  return (
    <div className="min-h-screen bg-[#F7F9F6]">
      <header className="bg-white border-b border-slate-200 px-4 sm:px-6 py-3.5">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <Link to="/"><SeedsLogo /></Link>
          <div className="flex items-center gap-3">
            <Link to="/" className="seeds-btn-secondary">
              <ArrowLeft className="h-4 w-4" />
              <span>Home</span>
            </Link>
            <Link to="/login" className="seeds-btn-primary">Portal Sign In</Link>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-6">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-[#16865B]">
            V.R. Siddhartha Deemed to be University
          </span>
          <h1 className="text-3xl font-extrabold text-slate-900 mt-1">Campus Innovation Showcase</h1>
          <p className="text-sm text-slate-600 mt-1">
            Approved student prototypes cleared for public visibility and industry collaboration.
          </p>
        </div>

        <div className="seeds-card p-4 grid sm:grid-cols-4 gap-3">
          <div className="sm:col-span-2 relative">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && load()}
              placeholder="Search title, technology, or reference ID..."
              className="seeds-input pl-9"
            />
          </div>
          <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)} className="seeds-input">
            <option value="">All Categories</option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <select value={stage} onChange={(e) => setStage(e.target.value)} className="seeds-input">
            <option value="">All Stages</option>
            <option value="SPROUT">Sprout (Lab Approved)</option>
            <option value="SAPLING">Sapling (Prototype Ready)</option>
            <option value="HARVEST">Harvest (Collaborating)</option>
          </select>
        </div>

        {loading ? (
          <div className="grid md:grid-cols-3 gap-5">
            {[1, 2, 3].map((i) => (
              <div key={i} className="seeds-card h-64 animate-pulse bg-slate-100" />
            ))}
          </div>
        ) : projects.length === 0 ? (
          <EmptyState title="No matching public prototypes" description="Adjust your filters or check back after faculty clears new prototypes." />
        ) : (
          <div className="grid md:grid-cols-3 gap-5">
            {projects.map((p) => (
              <div key={p.id} className="seeds-card p-5 flex flex-col justify-between space-y-4">
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-[#16865B]">{p.reference_id}</span>
                    {p.is_featured && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 border border-amber-200 px-2 py-0.5 text-[11px] font-bold text-amber-800">
                        <Star className="h-3 w-3 fill-amber-500 text-amber-500" />
                        Featured
                      </span>
                    )}
                  </div>
                  <h3 className="text-base font-bold text-slate-900">{p.title}</h3>
                  <div className="text-xs font-medium text-slate-500">{p.department_code} &bull; {p.category_name}</div>
                  <p className="text-sm text-slate-600 line-clamp-3">{p.description}</p>
                  <div className="text-xs text-slate-500"><strong>Stack:</strong> {p.technologies_used || 'Embedded & Software'}</div>
                </div>
                <div className="pt-3 border-t border-slate-100 space-y-2">
                  <LifecycleTracker currentStage={p.lifecycle_stage} compact />
                  {p.average_evaluation && (
                    <div className="text-xs font-semibold text-emerald-800 bg-emerald-50 rounded-lg px-2.5 py-1.5">
                      Industry Score: {p.average_evaluation.overall}/10
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
