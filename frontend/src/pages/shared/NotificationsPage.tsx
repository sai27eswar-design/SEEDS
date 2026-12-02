import { useEffect, useState } from 'react';
import { Bell, CheckCheck, Mail } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { NotificationItem } from '../../types';

export function NotificationsPage({ showOutboxOnly = false }: { showOutboxOnly?: boolean }) {
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [outbox, setOutbox] = useState<any[]>([]);
  const [selectedEmail, setSelectedEmail] = useState<any>(null);

  const load = async () => {
    const [nRes, oRes] = await Promise.all([
      apiRequest<{ items: NotificationItem[] }>('/notifications'),
      apiRequest<any[]>('/notifications/email-outbox'),
    ]);
    setNotifications(nRes.items || []);
    setOutbox(oRes || []);
    if (oRes?.[0] && !selectedEmail) setSelectedEmail(oRes[0]);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const markAllRead = async () => {
    await apiRequest('/notifications/read-all', { method: 'POST' });
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">
            {showOutboxOnly ? 'Development Email Outbox & SMTP Log' : 'Notifications & Email Outbox'}
          </h1>
          <p className="text-sm text-slate-600">
            Real-time application alerts and HTML email previews (captured here when SMTP is not configured).
          </p>
        </div>
        {!showOutboxOnly && (
          <button onClick={markAllRead} className="seeds-btn-secondary text-xs">
            <CheckCheck className="h-4 w-4" /> Mark All Read
          </button>
        )}
      </div>

      {!showOutboxOnly && (
        <div className="seeds-card overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-200 flex items-center gap-2 font-bold text-slate-900 text-sm">
            <Bell className="h-4 w-4 text-[#16865B]" /> In-App Notifications ({notifications.length})
          </div>
          <div className="divide-y divide-slate-100">
            {notifications.length === 0 ? (
              <div className="p-6 text-sm text-slate-500 text-center">No notifications yet.</div>
            ) : (
              notifications.map((n) => (
                <div key={n.id} className={`p-4 flex items-start justify-between gap-3 ${!n.is_read ? 'bg-emerald-50/40' : ''}`}>
                  <div>
                    <div className="font-bold text-sm text-slate-900">{n.title}</div>
                    <p className="text-xs text-slate-600 mt-0.5">{n.message}</p>
                    <div className="text-[11px] text-slate-400 mt-1">{new Date(n.created_at).toLocaleString()}</div>
                  </div>
                  {!n.is_read && <span className="h-2.5 w-2.5 rounded-full bg-[#16865B] shrink-0 mt-1.5" />}
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Email Outbox Preview */}
      <div className="grid lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 seeds-card overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-200 flex items-center gap-2 font-bold text-sm text-slate-900">
            <Mail className="h-4 w-4 text-[#F59E0B]" /> Email Outbox ({outbox.length})
          </div>
          <div className="divide-y divide-slate-100 max-h-96 overflow-y-auto">
            {outbox.map((em) => (
              <button
                key={em.id}
                onClick={() => setSelectedEmail(em)}
                className={`w-full text-left p-3.5 hover:bg-slate-50 ${selectedEmail?.id === em.id ? 'bg-emerald-50' : ''}`}
              >
                <div className="font-bold text-xs text-slate-900 truncate">{em.subject}</div>
                <div className="text-[11px] text-slate-500 truncate">To: {em.recipient_email} &bull; {em.delivery_status}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-7 seeds-card overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-200 font-bold text-sm text-slate-900">
            {selectedEmail ? selectedEmail.subject : 'Select an email to preview'}
          </div>
          {selectedEmail && (
            <div className="p-4">
              <div className="text-xs text-slate-500 mb-3">
                Recipient: <strong>{selectedEmail.recipient_name}</strong> ({selectedEmail.recipient_email}) &bull; Status: <strong>{selectedEmail.delivery_status}</strong>
              </div>
              <iframe
                title="Email Preview"
                srcDoc={selectedEmail.html_body}
                className="w-full h-96 rounded-lg border border-slate-200 bg-white"
              />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
