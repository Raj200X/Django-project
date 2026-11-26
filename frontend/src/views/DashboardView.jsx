import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Plus, Archive, Lock, Clock, Sparkles, ArrowRight, Layers, ShieldCheck, CheckCircle2 } from 'lucide-react';
import { api } from '../api';
import { BentoCapsuleCard } from '../components/BentoCapsuleCard';
import { CountdownDial } from '../components/CountdownDial';

export function DashboardView({ onSelectCapsule, onOpenCreate }) {
  const [capsules, setCapsules] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');

  const loadData = async () => {
    setLoading(true);
    try {
      const [dashRes, capsRes] = await Promise.all([
        api.getDashboard(),
        api.getCapsules(),
      ]);
      setStats(dashRes.stats);
      setCapsules(capsRes.capsules || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Find next upcoming reveal
  const nextRevealCapsule = capsules.find(
    (c) => (c.phase === 'sealed' || c.phase === 'accepting') && !c.my_membership?.is_archived
  );

  const filteredCapsules = capsules.filter((c) => {
    if (filter === 'all') return !c.my_membership?.is_archived;
    if (filter === 'archived') return c.my_membership?.is_archived;
    if (filter === 'accepting') return c.phase === 'accepting' && !c.my_membership?.is_archived;
    if (filter === 'sealed') return c.phase === 'sealed' && !c.my_membership?.is_archived;
    if (filter === 'revealed') return c.phase === 'revealed' && !c.my_membership?.is_archived;
    return true;
  });

  return (
    <div className="py-8 space-y-8">
      
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-4 pb-6 border-b border-white/[0.08]">
        <div>
          <span className="font-mono-numbers text-[11px] text-amber-400 font-semibold tracking-wider uppercase">
            Personal Repository & Collaborative Vaults
          </span>
          <h1 className="text-3xl sm:text-4xl font-serif-title font-bold text-white mt-1">
            Time Vaults
          </h1>
        </div>

        <button
          onClick={onOpenCreate}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-400 hover:to-amber-500 text-stone-950 font-bold text-xs tracking-tight shadow-lg shadow-amber-500/20 transition-all self-start sm:self-auto cursor-pointer"
        >
          <Plus className="w-4 h-4 stroke-[2.5]" />
          <span>Forge New Capsule</span>
        </button>
      </div>

      {/* Bento Grid Command Center */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        
        {/* Bento Hero: Next Upcoming Reveal (Spans 2 cols on desktop) */}
        {nextRevealCapsule ? (
          <div className="lg:col-span-2 bento-card-hero p-6 sm:p-8 flex flex-col justify-between relative overflow-hidden">
            <div className="relative z-10 space-y-4 max-w-xl">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-300 font-mono-numbers text-xs">
                <Clock className="w-3.5 h-3.5" />
                <span>Next Upcoming Revelation</span>
              </div>

              <div>
                <h2 className="text-2xl sm:text-3xl font-serif-title font-bold text-white">
                  {nextRevealCapsule.title}
                </h2>
                <p className="text-xs sm:text-sm text-stone-300 mt-1 line-clamp-2 font-light">
                  {nextRevealCapsule.description || 'Sealed time capsule awaiting arrival of unlock date.'}
                </p>
              </div>

              {/* Countdown Dial inside Hero */}
              <div className="pt-2">
                <CountdownDial
                  targetDate={nextRevealCapsule.countdown_target}
                  phase={nextRevealCapsule.phase}
                  onExpire={loadData}
                />
              </div>
            </div>

            <div className="mt-6 pt-4 border-t border-white/[0.08] flex items-center justify-between relative z-10">
              <span className="text-xs font-mono-numbers text-stone-400">
                Unlock Date: {new Date(nextRevealCapsule.unlock_at).toLocaleDateString()}
              </span>
              <button
                onClick={() => onSelectCapsule(nextRevealCapsule.id)}
                className="px-4 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-white text-xs font-semibold flex items-center gap-1.5 transition-colors"
              >
                <span>Access Vault</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        ) : (
          <div className="lg:col-span-2 bento-card p-6 sm:p-8 flex flex-col justify-center items-center text-center">
            <Archive className="w-10 h-10 text-stone-500 mb-3" />
            <h3 className="text-lg font-serif-title font-bold text-white">No Active Unlocks Queued</h3>
            <p className="text-xs text-stone-400 mt-1 max-w-sm">
              Forge a digital time capsule to preserve letters, media, and predictions for the future.
            </p>
            <button
              onClick={onOpenCreate}
              className="mt-4 px-4 py-2 rounded-xl bg-amber-500 text-stone-950 font-bold text-xs hover:bg-amber-400 transition-colors"
            >
              Forge Capsule Now
            </button>
          </div>
        )}

        {/* Bento Column 2: Stats & Fast Actions (Spans 1 col) */}
        <div className="flex flex-col gap-4">
          
          {/* Active Archives Counter */}
          <div className="bento-card p-5 flex items-center justify-between">
            <div className="space-y-1">
              <span className="font-mono-numbers text-[10px] uppercase text-stone-400 tracking-wider">
                Active Vaults
              </span>
              <p className="font-mono-numbers text-3xl font-bold text-white">
                {stats?.active_capsules ?? 0}
              </p>
              <span className="text-[11px] text-cyan-400 block">
                {stats?.pending_submissions ?? 0} pending your letter
              </span>
            </div>

            <div className="w-12 h-12 rounded-2xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400">
              <Clock className="w-6 h-6" />
            </div>
          </div>

          {/* Unlocked Discoveries Counter */}
          <div className="bento-card p-5 flex items-center justify-between">
            <div className="space-y-1">
              <span className="font-mono-numbers text-[10px] uppercase text-stone-400 tracking-wider">
                Revealed Memories
              </span>
              <p className="font-mono-numbers text-3xl font-bold text-emerald-400">
                {stats?.revealed_capsules ?? 0}
              </p>
              <span className="text-[11px] text-stone-400 block font-mono-numbers">
                {stats?.total_capsules ?? 0} total preserved records
              </span>
            </div>

            <div className="w-12 h-12 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
              <Sparkles className="w-6 h-6" />
            </div>
          </div>
        </div>
      </div>

      {/* Catalog Filters Bar */}
      <div className="flex items-center justify-between gap-4 border-b border-white/[0.08] pb-3 pt-4">
        <div className="flex items-center gap-1.5 overflow-x-auto py-1">
          {[
            { id: 'all', label: 'All Vaults' },
            { id: 'accepting', label: 'Accepting' },
            { id: 'sealed', label: 'Sealed' },
            { id: 'revealed', label: 'Unlocked' },
            { id: 'archived', label: 'Archived' },
          ].map((t) => (
            <button
              key={t.id}
              onClick={() => setFilter(t.id)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold transition-all ${
                filter === t.id
                  ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40 shadow-sm'
                  : 'text-stone-400 hover:text-stone-200 hover:bg-white/[0.04]'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        <span className="text-xs text-stone-400 font-mono-numbers hidden sm:block">
          {filteredCapsules.length} {filteredCapsules.length === 1 ? 'capsule' : 'capsules'}
        </span>
      </div>

      {/* Bento Grid Catalog */}
      {loading ? (
        <div className="py-20 text-center text-xs font-mono-numbers text-stone-400 flex flex-col items-center gap-3">
          <div className="w-8 h-8 rounded-full border-2 border-amber-400 border-t-transparent animate-spin" />
          <span>Synchronizing repository index...</span>
        </div>
      ) : filteredCapsules.length === 0 ? (
        <div className="py-16 text-center bento-card p-8">
          <Archive className="w-10 h-10 text-stone-600 mx-auto mb-3" />
          <h3 className="text-base font-bold text-white font-serif-title">No Capsules Found</h3>
          <p className="text-xs text-stone-400 mt-1 max-w-sm mx-auto">
            {filter === 'all'
              ? 'Begin by creating your first time capsule.'
              : `No records currently classified under "${filter}".`}
          </p>
        </div>
      ) : (
        <motion.div
          layout
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5"
        >
          <AnimatePresence>
            {filteredCapsules.map((capsule) => (
              <BentoCapsuleCard
                key={capsule.id}
                capsule={capsule}
                onClick={() => onSelectCapsule(capsule.id)}
              />
            ))}
          </AnimatePresence>
        </motion.div>
      )}
    </div>
  );
}
