import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Calendar, ArrowUpRight, Check } from 'lucide-react';
import { api } from '../api';

export function PredictionsView({ onSelectCapsule }) {
  const [predictions, setPredictions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filterCat, setFilterCat] = useState('all');

  useEffect(() => {
    async function loadPredictions() {
      try {
        const res = await api.getPredictions();
        setPredictions(res.predictions || []);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadPredictions();
  }, []);

  const categories = ['all', 'career', 'personal', 'world', 'relationship', 'education', 'other'];

  const filtered = filterCat === 'all'
    ? predictions
    : predictions.filter((p) => p.category === filterCat);

  return (
    <div className="py-8 space-y-6 max-w-4xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-4 pb-4 border-b border-white/[0.08]">
        <div>
          <h1 className="text-2xl font-serif-title font-normal text-white">
            Recorded Predictions
          </h1>
          <p className="text-xs text-stone-400 mt-1">
            Archived assertions and foresight statements across all vaults.
          </p>
        </div>

        {/* Category Filters */}
        <div className="flex items-center gap-1 overflow-x-auto py-1">
          {categories.map((c) => (
            <button
              key={c}
              onClick={() => setFilterCat(c)}
              className={`px-2.5 py-1 rounded text-xs font-mono-numbers uppercase transition-colors ${
                filterCat === c
                  ? 'bg-white/[0.08] text-white'
                  : 'text-stone-400 hover:text-stone-200'
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="py-16 text-center text-xs font-mono-numbers text-stone-400">Loading prediction index...</div>
      ) : filtered.length === 0 ? (
        <div className="py-16 text-center archival-panel rounded-xl border border-white/[0.08] p-8">
          <p className="text-sm text-stone-300 font-medium">No predictions recorded</p>
          <p className="text-xs text-stone-400 mt-1">Add assertions to any active capsule entry workbench.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {filtered.map((p) => (
            <div
              key={p.id}
              className="archival-panel p-5 rounded-xl border border-white/[0.08] flex flex-col justify-between space-y-3"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2 font-mono-numbers text-[10px]">
                  <span className="uppercase px-2 py-0.5 rounded bg-white/[0.04] text-stone-300">
                    {p.category}
                  </span>
                  {p.expected_by_date && (
                    <span className="text-stone-400">
                      Target: {p.expected_by_date}
                    </span>
                  )}
                </div>

                <p className="text-sm text-white font-serif-title italic leading-relaxed">
                  "{p.statement}"
                </p>
              </div>

              {p.reflections?.length > 0 && (
                <div className="p-2.5 rounded bg-white/[0.02] border border-white/[0.04] text-xs text-stone-300 space-y-1">
                  <p className="font-mono-numbers uppercase text-[10px] text-[#c89a4b]">Retrospective</p>
                  {p.reflections.map((r) => (
                    <p key={r.id}>
                      {r.body} {r.outcome && <span className="uppercase font-mono-numbers text-[10px]">({r.outcome})</span>}
                    </p>
                  ))}
                </div>
              )}

              <div className="pt-2 border-t border-white/[0.06] flex items-center justify-between text-xs text-stone-400">
                <span className="truncate pr-2 text-[11px] font-mono-numbers">Vault: {p.capsule_title}</span>
                <button
                  onClick={() => onSelectCapsule(p.capsule_id)}
                  className="text-stone-300 hover:text-white flex items-center gap-1 font-medium transition-colors shrink-0"
                >
                  <span>Open</span>
                  <ArrowUpRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
