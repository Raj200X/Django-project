import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  ArrowLeft, Clock, Lock, Send, Check, User, Users,
  Upload, Trash2, FileText, Download, Plus, AlertCircle, Sparkles,
  File, Image as ImageIcon, CheckCircle2, ChevronRight
} from 'lucide-react';
import { api } from '../api';
import { CountdownDial } from '../components/CountdownDial';
import { RevealCelebration } from '../components/RevealCelebration';

export function CapsuleDetailView({ capsuleId, onBack, onRefresh }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('contribution'); // 'contribution', 'overview', 'reveal'
  const [showCelebration, setShowCelebration] = useState(false);

  // Contribution state
  const [contribution, setContribution] = useState(null);
  const [letterText, setLetterText] = useState('');
  const [groupMessage, setGroupMessage] = useState('');
  const [attachments, setAttachments] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [savingContribution, setSavingContribution] = useState(false);
  const [uploadingFile, setUploadingFile] = useState(false);

  // Prediction inputs
  const [newPredStatement, setNewPredStatement] = useState('');
  const [newPredCategory, setNewPredCategory] = useState('career');
  const [newPredDate, setNewPredDate] = useState('');

  // Reveal data state
  const [revealData, setRevealData] = useState(null);
  const [loadingReveal, setLoadingReveal] = useState(false);
  const [newReflectionBody, setNewReflectionBody] = useState('');
  const [newReflectionOutcome, setNewReflectionOutcome] = useState('');
  const [selectedPredictionForReflection, setSelectedPredictionForReflection] = useState(null);

  // Invite state
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteSuccess, setInviteSuccess] = useState('');
  const [inviteError, setInviteError] = useState('');
  const [sendingInvite, setSendingInvite] = useState(false);

  const fetchDetail = async () => {
    try {
      const res = await api.getCapsuleDetail(capsuleId);
      setData(res);

      if (res.capsule.phase === 'revealed') {
        setActiveTab('reveal');
        fetchRevealContent();
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchContribution = async () => {
    try {
      const res = await api.getContribution(capsuleId);
      setContribution(res.contribution);
      setLetterText(res.contribution.letter_text || '');
      setGroupMessage(res.contribution.group_message || '');
      setAttachments(res.contribution.attachments || []);
      setPredictions(res.contribution.predictions || []);
    } catch (err) {
      console.error('No contribution or error:', err);
    }
  };

  const fetchRevealContent = async () => {
    setLoadingReveal(true);
    try {
      const res = await api.getRevealContent(capsuleId);
      setRevealData(res);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingReveal(false);
    }
  };

  useEffect(() => {
    fetchDetail();
    fetchContribution();
  }, [capsuleId]);

  const handleSaveContribution = async (intent = 'draft') => {
    setSavingContribution(true);
    try {
      const res = await api.saveContribution(capsuleId, {
        letter_text: letterText,
        group_message: groupMessage,
        intent,
      });
      setContribution(res.contribution);
      await fetchDetail();
      alert(intent === 'submit' ? 'Entry officially sealed until reveal date.' : 'Draft saved.');
    } catch (err) {
      alert(err.message || 'Error saving entry');
    } finally {
      setSavingContribution(false);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingFile(true);
    try {
      const res = await api.uploadAttachment(capsuleId, file);
      setAttachments((prev) => [...prev, res.attachment]);
    } catch (err) {
      alert(err.message || 'Failed to upload attachment');
    } finally {
      setUploadingFile(false);
      e.target.value = '';
    }
  };

  const handleDeleteAttachment = async (id) => {
    if (!confirm('Remove this attachment from your sealed entry?')) return;
    try {
      await api.deleteAttachment(id);
      setAttachments((prev) => prev.filter((a) => a.id !== id));
    } catch (err) {
      alert(err.message);
    }
  };

  const handleAddPrediction = async (e) => {
    e.preventDefault();
    if (!newPredStatement.trim()) return;
    try {
      const res = await api.addPrediction(capsuleId, {
        statement: newPredStatement.trim(),
        category: newPredCategory,
        expected_by_date: newPredDate || null,
      });
      setPredictions((prev) => [...prev, res.prediction]);
      setNewPredStatement('');
      setNewPredDate('');
    } catch (err) {
      alert(err.message);
    }
  };

  const handleDeletePrediction = async (id) => {
    try {
      await api.deletePrediction(id);
      setPredictions((prev) => prev.filter((p) => p.id !== id));
    } catch (err) {
      alert(err.message);
    }
  };

  const handleSendInvite = async (e) => {
    e.preventDefault();
    setInviteError('');
    setInviteSuccess('');
    setSendingInvite(true);
    try {
      await api.inviteMember(capsuleId, inviteEmail.trim());
      setInviteSuccess(`Invitation dispatched to ${inviteEmail}`);
      setInviteEmail('');
      await fetchDetail();
    } catch (err) {
      setInviteError(err.message);
    } finally {
      setSendingInvite(false);
    }
  };

  const handlePublishCapsule = async () => {
    if (!confirm('Publish this capsule and begin accepting entries?')) return;
    try {
      await api.publishCapsule(capsuleId);
      await fetchDetail();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleArchiveToggle = async () => {
    const isArchived = data.capsule.my_membership?.is_archived;
    try {
      await api.archiveCapsule(capsuleId, !isArchived);
      await fetchDetail();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleAddReflection = async (e) => {
    e.preventDefault();
    if (!newReflectionBody.trim()) return;
    try {
      await api.addReflection(capsuleId, {
        body: newReflectionBody.trim(),
        outcome: newReflectionOutcome,
        prediction_id: selectedPredictionForReflection || null,
      });
      setNewReflectionBody('');
      setNewReflectionOutcome('');
      setSelectedPredictionForReflection(null);
      await fetchRevealContent();
      alert('Reflection recorded.');
    } catch (err) {
      alert(err.message);
    }
  };

  if (loading || !data) {
    return (
      <div className="py-20 text-center text-xs font-mono-numbers text-stone-400 flex flex-col items-center gap-3">
        <div className="w-8 h-8 rounded-full border-2 border-amber-400 border-t-transparent animate-spin" />
        <span>Accessing capsule metadata...</span>
      </div>
    );
  }

  const { capsule, permissions, members, invitations } = data;
  const isCreator = permissions.can_edit;
  const isRevealed = capsule.phase === 'revealed';
  const isAccepting = capsule.phase === 'accepting';
  const canContribute = contribution?.can_edit ?? isAccepting;
  const isSealed = contribution?.state === 'submitted';

  const phasesList = [
    { id: 'draft', label: 'Draft' },
    { id: 'accepting', label: 'Open' },
    { id: 'sealed', label: 'Sealed Vault' },
    { id: 'revealed', label: 'Unlocked' },
  ];

  return (
    <div className="py-6 space-y-6">
      
      {/* Unlocking Modal */}
      <AnimatePresence>
        {showCelebration && (
          <RevealCelebration
            capsuleTitle={capsule.title}
            onComplete={() => setShowCelebration(false)}
          />
        )}
      </AnimatePresence>

      {/* Top Header */}
      <div className="flex items-center justify-between pb-4 border-b border-white/[0.08]">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-1.5 text-xs text-stone-400 hover:text-white transition-colors cursor-pointer"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Return to Vaults</span>
        </button>

        <div className="flex items-center gap-2">
          {capsule.phase === 'draft' && isCreator && (
            <button
              onClick={handlePublishCapsule}
              className="px-4 py-1.5 rounded-xl bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-400 text-stone-950 font-bold text-xs tracking-tight shadow-md transition-all cursor-pointer"
            >
              Publish & Open
            </button>
          )}
          {isRevealed && (
            <>
              <button
                onClick={() => setShowCelebration(true)}
                className="px-3.5 py-1.5 rounded-xl bg-emerald-500/15 border border-emerald-500/30 hover:bg-emerald-500/25 text-emerald-300 text-xs font-semibold flex items-center gap-1.5 transition-colors cursor-pointer"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>Replay Unlocking</span>
              </button>
              <button
                onClick={handleArchiveToggle}
                className="px-3.5 py-1.5 rounded-xl bento-inset hover:bg-white/[0.08] text-stone-300 text-xs font-medium transition-colors cursor-pointer"
              >
                {capsule.my_membership?.is_archived ? 'Unarchive' : 'Archive'}
              </button>
            </>
          )}
        </div>
      </div>

      {/* Timeline Progression Bar */}
      <div className="bento-card p-4">
        <div className="grid grid-cols-4 gap-2 text-center text-xs">
          {phasesList.map((p, idx) => {
            const isActive = capsule.phase === p.id;
            const isCompleted = phasesList.findIndex((item) => item.id === capsule.phase) >= idx;
            return (
              <div key={p.id} className="relative flex flex-col items-center">
                <div
                  className={`w-6 h-6 rounded-full flex items-center justify-center font-mono-numbers text-[10px] font-bold mb-1.5 border transition-all ${
                    isActive
                      ? 'bg-amber-500 text-stone-950 border-amber-300 shadow-md shadow-amber-500/30'
                      : isCompleted
                      ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                      : 'bg-white/[0.04] text-stone-500 border-white/[0.08]'
                  }`}
                >
                  {isCompleted && !isActive ? '✓' : idx + 1}
                </div>
                <span
                  className={`font-mono-numbers text-[11px] uppercase tracking-wider ${
                    isActive ? 'text-amber-400 font-bold' : isCompleted ? 'text-stone-300' : 'text-stone-500'
                  }`}
                >
                  {p.label}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Bento Hero Header Card */}
      <div className="bento-card-hero p-6 sm:p-8">
        <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-6">
          <div className="space-y-3 max-w-2xl">
            <div className="flex items-center gap-2 text-xs font-mono-numbers text-stone-400">
              <span className="uppercase text-amber-400 font-semibold">
                TC-{capsule.id.slice(0, 4).toUpperCase()}
              </span>
              <span>•</span>
              <span className="capitalize">{capsule.kind} Vault</span>
              <span>•</span>
              <span>Curated by {capsule.creator.display_name}</span>
            </div>

            <h1 className="text-2xl sm:text-4xl font-serif-title font-bold text-white">
              {capsule.title}
            </h1>

            <p className="text-xs sm:text-sm text-stone-300 leading-relaxed font-light">
              {capsule.description || 'No description provided.'}
            </p>
          </div>

          <div className="bento-inset p-4 self-start lg:self-auto">
            <CountdownDial
              targetDate={capsule.countdown_target}
              phase={capsule.phase}
              onExpire={fetchDetail}
            />
          </div>
        </div>
      </div>

      {/* Studio Navigation Tabs */}
      <div className="flex border-b border-white/[0.08] gap-6 text-xs font-semibold">
        {isRevealed && (
          <button
            onClick={() => setActiveTab('reveal')}
            className={`pb-3 relative transition-colors ${
              activeTab === 'reveal' ? 'text-emerald-400 font-bold' : 'text-stone-400 hover:text-stone-200'
            }`}
          >
            <span>Revealed Memories</span>
            {activeTab === 'reveal' && (
              <motion.div
                layoutId="capsuleTabPill"
                className="absolute bottom-0 left-0 right-0 h-0.5 bg-emerald-400"
              />
            )}
          </button>
        )}

        <button
          onClick={() => setActiveTab('contribution')}
          className={`pb-3 relative transition-colors ${
            activeTab === 'contribution' ? 'text-amber-400 font-bold' : 'text-stone-400 hover:text-stone-200'
          }`}
        >
          <span>My Sealed Entry</span>
          {activeTab === 'contribution' && (
            <motion.div
              layoutId="capsuleTabPill"
              className="absolute bottom-0 left-0 right-0 h-0.5 bg-amber-400"
            />
          )}
        </button>

        <button
          onClick={() => setActiveTab('overview')}
          className={`pb-3 relative transition-colors ${
            activeTab === 'overview' ? 'text-indigo-400 font-bold' : 'text-stone-400 hover:text-stone-200'
          }`}
        >
          <span>Participants ({members.length})</span>
          {activeTab === 'overview' && (
            <motion.div
              layoutId="capsuleTabPill"
              className="absolute bottom-0 left-0 right-0 h-0.5 bg-indigo-400"
            />
          )}
        </button>
      </div>

      {/* Tab 1: Revealed Archive (when unlocked) */}
      {activeTab === 'reveal' && isRevealed && (
        <div className="space-y-6">
          {loadingReveal ? (
            <div className="py-12 text-center text-xs font-mono-numbers text-stone-400">
              Decrypting member letters...
            </div>
          ) : !revealData ? (
            <div className="py-12 text-center text-xs font-mono-numbers text-stone-400">
              Unable to retrieve reveal data.
            </div>
          ) : (
            <>
              <div className="space-y-4">
                <h2 className="text-lg font-serif-title font-bold text-white">
                  Preserved Member Archives ({revealData.contributions.length})
                </h2>

                <div className="grid grid-cols-1 gap-6">
                  {revealData.contributions.map((c, i) => (
                    <div key={i} className="bento-card p-6 sm:p-7 space-y-5">
                      <div className="flex items-center justify-between pb-4 border-b border-white/[0.08]">
                        <div className="flex items-center gap-3">
                          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-amber-500 to-indigo-500 flex items-center justify-center font-bold text-xs text-stone-950 font-mono-numbers">
                            {c.author.display_name.charAt(0).toUpperCase()}
                          </div>
                          <div>
                            <p className="font-bold text-sm text-white">{c.author.display_name}</p>
                            <span className="text-[10px] text-stone-400 font-mono-numbers uppercase tracking-wider">
                              {c.author.role}
                            </span>
                          </div>
                        </div>

                        <span className="text-xs text-stone-400 font-mono-numbers">
                          Sealed: {c.submitted_at ? new Date(c.submitted_at).toLocaleDateString() : '—'}
                        </span>
                      </div>

                      {c.group_message && (
                        <div className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-200 text-xs">
                          <p className="font-mono-numbers uppercase text-[10px] text-indigo-300 font-bold mb-1">
                            Shared Group Message
                          </p>
                          <p className="whitespace-pre-line leading-relaxed font-light">{c.group_message}</p>
                        </div>
                      )}

                      {c.letter_text && (
                        <div className="p-6 rounded-xl letter-stationery text-sm shadow-inner">
                          <p className="font-mono-numbers uppercase text-[10px] text-amber-400 mb-2 tracking-wider font-semibold">
                            Letter to the Future
                          </p>
                          <p className="whitespace-pre-line leading-relaxed font-serif-title">{c.letter_text}</p>
                        </div>
                      )}

                      {/* Attachments */}
                      {c.attachments.length > 0 && (
                        <div className="space-y-2">
                          <p className="text-xs font-semibold text-stone-300">
                            Preserved Files ({c.attachments.length})
                          </p>
                          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                            {c.attachments.map((att) => (
                              <a
                                key={att.id}
                                href={att.download_url}
                                target="_blank"
                                rel="noreferrer"
                                className="bento-inset p-3 hover:border-white/[0.18] flex items-center justify-between text-xs text-stone-300 transition-colors"
                              >
                                <div className="flex items-center gap-2 truncate pr-2">
                                  <FileText className="w-4 h-4 text-amber-400 shrink-0" />
                                  <span className="truncate font-mono-numbers text-[11px]">{att.original_name}</span>
                                </div>
                                <Download className="w-3.5 h-3.5 text-stone-400 shrink-0" />
                              </a>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Predictions & Retrospectives */}
                      {c.predictions.length > 0 && (
                        <div className="space-y-2 pt-2 border-t border-white/[0.06]">
                          <p className="text-xs font-semibold text-stone-300">Forecasted Predictions</p>
                          <div className="space-y-2">
                            {c.predictions.map((p) => (
                              <div key={p.id} className="bento-inset p-3.5 text-xs space-y-2">
                                <div className="flex items-center justify-between">
                                  <span className="text-stone-200 font-medium">"{p.statement}"</span>
                                  <span className="text-[10px] px-2.5 py-0.5 rounded-full bg-white/[0.06] text-stone-300 font-mono-numbers uppercase">
                                    {p.category}
                                  </span>
                                </div>
                                {p.reflections.map((r) => (
                                  <div key={r.id} className="p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 text-[11px]">
                                    <span className="font-bold">{r.author}: </span>
                                    <span>{r.body}</span>
                                    {r.outcome && <span className="ml-1 text-[10px] text-emerald-400 uppercase font-mono-numbers">({r.outcome})</span>}
                                  </div>
                                ))}
                                <button
                                  onClick={() => setSelectedPredictionForReflection(p.id)}
                                  className="text-[11px] text-amber-400 hover:underline block pt-1 font-medium"
                                >
                                  + Record retrospective reflection on this prediction
                                </button>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Reflection Composer */}
              <div className="bento-card p-6 sm:p-7 space-y-3">
                <h3 className="text-base font-bold text-white font-serif-title flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-amber-400" />
                  <span>Leave a Retrospective Reflection</span>
                </h3>
                <form onSubmit={handleAddReflection} className="space-y-3">
                  <textarea
                    rows={3}
                    placeholder="Document your perspective on these memories now that time has passed..."
                    value={newReflectionBody}
                    onChange={(e) => setNewReflectionBody(e.target.value)}
                    className="w-full p-3.5 rounded-xl bg-slate-950/80 border border-white/[0.08] text-xs text-stone-100 focus:outline-none focus:border-amber-400 font-light leading-relaxed"
                    required
                  />
                  <div className="flex items-center justify-between">
                    <select
                      value={newReflectionOutcome}
                      onChange={(e) => setNewReflectionOutcome(e.target.value)}
                      className="px-3.5 py-2 rounded-xl bento-inset text-xs text-stone-300 font-mono-numbers"
                    >
                      <option value="">Outcome Assessment (Optional)</option>
                      <option value="achieved">Achieved</option>
                      <option value="partly">Partly Achieved</option>
                      <option value="not_yet">Not Yet</option>
                      <option value="changed">Changed Direction</option>
                    </select>

                    <button
                      type="submit"
                      className="px-5 py-2 rounded-xl bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-400 text-stone-950 font-bold text-xs shadow-md transition-all cursor-pointer"
                    >
                      Submit Reflection
                    </button>
                  </div>
                </form>
              </div>
            </>
          )}
        </div>
      )}

      {/* Tab 2: My Sealed Entry Workbench */}
      {activeTab === 'contribution' && (
        <div className="space-y-6">
          
          {/* Status Bar */}
          <div className="bento-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-3.5">
              <div className="w-10 h-10 rounded-xl bg-amber-500/15 border border-amber-500/30 flex items-center justify-center text-amber-400 shrink-0">
                <Lock className="w-5 h-5" />
              </div>
              <div>
                <p className="font-bold text-sm text-white">
                  {isSealed ? 'Entry Sealed & Time-Locked' : 'Personal Workbench (Draft)'}
                </p>
                <p className="text-xs text-stone-400 font-light mt-0.5">
                  {isSealed
                    ? 'Your submission is locked and will remain completely unread until unlock day.'
                    : 'Changes remain private to your account until you explicitly seal your submission.'}
                </p>
              </div>
            </div>

            {canContribute && (
              <div className="flex items-center gap-2.5">
                <button
                  type="button"
                  onClick={() => handleSaveContribution('draft')}
                  disabled={savingContribution}
                  className="px-4 py-2 rounded-xl bento-inset hover:bg-white/[0.08] text-xs font-semibold text-stone-300 transition-colors"
                >
                  Save Draft
                </button>
                <button
                  type="button"
                  onClick={() => handleSaveContribution('submit')}
                  disabled={savingContribution}
                  className="px-5 py-2 rounded-xl bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-400 text-stone-950 font-bold text-xs tracking-tight shadow-lg shadow-amber-500/20 transition-all flex items-center gap-2 cursor-pointer"
                >
                  <Lock className="w-3.5 h-3.5" />
                  <span>Seal Entry</span>
                </button>
              </div>
            )}
          </div>

          {/* Letter Editor */}
          <div className="bento-card p-6 sm:p-7 space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold font-serif-title text-white">
                  Letter to Your Future Self
                </h3>
                <p className="text-xs text-stone-400 mt-0.5">
                  Write openly. Reflect on thoughts, dilemmas, routines, and hopes for when this opens.
                </p>
              </div>
              <span className="font-mono-numbers text-[10px] text-stone-400">
                {letterText.length} characters
              </span>
            </div>

            <textarea
              rows={10}
              disabled={!canContribute}
              placeholder="Dear Future Me..."
              value={letterText}
              onChange={(e) => setLetterText(e.target.value)}
              className="w-full p-5 rounded-2xl letter-stationery text-sm leading-relaxed focus:outline-none focus:border-amber-400 disabled:opacity-80 shadow-inner"
            />
          </div>

          {/* Group Message (for Collective Capsules) */}
          {capsule.kind === 'collective' && (
            <div className="bento-card p-6 sm:p-7 space-y-3">
              <h3 className="text-base font-bold text-indigo-300">
                Shared Message for Participants
              </h3>
              <p className="text-xs text-stone-400">
                A shared message that all members will read together upon reveal.
              </p>
              <textarea
                rows={4}
                disabled={!canContribute}
                placeholder="To everyone unsealing this capsule..."
                value={groupMessage}
                onChange={(e) => setGroupMessage(e.target.value)}
                className="w-full p-4 rounded-xl bento-inset text-xs sm:text-sm text-stone-200 focus:outline-none focus:border-indigo-400 disabled:opacity-80"
              />
            </div>
          )}

          {/* Media Attachments Studio */}
          <div className="bento-card p-6 sm:p-7 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-white">Attached Documents & Photos</h3>
                <p className="text-xs text-stone-400">JPG, PNG, GIF, WebP, or PDF up to 10MB.</p>
              </div>

              {canContribute && (
                <label className="px-4 py-2 rounded-xl bento-inset hover:bg-white/[0.08] text-xs font-semibold text-stone-200 cursor-pointer flex items-center gap-2 transition-colors">
                  <Upload className="w-3.5 h-3.5 text-amber-400" />
                  <span>{uploadingFile ? 'Uploading...' : 'Upload Media'}</span>
                  <input
                    type="file"
                    className="hidden"
                    accept="image/*,.pdf"
                    onChange={handleFileUpload}
                    disabled={uploadingFile}
                  />
                </label>
              )}
            </div>

            {attachments.length === 0 ? (
              <div className="py-8 text-center bento-inset rounded-xl p-4 text-xs text-stone-400">
                No attachments added to your sealed entry yet.
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                {attachments.map((att) => (
                  <div
                    key={att.id}
                    className="bento-inset p-3.5 flex items-center justify-between text-xs"
                  >
                    <div className="flex items-center gap-2.5 truncate pr-2">
                      <File className="w-4 h-4 text-amber-400 shrink-0" />
                      <div className="truncate">
                        <p className="font-semibold text-stone-200 truncate font-mono-numbers text-[11px]">{att.original_name}</p>
                        <span className="text-[10px] text-stone-400 font-mono-numbers">{(att.byte_size / 1024).toFixed(1)} KB</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-1">
                      <a
                        href={att.download_url}
                        target="_blank"
                        rel="noreferrer"
                        className="p-1.5 rounded-lg hover:bg-white/[0.08] text-stone-400 hover:text-white"
                        title="Download"
                      >
                        <Download className="w-3.5 h-3.5" />
                      </a>
                      {canContribute && (
                        <button
                          onClick={() => handleDeleteAttachment(att.id)}
                          className="p-1.5 rounded-lg hover:bg-rose-500/10 text-stone-400 hover:text-rose-400"
                          title="Remove"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Predictions Studio */}
          <div className="bento-card p-6 sm:p-7 space-y-4">
            <div>
              <h3 className="text-base font-bold text-white">Future Predictions</h3>
              <p className="text-xs text-stone-400">
                Document testable assertions about career, personal life, or the world.
              </p>
            </div>

            {canContribute && (
              <form onSubmit={handleAddPrediction} className="flex flex-col sm:flex-row gap-2.5">
                <input
                  type="text"
                  placeholder="State a bold prediction for the future..."
                  value={newPredStatement}
                  onChange={(e) => setNewPredStatement(e.target.value)}
                  className="flex-1 px-4 py-2.5 rounded-xl bento-inset text-xs text-stone-100 focus:outline-none focus:border-amber-400"
                  required
                />
                <select
                  value={newPredCategory}
                  onChange={(e) => setNewPredCategory(e.target.value)}
                  className="px-3.5 py-2.5 rounded-xl bento-inset text-xs text-stone-300 font-mono-numbers"
                >
                  <option value="career">Career</option>
                  <option value="personal">Personal</option>
                  <option value="relationship">Relationship</option>
                  <option value="world">World</option>
                  <option value="education">Education</option>
                  <option value="other">Other</option>
                </select>
                <input
                  type="date"
                  value={newPredDate}
                  onChange={(e) => setNewPredDate(e.target.value)}
                  className="px-3.5 py-2.5 rounded-xl bento-inset text-xs text-stone-300 font-mono-numbers"
                />
                <button
                  type="submit"
                  className="px-5 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-stone-950 font-bold text-xs tracking-tight transition-colors shrink-0 cursor-pointer"
                >
                  + Add
                </button>
              </form>
            )}

            <div className="space-y-2 mt-2">
              {predictions.map((p) => (
                <div
                  key={p.id}
                  className="bento-inset p-3.5 flex items-center justify-between text-xs"
                >
                  <div>
                    <span className="text-stone-200 font-medium font-serif-title italic">"{p.statement}"</span>
                    <span className="ml-2.5 text-[10px] px-2.5 py-0.5 rounded-full bg-white/[0.06] text-stone-300 font-mono-numbers uppercase">
                      {p.category}
                    </span>
                    {p.expected_by_date && (
                      <span className="ml-2 text-[10px] text-stone-400 font-mono-numbers">Target: {p.expected_by_date}</span>
                    )}
                  </div>
                  {canContribute && (
                    <button
                      onClick={() => handleDeletePrediction(p.id)}
                      className="text-stone-400 hover:text-rose-400 p-1"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Overview & Members */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="bento-card p-6 sm:p-7 space-y-4">
            <h3 className="text-base font-bold text-white">
              Participating Members ({members.length})
            </h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              {members.map((m) => (
                <div
                  key={m.id}
                  className="bento-inset p-3.5 flex items-center justify-between text-xs"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-xl bg-indigo-500/20 text-indigo-300 font-mono-numbers font-bold flex items-center justify-center">
                      {m.display_name.charAt(0).toUpperCase()}
                    </div>
                    <div>
                      <p className="font-bold text-white">{m.display_name}</p>
                      <span className="text-[10px] text-stone-400 font-mono-numbers uppercase tracking-wider">{m.role}</span>
                    </div>
                  </div>
                  <div>
                    {m.has_submitted ? (
                      <span className="bento-badge border border-emerald-500/30 text-emerald-400 bg-emerald-500/10">
                        <CheckCircle2 className="w-3 h-3" /> Sealed
                      </span>
                    ) : (
                      <span className="text-[11px] font-mono-numbers text-stone-400">Pending</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Invitations Manager */}
          {isCreator && capsule.kind === 'collective' && (
            <div className="bento-card p-6 sm:p-7 space-y-4">
              <h3 className="text-base font-bold text-white">
                Dispatch Member Invitation
              </h3>

              {inviteError && (
                <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/25 text-rose-300 text-xs">
                  {inviteError}
                </div>
              )}
              {inviteSuccess && (
                <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-emerald-300 text-xs">
                  {inviteSuccess}
                </div>
              )}

              {permissions.can_invite ? (
                <form onSubmit={handleSendInvite} className="flex gap-2.5">
                  <input
                    type="email"
                    placeholder="invitee@example.com"
                    value={inviteEmail}
                    onChange={(e) => setInviteEmail(e.target.value)}
                    className="flex-1 px-4 py-2.5 rounded-xl bento-inset text-xs text-stone-100 focus:outline-none focus:border-amber-400"
                    required
                  />
                  <button
                    type="submit"
                    disabled={sendingInvite}
                    className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-amber-500 to-amber-600 hover:from-amber-400 text-stone-950 font-bold text-xs tracking-tight transition-all shrink-0 shadow-sm cursor-pointer"
                  >
                    {sendingInvite ? 'Dispatching...' : 'Dispatch Invite'}
                  </button>
                </form>
              ) : (
                <p className="text-xs text-stone-400">
                  Invitations can only be dispatched while the capsule is open and accepting contributions.
                </p>
              )}

              {invitations?.length > 0 && (
                <div className="space-y-2 pt-3 border-t border-white/[0.06]">
                  <p className="text-xs font-mono-numbers uppercase text-stone-400">Active Invitations</p>
                  <div className="space-y-2">
                    {invitations.map((inv) => (
                      <div
                        key={inv.id}
                        className="bento-inset p-3 flex items-center justify-between text-xs font-mono-numbers"
                      >
                        <span className="text-stone-200 text-xs">{inv.invited_email}</span>
                        <span className="text-[10px] text-stone-400 uppercase">
                          {inv.status} • Exp: {new Date(inv.expires_at).toLocaleDateString()}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
