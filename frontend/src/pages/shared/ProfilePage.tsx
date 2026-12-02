import React, { useState } from 'react';
import { UserCircle, Save } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { apiRequest } from '../../lib/api';
import { useToast } from '../../context/ToastContext';

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const { showToast } = useToast();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [skills, setSkills] = useState(user?.profile_details?.skills || '');
  const [bio, setBio] = useState(user?.profile_details?.bio || '');
  const [orgName, setOrgName] = useState(user?.profile_details?.organization_name || '');
  const [saving, setSaving] = useState(false);

  if (!user) return null;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiRequest('/auth/profile', {
        method: 'PUT',
        body: JSON.stringify({
          full_name: fullName,
          phone,
          skills,
          bio,
          organization_name: orgName || undefined,
        }),
      });
      await refreshUser();
      showToast('Profile updated successfully.', 'success');
    } catch (err: any) {
      showToast(err.message, 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div className="flex items-center gap-3">
        <div className="h-12 w-12 rounded-2xl bg-emerald-100 text-[#124734] flex items-center justify-center">
          <UserCircle className="h-7 w-7" />
        </div>
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">{user.full_name}</h1>
          <p className="text-sm text-slate-600">{user.role_display} &bull; {user.email}</p>
        </div>
      </div>

      <form onSubmit={handleSave} className="seeds-card p-6 space-y-4">
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="seeds-label">Full Name</label>
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="seeds-input" />
          </div>
          <div>
            <label className="seeds-label">Phone</label>
            <input value={phone} onChange={(e) => setPhone(e.target.value)} className="seeds-input" />
          </div>
        </div>

        {user.role_name === 'STUDENT' && (
          <>
            <div>
              <label className="seeds-label">Skills</label>
              <input value={skills} onChange={(e) => setSkills(e.target.value)} className="seeds-input" />
            </div>
            <div>
              <label className="seeds-label">Bio</label>
              <textarea rows={3} value={bio} onChange={(e) => setBio(e.target.value)} className="seeds-input" />
            </div>
          </>
        )}

        {(user.role_name === 'MSME_PARTNER' || user.role_name === 'NGO_PARTNER') && (
          <div>
            <label className="seeds-label">Organization Name</label>
            <input value={orgName} onChange={(e) => setOrgName(e.target.value)} className="seeds-input" />
          </div>
        )}

        <button type="submit" disabled={saving} className="seeds-btn-primary">
          <Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save Profile'}
        </button>
      </form>
    </div>
  );
}
