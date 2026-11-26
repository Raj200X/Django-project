import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  Archive, Lock, ArrowRight, ShieldCheck, Users, Clock,
  Sparkles, CheckCircle2, FileText, ChevronRight
} from 'lucide-react';

export function LandingView({ onGetStarted }) {
  const [demoLetter, setDemoLetter] = useState('By 2030, I hope to have completed my thesis, traveled to Kyoto, and launched our creative studio...');

  return (
    <div className="py-12 sm:py-20 space-y-20">
      
      {/* Editorial Hero Section */}
      <div className="max-w-4xl mx-auto text-center space-y-6">
        <motion.div
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="space-y-4"
        >
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bento-inset text-amber-300 text-xs font-mono-numbers tracking-wide">
            <Archive className="w-3.5 h-3.5 text-amber-400" />
            <span>Cryptographically Sealed Digital Artifacts</span>
          </div>

          <h1 className="text-4xl sm:text-6xl lg:text-7xl font-bold font-serif-title text-white tracking-tight leading-[1.12]">
            Write today. <br />
            <span className="text-amber-400 font-serif-title italic">Discover tomorrow.</span>
          </h1>

          <p className="max-w-2xl mx-auto text-sm sm:text-base text-stone-300 leading-relaxed font-light">
            Preserve authentic letters, ambitious life forecasts, and private memories in sealed digital vaults that only unlock at your chosen date in the future.
          </p>

          <div className="pt-4 flex flex-col sm:flex-row items-center justify-center gap-3.5">
            <button
              onClick={onGetStarted}
              className="w-full sm:w-auto px-8 py-3.5 rounded-xl bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-400 hover:to-amber-500 text-stone-950 font-bold text-xs tracking-tight shadow-xl shadow-amber-500/25 flex items-center justify-center gap-2 cursor-pointer transition-all"
            >
              <span>Begin Your Time Capsule</span>
              <ArrowRight className="w-4 h-4 stroke-[2.5]" />
            </button>
          </div>
        </motion.div>
      </div>

      {/* Interactive Interactive Preview Sandbox */}
      <motion.div
        initial={{ opacity: 0, y: 25 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6, delay: 0.15 }}
        className="max-w-3xl mx-auto bento-card p-6 sm:p-8 space-y-4"
      >
        <div className="flex items-center justify-between pb-3 border-b border-white/[0.08]">
          <div className="flex items-center gap-2.5">
            <div className="w-3 h-3 rounded-full bg-rose-500/80" />
            <div className="w-3 h-3 rounded-full bg-amber-500/80" />
            <div className="w-3 h-3 rounded-full bg-emerald-500/80" />
            <span className="font-mono-numbers text-xs text-stone-400 ml-2">live-preview.letter</span>
          </div>
          <span className="font-mono-numbers text-[11px] text-amber-400 font-semibold uppercase">
            [Interactive Studio]
          </span>
        </div>

        <div className="space-y-2">
          <label className="block text-xs font-mono-numbers text-stone-400 uppercase tracking-wider">
            Sample Sealed Letter
          </label>
          <textarea
            rows={4}
            value={demoLetter}
            onChange={(e) => setDemoLetter(e.target.value)}
            className="w-full p-4 rounded-xl letter-stationery text-xs sm:text-sm focus:outline-none focus:border-amber-400"
          />
        </div>

        <div className="flex items-center justify-between text-xs pt-2">
          <span className="font-mono-numbers text-stone-400 text-[11px]">
            Target Reveal: 2030-01-01 (7 Years Immutable)
          </span>
          <button
            onClick={onGetStarted}
            className="text-amber-400 hover:text-amber-300 font-semibold flex items-center gap-1 cursor-pointer"
          >
            <span>Seal this entry</span>
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </motion.div>

      {/* Architectural Bento Grid of Core Pillars */}
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="text-center space-y-1">
          <span className="font-mono-numbers text-[11px] text-amber-400 uppercase tracking-wider">
            System Design & Security Guarantees
          </span>
          <h2 className="text-2xl sm:text-3xl font-serif-title font-bold text-white">
            Enduring Preservation Architecture
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          
          {/* Card 1: Server-Side Sealing */}
          <div className="bento-card p-6 flex flex-col justify-between">
            <div className="space-y-3">
              <div className="w-10 h-10 rounded-xl bg-amber-500/15 border border-amber-500/30 flex items-center justify-center text-amber-400">
                <Lock className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-white font-serif-title">
                Server-Side Sealing
              </h3>
              <p className="text-xs text-stone-300 leading-relaxed font-light">
                Database triggers seal contribution rows the instant the deadline passes. Not even the capsule creator can view other members' letters before unlock.
              </p>
            </div>
            <span className="mt-4 font-mono-numbers text-[10px] text-amber-400 uppercase block">
              § 01 • Immutable Guarantee
            </span>
          </div>

          {/* Card 2: Solo & Collective Vaults */}
          <div className="bento-card p-6 flex flex-col justify-between">
            <div className="space-y-3">
              <div className="w-10 h-10 rounded-xl bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
                <Users className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-white font-serif-title">
                Collaborative Vaults
              </h3>
              <p className="text-xs text-stone-300 leading-relaxed font-light">
                Dispatch single-use invitations with cryptographically hashed tokens. Gather letters, collective statements, and attachments together.
              </p>
            </div>
            <span className="mt-4 font-mono-numbers text-[10px] text-indigo-400 uppercase block">
              § 02 • Group Preservation
            </span>
          </div>

          {/* Card 3: Predictions & Reflections */}
          <div className="bento-card p-6 flex flex-col justify-between">
            <div className="space-y-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
                <Sparkles className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-white font-serif-title">
                Foresight Ledger
              </h3>
              <p className="text-xs text-stone-300 leading-relaxed font-light">
                State structured predictions categorized across career, personal, and world affairs. Leave retrospective notes once reality unfolds.
              </p>
            </div>
            <span className="mt-4 font-mono-numbers text-[10px] text-emerald-400 uppercase block">
              § 03 • Retrospective Analysis
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
