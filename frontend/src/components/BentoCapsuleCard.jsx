import React from 'react';
import { motion } from 'framer-motion';
import { Users, User, ArrowUpRight, Lock, CheckCircle2, Clock, Sparkles } from 'lucide-react';

export function BentoCapsuleCard({ capsule, onClick }) {
  const isCollective = capsule.kind === 'collective';
  const phase = capsule.phase;
  const catalogCode = `TC-${capsule.id.slice(0, 4).toUpperCase()}`;

  // Calculate elapsed progress towards deadline or unlock
  const now = Date.now();
  const created = Date.parse(capsule.created_at);
  const target = Date.parse(capsule.countdown_target || capsule.unlock_at);
  const totalDuration = target - created;
  const elapsed = Math.max(0, Math.min(100, Math.round(((now - created) / totalDuration) * 100)));

  // Badges configuration
  const badgeConfig = {
    draft: { border: 'border-white/10 text-stone-400 bg-white/[0.04]', label: 'Draft', icon: Clock },
    accepting: { border: 'border-cyan-500/30 text-cyan-400 bg-cyan-500/10', label: 'Accepting', icon: Clock },
    sealed: { border: 'border-amber-500/30 text-amber-400 bg-amber-500/10', label: 'Sealed', icon: Lock },
    revealed: { border: 'border-emerald-500/30 text-emerald-400 bg-emerald-500/10', label: 'Unlocked', icon: Sparkles },
    cancelled: { border: 'border-rose-500/30 text-rose-400 bg-rose-500/10', label: 'Cancelled', icon: Lock },
  }[phase] || { border: 'border-white/10 text-stone-400', label: phase, icon: Clock };

  const IconComponent = badgeConfig.icon;

  return (
    <motion.div
      whileHover={{ y: -3 }}
      transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
      onClick={onClick}
      className="bento-card bento-card-interactive p-5 sm:p-6 flex flex-col justify-between cursor-pointer group"
    >
      <div>
        {/* Top Accession & Status */}
        <div className="flex items-center justify-between gap-2 mb-4">
          <span className="font-mono-numbers text-[11px] font-semibold text-stone-400 tracking-wider">
            {catalogCode}
          </span>

          <span className={`bento-badge border ${badgeConfig.border}`}>
            <IconComponent className="w-3 h-3" />
            <span>{badgeConfig.label}</span>
          </span>
        </div>

        {/* Title */}
        <h3 className="text-lg font-bold text-white group-hover:text-amber-400 transition-colors font-serif-title line-clamp-1">
          {capsule.title}
        </h3>

        {/* Description */}
        <p className="text-xs text-stone-400 mt-2 line-clamp-2 leading-relaxed font-light">
          {capsule.description || 'Sealed time capsule preserving letters, predictions, and media.'}
        </p>
      </div>

      <div className="mt-6 space-y-4">
        {/* Progress Timeline Gauge */}
        {phase !== 'revealed' && phase !== 'cancelled' && (
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-[10px] font-mono-numbers text-stone-400">
              <span>Timeline Progress</span>
              <span>{elapsed}%</span>
            </div>
            <div className="h-1.5 w-full bg-white/[0.06] rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-amber-500 to-amber-300 rounded-full transition-all duration-500"
                style={{ width: `${elapsed}%` }}
              />
            </div>
          </div>
        )}

        {/* Bottom Metadata & Avatars */}
        <div className="pt-3 border-t border-white/[0.06] flex items-center justify-between text-xs">
          <div className="flex items-center gap-2 font-mono-numbers text-stone-400 text-[11px]">
            {isCollective ? (
              <span className="inline-flex items-center gap-1.5 text-indigo-300">
                <Users className="w-3.5 h-3.5" />
                <span>{capsule.members_count} Members</span>
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 text-stone-400">
                <User className="w-3.5 h-3.5" />
                <span>Solo Vault</span>
              </span>
            )}

            {capsule.my_membership?.has_submitted && (
              <span className="inline-flex items-center gap-1 text-emerald-400 ml-1">
                <CheckCircle2 className="w-3 h-3" />
                <span>Sealed</span>
              </span>
            )}
          </div>

          <div className="flex items-center gap-1 text-stone-400 group-hover:text-white transition-colors font-medium text-[11px]">
            <span>Inspect</span>
            <ArrowUpRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
          </div>
        </div>
      </div>
    </motion.div>
  );
}
