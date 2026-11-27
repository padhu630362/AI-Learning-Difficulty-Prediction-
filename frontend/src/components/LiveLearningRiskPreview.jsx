import React, { useState, useEffect } from 'react';
import { Brain, BookOpen, ChevronDown, Loader2 } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import axiosClient from '../api/axiosClient';

/**
 * LiveLearningRiskPreview
 *
 * Minimal, student-friendly, and professional preview component displaying:
 * 1. Topic Name (actual topic selected by student or associated with current prediction)
 * 2. Difficulty Level (actual topic difficulty)
 * 3. Quiz Performance (actual percentage from student assessment data)
 * 4. Difficulty Risk (actual ML prediction: Low, Medium, High)
 * 5. Recommended Action (one short, meaningful recommendation based on actual prediction)
 *
 * All hardcoded/simulated elements and excessive statistics removed.
 */
const LiveLearningRiskPreview = () => {
  const { isDark } = useTheme();
  const [topics, setTopics] = useState([]);
  const [selectedTopicId, setSelectedTopicId] = useState('');
  const [preview, setPreview] = useState(null);
  const [loadingTopics, setLoadingTopics] = useState(true);
  const [loadingPreview, setLoadingPreview] = useState(false);

  // Fetch available topics on mount
  useEffect(() => {
    let isMounted = true;
    const loadInitialTopics = async () => {
      try {
        setLoadingTopics(true);
        const res = await axiosClient.get('/predictions/live-preview');
        if (isMounted && res.data?.topics) {
          setTopics(res.data.topics);
        }
      } catch (err) {
        console.warn('Unable to load topics for preview:', err);
      } finally {
        if (isMounted) setLoadingTopics(false);
      }
    };
    loadInitialTopics();
    return () => {
      isMounted = false;
    };
  }, []);

  // Fetch real empirical preview when topic selection changes
  useEffect(() => {
    if (!selectedTopicId) {
      setPreview(null);
      return;
    }

    let isMounted = true;
    const fetchTopicPreview = async () => {
      try {
        setLoadingPreview(true);
        const res = await axiosClient.get(`/predictions/live-preview?topic_id=${selectedTopicId}`);
        if (isMounted) {
          setPreview(res.data?.preview || null);
        }
      } catch (err) {
        console.warn('Unable to load topic preview:', err);
        if (isMounted) setPreview(null);
      } finally {
        if (isMounted) setLoadingPreview(false);
      }
    };

    fetchTopicPreview();
    return () => {
      isMounted = false;
    };
  }, [selectedTopicId]);

  const getRiskBadgeClass = (risk) => {
    switch (risk) {
      case 'High':
        return 'text-rose-700 bg-rose-100/90 dark:text-rose-300 dark:bg-rose-950/80 border-rose-300 dark:border-rose-800';
      case 'Medium':
      case 'Moderate':
        return 'text-amber-800 bg-amber-100/90 dark:text-amber-300 dark:bg-amber-950/80 border-amber-300 dark:border-amber-800';
      case 'Low':
      default:
        return 'text-emerald-700 bg-emerald-100/90 dark:text-emerald-300 dark:bg-emerald-950/80 border-emerald-300 dark:border-emerald-800';
    }
  };

  return (
    <div
      id="simulator"
      className={`p-6 sm:p-7 rounded-3xl border shadow-xl transition-all duration-300 relative overflow-hidden ${
        isDark
          ? 'bg-forest-950/90 border-forest-800 shadow-forest-950/60'
          : 'bg-white border-forest-200/80 shadow-card-morning'
      }`}
    >
      {/* Card Header */}
      <div className="flex items-center justify-between pb-4 border-b border-forest-200/60 dark:border-forest-800/80">
        <div className="flex items-center space-x-2.5">
          <div className="w-8 h-8 rounded-xl bg-emerald-500/15 flex items-center justify-center text-emerald-600 dark:text-emerald-400 border border-emerald-500/30">
            <Brain className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold font-serif leading-tight text-forest-900 dark:text-forest-100">
              Live Learning Risk Preview
            </h2>
            <span className="text-[11px] text-forest-500 dark:text-forest-400">
              Empirical ML Difficulty Analytics
            </span>
          </div>
        </div>
        <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-gold-500/10 text-gold-600 dark:text-gold-300 border border-gold-500/30">
          Live Data
        </span>
      </div>

      {/* Topic Selector Dropdown */}
      <div className="mt-4">
        <label
          htmlFor="preview-topic-select"
          className="block text-[11px] font-semibold text-forest-600 dark:text-forest-400 mb-1.5"
        >
          Select Topic
        </label>
        <div className="relative">
          <select
            id="preview-topic-select"
            value={selectedTopicId}
            onChange={(e) => setSelectedTopicId(e.target.value)}
            disabled={loadingTopics}
            className="w-full appearance-none pl-3.5 pr-8 py-2.5 text-xs font-medium rounded-xl border border-forest-200 dark:border-forest-700 bg-forest-50/70 dark:bg-forest-900/60 text-forest-900 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500/40 focus:border-emerald-500 transition-all cursor-pointer disabled:opacity-50"
          >
            <option value="">-- Choose a topic --</option>
            {topics.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name} {t.subject_name ? `(${t.subject_name})` : ''}
              </option>
            ))}
          </select>
          <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-forest-400">
            {loadingTopics ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <ChevronDown className="w-3.5 h-3.5" />
            )}
          </div>
        </div>
      </div>

      {/* Main Body: Loading, Empty State, or Preview Details */}
      {loadingPreview ? (
        <div className="py-12 text-center">
          <Loader2 className="w-6 h-6 text-emerald-600 dark:text-emerald-400 animate-spin mx-auto mb-2" />
          <p className="text-xs text-forest-500 dark:text-forest-400">Fetching live learning risk...</p>
        </div>
      ) : !selectedTopicId || !preview ? (
        /* Empty State */
        <div className="mt-4 py-10 px-4 text-center rounded-2xl bg-forest-50/50 dark:bg-forest-900/30 border border-dashed border-forest-200 dark:border-forest-800">
          <BookOpen className="w-8 h-8 text-forest-400 dark:text-forest-500 mx-auto mb-2 opacity-70" />
          <p className="text-xs sm:text-sm font-medium text-forest-700 dark:text-forest-300">
            Select a topic to view its learning risk.
          </p>
        </div>
      ) : (
        /* Populated Live Learning Risk Card */
        <div className="mt-4 space-y-3.5">
          {/* Topic & Topic Difficulty */}
          <div className="p-3.5 rounded-2xl bg-forest-50/80 dark:bg-forest-900/60 border border-forest-200/70 dark:border-forest-800/70">
            <div className="flex items-center justify-between text-xs">
              <div>
                <span className="text-[11px] font-medium text-forest-500 dark:text-forest-400 block">Topic</span>
                <span className="font-bold text-forest-900 dark:text-forest-100 text-sm">
                  {preview.topic_name}
                </span>
              </div>
              <div className="text-right">
                <span className="text-[11px] font-medium text-forest-500 dark:text-forest-400 block">Difficulty</span>
                <span className="inline-block px-2.5 py-0.5 mt-0.5 rounded-md text-[11px] font-semibold bg-forest-200/80 dark:bg-forest-800 text-forest-800 dark:text-forest-200">
                  {preview.difficulty_level || 'Intermediate'}
                </span>
              </div>
            </div>
          </div>

          {/* 2-Column Grid: Quiz Performance & Difficulty Risk */}
          <div className="grid grid-cols-2 gap-3">
            <div className="p-3.5 rounded-2xl bg-forest-50/60 dark:bg-forest-900/40 border border-forest-200/60 dark:border-forest-800/60">
              <span className="text-[11px] font-medium text-forest-500 dark:text-forest-400 block mb-1">
                Quiz Performance
              </span>
              <span className="text-base font-bold text-emerald-700 dark:text-emerald-400">
                {preview.quiz_performance}
              </span>
            </div>

            <div className="p-3.5 rounded-2xl bg-forest-50/60 dark:bg-forest-900/40 border border-forest-200/60 dark:border-forest-800/60">
              <span className="text-[11px] font-medium text-forest-500 dark:text-forest-400 block mb-1">
                Difficulty Risk
              </span>
              <span
                className={`inline-block px-2.5 py-0.5 rounded-lg text-xs font-bold border ${getRiskBadgeClass(
                  preview.difficulty_risk
                )}`}
              >
                {preview.difficulty_risk}
              </span>
            </div>
          </div>

          {/* Section: Recommended Action */}
          <div className="p-3.5 rounded-2xl bg-gold-500/10 dark:bg-gold-500/5 border border-gold-500/30">
            <span className="text-xs font-bold text-gold-700 dark:text-gold-300 block mb-1">
              Recommended Action
            </span>
            <p className="text-xs text-forest-800 dark:text-forest-200 leading-relaxed font-sans">
              {preview.recommended_action}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

export default LiveLearningRiskPreview;

