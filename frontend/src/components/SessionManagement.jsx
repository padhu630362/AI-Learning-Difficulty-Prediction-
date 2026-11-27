import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import Modal from './Modal';
import {
  Shield,
  Smartphone,
  Laptop,
  Globe,
  Clock,
  LogOut,
  RefreshCw,
  CheckCircle,
  AlertTriangle,
  Info
} from 'lucide-react';

const SessionManagement = () => {
  const { fetchSessions, revokeSession, revokeOtherSessions, revokeAllSessions } = useAuth();
  const toast = useToast();

  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);

  // Confirmation Modals State
  const [sessionToRevoke, setSessionToRevoke] = useState(null);
  const [isRevokeOthersModalOpen, setIsRevokeOthersModalOpen] = useState(false);
  const [isRevokeAllModalOpen, setIsRevokeAllModalOpen] = useState(false);

  const loadSessions = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchSessions();
      setSessions(data);
    } catch (err) {
      toast.error('Failed to load active login sessions.');
    } finally {
      setLoading(false);
    }
  }, [fetchSessions, toast]);

  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  const handleRevokeSingle = async () => {
    if (!sessionToRevoke) return;
    setActionLoading(true);
    try {
      await revokeSession(sessionToRevoke.session_id);
      toast.success('Session terminated successfully.');
      setSessionToRevoke(null);
      await loadSessions();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to terminate session.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRevokeOthers = async () => {
    setActionLoading(true);
    try {
      const res = await revokeOtherSessions();
      toast.success(res.message || 'Terminated all other active sessions.');
      setIsRevokeOthersModalOpen(false);
      await loadSessions();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to terminate other sessions.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleRevokeAll = async () => {
    setActionLoading(true);
    try {
      await revokeAllSessions();
      toast.success('All sessions terminated. Redirecting to login...');
      setIsRevokeAllModalOpen(false);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to terminate all sessions.');
    } finally {
      setActionLoading(false);
    }
  };

  const getDeviceIcon = (deviceInfo = '') => {
    const lower = deviceInfo.toLowerCase();
    if (lower.includes('android') || lower.includes('iphone') || lower.includes('mobile')) {
      return <Smartphone className="w-5 h-5 text-forest-500 dark:text-forest-400" />;
    }
    return <Laptop className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />;
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return 'Just now';
    try {
      const d = new Date(dateStr);
      return d.toLocaleString([], {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return dateStr;
    }
  };

  const currentSession = sessions.find((s) => s.is_current);
  const otherSessions = sessions.filter((s) => !s.is_current);

  return (
    <div className="bg-white dark:bg-forest-900 border border-ivory-200 dark:border-forest-800 rounded-2xl p-6 shadow-sm">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-ivory-200 dark:border-forest-800">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-emerald-50 dark:bg-forest-800/80 rounded-xl text-emerald-600 dark:text-emerald-400">
            <Shield className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-forest-950 dark:text-ivory-100">
              Active Sessions & Device Security
            </h3>
            <p className="text-xs text-forest-500 dark:text-forest-400">
              Manage and revoke active login sessions across your browsers and devices.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={loadSessions}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg bg-ivory-100 dark:bg-forest-800 text-forest-700 dark:text-forest-200 hover:bg-ivory-200 transition-colors"
            title="Refresh sessions list"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>

          {otherSessions.length > 0 && (
            <button
              onClick={() => setIsRevokeOthersModalOpen(true)}
              className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg bg-amber-500/10 text-amber-600 dark:text-amber-400 hover:bg-amber-500/20 border border-amber-500/20 transition-colors"
            >
              <LogOut className="w-3.5 h-3.5" />
              Log Out Other Sessions
            </button>
          )}

          <button
            onClick={() => setIsRevokeAllModalOpen(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg bg-rose-500/10 text-rose-600 dark:text-rose-400 hover:bg-rose-500/20 border border-rose-500/20 transition-colors"
          >
            <LogOut className="w-3.5 h-3.5" />
            Log Out All
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="pt-6 space-y-6">
        {loading ? (
          <div className="py-12 flex flex-col items-center justify-center text-forest-400">
            <RefreshCw className="w-6 h-6 animate-spin mb-2" />
            <span className="text-xs">Loading active sessions...</span>
          </div>
        ) : (
          <>
            {/* Current Session */}
            {currentSession && (
              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-forest-400 mb-3">
                  Current Session
                </h4>
                <div className="p-4 rounded-xl border-2 border-emerald-500/30 bg-emerald-50/20 dark:bg-emerald-950/10 flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div className="flex items-start gap-3.5">
                    <div className="p-2 bg-emerald-100 dark:bg-emerald-900/40 rounded-lg">
                      {getDeviceIcon(currentSession.device_info)}
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-bold text-forest-900 dark:text-ivory-100">
                          {currentSession.device_info}
                        </span>
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 dark:bg-emerald-900/50 text-emerald-700 dark:text-emerald-300">
                          <CheckCircle className="w-3 h-3" />
                          This Browser Tab
                        </span>
                      </div>
                      <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-forest-500 dark:text-forest-400">
                        <span className="flex items-center gap-1">
                          <Globe className="w-3 h-3" />
                          IP: {currentSession.ip_address}
                        </span>
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          Signed in: {formatDate(currentSession.login_time)}
                        </span>
                        <span>
                          Last active: {formatDate(currentSession.last_activity)}
                        </span>
                      </div>
                    </div>
                  </div>

                  <span className="text-xs text-emerald-600 dark:text-emerald-400 font-medium px-3 py-1 bg-emerald-50 dark:bg-emerald-900/20 rounded-lg self-start md:self-auto">
                    Active & Authenticated
                  </span>
                </div>
              </div>
            )}

            {/* Other Active Sessions */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-forest-400 mb-3">
                Other Active Sessions ({otherSessions.length})
              </h4>

              {otherSessions.length === 0 ? (
                <div className="p-6 rounded-xl border border-dashed border-ivory-300 dark:border-forest-800 text-center">
                  <Info className="w-5 h-5 mx-auto text-forest-400 mb-1.5" />
                  <p className="text-xs font-medium text-forest-600 dark:text-forest-300">
                    No other active login sessions detected.
                  </p>
                  <p className="text-[11px] text-forest-400 mt-0.5">
                    Your account is currently only active in this browser session.
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  {otherSessions.map((sess) => (
                    <div
                      key={sess.session_id}
                      className="p-4 rounded-xl border border-ivory-200 dark:border-forest-800 bg-ivory-50/50 dark:bg-forest-950/30 flex flex-col md:flex-row md:items-center justify-between gap-4 hover:border-gold-500/30 transition-all"
                    >
                      <div className="flex items-start gap-3.5">
                        <div className="p-2 bg-ivory-200 dark:bg-forest-800 rounded-lg">
                          {getDeviceIcon(sess.device_info)}
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-semibold text-forest-900 dark:text-ivory-100">
                              {sess.device_info}
                            </span>
                            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-ivory-200 dark:bg-forest-800 text-forest-600 dark:text-forest-300">
                              Active
                            </span>
                          </div>
                          <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-forest-500 dark:text-forest-400">
                            <span className="flex items-center gap-1">
                              <Globe className="w-3 h-3" />
                              IP: {sess.ip_address}
                            </span>
                            <span className="flex items-center gap-1">
                              <Clock className="w-3 h-3" />
                              Signed in: {formatDate(sess.login_time)}
                            </span>
                            <span>
                              Last active: {formatDate(sess.last_activity)}
                            </span>
                          </div>
                        </div>
                      </div>

                      <button
                        onClick={() => setSessionToRevoke(sess)}
                        className="self-start md:self-auto px-3 py-1.5 text-xs font-semibold text-rose-600 dark:text-rose-400 bg-rose-50 dark:bg-rose-950/30 hover:bg-rose-100 dark:hover:bg-rose-900/50 rounded-lg border border-rose-200 dark:border-rose-900/50 transition-colors"
                      >
                        Terminate Session
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </div>

      {/* Confirmation Modal: Terminate Single Session */}
      <Modal
        isOpen={!!sessionToRevoke}
        onClose={() => setSessionToRevoke(null)}
        title="Terminate Session"
      >
        <div className="space-y-4">
          <div className="flex items-center gap-3 p-3 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900/50 rounded-xl text-amber-800 dark:text-amber-300 text-xs">
            <AlertTriangle className="w-5 h-5 flex-shrink-0" />
            <p>
              Are you sure you want to log out this session on{' '}
              <strong>{sessionToRevoke?.device_info}</strong> (IP: {sessionToRevoke?.ip_address})?
              Any unsaved activity on that device will end immediately.
            </p>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              onClick={() => setSessionToRevoke(null)}
              className="px-4 py-2 text-xs font-semibold rounded-lg bg-ivory-100 dark:bg-forest-800 text-forest-700 dark:text-forest-200"
            >
              Cancel
            </button>
            <button
              onClick={handleRevokeSingle}
              disabled={actionLoading}
              className="px-4 py-2 text-xs font-semibold rounded-lg bg-rose-600 text-white hover:bg-rose-700"
            >
              {actionLoading ? 'Terminating...' : 'Terminate Session'}
            </button>
          </div>
        </div>
      </Modal>

      {/* Confirmation Modal: Revoke Other Sessions */}
      <Modal
        isOpen={isRevokeOthersModalOpen}
        onClose={() => setIsRevokeOthersModalOpen(false)}
        title="Log Out Other Sessions"
      >
        <div className="space-y-4">
          <div className="flex items-center gap-3 p-3 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900/50 rounded-xl text-amber-800 dark:text-amber-300 text-xs">
            <AlertTriangle className="w-5 h-5 flex-shrink-0" />
            <p>
              This will log out all other active sessions across any other browsers, tabs, or devices.
              Your current session will remain active.
            </p>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              onClick={() => setIsRevokeOthersModalOpen(false)}
              className="px-4 py-2 text-xs font-semibold rounded-lg bg-ivory-100 dark:bg-forest-800 text-forest-700 dark:text-forest-200"
            >
              Cancel
            </button>
            <button
              onClick={handleRevokeOthers}
              disabled={actionLoading}
              className="px-4 py-2 text-xs font-semibold rounded-lg bg-amber-600 text-white hover:bg-amber-700"
            >
              {actionLoading ? 'Logging out others...' : 'Log Out Others'}
            </button>
          </div>
        </div>
      </Modal>

      {/* Confirmation Modal: Revoke All Sessions */}
      <Modal
        isOpen={isRevokeAllModalOpen}
        onClose={() => setIsRevokeAllModalOpen(false)}
        title="Log Out All Sessions"
      >
        <div className="space-y-4">
          <div className="flex items-center gap-3 p-3 bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900/50 rounded-xl text-rose-800 dark:text-rose-300 text-xs">
            <AlertTriangle className="w-5 h-5 flex-shrink-0" />
            <p>
              This will terminate <strong>all active sessions</strong>, including this browser tab.
              You will need to sign in again.
            </p>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              onClick={() => setIsRevokeAllModalOpen(false)}
              className="px-4 py-2 text-xs font-semibold rounded-lg bg-ivory-100 dark:bg-forest-800 text-forest-700 dark:text-forest-200"
            >
              Cancel
            </button>
            <button
              onClick={handleRevokeAll}
              disabled={actionLoading}
              className="px-4 py-2 text-xs font-semibold rounded-lg bg-rose-600 text-white hover:bg-rose-700"
            >
              {actionLoading ? 'Logging out all...' : 'Log Out Everywhere'}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
};

export default SessionManagement;

