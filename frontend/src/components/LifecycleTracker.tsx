import { CheckCircle2, Sprout, Cpu, Trees, Handshake } from 'lucide-react';
import { LifecycleStage } from '../types';

const STAGES: Array<{
  key: LifecycleStage;
  label: string;
  subtitle: string;
  icon: typeof Sprout;
}> = [
  { key: 'SEED', label: '1. Seed', subtitle: 'Idea Submitted & Validated', icon: Sprout },
  { key: 'SPROUT', label: '2. Sprout', subtitle: 'Lab Approved & Gear Allocated', icon: Cpu },
  { key: 'SAPLING', label: '3. Sapling', subtitle: 'Prototype Ready', icon: Trees },
  { key: 'HARVEST', label: '4. Harvest', subtitle: 'MSME / NGO Collaboration', icon: Handshake },
];

export function LifecycleTracker({
  currentStage,
  compact = false,
}: {
  currentStage: LifecycleStage;
  compact?: boolean;
}) {
  const activeIdx = Math.max(
    0,
    STAGES.findIndex((s) => s.key === currentStage)
  );

  if (compact) {
    return (
      <div className="flex items-center gap-1.5">
        {STAGES.map((stage, idx) => {
          const done = idx <= activeIdx;
          return (
            <div key={stage.key} className="flex items-center gap-1" title={`${stage.label}: ${stage.subtitle}`}>
              <span
                className={`h-2.5 w-6 rounded-full transition-colors ${
                  idx < activeIdx
                    ? 'bg-[#16865B]'
                    : idx === activeIdx
                    ? 'bg-[#F59E0B]'
                    : 'bg-slate-200'
                }`}
              />
            </div>
          );
        })}
        <span className="ml-1 text-xs font-semibold text-slate-600">{STAGES[activeIdx].label}</span>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
      {STAGES.map((stage, idx) => {
        const Icon = stage.icon;
        const isCompleted = idx < activeIdx;
        const isCurrent = idx === activeIdx;
        return (
          <div
            key={stage.key}
            className={`relative rounded-xl border p-3.5 transition-all ${
              isCurrent
                ? 'border-[#16865B] bg-emerald-50/70 ring-1 ring-[#16865B]/20'
                : isCompleted
                ? 'border-emerald-200 bg-white'
                : 'border-slate-200 bg-slate-50/70 opacity-75'
            }`}
          >
            <div className="flex items-center justify-between mb-2">
              <div
                className={`h-8 w-8 rounded-lg flex items-center justify-center ${
                  isCurrent
                    ? 'bg-[#124734] text-white'
                    : isCompleted
                    ? 'bg-emerald-100 text-[#124734]'
                    : 'bg-slate-200 text-slate-500'
                }`}
              >
                <Icon className="h-4 w-4" />
              </div>
              {isCompleted && <CheckCircle2 className="h-4 w-4 text-[#16865B]" />}
              {isCurrent && (
                <span className="rounded-full bg-[#F59E0B]/15 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-amber-800">
                  Active
                </span>
              )}
            </div>
            <div className="text-sm font-bold text-slate-900">{stage.label}</div>
            <div className="text-xs text-slate-600 mt-0.5">{stage.subtitle}</div>
          </div>
        );
      })}
    </div>
  );
}
