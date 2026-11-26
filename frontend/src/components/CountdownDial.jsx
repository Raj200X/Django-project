import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Lock, Clock, CheckCircle2, AlertCircle } from 'lucide-react';

export function CountdownDial({ targetDate, startDate, phase, onExpire }) {
  const [timeLeft, setTimeLeft] = useState(calculateTime(targetDate));

  function calculateTime(endtime) {
    if (!endtime) return { total: 0, days: 0, hours: 0, minutes: 0, seconds: 0 };
    const total = Date.parse(endtime) - Date.now();
    const seconds = Math.max(0, Math.floor((total / 1000) % 60));
    const minutes = Math.max(0, Math.floor((total / 1000 / 60) % 60));
    const hours = Math.max(0, Math.floor((total / (1000 * 60 * 60)) % 24));
    const days = Math.max(0, Math.floor(total / (1000 * 60 * 60 * 24)));
    return { total, days, hours, minutes, seconds };
  }

  useEffect(() => {
    if (!targetDate) return;
    const interval = setInterval(() => {
      const remaining = calculateTime(targetDate);
      setTimeLeft(remaining);
      if (remaining.total <= 0) {
        clearInterval(interval);
        if (onExpire) onExpire();
      }
    }, 1000);
    return () => clearInterval(interval);
  }, [targetDate]);

  if (phase === 'revealed') {
    return (
      <div className="flex items-center gap-2.5 px-4 py-2 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 font-mono-numbers text-xs">
        <CheckCircle2 className="w-4 h-4 text-emerald-400" />
        <span className="font-semibold tracking-wider uppercase">Vault Unlocked</span>
      </div>
    );
  }

  if (phase === 'cancelled') {
    return (
      <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-rose-500/10 border border-rose-500/25 text-rose-300 text-xs font-mono-numbers">
        <AlertCircle className="w-3.5 h-3.5" />
        <span>Cancelled</span>
      </div>
    );
  }

  const isSealed = phase === 'sealed';

  const units = [
    { label: 'DAYS', value: timeLeft.days },
    { label: 'HOURS', value: timeLeft.hours },
    { label: 'MINUTES', value: timeLeft.minutes },
    { label: 'SECONDS', value: timeLeft.seconds },
  ];

  return (
    <div className="flex flex-col">
      <div className="flex items-center gap-2 mb-2">
        <span className="w-2 h-2 rounded-full bg-amber-400 animate-ping" />
        <span className="font-mono-numbers text-[11px] uppercase tracking-wider text-stone-400 font-medium">
          {isSealed ? 'Sealed — Unlocks In' : 'Submission Window Closes In'}
        </span>
      </div>

      <div className="grid grid-cols-4 gap-2 sm:gap-3">
        {units.map((unit) => (
          <div
            key={unit.label}
            className="bento-inset px-3 py-2.5 flex flex-col items-center justify-center min-w-[64px]"
          >
            <span className="font-mono-numbers text-xl sm:text-2xl font-bold text-white tracking-tight">
              {String(unit.value).padStart(2, '0')}
            </span>
            <span className="font-mono-numbers text-[9px] text-stone-400 tracking-wider mt-0.5">
              {unit.label}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
