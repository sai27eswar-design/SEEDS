import React, { useEffect, useState } from 'react';
import { FlaskConical, Plus } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { EquipmentItem, LabRequestItem, Project } from '../../types';
import { StatusBadge } from '../../components/StatusBadge';
import { EmptyState } from '../../components/EmptyState';
import { useToast } from '../../context/ToastContext';

export function StudentLabRequestsPage() {
  const [requests, setRequests] = useState<LabRequestItem[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [labs, setLabs] = useState<Array<{ id: number; name: string }>>([]);
  const [equipment, setEquipment] = useState<EquipmentItem[]>([]);
  const [showForm, setShowForm] = useState(false);

  const [projectId, setProjectId] = useState('');
  const [labId, setLabId] = useState('');
  const [equipId, setEquipId] = useState('');
  const [qty, setQty] = useState(1);
  const [duration, setDuration] = useState('4 Weeks');
  const [purpose, setPurpose] = useState('');
  const { showToast } = useToast();

  const load = async () => {
    const [reqData, projData, labData, eqData] = await Promise.all([
      apiRequest<LabRequestItem[]>('/labs/requests'),
      apiRequest<{ items: Project[] }>('/projects'),
      apiRequest<Array<{ id: number; name: string }>>('/labs'),
      apiRequest<EquipmentItem[]>('/labs/equipment'),
    ]);
    setRequests(reqData);
    setProjects(projData.items || []);
    setLabs(labData);
    setEquipment(eqData);
    if (projData.items?.[0] && !projectId) setProjectId(String(projData.items[0].id));
    if (labData?.[0] && !labId) setLabId(String(labData[0].id));
    if (eqData?.[0] && !equipId) setEquipId(String(eqData[0].id));
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/labs/requests', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          laboratory_id: Number(labId),
          usage_duration: duration,
          purpose,
          items: [{ equipment_id: Number(equipId), quantity: Number(qty) }],
        }),
      });
      showToast('Lab equipment request submitted!', 'success');
      setShowForm(false);
      setPurpose('');
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Laboratory Requests &amp; Permissions</h1>
          <p className="text-sm text-slate-600">Request campus lab slots and hardware kits, and view issued SEEDS-LAB permission IDs.</p>
        </div>
        <button onClick={() => setShowForm((v) => !v)} className="seeds-btn-primary">
          <Plus className="h-4 w-4" /> New Lab Request
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="seeds-card p-5 space-y-4">
          <h3 className="text-base font-bold text-slate-900">Request Additional Lab Equipment</h3>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="seeds-label">Project</label>
              <select value={projectId} onChange={(e) => setProjectId(e.target.value)} className="seeds-input" required>
                {projects.map((p) => <option key={p.id} value={p.id}>{p.reference_id} - {p.title}</option>)}
              </select>
            </div>
            <div>
              <label className="seeds-label">Laboratory</label>
              <select value={labId} onChange={(e) => setLabId(e.target.value)} className="seeds-input" required>
                {labs.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
              </select>
            </div>
          </div>
          <div className="grid sm:grid-cols-3 gap-4">
            <div className="sm:col-span-2">
              <label className="seeds-label">Equipment</label>
              <select value={equipId} onChange={(e) => setEquipId(e.target.value)} className="seeds-input" required>
                {equipment.map((eq) => (
                  <option key={eq.id} value={eq.id} disabled={eq.available_stock <= 0}>
                    {eq.name} ({eq.available_stock} avail in {eq.laboratory_name})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="seeds-label">Quantity</label>
              <input type="number" min={1} value={qty} onChange={(e) => setQty(Number(e.target.value))} className="seeds-input" />
            </div>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="seeds-label">Usage Duration</label>
              <input value={duration} onChange={(e) => setDuration(e.target.value)} className="seeds-input" />
            </div>
            <div>
              <label className="seeds-label">Purpose</label>
              <input value={purpose} onChange={(e) => setPurpose(e.target.value)} placeholder="Bench testing and sensor calibration" className="seeds-input" />
            </div>
          </div>
          <div className="flex gap-2">
            <button type="submit" className="seeds-btn-primary">Submit Request</button>
            <button type="button" onClick={() => setShowForm(false)} className="seeds-btn-secondary">Cancel</button>
          </div>
        </form>
      )}

      {requests.length === 0 ? (
        <EmptyState title="No lab requests yet" description="Submit a proposal with equipment or create a lab request above." />
      ) : (
        <div className="space-y-4">
          {requests.map((lr) => (
            <div key={lr.id} className="seeds-card p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <FlaskConical className="h-5 w-5 text-[#16865B]" />
                  <div>
                    <div className="font-bold text-slate-900">{lr.project_title} ({lr.project_reference_id})</div>
                    <div className="text-xs text-slate-500">{lr.laboratory_name} &bull; {lr.laboratory_location}</div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {lr.permission_id && (
                    <span className="font-mono text-xs font-bold bg-emerald-100 text-[#124734] px-2.5 py-1 rounded-lg">
                      {lr.permission_id}
                    </span>
                  )}
                  <StatusBadge status={lr.status} />
                </div>
              </div>
              {lr.scheduled_slot && (
                <div className="text-xs font-semibold text-emerald-900 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
                  Allocated Slot: {lr.scheduled_slot}
                </div>
              )}
              <div className="flex flex-wrap gap-2">
                {lr.allocations.map((al) => (
                  <span key={al.id} className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700">
                    {al.equipment_name} &times;{al.quantity} &bull; {al.status}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
