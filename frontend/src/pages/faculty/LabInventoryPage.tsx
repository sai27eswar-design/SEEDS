import React, { useEffect, useState } from 'react';
import { Boxes, Plus, RotateCcw, CheckCircle2, XCircle, Wrench } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { EquipmentItem, LabRequestItem } from '../../types';
import { StatusBadge } from '../../components/StatusBadge';
import { useToast } from '../../context/ToastContext';

export function LabInventoryPage({ mode = 'equipment' }: { mode?: 'equipment' | 'requests' | 'scheduling' }) {
  const [equipment, setEquipment] = useState<EquipmentItem[]>([]);
  const [labs, setLabs] = useState<Array<{ id: number; name: string; code: string; location: string; lab_admin_name: string; total_units: number; available_units: number }>>([]);
  const [requests, setRequests] = useState<LabRequestItem[]>([]);
  const [allocations, setAllocations] = useState<any[]>([]);
  const [showAdd, setShowAdd] = useState(false);

  const [form, setForm] = useState({
    laboratory_id: '',
    name: '',
    sku: '',
    category: 'Sensors',
    specifications: '',
    total_quantity: 5,
  });
  const { showToast } = useToast();

  const load = async () => {
    const [labData, eqData, reqData, allocData] = await Promise.all([
      apiRequest<any[]>('/labs'),
      apiRequest<EquipmentItem[]>('/labs/equipment'),
      apiRequest<LabRequestItem[]>('/labs/requests'),
      apiRequest<any[]>('/labs/allocations'),
    ]);
    setLabs(labData);
    setEquipment(eqData);
    setRequests(reqData);
    setAllocations(allocData);
    if (labData[0] && !form.laboratory_id) setForm((f) => ({ ...f, laboratory_id: String(labData[0].id) }));
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const handleAddEquipment = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/labs/equipment', {
        method: 'POST',
        body: JSON.stringify({ ...form, laboratory_id: Number(form.laboratory_id), total_quantity: Number(form.total_quantity) }),
      });
      showToast('Equipment added to laboratory inventory.', 'success');
      setShowAdd(false);
      setForm({ ...form, name: '', sku: '', specifications: '' });
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const toggleMaintenance = async (eq: EquipmentItem) => {
    const next = eq.maintenance_status === 'OPERATIONAL' ? 'MAINTENANCE' : 'OPERATIONAL';
    try {
      await apiRequest(`/labs/equipment/${eq.id}`, {
        method: 'PUT',
        body: JSON.stringify({ maintenance_status: next }),
      });
      showToast(`${eq.name} status updated to ${next}.`, 'success');
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const decideRequest = async (id: number, action: 'LAB_APPROVE' | 'REJECT') => {
    try {
      const res = await apiRequest<LabRequestItem>(`/labs/requests/${id}/decision`, {
        method: 'POST',
        body: JSON.stringify({
          action,
          scheduled_slot: 'Mon, Wed & Fri, 2:00 PM - 5:00 PM',
          remarks: action === 'LAB_APPROVE' ? 'Approved & stock allocated.' : 'Declined due to schedule conflict.',
        }),
      });
      showToast(
        action === 'LAB_APPROVE' ? `Lab Permission Issued: ${res.permission_id}` : 'Lab request declined.',
        action === 'LAB_APPROVE' ? 'success' : 'info'
      );
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  const handleReturn = async (allocId: number) => {
    try {
      await apiRequest(`/labs/allocations/${allocId}/return`, { method: 'POST' });
      showToast('Equipment marked returned and stock restored.', 'success');
      await load();
    } catch (err: any) {
      showToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">
            {mode === 'requests' ? 'Lab Allocation Requests' : mode === 'scheduling' ? 'Campus Lab Scheduling' : 'Laboratory Equipment Inventory'}
          </h1>
          <p className="text-sm text-slate-600">
            Real-time hardware stock tracking, allocation approvals (<code>SEEDS-LAB-2026-XXXX</code>), returns, and maintenance status.
          </p>
        </div>
        {mode === 'equipment' && (
          <button onClick={() => setShowAdd((v) => !v)} className="seeds-btn-primary">
            <Plus className="h-4 w-4" /> Register Equipment
          </button>
        )}
      </div>

      {/* Labs Summary */}
      <div className="grid md:grid-cols-3 gap-4">
        {labs.map((lab) => (
          <div key={lab.id} className="seeds-card p-4 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs font-bold text-[#16865B]">{lab.code}</span>
              <span className="text-xs font-semibold text-slate-500">{lab.available_units}/{lab.total_units} units free</span>
            </div>
            <div className="font-bold text-slate-900 text-sm">{lab.name}</div>
            <div className="text-xs text-slate-500">{lab.location} &bull; Admin: {lab.lab_admin_name}</div>
          </div>
        ))}
      </div>

      {showAdd && (
        <form onSubmit={handleAddEquipment} className="seeds-card p-5 space-y-4">
          <h3 className="text-base font-bold text-slate-900">Register New Laboratory Hardware</h3>
          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="seeds-label">Laboratory</label>
              <select value={form.laboratory_id} onChange={(e) => setForm({ ...form, laboratory_id: e.target.value })} className="seeds-input">
                {labs.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
              </select>
            </div>
            <div>
              <label className="seeds-label">Equipment Name</label>
              <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="ESP32-S3 DevKit" className="seeds-input" />
            </div>
            <div>
              <label className="seeds-label">SKU Code</label>
              <input required value={form.sku} onChange={(e) => setForm({ ...form, sku: e.target.value })} placeholder="EQ-IOT-099" className="seeds-input" />
            </div>
          </div>
          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="seeds-label">Category</label>
              <input value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="seeds-input" />
            </div>
            <div>
              <label className="seeds-label">Total Quantity</label>
              <input type="number" min={1} value={form.total_quantity} onChange={(e) => setForm({ ...form, total_quantity: Number(e.target.value) })} className="seeds-input" />
            </div>
            <div>
              <label className="seeds-label">Specifications</label>
              <input value={form.specifications} onChange={(e) => setForm({ ...form, specifications: e.target.value })} className="seeds-input" />
            </div>
          </div>
          <div className="flex gap-2">
            <button type="submit" className="seeds-btn-primary">Save Equipment</button>
            <button type="button" onClick={() => setShowAdd(false)} className="seeds-btn-secondary">Cancel</button>
          </div>
        </form>
      )}

      {mode === 'equipment' && (
        <div className="seeds-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">SKU</th>
                  <th className="px-4 py-3">Equipment</th>
                  <th className="px-4 py-3">Laboratory</th>
                  <th className="px-4 py-3">Total</th>
                  <th className="px-4 py-3">Available</th>
                  <th className="px-4 py-3">Reserved</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {equipment.map((eq) => (
                  <tr key={eq.id}>
                    <td className="px-4 py-3 font-mono text-xs text-slate-600">{eq.sku}</td>
                    <td className="px-4 py-3">
                      <div className="font-semibold text-slate-900 flex items-center gap-1.5">
                        <Boxes className="h-4 w-4 text-[#16865B]" /> {eq.name}
                      </div>
                      <div className="text-xs text-slate-500">{eq.specifications}</div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">{eq.laboratory_name}</td>
                    <td className="px-4 py-3 font-semibold">{eq.total_quantity}</td>
                    <td className="px-4 py-3 font-bold text-[#16865B]">{eq.available_stock}</td>
                    <td className="px-4 py-3 font-semibold text-amber-700">{eq.reserved_stock}</td>
                    <td className="px-4 py-3"><StatusBadge status={eq.maintenance_status} /></td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => toggleMaintenance(eq)}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-[#124734]"
                      >
                        <Wrench className="h-3.5 w-3.5" />
                        {eq.maintenance_status === 'OPERATIONAL' ? 'Set Maintenance' : 'Set Operational'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {(mode === 'requests' || mode === 'scheduling') && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200">
            <h2 className="text-base font-bold text-slate-900">Laboratory Requests &amp; Scheduled Slots</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Permission ID</th>
                  <th className="px-4 py-3">Project</th>
                  <th className="px-4 py-3">Lab &amp; Slot</th>
                  <th className="px-4 py-3">Items</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Decision</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {requests.map((lr) => (
                  <tr key={lr.id}>
                    <td className="px-4 py-3 font-mono text-xs font-bold text-[#124734]">{lr.permission_id || 'Pending'}</td>
                    <td className="px-4 py-3">
                      <div className="font-semibold text-slate-900">{lr.project_title}</div>
                      <div className="text-xs text-slate-500">{lr.project_reference_id} &bull; {lr.requester_name}</div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      <div>{lr.laboratory_name}</div>
                      <div className="text-slate-500">{lr.scheduled_slot || lr.preferred_dates || lr.usage_duration}</div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-700">
                      {lr.allocations.map((a) => `${a.equipment_name} (x${a.quantity})`).join(', ')}
                    </td>
                    <td className="px-4 py-3"><StatusBadge status={lr.status} /></td>
                    <td className="px-4 py-3 text-right space-x-1.5">
                      {lr.status !== 'APPROVED' && lr.status !== 'REJECTED' && (
                        <>
                          <button onClick={() => decideRequest(lr.id, 'LAB_APPROVE')} className="inline-flex items-center gap-1 rounded-lg bg-[#124734] px-2.5 py-1 text-xs font-bold text-white">
                            <CheckCircle2 className="h-3.5 w-3.5" /> Allocate
                          </button>
                          <button onClick={() => decideRequest(lr.id, 'REJECT')} className="inline-flex items-center gap-1 rounded-lg border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-semibold text-red-700">
                            <XCircle className="h-3.5 w-3.5" /> Decline
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Active Allocations & Returns */}
      <div className="seeds-card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-base font-bold text-slate-900">Equipment Allocation &amp; Return Log</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Permission</th>
                <th className="px-4 py-3">Project</th>
                <th className="px-4 py-3">Equipment</th>
                <th className="px-4 py-3">Qty</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Return</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {allocations.map((al) => (
                <tr key={al.id}>
                  <td className="px-4 py-2.5 font-mono text-xs">{al.permission_code || '-'}</td>
                  <td className="px-4 py-2.5 text-xs font-semibold">{al.project_title}</td>
                  <td className="px-4 py-2.5 text-xs">{al.equipment_name}</td>
                  <td className="px-4 py-2.5 text-xs font-bold">{al.quantity}</td>
                  <td className="px-4 py-2.5"><StatusBadge status={al.status} /></td>
                  <td className="px-4 py-2.5 text-right">
                    {al.status === 'ALLOCATED' && (
                      <button
                        onClick={() => handleReturn(al.id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        <RotateCcw className="h-3.5 w-3.5" /> Mark Returned
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
