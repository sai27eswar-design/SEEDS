const STATUS_STYLES: Record<string, string> = {
  SUBMITTED: 'bg-amber-50 text-amber-800 border-amber-200',
  UNDER_REVIEW: 'bg-blue-50 text-blue-800 border-blue-200',
  MODIFICATION_REQUESTED: 'bg-orange-50 text-orange-800 border-orange-200',
  APPROVED: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  REJECTED: 'bg-red-50 text-red-800 border-red-200',
  PROTOTYPE_READY: 'bg-teal-50 text-teal-800 border-teal-200',
  COLLABORATING: 'bg-green-100 text-[#124734] border-green-300',
  DRAFT: 'bg-slate-100 text-slate-700 border-slate-200',
  PENDING_FACULTY: 'bg-amber-50 text-amber-800 border-amber-200',
  PENDING_LAB_ADMIN: 'bg-blue-50 text-blue-800 border-blue-200',
  OPERATIONAL: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  MAINTENANCE: 'bg-amber-50 text-amber-800 border-amber-200',
  RETIRED: 'bg-red-50 text-red-800 border-red-200',
  ALLOCATED: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  RETURNED: 'bg-slate-100 text-slate-700 border-slate-200',
  PENDING: 'bg-amber-50 text-amber-800 border-amber-200',
  IN_DISCUSSION: 'bg-blue-50 text-blue-800 border-blue-200',
  ACCEPTED: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  DECLINED: 'bg-red-50 text-red-800 border-red-200',
};

export function StatusBadge({ status }: { status: string }) {
  const key = status?.toUpperCase() || 'DRAFT';
  const cls = STATUS_STYLES[key] || 'bg-slate-100 text-slate-700 border-slate-200';
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {key.replace(/_/g, ' ')}
    </span>
  );
}
