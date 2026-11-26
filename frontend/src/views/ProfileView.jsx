import React, { useState } from 'react';
import { User, Globe, ShieldCheck, Check } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../api';

export function ProfileView() {
  const { user, refreshUser, verifySelf } = useAuth();
  const [displayName, setDisplayName] = useState(user?.display_name || '');
  const [timezone, setTimezone] = useState(user?.timezone || 'UTC');
  const [emailNotifications, setEmailNotifications] = useState(user?.email_notifications ?? true);
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState(false);

  const timezones = [
    'UTC',
    'America/New_York',
    'America/Chicago',
    'America/Denver',
    'America/Los_Angeles',
    'Europe/London',
    'Europe/Paris',
    'Asia/Tokyo',
    'Asia/Kolkata',
    'Australia/Sydney',
  ];

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSuccess(false);
    try {
      await api.updateProfile({
        display_name: displayName,
        timezone,
        email_notifications: emailNotifications,
      });
      await refreshUser();
      setSuccess(true);
      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      alert(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="py-8 max-w-lg mx-auto space-y-6">
      <div className="pb-4 border-b border-white/[0.08]">
        <h1 className="text-2xl font-serif-title font-normal text-white">
          Account & Preferences
        </h1>
        <p className="text-xs text-stone-400 mt-1">
          Identity settings and localized countdown timezone configuration.
        </p>
      </div>

      <div className="archival-panel p-6 sm:p-7 rounded-xl border border-white/[0.08] space-y-5">
        
        {/* Verification Status */}
        <div className="p-3.5 rounded-lg bg-[#14161f] border border-white/[0.06] flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold text-white font-mono-numbers">{user?.email}</p>
            <p className="text-[11px] text-stone-400">
              {user?.email_verified ? 'Verified identity' : 'Pending email verification'}
            </p>
          </div>

          {!user?.email_verified && (
            <button
              onClick={verifySelf}
              className="px-2.5 py-1 rounded bg-[#c89a4b]/15 text-[#c89a4b] text-[11px] font-semibold hover:bg-[#c89a4b]/25 transition-colors"
            >
              Verify Now (Dev)
            </button>
          )}
        </div>

        {success && (
          <div className="p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/25 text-emerald-300 text-xs flex items-center gap-2">
            <Check className="w-3.5 h-3.5" />
            <span>Preferences updated.</span>
          </div>
        )}

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-stone-300 mb-1">
              Display Name
            </label>
            <input
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="w-full px-3.5 py-2 rounded-lg bg-[#14161f] border border-white/[0.08] text-white text-xs focus:outline-none focus:border-[#c89a4b]"
              required
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-300 mb-1">
              Display Timezone
            </label>
            <select
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-[#14161f] border border-white/[0.08] text-white text-xs font-mono-numbers focus:outline-none focus:border-[#c89a4b]"
            >
              {timezones.map((tz) => (
                <option key={tz} value={tz}>
                  {tz}
                </option>
              ))}
            </select>
            <span className="text-[10px] text-stone-400 mt-1 block">Renders time targets and deadlines in your preferred zone.</span>
          </div>

          <div className="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="notifications"
              checked={emailNotifications}
              onChange={(e) => setEmailNotifications(e.target.checked)}
              className="rounded bg-[#14161f] border-white/[0.1] text-[#c89a4b] focus:ring-0"
            />
            <label htmlFor="notifications" className="text-xs text-stone-300 cursor-pointer">
              Send dispatch notifications for capsule invitations and reveals
            </label>
          </div>

          <div className="pt-3 border-t border-white/[0.08] flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-1.5 rounded-lg bg-[#c89a4b] hover:bg-[#d8ab5b] text-stone-950 font-semibold text-xs tracking-tight transition-colors shadow-sm"
            >
              {saving ? 'Saving...' : 'Save Settings'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
