import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { X, Calendar, Lock, Users, User, Clock, AlertCircle } from 'lucide-react';
import { api } from '../api';

export function CreateCapsuleModal({ isOpen, onClose, onSuccess }) {
  const [kind, setKind] = useState('personal');
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [deadline, setDeadline] = useState('');
  const [unlockAt, setUnlockAt] = useState('');
  const [publishNow, setPublishNow] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!title.trim()) {
      setError('Capsule title is required');
      return;
    }
    if (!deadline || !unlockAt) {
      setError('Both contribution deadline and unlock date are required');
      return;
    }

    const dDate = new Date(deadline);
    const uDate = new Date(unlockAt);
    const now = new Date();

    if (dDate <= now) {
      setError('Contribution deadline must be in the future');
      return;
    }
    if (uDate <= dDate) {
      setError('Unlock date must be set after the contribution deadline');
      return;
    }

    setLoading(true);
    try {
      const res = await api.createCapsule({
        title: title.trim(),
        description: description.trim(),
        kind,
        contribution_deadline: dDate.toISOString(),
        unlock_at: uDate.toISOString(),
        publish_now: publishNow,
      });
      onSuccess(res.capsule);
      onClose();
    } catch (err) {
      setError(err.message || 'Failed to create capsule');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/85 backdrop-blur-sm">
      <motion.div
        initial={{ opacity: 0, scale: 0.98 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.98 }}
        transition={{ duration: 0.15 }}
        className="w-full max-w-lg archival-panel rounded-2xl p-6 sm:p-7 border border-white/[0.12] max-h-[90vh] overflow-y-auto"
      >
        <div className="flex items-center justify-between pb-3.5 border-b border-white/[0.08]">
          <div>
            <h2 className="text-lg font-serif-title font-normal text-white">Create New Time Capsule</h2>
            <p className="text-xs text-stone-400 mt-0.5">Establish an archival record for future unsealing.</p>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-md text-stone-400 hover:text-white transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {error && (
          <div className="mt-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/25 text-rose-300 text-xs flex items-center gap-2">
            <AlertCircle className="w-3.5 h-3.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          
          {/* Type Selector */}
          <div>
            <label className="block text-xs font-medium text-stone-300 mb-2">Archive Type</label>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setKind('personal')}
                className={`p-3 rounded-lg border text-left transition-all ${
                  kind === 'personal'
                    ? 'bg-white/[0.08] border-[#c89a4b]/50 text-white'
                    : 'bg-[#14161f] border-white/[0.06] text-stone-400 hover:border-white/[0.12]'
                }`}
              >
                <p className="text-xs font-semibold text-white">Solo Archive</p>
                <p className="text-[11px] text-stone-400 mt-0.5 font-light">Solely for your future self.</p>
              </button>

              <button
                type="button"
                onClick={() => setKind('collective')}
                className={`p-3 rounded-lg border text-left transition-all ${
                  kind === 'collective'
                    ? 'bg-white/[0.08] border-[#c89a4b]/50 text-white'
                    : 'bg-[#14161f] border-white/[0.06] text-stone-400 hover:border-white/[0.12]'
                }`}
              >
                <p className="text-xs font-semibold text-white">Collaborative Vault</p>
                <p className="text-[11px] text-stone-400 mt-0.5 font-light">Invite peers to contribute.</p>
              </button>
            </div>
          </div>

          {/* Title */}
          <div>
            <label className="block text-xs font-medium text-stone-300 mb-1">Title</label>
            <input
              type="text"
              placeholder="e.g. Letters to 2030, Class of 2026 Archive"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full px-3.5 py-2 rounded-lg bg-[#14161f] border border-white/[0.08] text-white text-xs focus:outline-none focus:border-[#c89a4b]"
              required
            />
          </div>

          {/* Description */}
          <div>
            <label className="block text-xs font-medium text-stone-300 mb-1">Description (Optional)</label>
            <textarea
              rows={2}
              placeholder="Brief context regarding what this archive preserves."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full px-3.5 py-2 rounded-lg bg-[#14161f] border border-white/[0.08] text-white text-xs focus:outline-none focus:border-[#c89a4b]"
            />
          </div>

          {/* Date Picker Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-stone-300 mb-1">
                Contribution Deadline
              </label>
              <input
                type="datetime-local"
                value={deadline}
                onChange={(e) => setDeadline(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-[#14161f] border border-white/[0.08] text-white text-xs font-mono-numbers focus:outline-none focus:border-[#c89a4b]"
                required
              />
              <span className="text-[10px] text-stone-400 mt-1 block">Submissions locked past this date.</span>
            </div>

            <div>
              <label className="block text-xs font-medium text-stone-300 mb-1">
                Unlock & Reveal Date
              </label>
              <input
                type="datetime-local"
                value={unlockAt}
                onChange={(e) => setUnlockAt(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-[#14161f] border border-white/[0.08] text-white text-xs font-mono-numbers focus:outline-none focus:border-[#c89a4b]"
                required
              />
              <span className="text-[10px] text-stone-400 mt-1 block">Archive made public to members.</span>
            </div>
          </div>

          {/* Publish Checkbox */}
          <div className="flex items-center gap-2 pt-1">
            <input
              type="checkbox"
              id="publishNow"
              checked={publishNow}
              onChange={(e) => setPublishNow(e.target.checked)}
              className="rounded bg-[#14161f] border-white/[0.1] text-[#c89a4b] focus:ring-0"
            />
            <label htmlFor="publishNow" className="text-xs text-stone-300 cursor-pointer">
              Publish immediately (opens submission window and member invites)
            </label>
          </div>

          {/* Actions */}
          <div className="pt-4 border-t border-white/[0.08] flex justify-end gap-2.5">
            <button
              type="button"
              onClick={onClose}
              className="px-3.5 py-1.5 rounded-lg border border-white/[0.1] hover:bg-white/[0.04] text-xs text-stone-300 font-medium transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-1.5 rounded-lg bg-[#c89a4b] hover:bg-[#d8ab5b] text-stone-950 text-xs font-semibold tracking-tight shadow-sm transition-colors cursor-pointer"
            >
              {loading ? 'Creating...' : 'Create Capsule'}
            </button>
          </div>
        </form>
      </motion.div>
    </div>
  );
}
