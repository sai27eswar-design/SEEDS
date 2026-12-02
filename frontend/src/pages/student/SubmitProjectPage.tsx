import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, Plus, Trash2, Upload, CheckCircle2, ArrowLeft, ArrowRight, AlertCircle } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { Department, EquipmentItem, ProjectCategory } from '../../types';

const MAX_ATTACHMENT_SIZE_BYTES = 10 * 1024 * 1024;
const ALLOWED_ATTACHMENT_EXTENSIONS = new Set([
  '.pdf', '.png', '.jpg', '.jpeg', '.webp', '.docx', '.txt', '.csv',
]);

export function SubmitProjectPage() {
  const { user } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [step, setStep] = useState(1);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [categories, setCategories] = useState<ProjectCategory[]>([]);
  const [labs, setLabs] = useState<Array<{ id: number; name: string; location: string }>>([]);
  const [equipment, setEquipment] = useState<EquipmentItem[]>([]);

  const [form, setForm] = useState({
    title: '',
    description: '',
    department_id: user?.department_id ? String(user.department_id) : '',
    team_name: '',
    team_leader_name: user?.full_name || '',
    contact_email: user?.email || '',
    problem_statement: '',
    proposed_solution: '',
    category_id: '',
    technologies_used: '',
    innovation_description: '',
    expected_impact: '',
    project_objectives: '',
    preferred_lab_id: '',
    required_components: '',
    expected_usage_duration: '4 Weeks',
    preferred_dates: '',
    additional_requirements: '',
    estimated_budget: '15000',
    funding_requirements: 'Campus Seed Grant / Lab Hardware',
  });

  const [members, setMembers] = useState<Array<{ name: string; roll_number: string; email: string; role_in_team: string }>>([
    { name: user?.full_name || '', roll_number: user?.profile_details?.roll_number || '', email: user?.email || '', role_in_team: 'Team Leader' },
  ]);
  const [selectedEquipment, setSelectedEquipment] = useState<Array<{ equipment_id: number; quantity: number }>>([]);
  const [files, setFiles] = useState<File[]>([]);
  const submitInProgress = useRef(false);
  const submissionKey = useRef<{ fingerprint: string; key: string } | null>(null);

  // AI Assistant state
  const [aiBusy, setAiBusy] = useState('');
  const [aiResult, setAiResult] = useState<{
    category?: any;
    similar?: any;
    equipment?: any;
    improve?: any;
  }>({});

  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    Promise.all([
      apiRequest<Department[]>('/admin/departments'),
      apiRequest<ProjectCategory[]>('/projects/categories'),
      apiRequest<Array<{ id: number; name: string; location: string }>>('/labs'),
      apiRequest<EquipmentItem[]>('/labs/equipment'),
    ])
      .then(([depts, cats, labList, eqList]) => {
        setDepartments(depts);
        setCategories(cats);
        setLabs(labList);
        setEquipment(eqList);
        if (!form.department_id && depts[0]) setForm((f) => ({ ...f, department_id: String(depts[0].id) }));
        if (!form.category_id && cats[0]) setForm((f) => ({ ...f, category_id: String(cats[0].id) }));
        if (!form.preferred_lab_id && labList[0]) setForm((f) => ({ ...f, preferred_lab_id: String(labList[0].id) }));
      })
      .catch(() => {});
  }, []);

  const toggleEquipment = (eqId: number) => {
    setSelectedEquipment((prev) => {
      const exists = prev.find((i) => i.equipment_id === eqId);
      if (exists) return prev.filter((i) => i.equipment_id !== eqId);
      return [...prev, { equipment_id: eqId, quantity: 1 }];
    });
  };

  const updateEquipQty = (eqId: number, qty: number) => {
    setSelectedEquipment((prev) =>
      prev.map((i) => (i.equipment_id === eqId ? { ...i, quantity: Math.max(1, qty) } : i))
    );
  };

  const runAI = async (mode: 'categorize' | 'similar' | 'recommend-equipment' | 'improve') => {
    if (!form.title.trim()) {
      showToast('Enter a Project Title first so the AI assistant can analyze your proposal.', 'info');
      return;
    }
    setAiBusy(mode);
    try {
      const payload = {
        title: form.title,
        description: form.description,
        problem_statement: form.problem_statement,
        proposed_solution: form.proposed_solution,
        expected_impact: form.expected_impact,
        estimated_budget: Number(form.estimated_budget || 0),
      };
      const res = await apiRequest<any>(`/ai/${mode}`, {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      if (mode === 'categorize') {
        setAiResult((r) => ({ ...r, category: res }));
        const matchedCat = categories.find((c) => c.name.toLowerCase() === String(res.suggested_category).toLowerCase());
        if (matchedCat) {
          setForm((f) => ({ ...f, category_id: String(matchedCat.id) }));
        }
      } else if (mode === 'similar') {
        setAiResult((r) => ({ ...r, similar: res }));
      } else if (mode === 'recommend-equipment') {
        setAiResult((r) => ({ ...r, equipment: res }));
      } else if (mode === 'improve') {
        setAiResult((r) => ({ ...r, improve: res }));
      }
      showToast('AI analysis updated.', 'success');
    } catch (err: any) {
      showToast(err.message || 'AI assistant failed', 'error');
    } finally {
      setAiBusy('');
    }
  };

  const handleSubmit = async (isDraft = false) => {
    if (submitInProgress.current) return;
    submitInProgress.current = true;
    setSubmitting(true);
    try {
      const payload = {
        ...form,
        department_id: Number(form.department_id),
        category_id: Number(form.category_id),
        preferred_lab_id: form.preferred_lab_id ? Number(form.preferred_lab_id) : null,
        estimated_budget: Number(form.estimated_budget || 0),
        members,
        requested_equipment: selectedEquipment,
        is_draft: isDraft,
      };
      const fingerprint = JSON.stringify({
        ...payload,
        attachments: files.map(({ name, size, lastModified, type }) => ({ name, size, lastModified, type })),
      });
      if (!submissionKey.current || submissionKey.current.fingerprint !== fingerprint) {
        submissionKey.current = { fingerprint, key: crypto.randomUUID() };
      }
      const requestPayload = {
        ...payload,
        submission_key: submissionKey.current.key,
      };

      const created = await apiRequest<any>('/projects', {
        method: 'POST',
        body: JSON.stringify(requestPayload),
      });

      // Upload attached documents if any
      for (const file of files) {
        const alreadyUploaded = (created.attachments || []).some((attachment: {
          file_name: string;
          file_size_bytes: number;
          mime_type: string;
        }) => attachment.file_name === file.name
          && attachment.file_size_bytes === file.size
          && (!file.type || attachment.mime_type === file.type));
        if (alreadyUploaded) continue;

        const fd = new FormData();
        fd.append('file', file);
        fd.append('file_type', file.name.toLowerCase().endsWith('.pdf') ? 'proposal_pdf' : 'supporting_doc');
        fd.append('is_confidential', 'true');
        try {
          await apiRequest(`/projects/${created.id}/attachments`, {
            method: 'POST',
            body: fd,
          });
        } catch (error) {
          const reason = error instanceof Error ? error.message : 'Unknown upload error';
          throw new Error(`Proposal ${created.reference_id} was saved, but "${file.name}" could not be uploaded. Retry submission to complete the upload. ${reason}`);
        }
      }

      submissionKey.current = null;
      showToast(
        isDraft
          ? `Draft saved (${created.reference_id})`
          : `Project submitted! Reference ID: ${created.reference_id}`,
        'success'
      );
      navigate(`/student/projects/${created.id}`);
    } catch (error) {
      showToast(error instanceof Error ? error.message : 'Failed to submit project. Please try again.', 'error');
    } finally {
      submitInProgress.current = false;
      setSubmitting(false);
    }
  };

  const handleAttachmentSelection = (event: React.ChangeEvent<HTMLInputElement>) => {
    const selected = Array.from(event.target.files || []);
    const invalid = selected.find((file) => {
      const extension = `.${file.name.split('.').pop()?.toLowerCase() || ''}`;
      return !ALLOWED_ATTACHMENT_EXTENSIONS.has(extension)
        || file.size === 0
        || file.size > MAX_ATTACHMENT_SIZE_BYTES;
    });
    if (invalid) {
      showToast(
        !ALLOWED_ATTACHMENT_EXTENSIONS.has(`.${invalid.name.split('.').pop()?.toLowerCase() || ''}`)
          ? 'Unsupported attachment type. Choose PDF, PNG, JPG, WEBP, DOCX, TXT, or CSV.'
          : `Each attachment must be between 1 byte and ${MAX_ATTACHMENT_SIZE_BYTES / (1024 * 1024)} MB.`,
        'error'
      );
      event.target.value = '';
      return;
    }
    setFiles(selected);
  };

  const steps = ['1. Basic Info', '2. Innovation Details', '3. Lab Requirements', '4. Budget & Files', '5. Review & Submit'];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Submit New Innovation Proposal</h1>
        <p className="text-sm text-slate-600">
          Complete the 5-step SEEDS intake form. Use the AI Innovation Assistant at any step for categorization, duplicate checks, and lab gear suggestions.
        </p>
      </div>

      {/* Stepper */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
        {steps.map((label, i) => {
          const num = i + 1;
          const active = step === num;
          const done = step > num;
          return (
            <button
              key={label}
              type="button"
              onClick={() => setStep(num)}
              className={`rounded-xl border px-3 py-2.5 text-left text-xs font-bold transition-colors ${
                active
                  ? 'bg-[#124734] text-white border-[#124734]'
                  : done
                  ? 'bg-emerald-50 text-[#124734] border-emerald-200'
                  : 'bg-white text-slate-500 border-slate-200'
              }`}
            >
              {label}
            </button>
          );
        })}
      </div>

      <div className="grid lg:grid-cols-12 gap-6 items-start">
        {/* Main Form */}
        <div className="lg:col-span-8 seeds-card p-6 space-y-5">
          {step === 1 && (
            <div className="space-y-4">
              <h2 className="text-lg font-bold text-slate-900">Step 1: Basic Information &amp; Team</h2>
              <div>
                <label className="seeds-label">Project Title *</label>
                <input
                  type="text"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  placeholder="e.g. Solar-Powered Smart Irrigation & Edge Soil Diagnostics"
                  className="seeds-input"
                />
              </div>
              <div>
                <label className="seeds-label">Project Description *</label>
                <textarea
                  rows={4}
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                  placeholder="Summarize your innovation idea, target beneficiaries, and key capabilities..."
                  className="seeds-input"
                />
              </div>
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="seeds-label">Department *</label>
                  <select value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })} className="seeds-input">
                    {departments.map((d) => <option key={d.id} value={d.id}>{d.code} - {d.name}</option>)}
                  </select>
                </div>
                <div>
                  <label className="seeds-label">Team Name *</label>
                  <input
                    type="text"
                    value={form.team_name}
                    onChange={(e) => setForm({ ...form, team_name: e.target.value })}
                    placeholder="e.g. EcoGrid Innovators"
                    className="seeds-input"
                  />
                </div>
              </div>
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="seeds-label">Team Leader *</label>
                  <input type="text" value={form.team_leader_name} onChange={(e) => setForm({ ...form, team_leader_name: e.target.value })} className="seeds-input" />
                </div>
                <div>
                  <label className="seeds-label">Contact Email *</label>
                  <input type="email" value={form.contact_email} onChange={(e) => setForm({ ...form, contact_email: e.target.value })} className="seeds-input" />
                </div>
              </div>

              <div className="space-y-2 pt-2">
                <div className="flex items-center justify-between">
                  <label className="seeds-label mb-0">Team Members</label>
                  <button
                    type="button"
                    onClick={() => setMembers([...members, { name: '', roll_number: '', email: '', role_in_team: 'Member' }])}
                    className="text-xs font-bold text-[#16865B] inline-flex items-center gap-1 hover:underline"
                  >
                    <Plus className="h-3.5 w-3.5" /> Add Member
                  </button>
                </div>
                {members.map((m, idx) => (
                  <div key={idx} className="grid sm:grid-cols-12 gap-2 items-center">
                    <input
                      placeholder="Name"
                      value={m.name}
                      onChange={(e) => setMembers(members.map((x, i) => (i === idx ? { ...x, name: e.target.value } : x)))}
                      className="seeds-input sm:col-span-4"
                    />
                    <input
                      placeholder="Roll No"
                      value={m.roll_number}
                      onChange={(e) => setMembers(members.map((x, i) => (i === idx ? { ...x, roll_number: e.target.value } : x)))}
                      className="seeds-input sm:col-span-3"
                    />
                    <input
                      placeholder="Role"
                      value={m.role_in_team}
                      onChange={(e) => setMembers(members.map((x, i) => (i === idx ? { ...x, role_in_team: e.target.value } : x)))}
                      className="seeds-input sm:col-span-4"
                    />
                    <button
                      type="button"
                      onClick={() => setMembers(members.filter((_, i) => i !== idx))}
                      className="text-slate-400 hover:text-red-600 sm:col-span-1 flex justify-center"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <h2 className="text-lg font-bold text-slate-900">Step 2: Innovation Details</h2>
              <div>
                <label className="seeds-label">Problem Statement *</label>
                <textarea rows={3} value={form.problem_statement} onChange={(e) => setForm({ ...form, problem_statement: e.target.value })} className="seeds-input" />
              </div>
              <div>
                <label className="seeds-label">Proposed Solution *</label>
                <textarea rows={3} value={form.proposed_solution} onChange={(e) => setForm({ ...form, proposed_solution: e.target.value })} className="seeds-input" />
              </div>
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="seeds-label">Project Category *</label>
                  <select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })} className="seeds-input">
                    {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
                <div>
                  <label className="seeds-label">Technologies Used</label>
                  <input type="text" value={form.technologies_used} onChange={(e) => setForm({ ...form, technologies_used: e.target.value })} placeholder="ESP32, Python, React, TensorFlow Lite" className="seeds-input" />
                </div>
              </div>
              <div>
                <label className="seeds-label">Innovation Description</label>
                <textarea rows={2} value={form.innovation_description} onChange={(e) => setForm({ ...form, innovation_description: e.target.value })} className="seeds-input" />
              </div>
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="seeds-label">Expected Impact</label>
                  <textarea rows={2} value={form.expected_impact} onChange={(e) => setForm({ ...form, expected_impact: e.target.value })} className="seeds-input" />
                </div>
                <div>
                  <label className="seeds-label">Project Objectives</label>
                  <textarea rows={2} value={form.project_objectives} onChange={(e) => setForm({ ...form, project_objectives: e.target.value })} className="seeds-input" />
                </div>
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-4">
              <h2 className="text-lg font-bold text-slate-900">Step 3: Laboratory &amp; Equipment Requirements</h2>
              <div className="grid sm:grid-cols-3 gap-4">
                <div>
                  <label className="seeds-label">Preferred Laboratory</label>
                  <select value={form.preferred_lab_id} onChange={(e) => setForm({ ...form, preferred_lab_id: e.target.value })} className="seeds-input">
                    {labs.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                  </select>
                </div>
                <div>
                  <label className="seeds-label">Usage Duration</label>
                  <input type="text" value={form.expected_usage_duration} onChange={(e) => setForm({ ...form, expected_usage_duration: e.target.value })} className="seeds-input" />
                </div>
                <div>
                  <label className="seeds-label">Preferred Dates</label>
                  <input type="text" value={form.preferred_dates} onChange={(e) => setForm({ ...form, preferred_dates: e.target.value })} placeholder="Jan 2027 - Feb 2027" className="seeds-input" />
                </div>
              </div>

              <div>
                <label className="seeds-label">Select Equipment from Live Campus Inventory</label>
                <div className="max-h-64 overflow-y-auto border border-slate-200 rounded-xl divide-y divide-slate-100">
                  {equipment.map((eq) => {
                    const sel = selectedEquipment.find((s) => s.equipment_id === eq.id);
                    return (
                      <div key={eq.id} className="flex items-center justify-between px-3.5 py-2.5 text-sm">
                        <label className="flex items-center gap-2.5 cursor-pointer flex-1">
                          <input
                            type="checkbox"
                            checked={Boolean(sel)}
                            disabled={eq.available_stock <= 0 || eq.maintenance_status !== 'OPERATIONAL'}
                            onChange={() => toggleEquipment(eq.id)}
                            className="rounded border-slate-300 text-[#16865B] focus:ring-[#16865B]"
                          />
                          <div>
                            <div className="font-semibold text-slate-900">{eq.name}</div>
                            <div className="text-xs text-slate-500">
                              {eq.laboratory_name} &bull; Stock: {eq.available_stock}/{eq.total_quantity}
                            </div>
                          </div>
                        </label>
                        {sel && (
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-slate-500">Qty:</span>
                            <input
                              type="number"
                              min={1}
                              max={eq.available_stock}
                              value={sel.quantity}
                              onChange={(e) => updateEquipQty(eq.id, Number(e.target.value))}
                              className="w-16 rounded border border-slate-300 px-2 py-1 text-xs"
                            />
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>

              <div>
                <label className="seeds-label">Additional Components / Consumables</label>
                <input type="text" value={form.required_components} onChange={(e) => setForm({ ...form, required_components: e.target.value })} placeholder="Jumper wires, solder, 3D printer PLA filament" className="seeds-input" />
              </div>
              <div>
                <label className="seeds-label">Additional Safety or Bench Notes</label>
                <textarea rows={2} value={form.additional_requirements} onChange={(e) => setForm({ ...form, additional_requirements: e.target.value })} className="seeds-input" />
              </div>
            </div>
          )}

          {step === 4 && (
            <div className="space-y-4">
              <h2 className="text-lg font-bold text-slate-900">Step 4: Budget &amp; Proposal Attachments</h2>
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="seeds-label">Estimated Budget (₹ INR)</label>
                  <input type="number" min={0} value={form.estimated_budget} onChange={(e) => setForm({ ...form, estimated_budget: e.target.value })} className="seeds-input" />
                </div>
                <div>
                  <label className="seeds-label">Funding Requirements</label>
                  <input type="text" value={form.funding_requirements} onChange={(e) => setForm({ ...form, funding_requirements: e.target.value })} className="seeds-input" />
                </div>
              </div>

              <div>
                <label className="seeds-label">Upload Proposal PDF, Architecture Images, or Supporting Docs</label>
                <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/70 p-6 cursor-pointer hover:border-[#16865B] transition-colors">
                  <Upload className="h-6 w-6 text-[#16865B] mb-2" />
                  <span className="text-sm font-semibold text-slate-700">Click to select files (PDF, PNG, JPG, WEBP, DOCX, TXT, CSV; max 10 MB each)</span>
                  <input
                    type="file"
                    multiple
                    accept=".pdf,.png,.jpg,.jpeg,.webp,.docx,.txt,.csv"
                    onChange={handleAttachmentSelection}
                    className="hidden"
                  />
                </label>
                {files.length > 0 && (
                  <ul className="mt-3 space-y-1 text-xs text-slate-700">
                    {files.map((f, idx) => (
                      <li key={idx} className="flex items-center justify-between bg-slate-50 px-3 py-1.5 rounded border border-slate-200">
                        <span>{f.name} ({Math.round(f.size / 1024)} KB)</span>
                        <button type="button" onClick={() => setFiles(files.filter((_, i) => i !== idx))} className="text-red-600 font-semibold">Remove</button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          )}

          {step === 5 && (
            <div className="space-y-4">
              <h2 className="text-lg font-bold text-slate-900">Step 5: Review &amp; Submit to Faculty Queue</h2>
              <div className="rounded-xl bg-[#F7F9F6] border border-slate-200 p-4 space-y-2 text-sm">
                <div><strong>Title:</strong> {form.title || '(Missing)'}</div>
                <div><strong>Team:</strong> {form.team_name} (Lead: {form.team_leader_name})</div>
                <div><strong>Problem:</strong> {form.problem_statement || '(Missing)'}</div>
                <div><strong>Solution:</strong> {form.proposed_solution || '(Missing)'}</div>
                <div><strong>Budget:</strong> ₹{Number(form.estimated_budget || 0).toLocaleString()}</div>
                <div><strong>Selected Lab Equipment:</strong> {selectedEquipment.length} item(s)</div>
                <div><strong>Attachments:</strong> {files.length} file(s)</div>
              </div>
              <div className="flex flex-wrap gap-3">
                <button type="button" disabled={submitting} onClick={() => handleSubmit(true)} className="seeds-btn-secondary">
                  Save as Draft
                </button>
                <button type="button" disabled={submitting} onClick={() => handleSubmit(false)} className="seeds-btn-primary">
                  <CheckCircle2 className="h-4 w-4" />
                  <span>{submitting ? 'Submitting Proposal...' : 'Submit Proposal to SEEDS'}</span>
                </button>
              </div>
            </div>
          )}

          <div className="flex items-center justify-between pt-4 border-t border-slate-100">
            <button
              type="button"
              disabled={step === 1}
              onClick={() => setStep((s) => Math.max(1, s - 1))}
              className="seeds-btn-secondary"
            >
              <ArrowLeft className="h-4 w-4" /> Previous
            </button>
            {step < 5 && (
              <button
                type="button"
                onClick={() => setStep((s) => Math.min(5, s + 1))}
                className="seeds-btn-primary"
              >
                Next Step <ArrowRight className="h-4 w-4" />
              </button>
            )}
          </div>
        </div>

        {/* AI Assistant Sidebar */}
        <div className="lg:col-span-4 seeds-card p-5 space-y-4 border-emerald-200">
          <div className="flex items-center gap-2 text-[#124734]">
            <Sparkles className="h-5 w-5 text-[#F59E0B]" />
            <h3 className="text-base font-bold">AI Innovation Assistant</h3>
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">
            Powered by Google Gemini (with transparent local fallback when no API key is configured). Advisory only&mdash;human faculty make final review decisions.
          </p>

          <div className="grid grid-cols-1 gap-2">
            <button type="button" disabled={!!aiBusy} onClick={() => runAI('categorize')} className="seeds-btn-secondary justify-start text-xs">
              <Sparkles className="h-3.5 w-3.5 text-[#16865B]" />
              {aiBusy === 'categorize' ? 'Analyzing...' : 'Auto-Categorize Proposal'}
            </button>
            <button type="button" disabled={!!aiBusy} onClick={() => runAI('similar')} className="seeds-btn-secondary justify-start text-xs">
              <Sparkles className="h-3.5 w-3.5 text-[#16865B]" />
              {aiBusy === 'similar' ? 'Checking Database...' : 'Check Similar Campus Projects'}
            </button>
            <button type="button" disabled={!!aiBusy} onClick={() => runAI('recommend-equipment')} className="seeds-btn-secondary justify-start text-xs">
              <Sparkles className="h-3.5 w-3.5 text-[#16865B]" />
              {aiBusy === 'recommend-equipment' ? 'Matching Inventory...' : 'Auto-Suggest Lab Equipment'}
            </button>
            <button type="button" disabled={!!aiBusy} onClick={() => runAI('improve')} className="seeds-btn-secondary justify-start text-xs">
              <Sparkles className="h-3.5 w-3.5 text-[#F59E0B]" />
              {aiBusy === 'improve' ? 'Reviewing Draft...' : 'Proposal Improvement Tips'}
            </button>
          </div>

          {aiResult.category && (
            <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3 text-xs space-y-1">
              <div className="font-bold text-[#124734]">
                Suggested Category: {aiResult.category.suggested_category} ({Math.round((aiResult.category.confidence || 0) * 100)}%)
              </div>
              <div className="text-slate-600">{aiResult.category.rationale}</div>
              <div className="text-[11px] text-slate-500 italic">{aiResult.category.notice}</div>
            </div>
          )}

          {aiResult.similar && (
            <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs space-y-1.5">
              <div className="font-bold text-amber-900">
                Similar Campus Projects ({aiResult.similar.similar_projects?.length || 0})
              </div>
              {(aiResult.similar.similar_projects || []).length === 0 ? (
                <div className="text-slate-600">No closely overlapping campus projects found.</div>
              ) : (
                aiResult.similar.similar_projects.map((sp: any) => (
                  <div key={sp.project_id} className="bg-white rounded p-2 border border-amber-100">
                    <div className="font-semibold text-slate-900">{sp.reference_id}: {sp.title}</div>
                    <div className="text-[11px] text-slate-600">Match: {sp.similarity_score}% &bull; {sp.stage || sp.lifecycle_stage}</div>
                  </div>
                ))
              )}
              <div className="text-[11px] text-slate-500 italic">{aiResult.similar.notice}</div>
            </div>
          )}

          {aiResult.equipment && (
            <div className="rounded-xl bg-slate-50 border border-slate-200 p-3 text-xs space-y-2">
              <div className="font-bold text-slate-900">Recommended Lab Equipment</div>
              {(aiResult.equipment.recommendations || []).map((rec: any) => (
                <div key={rec.equipment_id} className="bg-white rounded p-2 border border-slate-200 flex items-center justify-between gap-2">
                  <div>
                    <div className="font-semibold text-slate-900">{rec.name}</div>
                    <div className="text-[11px] text-slate-500">{rec.reason}</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      if (!selectedEquipment.find((s) => s.equipment_id === rec.equipment_id)) {
                        setSelectedEquipment([...selectedEquipment, { equipment_id: rec.equipment_id, quantity: rec.recommended_qty || 1 }]);
                        showToast(`Added ${rec.name} to Step 3`, 'success');
                      }
                    }}
                    className="shrink-0 rounded bg-[#124734] px-2 py-1 text-[11px] font-bold text-white"
                  >
                    + Add
                  </button>
                </div>
              ))}
              <div className="text-[11px] text-slate-500 italic">{aiResult.equipment.notice}</div>
            </div>
          )}

          {aiResult.improve && (
            <div className="rounded-xl bg-blue-50 border border-blue-200 p-3 text-xs space-y-1.5">
              <div className="font-bold text-blue-950 flex items-center gap-1">
                <AlertCircle className="h-3.5 w-3.5" /> Improvement Checklist
              </div>
              <ul className="list-disc pl-4 space-y-1 text-slate-700">
                {(aiResult.improve.suggestions || []).map((s: string, i: number) => (
                  <li key={i}>{s}</li>
                ))}
              </ul>
              <div className="text-[11px] text-slate-500 italic">{aiResult.improve.notice}</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
