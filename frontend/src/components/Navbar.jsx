import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Archive, Bell, User, LogOut, Plus, Check, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../api';

export function Navbar({ activeTab, onTabChange, onOpenCreate, onOpenAuth }) {
  const { user, logout, unreadNotifications, refreshUser, verifySelf } = useAuth();
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [loadingNotes, setLoadingNotes] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);

  const fetchNotifications = async () => {
    setLoadingNotes(true);
    try {
      const res = await api.getNotifications();
      setNotifications(res.notifications || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingNotes(false);
    }
  };

  const handleToggleNotifications = () => {
    if (!notificationsOpen) {
      fetchNotifications();
    }
    setNotificationsOpen(!notificationsOpen);
  };

  const handleMarkAllRead = async () => {
    try {
      await api.markAllNotificationsRead();
      await fetchNotifications();
      await refreshUser();
    } catch (err) {
      console.error(err);
    }
  };

  const navItems = [
    { id: 'dashboard', label: 'Capsules' },
    { id: 'predictions', label: 'Predictions' },
    { id: 'timeline', label: 'Chronology' },
  ];

  return (
    <header className="sticky top-0 z-40 w-full bg-[#0b0c10]/90 backdrop-blur-md border-b border-white/[0.08]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-15 flex items-center justify-between">
        
        {/* Brand */}
        <div className="flex items-center gap-8">
          <button
            onClick={() => onTabChange('dashboard')}
            className="flex items-center gap-3 text-left group"
          >
            <div className="w-8 h-8 rounded-lg bg-[#191c24] border border-[#c89a4b]/30 flex items-center justify-center text-[#c89a4b]">
              <Archive className="w-4 h-4" />
            </div>
            <div>
              <span className="font-semibold text-sm tracking-tight text-white block">
                TimeCapsule
              </span>
              <span className="hidden sm:block text-[11px] text-stone-400 font-mono-numbers">
                Archival Repository
              </span>
            </div>
          </button>

          {/* Navigation Links */}
          {user && (
            <nav className="hidden md:flex items-center gap-1">
              {navItems.map((item) => {
                const isActive = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => onTabChange(item.id)}
                    className={`relative px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                      isActive ? 'text-white' : 'text-stone-400 hover:text-stone-200'
                    }`}
                  >
                    {item.label}
                    {isActive && (
                      <motion.div
                        layoutId="navPill"
                        className="absolute inset-0 bg-white/[0.06] border border-white/[0.08] rounded-md -z-10"
                        transition={{ type: 'spring', stiffness: 500, damping: 40 }}
                      />
                    )}
                  </button>
                );
              })}
            </nav>
          )}
        </div>

        {/* Action Buttons & User Menu */}
        <div className="flex items-center gap-2.5">
          {user ? (
            <>
              {/* New Capsule Button */}
              <button
                onClick={onOpenCreate}
                className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#c89a4b] hover:bg-[#d8ab5b] text-stone-950 font-semibold text-xs tracking-tight transition-colors shadow-sm cursor-pointer"
              >
                <Plus className="w-3.5 h-3.5 stroke-[2.5]" />
                <span>New Capsule</span>
              </button>

              {/* Notifications */}
              <div className="relative">
                <button
                  onClick={handleToggleNotifications}
                  className="relative p-2 rounded-lg bg-[#14161f] hover:bg-[#1a1d28] border border-white/[0.08] text-stone-300 hover:text-white transition-colors"
                >
                  <Bell className="w-3.5 h-3.5" />
                  {unreadNotifications > 0 && (
                    <span className="absolute -top-1 -right-1 flex h-4 w-4 items-center justify-center rounded-full bg-[#c89a4b] text-[10px] font-bold text-stone-950">
                      {unreadNotifications}
                    </span>
                  )}
                </button>

                <AnimatePresence>
                  {notificationsOpen && (
                    <motion.div
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: 6 }}
                      transition={{ duration: 0.15 }}
                      className="absolute right-0 mt-2 w-80 archival-panel rounded-xl shadow-2xl p-4 z-50"
                    >
                      <div className="flex items-center justify-between pb-2.5 border-b border-white/[0.08]">
                        <span className="font-semibold text-xs text-stone-200">Notifications</span>
                        {unreadNotifications > 0 && (
                          <button
                            onClick={handleMarkAllRead}
                            className="text-[11px] text-[#c89a4b] hover:underline flex items-center gap-1 font-medium"
                          >
                            <Check className="w-3 h-3" /> Mark all read
                          </button>
                        )}
                      </div>

                      <div className="max-h-72 overflow-y-auto mt-2 space-y-1.5">
                        {loadingNotes ? (
                          <div className="py-6 text-center text-xs text-stone-400">Loading notices...</div>
                        ) : notifications.length === 0 ? (
                          <div className="py-6 text-center text-xs text-stone-400">No notifications.</div>
                        ) : (
                          notifications.map((n) => (
                            <div
                              key={n.id}
                              className={`p-2.5 rounded-lg border text-xs ${
                                n.read
                                  ? 'bg-transparent border-transparent text-stone-400'
                                  : 'bg-white/[0.03] border-white/[0.08] text-stone-200'
                              }`}
                            >
                              <p className="leading-snug">{n.message}</p>
                              <span className="text-[10px] text-stone-400 mt-1 block font-mono-numbers">
                                {new Date(n.created_at).toLocaleString()}
                              </span>
                            </div>
                          ))
                        )}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>

              {/* User Menu */}
              <div className="relative">
                <button
                  onClick={() => setUserMenuOpen(!userMenuOpen)}
                  className="flex items-center gap-2 p-1 sm:px-2.5 sm:py-1.5 rounded-lg bg-[#14161f] hover:bg-[#1a1d28] border border-white/[0.08] text-stone-200 transition-colors"
                >
                  <div className="w-6 h-6 rounded bg-[#202430] border border-white/[0.08] flex items-center justify-center font-mono-numbers text-xs font-semibold text-[#c89a4b]">
                    {user.display_name.charAt(0).toUpperCase()}
                  </div>
                  <span className="hidden sm:block text-xs font-medium max-w-[110px] truncate">
                    {user.display_name}
                  </span>
                </button>

                <AnimatePresence>
                  {userMenuOpen && (
                    <motion.div
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: 6 }}
                      transition={{ duration: 0.15 }}
                      className="absolute right-0 mt-2 w-56 archival-panel rounded-xl shadow-2xl p-2 z-50 text-xs"
                    >
                      <div className="px-3 py-2 border-b border-white/[0.08]">
                        <p className="font-semibold text-stone-200">{user.display_name}</p>
                        <p className="text-stone-400 truncate text-[11px] font-mono-numbers">{user.email}</p>
                        {!user.email_verified && (
                          <button
                            onClick={async () => {
                              await verifySelf();
                              setUserMenuOpen(false);
                            }}
                            className="mt-2 w-full flex items-center justify-center gap-1.5 py-1 rounded bg-[#c89a4b]/15 text-[#c89a4b] text-[10px] font-semibold hover:bg-[#c89a4b]/25 transition-colors"
                          >
                            <ShieldCheck className="w-3 h-3" /> Verify Email (Dev)
                          </button>
                        )}
                      </div>

                      <div className="py-1">
                        <button
                          onClick={() => {
                            onTabChange('profile');
                            setUserMenuOpen(false);
                          }}
                          className="w-full text-left px-3 py-2 rounded-md hover:bg-white/[0.04] text-stone-300 hover:text-white flex items-center gap-2"
                        >
                          <User className="w-3.5 h-3.5 text-stone-400" />
                          <span>Profile & Timezone</span>
                        </button>
                        <button
                          onClick={() => {
                            logout();
                            setUserMenuOpen(false);
                          }}
                          className="w-full text-left px-3 py-2 rounded-md hover:bg-rose-500/10 text-rose-400 hover:text-rose-300 flex items-center gap-2"
                        >
                          <LogOut className="w-3.5 h-3.5" />
                          <span>Sign Out</span>
                        </button>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </>
          ) : (
            <button
              onClick={onOpenAuth}
              className="px-3.5 py-1.5 rounded-lg bg-[#c89a4b] hover:bg-[#d8ab5b] text-stone-950 font-semibold text-xs tracking-tight transition-colors shadow-sm cursor-pointer"
            >
              Sign In
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
