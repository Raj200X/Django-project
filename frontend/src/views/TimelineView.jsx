import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Calendar, Lock, CheckCircle, ArrowUpRight } from 'lucide-react';
import { api } from '../api';

export function TimelineView({ onSelectCapsule }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadTimeline() {
      try {
        const res = await api.getTimeline();
        setItems(res.timeline || []);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadTimeline();
  }, []);

  return (
    <div className="py-8 max-w-2xl mx-auto space-y-6">
      <div className="pb-4 border-b border-white/[0.08]">
        <h1 className="text-2xl font-serif-title font-normal text-white">
          Chronological Ledger
        </h1>
        <p className="text-xs text-stone-400 mt-1">
          A dated retrospective of all sealed vaults and revelations.
        </p>
      </div>

      {loading ? (
        <div className="py-16 text-center text-xs font-mono-numbers text-stone-400">Loading chronology records...</div>
      ) : items.length === 0 ? (
        <div className="py-16 text-center archival-panel rounded-xl border border-white/[0.08] p-8">
          <Calendar className="w-8 h-8 text-stone-400 mx-auto mb-2" />
          <p className="text-sm text-stone-300 font-medium">Ledger awaiting entries</p>
          <p className="text-xs text-stone-400 mt-1">Create or participate in a capsule to begin recording milestones.</p>
        </div>
      ) : (
        <div className="relative border-l border-white/[0.1] ml-4 sm:ml-6 pl-6 sm:pl-8 space-y-6 my-6">
          {items.map((item, idx) => {
            const isRevealed = item.type === 'capsule_revealed';
            return (
              <motion.div
                key={idx}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.15, delay: idx * 0.03 }}
                className="relative group"
              >
                {/* Node marker */}
                <div
                  className={`absolute -left-[31px] sm:-left-[39px] top-1.5 w-4 h-4 rounded-full border flex items-center justify-center ${
                    isRevealed
                      ? 'bg-emerald-500/20 border-emerald-400 text-emerald-400'
                      : 'bg-[#14161f] border-white/[0.2] text-stone-400'
                  }`}
                />

                {/* Event Card */}
                <div
                  onClick={() => onSelectCapsule(item.capsule_id)}
                  className="archival-panel p-4 rounded-xl border border-white/[0.08] hover:border-white/[0.2] transition-colors cursor-pointer flex items-center justify-between"
                >
                  <div className="space-y-1">
                    <span className="text-[11px] font-mono-numbers text-stone-400">
                      {new Date(item.date).toLocaleDateString(undefined, {
                        year: 'numeric',
                        month: 'short',
                        day: 'numeric',
                      })}
                    </span>
                    <h3 className="text-sm font-semibold text-white group-hover:text-[#c89a4b] transition-colors font-serif-title">
                      {item.title}
                    </h3>
                    <p className="text-xs text-stone-400 font-light">
                      {item.event} • <span className="capitalize">{item.kind} archive</span>
                    </p>
                  </div>

                  <ArrowUpRight className="w-4 h-4 text-stone-500 group-hover:text-white transition-colors" />
                </div>
              </motion.div>
            );
          })}
        </div>
      )}
    </div>
  );
}
