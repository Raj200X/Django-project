import React, { useState, useEffect } from 'react';
import { Lock, Clock, CheckCircle } from 'lucide-react';

export function CountdownClock({ targetDate, phase, onExpire }) {
  const [timeLeft, setTimeLeft] = useState(getTimeRemaining(targetDate));

  function getTimeRemaining(endtime) {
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
      const remaining = getTimeRemaining(targetDate);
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
      <div className="flex items-center gap-2 px-3 py-1.5 rounded bg-emerald-500/10 border border-emerald-500/25 text-emerald-300 text-xs font-mono-numbers">
        <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
        <span>UNLOCKED & REVEALED</span>
      </div>
    );
  }

  if (phase === 'cancelled') {
    return (
      <div className="flex items-center gap-2 px-3 py-1.5 rounded bg-rose-500/10 border border-rose-500/25 text-rose-300 text-xs font-mono-numbers">
        <span>ARCHIVE CANCELLED</span>
      </div>
    );
  }

  const isSealed = phase === 'sealed';

  const units = [
    { label: 'd', value: timeLeft.days },
    { label: 'h', value: timeLeft.hours },
    { label: 'm', value: timeLeft.minutes },
    { label: 's', value: timeLeft.seconds },
  ];

  return (
    <div className="flex flex-col items-start sm:items-end">
      <div className="flex items-center gap-1.5 text-[11px] font-mono-numbers uppercase text-stone-400 mb-1.5">
        {isSealed ? (
          <>
            <Lock className="w-3 h-3 text-[#c89a4b]" />
            <span>Sealed — Unlocks in</span>
          </>
        ) : (
          <>
            <Clock className="w-3 h-3 text-stone-400" />
            <span>Open — Deadline in</span>
          </>
        )}
      </div>

      {/* Disciplined Mechanical Time Display */}
      <div className="flex items-center gap-1.5">
        {units.map((unit, i) => (
          <div key={unit.label} className="flex items-baseline">
            <span className="font-mono-numbers text-xl sm:text-2xl font-semibold text-white tracking-tight">
              {String(unit.value).padStart(2, '0')}
            </span>
            <span className="text-[10px] font-mono-numbers text-stone-400 ml-0.5">
              {unit.label}
            </span>
            {i < units.length - 1 && (
              <span className="font-mono-numbers text-stone-500 mx-1 text-sm">:</span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
