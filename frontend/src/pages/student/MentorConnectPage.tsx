import React, { useEffect, useState } from 'react';
import { Users, Send } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { Project } from '../../types';
import { StatusBadge } from '../../components/StatusBadge';
import { useToast } from '../../context/ToastContext';

export function MentorConnectPage() {
  const [mentors, setMentors] = useState<any[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [requests, setRequests] = useState<any[]>([]);
  const [projectId, setProjectId] = useState('');
  const [mentorId, setMentorId] = useState('');
  const [topic, setTopic] = useState('');
  const [message, setMessage] = useState('');
  const { showToast } = useToast();

  const load = async () => {
    const [mData, pData, rData] = await Promise.all([
      apiRequest<any[]>('/projects/mentors'),
      apiRequest<{ items: Project[] }>('/projects'),
      apiRequest<any[]>('/partners/mentorship'),
    ]);
    setMentors(mData);
    setProjects(pData.items || []);
    setRequests(rData);
    if (pData.items?.[0] && !projectId) setProjectId(String(pData.items[0].id));
    if (mData?.[0] && !mentorId) setMentorId(String(mData[0].id));
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/partners/mentorship', {
        method: 'POST',
        body: JSON.stringify({ project_id: Number(projectId), mentor_id: Number(mentorId), topic, message }),
      });
      showToast('Mentorship request sent!', 'success');
      setTopic('');
      setMessage('');
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Faculty &amp; Industry Mentor Connect</h1>
        <p className="text-sm text-slate-600">Find faculty mentors by specialization and schedule guidance sessions for your project.</p>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 space-y-4">
          <h2 className="text-base font-bold text-slate-900">Available Faculty Mentors</h2>
          <div className="grid sm:grid-cols-2 gap-4">
            {mentors.map((m) => (
              <div key={m.id} className="seeds-card p-4 space-y-2">
                <div className="flex items-center gap-2.5">
                  <div className="h-9 w-9 rounded-full bg-emerald-100 text-[#124734] flex items-center justify-center font-bold text-sm">
                    <Users className="h-4 w-4" />
                  </div>
                  <div>
                    <div className="font-bold text-slate-900 text-sm">{m.full_name}</div>
                    <div className="text-xs text-[#16865B] font-semibold">{m.department_code} &bull; {m.designation}</div>
                  </div>
                </div>
                <p className="text-xs text-slate-600">{m.specialization || 'Campus Innovation & Entrepreneurship'}</p>
                <div className="text-[11px] text-slate-500">Office: {m.office_room || 'Academic Block'}</div>
                <button
                  onClick={() => setMentorId(String(m.id))}
                  className="text-xs font-bold text-[#124734] hover:underline"
                >
                  Select as Mentor &rarr;
                </button>
              </div>
            ))}
          </div>

          <h2 className="text-base font-bold text-slate-900 pt-2">My Mentorship Sessions</h2>
          <div className="space-y-2.5">
            {requests.map((r) => (
              <div key={r.id} className="seeds-card p-4 flex items-center justify-between gap-3">
                <div>
                  <div className="font-bold text-sm text-slate-900">{r.topic}</div>
                  <div className="text-xs text-slate-600">{r.project_title} &bull; Mentor: {r.mentor_name}</div>
                </div>
                <StatusBadge status={r.status} />
              </div>
            ))}
          </div>
        </div>

        <form onSubmit={handleRequest} className="lg:col-span-5 seeds-card p-5 space-y-4">
          <h2 className="text-base font-bold text-slate-900">Request Mentorship Session</h2>
          <div>
            <label className="seeds-label">Project</label>
            <select value={projectId} onChange={(e) => setProjectId(e.target.value)} className="seeds-input" required>
              {projects.map((p) => <option key={p.id} value={p.id}>{p.reference_id} - {p.title}</option>)}
            </select>
          </div>
          <div>
            <label className="seeds-label">Faculty Mentor</label>
            <select value={mentorId} onChange={(e) => setMentorId(e.target.value)} className="seeds-input" required>
              {mentors.map((m) => <option key={m.id} value={m.id}>{m.full_name} ({m.department_code})</option>)}
            </select>
          </div>
          <div>
            <label className="seeds-label">Topic</label>
            <input required value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Sensor calibration / Architecture review" className="seeds-input" />
          </div>
          <div>
            <label className="seeds-label">Message</label>
            <textarea rows={3} value={message} onChange={(e) => setMessage(e.target.value)} className="seeds-input" />
          </div>
          <button type="submit" className="seeds-btn-primary w-full">
            <Send className="h-4 w-4" /> Send Mentorship Request
          </button>
        </form>
      </div>
    </div>
  );
}
