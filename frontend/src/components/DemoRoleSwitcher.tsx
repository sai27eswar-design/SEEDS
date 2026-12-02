import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Layers, ChevronUp, ChevronDown, ArrowRightLeft } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth, getHomeRouteForRole } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { DemoAccount } from '../types';

export function DemoRoleSwitcher() {
  const [open, setOpen] = useState(false);
  const [accounts, setAccounts] = useState<DemoAccount[]>([]);
  const [busyId, setBusyId] = useState<number | null>(null);
  const { user, switchDemoAccount } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  useEffect(() => {
    apiRequest<{ accounts: DemoAccount[] }>('/auth/demo-accounts')
      .then((res) => setAccounts(res.accounts || []))
      .catch(() => {});
  }, []);

  if (accounts.length === 0) return null;

  const handleSwitch = async (acc: DemoAccount) => {
    setBusyId(acc.id);
    try {
      const switched = await switchDemoAccount(acc.id);
      showToast(`Switched to ${switched.full_name} (${switched.role_display})`, 'success');
      setOpen(false);
      navigate(getHomeRouteForRole(switched.role_name));
    } catch (err: any) {
      showToast(err.message || 'Could not switch role', 'error');
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="fixed bottom-4 right-4 z-40">
      {open && (
        <div className="mb-2 w-80 rounded-2xl border border-slate-200 bg-white shadow-2xl overflow-hidden">
          <div className="bg-[#124734] px-4 py-3 text-white">
            <div className="text-xs font-bold uppercase tracking-wider text-emerald-200">
              Live Demo Role Switcher
            </div>
            <div className="text-xs text-emerald-100/90 mt-0.5">
              V.R. Siddhartha Campus Presentation Mode
            </div>
          </div>
          <div className="max-h-80 overflow-y-auto divide-y divide-slate-100 p-1.5">
            {accounts.map((acc) => {
              const active = user?.id === acc.id;
              return (
                <button
                  key={acc.id}
                  disabled={busyId !== null}
                  onClick={() => handleSwitch(acc)}
                  className={`w-full text-left rounded-lg px-3 py-2 flex items-center justify-between transition-colors ${
                    active ? 'bg-emerald-50 border border-emerald-200' : 'hover:bg-slate-50'
                  }`}
                >
                  <div className="min-w-0 pr-2">
                    <div className="text-xs font-bold text-slate-900 truncate">{acc.role_display}</div>
                    <div className="text-[11px] text-slate-600 truncate">
                      {acc.full_name} {acc.department_code ? `(${acc.department_code})` : ''}
                    </div>
                  </div>
                  <span className="shrink-0 text-[11px] font-semibold text-[#16865B]">
                    {busyId === acc.id ? 'Switching...' : active ? 'Active' : 'Switch'}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      <button
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-2 rounded-full bg-[#124734] px-4 py-2.5 text-xs font-bold text-white shadow-lg hover:bg-[#16865B] transition-all border border-emerald-400/30"
      >
        <ArrowRightLeft className="h-4 w-4 text-[#F59E0B]" />
        <span>Quick Role Switcher</span>
        {user && (
          <span className="rounded-full bg-white/15 px-2 py-0.5 text-[10px] font-semibold">
            {user.role_name}
          </span>
        )}
        {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronUp className="h-3.5 w-3.5" />}
      </button>
    </div>
  );
}
