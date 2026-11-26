import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useAuth } from './context/AuthContext';
import { Navbar } from './components/Navbar';
import { LandingView } from './views/LandingView';
import { DashboardView } from './views/DashboardView';
import { CapsuleDetailView } from './views/CapsuleDetailView';
import { PredictionsView } from './views/PredictionsView';
import { TimelineView } from './views/TimelineView';
import { ProfileView } from './views/ProfileView';
import { CreateCapsuleModal } from './views/CreateCapsuleModal';
import { AuthModal } from './views/AuthModal';
import { api } from './api';

export function App() {
  const { user, loading } = useAuth();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [selectedCapsuleId, setSelectedCapsuleId] = useState(null);
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [authModalOpen, setAuthModalOpen] = useState(false);

  // Check for invitation token in URL query (e.g. ?invite=...)
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const inviteToken = params.get('invite');
    if (inviteToken && user) {
      api.acceptInvite(inviteToken)
        .then((res) => {
          alert('Invitation accepted. Accessing capsule now.');
          setSelectedCapsuleId(res.capsule_id);
          window.history.replaceState({}, '', '/');
        })
        .catch((err) => {
          alert(`Invitation error: ${err.message}`);
        });
    }
  }, [user]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0b0c10] text-[#c89a4b]">
        <div className="flex flex-col items-center gap-2">
          <div className="w-6 h-6 rounded-full border-2 border-[#c89a4b] border-t-transparent animate-spin" />
          <span className="text-xs font-mono-numbers text-stone-400">
            Accessing archival storage...
          </span>
        </div>
      </div>
    );
  }

  const handleSelectCapsule = (id) => {
    setSelectedCapsuleId(id);
  };

  const handleBackToDashboard = () => {
    setSelectedCapsuleId(null);
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#0b0c10] text-stone-200">
      {/* Quiet Archival Navigation */}
      <Navbar
        activeTab={activeTab}
        onTabChange={(tab) => {
          setSelectedCapsuleId(null);
          setActiveTab(tab);
        }}
        onOpenCreate={() => setCreateModalOpen(true)}
        onOpenAuth={() => setAuthModalOpen(true)}
      />

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8">
        <AnimatePresence mode="wait">
          {!user ? (
            <motion.div
              key="landing"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.2 }}
            >
              <LandingView onGetStarted={() => setAuthModalOpen(true)} />
            </motion.div>
          ) : selectedCapsuleId ? (
            <motion.div
              key={`capsule-${selectedCapsuleId}`}
              initial={{ opacity: 0, x: 12 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -12 }}
              transition={{ duration: 0.2 }}
            >
              <CapsuleDetailView
                capsuleId={selectedCapsuleId}
                onBack={handleBackToDashboard}
                onRefresh={() => {}}
              />
            </motion.div>
          ) : activeTab === 'dashboard' || activeTab === 'capsules' ? (
            <motion.div
              key="dashboard"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.15 }}
            >
              <DashboardView
                onSelectCapsule={handleSelectCapsule}
                onOpenCreate={() => setCreateModalOpen(true)}
              />
            </motion.div>
          ) : activeTab === 'predictions' ? (
            <motion.div
              key="predictions"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.15 }}
            >
              <PredictionsView onSelectCapsule={handleSelectCapsule} />
            </motion.div>
          ) : activeTab === 'timeline' ? (
            <motion.div
              key="timeline"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.15 }}
            >
              <TimelineView onSelectCapsule={handleSelectCapsule} />
            </motion.div>
          ) : activeTab === 'profile' ? (
            <motion.div
              key="profile"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.15 }}
            >
              <ProfileView />
            </motion.div>
          ) : null}
        </AnimatePresence>
      </main>

      {/* Modals */}
      <CreateCapsuleModal
        isOpen={createModalOpen}
        onClose={() => setCreateModalOpen(false)}
        onSuccess={(newCapsule) => {
          setSelectedCapsuleId(newCapsule.id);
        }}
      />

      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
      />

      {/* Archival Footer */}
      <footer className="mt-auto py-8 border-t border-white/[0.06] text-center text-[11px] font-mono-numbers text-stone-500">
        <p>TimeCapsule • Archival Digital Repository • Server-Authoritative Reveal Policy</p>
      </footer>
    </div>
  );
}
