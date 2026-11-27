import React, { useState, useEffect } from 'react';
import axiosClient from '../../api/axiosClient';
import TiltCard from '../../components/TiltCard';
import MagneticButton from '../../components/MagneticButton';
import { useToast } from '../../context/ToastContext';
import { Lightbulb, CheckCircle2, Clock, ExternalLink, Filter, Sparkles } from 'lucide-react';

const StudentRecommendations = () => {
  const toast = useToast();
  const [recommendations, setRecommendations] = useState([]);
  const [activeFilter, setActiveFilter] = useState('pending'); // 'all', 'pending', 'completed'
  const [loading, setLoading] = useState(true);
  const [updatingId, setUpdatingId] = useState(null);

  useEffect(() => {
    fetchRecommendations();
  }, [activeFilter]);

  const fetchRecommendations = async () => {
    setLoading(true);
    try {
      let endpoint = '/recommendations/my-recommendations';
      if (activeFilter === 'pending') endpoint += '?status=pending';
      else if (activeFilter === 'completed') endpoint += '?status=completed';

      const res = await axiosClient.get(endpoint);
      setRecommendations(res.data.recommendations || []);
    } catch (err) {
      console.error('Failed to fetch recommendations:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleMarkComplete = async (recId) => {
    setUpdatingId(recId);
    try {
      await axiosClient.put(`/recommendations/${recId}/complete`);
      toast.success('Study action completed! Great work.');
      if (activeFilter === 'pending') {
        setRecommendations((prev) => prev.filter((r) => r.id !== recId));
      } else {
        fetchRecommendations();
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to update recommendation.');
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold font-serif text-forest-950 dark:text-forest-100 tracking-tight">
            Personalized Study Guidance
          </h1>
          <p className="text-xs sm:text-sm text-forest-600 dark:text-forest-400 mt-1 max-w-2xl">
            Machine-learning generated actions targeted at resolving specific learning bottlenecks.
          </p>
        </div>

        {/* Filter buttons */}
        <div className="flex flex-wrap gap-1 bg-ivory-100 dark:bg-forest-900 p-1 rounded-xl border border-forest-200 dark:border-forest-800">
          <button
            onClick={() => setActiveFilter('pending')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
              activeFilter === 'pending'
                ? 'bg-emerald-700 dark:bg-gold-500 text-white dark:text-forest-950 shadow-xs'
                : 'text-forest-600 dark:text-forest-400 hover:text-forest-900 dark:hover:text-forest-200'
            }`}
          >
            Pending Tasks
          </button>
          <button
            onClick={() => setActiveFilter('completed')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
              activeFilter === 'completed'
                ? 'bg-emerald-700 dark:bg-gold-500 text-white dark:text-forest-950 shadow-xs'
                : 'text-forest-600 dark:text-forest-400 hover:text-forest-900 dark:hover:text-forest-200'
            }`}
          >
            Completed
          </button>
          <button
            onClick={() => setActiveFilter('all')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
              activeFilter === 'all'
                ? 'bg-emerald-700 dark:bg-gold-500 text-white dark:text-forest-950 shadow-xs'
                : 'text-forest-600 dark:text-forest-400 hover:text-forest-900 dark:hover:text-forest-200'
            }`}
          >
            All Guidance
          </button>
        </div>
      </div>

      {recommendations.length === 0 ? (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200 dark:border-forest-800 p-8 sm:p-12 text-center shadow-xs">
          <CheckCircle2 className="w-10 h-10 text-emerald-500 mx-auto mb-3" />
          <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">No recommendations found</h3>
          <p className="text-xs text-forest-500 dark:text-forest-400 mt-1 max-w-sm mx-auto">
            {activeFilter === 'pending'
              ? 'Great job! You have cleared all pending study suggestions.'
              : 'No recommendation history available.'}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {recommendations.map((rec) => (
            <TiltCard key={rec.id} maxTilt={4} className="h-full">
              <div
                className={`rounded-2xl border p-5 transition-all flex flex-col justify-between h-full ${
                  rec.is_completed
                    ? 'bg-ivory-50/60 dark:bg-forest-900/30 border-forest-200/70 dark:border-forest-800/70 opacity-75'
                    : 'bg-white dark:bg-forest-950 border-forest-200/80 dark:border-forest-800/80 shadow-xs hover:border-emerald-500/50'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-[11px] font-bold tracking-wider uppercase text-emerald-700 dark:text-gold-400 bg-forest-100/70 dark:bg-forest-900 px-2 py-0.5 rounded-md border border-forest-200/60 dark:border-forest-800">
                      {rec.subject_name || 'General'} • {rec.topic_name || 'Topic'}
                    </span>
                    <span
                      className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full border ${
                        rec.priority === 'high'
                          ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300 border-rose-200 dark:border-rose-800'
                          : rec.priority === 'medium'
                          ? 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300 border-amber-200 dark:border-amber-800'
                          : 'bg-forest-100 text-forest-600 dark:bg-forest-900 dark:text-forest-400 border-forest-200 dark:border-forest-800'
                      }`}
                    >
                      {rec.priority} Priority
                    </span>
                  </div>

                  <h3 className="text-base font-bold text-forest-950 dark:text-forest-100 mt-1">{rec.suggested_action}</h3>
                  <p className="text-xs text-forest-600 dark:text-forest-400 mt-1.5 leading-relaxed">{rec.reason}</p>
                </div>

                <div className="mt-5 pt-3 border-t border-forest-100 dark:border-forest-800/80 flex flex-wrap items-center justify-between gap-2 text-xs">
                  {rec.resource_url ? (
                    <a
                      href={rec.resource_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-emerald-700 dark:text-gold-400 font-semibold hover:underline flex items-center space-x-1"
                    >
                      <span>Official Resource</span>
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  ) : (
                    <span className="text-forest-400 text-xs">Curriculum standard material</span>
                  )}

                  {!rec.is_completed ? (
                    <MagneticButton
                      as="button"
                      pullDistance={3}
                      onClick={() => handleMarkComplete(rec.id)}
                      disabled={updatingId === rec.id}
                      className="px-3 py-1.5 bg-emerald-50 dark:bg-emerald-950/60 hover:bg-emerald-100 text-emerald-700 dark:text-emerald-300 font-semibold rounded-lg border border-emerald-200 dark:border-emerald-800 flex items-center space-x-1.5 transition-colors disabled:opacity-50 cursor-pointer"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span>{updatingId === rec.id ? 'Saving...' : 'Mark as Done'}</span>
                    </MagneticButton>
                  ) : (
                    <span className="text-emerald-600 dark:text-emerald-400 font-semibold flex items-center space-x-1">
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span>Completed</span>
                    </span>
                  )}
                </div>
              </div>
            </TiltCard>
          ))}
        </div>
      )}
    </div>
  );
};

export default StudentRecommendations;

