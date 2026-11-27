import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { X, Lock, Mail, User, AlertCircle, ArrowRight } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function AuthModal({ isOpen, onClose }) {
  const { login, register } = useAuth();
  const [isRegister, setIsRegister] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      if (isRegister) {
        if (!displayName.trim()) throw new Error('Display name is required');
        await register(email, password, displayName);
      } else {
        await login(email, password);
      }
      onClose();
    } catch (err) {
      setError(err.message || 'Authentication failed');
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
        className="w-full max-w-sm archival-panel rounded-2xl p-6 sm:p-7 border border-white/[0.12]"
      >
        <div className="flex items-center justify-between pb-3.5 border-b border-white/[0.08]">
          <div>
            <h2 className="text-base font-serif-title font-normal text-white">
              {isRegister ? 'Create Archive Account' : 'Sign In to TimeCapsule'}
            </h2>
            <p className="text-xs text-stone-400 mt-0.5">
              {isRegister ? 'Begin preserving memories for the future' : 'Access your sealed archives'}
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded text-stone-400 hover:text-white transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {error && (
          <div className="mt-4 p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/25 text-rose-300 text-xs flex items-center gap-2">
            <AlertCircle className="w-3.5 h-3.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-4 space-y-3.5">
          {isRegister && (
            <div>
              <label className="block text-xs font-medium text-stone-300 mb-1">Display Name</label>
              <input
                type="text"
                placeholder="Alex Rivera"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                className="w-full px-3.5 py-2 rounded-lg bg-[#14161f] border border-white/[0.08] text-white text-xs focus:outline-none focus:border-[#c89a4b]"
                required={isRegister}
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-stone-300 mb-1">Email Address</label>
            <input
              type="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3.5 py-2 rounded-lg bg-[#14161f] border border-white/[0.08] text-white text-xs focus:outline-none focus:border-[#c89a4b]"
              required
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-300 mb-1">Password</label>
            <input
              type="password"
              placeholder="••••••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3.5 py-2 rounded-lg bg-[#14161f] border border-white/[0.08] text-white text-xs focus:outline-none focus:border-[#c89a4b]"
              required
            />
            {isRegister && (
              <p className="text-[10px] text-stone-400 mt-1">Must be at least 10 characters.</p>
            )}
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-lg bg-[#c89a4b] hover:bg-[#d8ab5b] text-stone-950 font-semibold text-xs tracking-tight transition-colors shadow-sm flex items-center justify-center gap-1.5 cursor-pointer mt-1"
          >
            <span>{loading ? 'Authenticating...' : isRegister ? 'Register Account' : 'Sign In'}</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </form>

        <div className="mt-5 text-center pt-3.5 border-t border-white/[0.08] text-xs text-stone-400">
          {isRegister ? (
            <span>
              Already have an account?{' '}
              <button
                type="button"
                onClick={() => {
                  setIsRegister(false);
                  setError('');
                }}
                className="text-[#c89a4b] hover:underline font-medium"
              >
                Sign In
              </button>
            </span>
          ) : (
            <span>
              New to TimeCapsule?{' '}
              <button
                type="button"
                onClick={() => {
                  setIsRegister(true);
                  setError('');
                }}
                className="text-[#c89a4b] hover:underline font-medium"
              >
                Register
              </button>
            </span>
          )}
        </div>
      </motion.div>
    </div>
  );
}
