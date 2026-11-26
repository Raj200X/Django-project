import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import confetti from 'canvas-confetti';
import { Lock, Unlock, Check } from 'lucide-react';

export function RevealCelebration({ onComplete, capsuleTitle }) {
  const [stage, setStage] = useState('locked'); // 'locked' -> 'unlocking' -> 'unlocked'

  useEffect(() => {
    const t1 = setTimeout(() => {
      setStage('unlocking');
    }, 400);

    const t2 = setTimeout(() => {
      setStage('unlocked');
      try {
        confetti({
          particleCount: 65,
          spread: 60,
          origin: { y: 0.55 },
          colors: ['#c89a4b', '#d8ab5b', '#f5f3ec', '#9da1aa'],
        });
      } catch (e) {
        console.warn(e);
      }
    }, 1400);

    const t3 = setTimeout(() => {
      if (onComplete) onComplete();
    }, 3200);

    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(t3);
    };
  }, []);

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 backdrop-blur-md p-4"
    >
      <div className="text-center max-w-sm mx-auto flex flex-col items-center">
        
        {/* Precision Vault Mechanical Lock */}
        <div className="w-20 h-20 rounded-2xl bg-[#14161f] border border-white/[0.12] flex items-center justify-center mb-5 shadow-xl">
          <AnimatePresence mode="wait">
            {stage === 'unlocked' ? (
              <motion.div
                key="unlocked-icon"
                initial={{ scale: 0.8, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                transition={{ duration: 0.2 }}
                className="text-[#c89a4b]"
              >
                <Unlock className="w-8 h-8 stroke-[1.75]" />
              </motion.div>
            ) : (
              <motion.div
                key="locked-icon"
                animate={stage === 'unlocking' ? { rotate: [0, -15, 15, 0] } : {}}
                transition={{ duration: 0.6 }}
                className="text-stone-400"
              >
                <Lock className="w-8 h-8 stroke-[1.75]" />
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Status text */}
        <div className="space-y-1">
          <span className="font-mono-numbers text-[11px] text-[#c89a4b] uppercase tracking-wider block">
            {stage === 'unlocked' ? '[UNLOCKED]' : '[VERIFYING TIME SIGNATURE]'}
          </span>
          <h2 className="text-xl font-normal font-serif-title text-white">
            {stage === 'unlocked' ? 'Archive Unsealed' : 'Releasing Sealed Vault'}
          </h2>
          <p className="text-xs text-stone-400 max-w-xs mx-auto font-light leading-relaxed">
            {stage === 'unlocked'
              ? `All member letters, predictions, and documents for ${capsuleTitle} are now available for reading.`
              : 'Decoupling time-lock constraints and preparing archival documents...'}
          </p>
        </div>
      </div>
    </motion.div>
  );
}
