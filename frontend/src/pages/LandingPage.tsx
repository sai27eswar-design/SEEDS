import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Sprout,
  Cpu,
  Trees,
  Handshake,
  ShieldCheck,
  Sparkles,
  FlaskConical,
  Building2,
  CheckCircle2,
} from 'lucide-react';
import { SeedsLogo } from '../components/SeedsLogo';
import { apiRequest } from '../lib/api';
import { Project } from '../types';
import { useAuth } from '../context/AuthContext';
import { LifecycleTracker } from '../components/LifecycleTracker';

export function LandingPage() {
  const { user, getDashboardHome } = useAuth();
  const [featured, setFeatured] = useState<Project[]>([]);

  useEffect(() => {
    apiRequest<Project[]>('/projects/public')
      .then((res) => setFeatured(res.slice(0, 3)))
      .catch(() => {});
  }, []);

  return (
    <div className="min-h-screen bg-[#F7F9F6] text-[#1F2937]">
      {/* Navbar */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-3">
            <SeedsLogo />
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600">
            <a href="#lifecycle" className="hover:text-[#124734]">How It Works</a>
            <a href="#portals" className="hover:text-[#124734]">Portals</a>
            <Link to="/showcase" className="hover:text-[#124734]">Innovation Showcase</Link>
          </nav>
          <div className="flex items-center gap-2.5">
            {user ? (
              <Link to={getDashboardHome()} className="seeds-btn-primary">
                <span>Go to Dashboard</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="seeds-btn-secondary">Sign In</Link>
                <Link to="/register" className="seeds-btn-primary">Register</Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative bg-[#124734] text-white overflow-hidden">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-16 sm:py-22 grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/10 border border-emerald-400/30 px-3.5 py-1.5 text-xs font-semibold text-emerald-100">
              <Building2 className="h-3.5 w-3.5 text-[#F59E0B]" />
              <span>V.R. Siddhartha Deemed to be University &bull; Campus Incubation Portal</span>
            </div>
            <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-tight">
              Transform Campus Ideas into Real-World Prototypes &amp; Startups.
            </h1>
            <p className="text-base sm:text-lg text-emerald-100/90 max-w-2xl leading-relaxed">
              <strong>SEEDS (Student Entrepreneurship and Education Development System)</strong> digitizes the complete innovation journey&mdash;from student proposal submission and AI-assisted faculty review to live lab equipment allocation and MSME/NGO commercialization.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                to={user ? getDashboardHome() : '/login'}
                className="inline-flex items-center gap-2 rounded-lg bg-[#F59E0B] px-5 py-3 text-sm font-bold text-slate-900 hover:bg-amber-400 transition-colors"
              >
                <span>{user ? 'Open My Portal' : 'Launch SEEDS Portal'}</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/showcase"
                className="inline-flex items-center gap-2 rounded-lg border border-emerald-300/40 bg-white/10 px-5 py-3 text-sm font-semibold text-white hover:bg-white/20 transition-colors"
              >
                <span>Explore Campus Prototypes</span>
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-2xl bg-white text-slate-900 p-6 shadow-2xl border border-emerald-900/10 space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-[#16865B]">
                  Campus Innovation Impact
                </span>
                <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-bold text-[#124734]">
                  Live Database
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-[#F7F9F6] p-3.5 border border-slate-200/70">
                  <div className="text-2xl font-extrabold text-[#124734]">&lt; 48 hrs</div>
                  <div className="text-xs text-slate-600 mt-0.5">Target Lab Approval Time</div>
                </div>
                <div className="rounded-xl bg-[#F7F9F6] p-3.5 border border-slate-200/70">
                  <div className="text-2xl font-extrabold text-[#16865B]">4 Stages</div>
                  <div className="text-xs text-slate-600 mt-0.5">Seed to Harvest Tracking</div>
                </div>
                <div className="rounded-xl bg-[#F7F9F6] p-3.5 border border-slate-200/70">
                  <div className="text-2xl font-extrabold text-[#F59E0B]">7 Roles</div>
                  <div className="text-xs text-slate-600 mt-0.5">RBAC Campus Governance</div>
                </div>
                <div className="rounded-xl bg-[#F7F9F6] p-3.5 border border-slate-200/70">
                  <div className="text-2xl font-extrabold text-[#124734]">AI + Lab</div>
                  <div className="text-xs text-slate-600 mt-0.5">Live Stock &amp; Similarity Check</div>
                </div>
              </div>
              <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3 text-xs text-emerald-950 flex items-start gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-[#16865B] shrink-0 mt-0.5" />
                <span>
                  Use the <strong>Quick Role Switcher</strong> in the bottom-right corner to test Student, Faculty, Lab Admin, Incubation Admin, and MSME/NGO Partner dashboards live.
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 4-Stage Lifecycle */}
      <section id="lifecycle" className="max-w-7xl mx-auto px-4 sm:px-6 py-14 space-y-6">
        <div className="text-center max-w-2xl mx-auto">
          <span className="text-xs font-bold uppercase tracking-wider text-[#16865B]">How SEEDS Works</span>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-1">
            The 4-Stage Campus Innovation Lifecycle
          </h2>
          <p className="text-sm text-slate-600 mt-2">
            Every student innovation moves transparently from initial validation to laboratory prototyping and external MSME/NGO commercialization.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { icon: Sprout, title: '1. SEED', desc: 'Students submit structured proposals with AI categorization, similarity checks, and equipment selection.', color: 'bg-amber-50 text-amber-700' },
            { icon: Cpu, title: '2. SPROUT', desc: 'Faculty approves proposal, Lab Admin allocates stock atomically, and issues SEEDS-LAB permission IDs.', color: 'bg-emerald-50 text-[#16865B]' },
            { icon: Trees, title: '3. SAPLING', desc: 'Prototype built in campus labs, benchmarked, and cleared for public MSME & NGO partner discovery.', color: 'bg-teal-50 text-teal-800' },
            { icon: Handshake, title: '4. HARVEST', desc: 'MSME and NGO partners evaluate prototypes on 5 criteria and initiate pilot deployments or funding.', color: 'bg-green-100 text-[#124734]' },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="seeds-card p-5 space-y-3">
                <div className={`h-10 w-10 rounded-xl flex items-center justify-center ${item.color}`}>
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-bold text-slate-900">{item.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{item.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Portals */}
      <section id="portals" className="bg-white border-y border-slate-200 py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 space-y-8">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-[#16865B]">Connected Ecosystem</span>
              <h2 className="text-2xl font-extrabold text-slate-900 mt-1">Role-Based Institutional Portals</h2>
            </div>
            <Link to="/register" className="text-sm font-semibold text-[#16865B] hover:underline inline-flex items-center gap-1">
              <span>Create Campus Account</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="grid md:grid-cols-3 gap-5">
            <div className="seeds-card p-6 space-y-3">
              <Sparkles className="h-6 w-6 text-[#F59E0B]" />
              <h3 className="text-lg font-bold text-slate-900">Student Innovator Portal</h3>
              <p className="text-sm text-slate-600">
                5-step guided submission, AI equipment suggestions, duplicate checks, document uploads, and live 4-stage milestone tracking.
              </p>
            </div>
            <div className="seeds-card p-6 space-y-3">
              <FlaskConical className="h-6 w-6 text-[#16865B]" />
              <h3 className="text-lg font-bold text-slate-900">Faculty &amp; Lab Control</h3>
              <p className="text-sm text-slate-600">
                AI Executive Briefs, confirmed approve/reject workflows, atomic lab inventory deduction, permission IDs, and equipment returns.
              </p>
            </div>
            <div className="seeds-card p-6 space-y-3">
              <ShieldCheck className="h-6 w-6 text-[#124734]" />
              <h3 className="text-lg font-bold text-slate-900">MSME, NGO &amp; Incubation Cell</h3>
              <p className="text-sm text-slate-600">
                IP-protected prototype discovery, 5-metric partner scoring, collaboration proposals, CSV/PDF reports, and audit trails.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Featured Public Projects */}
      {featured.length > 0 && (
        <section className="max-w-7xl mx-auto px-4 sm:px-6 py-14 space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-[#16865B]">Campus Showcase</span>
              <h2 className="text-2xl font-extrabold text-slate-900 mt-1">Featured V.R. Siddhartha Prototypes</h2>
            </div>
            <Link to="/showcase" className="seeds-btn-secondary">View All</Link>
          </div>
          <div className="grid md:grid-cols-3 gap-5">
            {featured.map((proj) => (
              <div key={proj.id} className="seeds-card p-5 flex flex-col justify-between space-y-4">
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-[#16865B]">{proj.reference_id}</span>
                    <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-[11px] font-semibold text-[#124734]">
                      {proj.department_code} &bull; {proj.category_name}
                    </span>
                  </div>
                  <h3 className="text-base font-bold text-slate-900">{proj.title}</h3>
                  <p className="text-sm text-slate-600 line-clamp-3">{proj.description}</p>
                </div>
                <div className="space-y-3 pt-2 border-t border-slate-100">
                  <LifecycleTracker currentStage={proj.lifecycle_stage} compact />
                  {proj.average_evaluation && (
                    <div className="text-xs font-semibold text-amber-700 bg-amber-50 rounded-lg px-2.5 py-1.5">
                      Partner Rating: {proj.average_evaluation.overall}/10 ({proj.average_evaluation.count} review)
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      <footer className="bg-[#124734] text-emerald-100 py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs">
          <div>
            <strong>SEEDS</strong> &mdash; Student Entrepreneurship and Education Development System &bull; V.R. Siddhartha Deemed to be University
          </div>
          <div className="flex items-center gap-4">
            <Link to="/showcase" className="hover:text-white">Showcase</Link>
            <Link to="/login" className="hover:text-white">Portal Login</Link>
            <Link to="/register" className="hover:text-white">Register</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
