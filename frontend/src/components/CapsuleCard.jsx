import React from 'react';
import { motion } from 'framer-motion';
import { Users, User, ArrowUpRight, Lock, Check } from 'lucide-react';

export function CapsuleCard({ capsule, onClick }) {
  const isCollective = capsule.kind === 'collective';
  const phase = capsule.phase;
  const catalogCode = `TC-${capsule.id.slice(0, 4).toUpperCase()}`;

  // Clean archival status stamps (no neon glows)
  const stampConfig = {
    draft: { border: 'border-white/10 text-stone-400 bg-white/[0.03]', label: 'Draft' },
    accepting: { border: 'border-white/20 text-stone-300 bg-white/[0.04]', label: 'Open' },
    sealed: { border: 'border-[#c89a4b]/40 text-[#c89a4b] bg-[#c89a4b]/10', label: 'Sealed' },
    revealed: { border: 'border-emerald-500/30 text-emerald-400 bg-emerald-500/10', label: 'Unlocked' },
    cancelled: { border: 'border-rose-500/30 text-rose-400 bg-rose-500/10', label: 'Cancelled' },
  }[phase] || { border: 'border-white/10 text-stone-400', label: phase };

  return (
    <motion.div
      whileHover={{ y: -2 }}
      transition={{ duration: 0.15, ease: 'easeOut' }}
      onClick={onClick}
      className="group cursor-pointer archival-panel rounded-xl p-5 hover:border-white/20 transition-colors flex flex-col justify-between"
    >
      <div>
        {/* Catalog accession number & status stamp */}
        <div className="flex items-center justify-between gap-2 mb-3">
          <span className="font-mono-numbers text-[11px] text-stone-400 tracking-wider">
            {catalogCode}
          </span>

          <div className="flex items-center gap-2">
            <span className={`status-stamp border ${stampConfig.border}`}>
              {phase === 'sealed' && <Lock className="w-2.5 h-2.5" />}
              {stampConfig.label}
            </span>
          </div>
        </div>

        {/* Title */}
        <h3 className="text-base font-semibold text-white group-hover:text-[#c89a4b] transition-colors line-clamp-1 font-serif-title">
          {capsule.title}
        </h3>

        {/* Description */}
        <p className="text-xs text-stone-400 mt-1.5 line-clamp-2 leading-relaxed">
          {capsule.description || 'Sealed archival record of letters, predictions, and documents.'}
        </p>
      </div>

      {/* Footer Metadata */}
      <div className="mt-6 pt-3 border-t border-white/[0.06] flex items-center justify-between text-xs text-stone-400">
        <div className="flex items-center gap-3">
          <span className="inline-flex items-center gap-1 font-mono-numbers text-[11px]">
            {isCollective ? (
              <>
                <Users className="w-3 h-3 text-stone-400" />
                <span>{capsule.members_count} participants</span>
              </>
            ) : (
              <>
                <User className="w-3 h-3 text-stone-400" />
                <span>Solo vault</span>
              </>
            )}
          </span>

          {capsule.my_membership?.has_submitted && (
            <span className="inline-flex items-center gap-1 text-[11px] text-[#c89a4b] font-mono-numbers">
              <Check className="w-3 h-3" /> Entry sealed
            </span>
          )}
        </div>

        <div className="flex items-center gap-1 text-stone-400 group-hover:text-white transition-colors">
          <span className="text-[11px] font-medium">Inspect</span>
          <ArrowUpRight className="w-3.5 h-3.5" />
        </div>
      </div>
    </motion.div>
  );
}
