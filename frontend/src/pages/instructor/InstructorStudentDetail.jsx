import React, { useState, useEffect, useMemo } from 'react';
import { useParams, Link } from 'react-router-dom';
import axiosClient from '../../api/axiosClient';
import { useToast } from '../../context/ToastContext';
import { User, Sparkles, Clock, CheckCircle2, ChevronLeft, Layers, AlertCircle, ChevronDown, ChevronUp, History } from 'lucide-react';
import { formatDate } from '../../utils/formatters';

const InstructorStudentDetail = () => {
  const toast = useToast();
  const { studentId } = useParams();
  const [student, setStudent] = useState(null);
  const [results, setResults] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [loading, setLoading] = useState(true);

  // Prediction trigger on topic
  const [selectedTopicId, setSelectedTopicId] = useState('');
  const [predicting, setPredicting] = useState(false);
  const [expandedTopics, setExpandedTopics] = useState({});

  const toggleTopicHistory = (topicKey) => {
    setExpandedTopics((prev) => ({
      ...prev,
      [topicKey]: !prev[topicKey],
    }));
  };

  // Group predictions by topic chronologically (TASK 9)
  const groupedPredictions = useMemo(() => {
    const groups = {};
    (predictions || []).forEach((p) => {
      const key = p.topic_id || p.topic_name || 'general';
      if (!groups[key]) {
        groups[key] = {
          topic_id: p.topic_id,
          topic_name: p.topic_name,
          subject_name: p.subject_name,
          records: [],
        };
      }
      groups[key].records.push(p);
    });
    // Sort each group newest first
    Object.values(groups).forEach((g) => {
      g.records.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
    });
    return Object.values(groups);
  }, [predictions]);

  useEffect(() => {
    fetchStudentProfile();
  }, [studentId]);

  const fetchStudentProfile = async () => {
    setLoading(true);
    try {
      const [studRes, resRes, predRes, recRes, subsRes] = await Promise.all([
        axiosClient.get('/users/students'),
        axiosClient.get(`/assessments/student/${studentId}`),
        axiosClient.get(`/predictions/student/${studentId}`),
        axiosClient.get(`/recommendations/student/${studentId}`),
        axiosClient.get(`/subjects?student_id=${studentId}&include_topics=true`),
      ]);

      let found = (studRes.data.students || []).find((s) => s.id === parseInt(studentId));
      if (!found) {
        try {
          const userRes = await axiosClient.get(`/users/${studentId}`);
          found = userRes.data.user;
        } catch {}
      }
      setStudent(found);
      setResults(resRes.data.results || []);
      setPredictions(predRes.data.predictions || []);
      setRecommendations(recRes.data.recommendations || []);
      setSubjects(subsRes.data.subjects || []);
    } catch (err) {
      console.error('Failed to load student details:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleRunPredict = async () => {
    if (!selectedTopicId) return;
    setPredicting(true);
    try {
      await axiosClient.post('/predictions/predict', {
        student_id: parseInt(studentId),
        topic_id: parseInt(selectedTopicId),
      });
      toast.success('Prediction generated successfully!');
      fetchStudentProfile();
    } catch (err) {
      if (err.response?.status === 422) {
        toast.warning(err.response?.data?.error || 'Student has insufficient assessment data in this topic.');
      } else {
        toast.error(err.response?.data?.error || 'Failed to generate prediction');
      }
    } finally {
      setPredicting(false);
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-slate-500">Loading student records...</div>;
  }

  if (!student) {
    return <div className="p-8 text-center text-slate-500">Student not found.</div>;
  }

  const avgScore = results.length > 0
    ? Math.round(results.reduce((a, b) => a + b.percentage, 0) / results.length)
    : 0;

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-6">
      <Link to="/instructor/dashboard" className="text-xs font-semibold text-forest-700 dark:text-gold-400 hover:text-emerald-700 flex items-center">
        <ChevronLeft className="w-4 h-4 mr-0.5" /> Back to Dashboard
      </Link>

      {/* Profile banner */}
      <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 sm:p-6 shadow-xs flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div className="flex items-center space-x-3 sm:space-x-4">
          <div className="h-12 w-12 sm:h-14 sm:w-14 rounded-2xl bg-emerald-50 dark:bg-forest-900 border border-emerald-200 dark:border-forest-800 flex items-center justify-center text-emerald-700 dark:text-gold-400 font-bold text-lg sm:text-xl shrink-0">
            {student.full_name.charAt(0)}
          </div>
          <div>
            <h1 className="text-lg sm:text-xl font-bold font-serif text-forest-950 dark:text-forest-100">{student.full_name}</h1>
            <p className="text-xs text-forest-500 dark:text-forest-400 font-mono">@{student.username} • {student.email}</p>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-2 sm:gap-6 text-xs text-forest-600 dark:text-forest-300 border-t md:border-t-0 pt-3 md:pt-0 w-full md:w-auto text-center sm:text-left">
          <div>
            <p className="text-forest-400 uppercase font-semibold text-[10px] sm:text-xs">Average Grade</p>
            <p className="text-base sm:text-lg font-bold font-serif text-forest-950 dark:text-forest-100">{avgScore}%</p>
          </div>
          <div>
            <p className="text-forest-400 uppercase font-semibold text-[10px] sm:text-xs">Submissions</p>
            <p className="text-base sm:text-lg font-bold font-serif text-forest-950 dark:text-forest-100">{results.length}</p>
          </div>
          <div>
            <p className="text-forest-400 uppercase font-semibold text-[10px] sm:text-xs">Predictions</p>
            <p className="text-base sm:text-lg font-bold font-serif text-forest-950 dark:text-forest-100">{predictions.length}</p>
          </div>
        </div>
      </div>

      {/* Manual Predict Trigger */}
      <div className="bg-emerald-50/60 dark:bg-forest-900/40 rounded-2xl border border-emerald-200 dark:border-forest-800 p-4 sm:p-5 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
        <div className="flex items-center space-x-2.5">
          <Sparkles className="w-5 h-5 text-emerald-600 dark:text-gold-400 shrink-0" />
          <div>
            <h3 className="text-sm font-bold text-forest-950 dark:text-forest-100">Run Targeted AI Difficulty Evaluation</h3>
            <p className="text-xs text-forest-600 dark:text-forest-400">Evaluate student's projected difficulty for a specific topic</p>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2 w-full sm:w-auto">
          <select
            value={selectedTopicId}
            onChange={(e) => setSelectedTopicId(e.target.value)}
            className="px-3 py-2 rounded-xl border border-forest-200 dark:border-forest-800 text-xs bg-white dark:bg-forest-950 text-forest-900 dark:text-forest-100 focus:outline-none w-full sm:w-64"
          >
            <option value="">Select Curriculum Topic...</option>
            {subjects.map((sub) => (
              <optgroup key={sub.id} label={sub.name}>
                {sub.topics?.map((t) => (
                  <option key={t.id} value={t.id}>{t.name}</option>
                ))}
              </optgroup>
            ))}
          </select>
          <button
            onClick={handleRunPredict}
            disabled={!selectedTopicId || predicting}
            className="px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white text-xs font-semibold rounded-xl shadow-xs transition-colors disabled:opacity-50 whitespace-nowrap cursor-pointer"
          >
            {predicting ? 'Evaluating...' : 'Evaluate'}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Assessment Marks */}
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 sm:p-6 shadow-xs min-w-0">
          <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100 mb-4">Academic Results Log</h3>
          {results.length === 0 ? (
            <p className="text-xs text-forest-400 italic">No assessment submissions logged.</p>
          ) : (
            <div className="space-y-3">
              {results.map((r) => (
                <div key={r.id} className="p-3.5 rounded-xl border border-slate-100 bg-slate-50/50 flex justify-between items-center text-xs">
                  <div>
                    <p className="font-bold text-slate-900">{r.assessment_title}</p>
                    <p className="text-slate-500 mt-0.5">{r.subject_name} • {r.topic_name}</p>
                  </div>
                  <div className="text-right">
                    <span className={`font-bold ${r.percentage >= 70 ? 'text-emerald-600' : r.percentage >= 50 ? 'text-amber-600' : 'text-rose-600'}`}>
                      {r.percentage}% ({r.marks_obtained}/{r.max_marks})
                    </span>
                    <p className="text-[10px] text-slate-400">{r.study_time_minutes} min study</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Prediction Records */}
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 sm:p-6 shadow-xs min-w-0">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">Learning Difficulty Predictions</h3>
            <span className="text-xs text-forest-500 dark:text-forest-400 font-medium">
              {groupedPredictions.length} Topic{groupedPredictions.length === 1 ? '' : 's'} Evaluated
            </span>
          </div>
          {groupedPredictions.length === 0 ? (
            <p className="text-xs text-slate-400 italic">No difficulty predictions generated yet.</p>
          ) : (
            <div className="space-y-4">
              {groupedPredictions.map((group) => {
                const latest = group.records[0];
                const history = group.records.slice(1);
                const isExpanded = !!expandedTopics[group.topic_id];

                return (
                  <div key={group.topic_id || group.topic_name} className="p-4 rounded-xl border border-slate-200/80 bg-slate-50/60 space-y-3">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                      <div>
                        <div className="flex items-center space-x-2">
                          <p className="font-bold text-slate-900 text-sm">{latest.topic_name}</p>
                          <span className="text-[10px] text-slate-400 font-normal">
                            Latest: {formatDate(latest.created_at)}
                          </span>
                        </div>
                        <p className="text-slate-500 text-[11px] mt-0.5">{latest.subject_name}</p>
                      </div>

                      <div className="flex items-center space-x-3 self-start sm:self-auto">
                        <div className="text-left sm:text-right">
                          <span
                            className={`px-2.5 py-0.5 rounded-full font-semibold text-[10px] inline-block ${
                              latest.predicted_difficulty === 'High'
                                ? 'bg-rose-100 text-rose-700 border border-rose-200'
                                : latest.predicted_difficulty === 'Moderate'
                                ? 'bg-amber-100 text-amber-700 border border-amber-200'
                                : 'bg-emerald-100 text-emerald-700 border border-emerald-200'
                            }`}
                          >
                            {latest.predicted_difficulty} Difficulty
                          </span>
                          <p className="text-[10px] text-slate-400 mt-0.5">
                            Confidence: {Math.round((latest.probability_low || latest.probability_moderate || latest.probability_high || 1.0) * 100)}%
                          </p>
                        </div>
                      </div>
                    </div>

                    {/* Historical predictions toggle (TASK 9) */}
                    {history.length > 0 && (
                      <div className="pt-2 border-t border-slate-200/60">
                        <button
                          onClick={() => toggleTopicHistory(group.topic_id)}
                          className="flex items-center space-x-1.5 text-xs text-forest-700 dark:text-gold-400 hover:text-emerald-700 font-semibold cursor-pointer"
                        >
                          <History className="w-3.5 h-3.5" />
                          <span>{isExpanded ? 'Hide' : 'View'} prior evaluations ({history.length})</span>
                          {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                        </button>

                        {isExpanded && (
                          <div className="mt-2.5 space-y-1.5 pl-2 border-l-2 border-emerald-300 dark:border-forest-700">
                            {history.map((h, hIdx) => (
                              <div key={h.id || hIdx} className="flex items-center justify-between text-[11px] py-1 text-slate-600 bg-white/70 px-2.5 rounded-lg border border-slate-100">
                                <span>{formatDate(h.created_at, true)}</span>
                                <div className="flex items-center space-x-2">
                                  <span className={`px-2 py-0.5 rounded text-[10px] font-medium ${
                                    h.predicted_difficulty === 'High' ? 'text-rose-700 bg-rose-50' :
                                    h.predicted_difficulty === 'Moderate' ? 'text-amber-700 bg-amber-50' :
                                    'text-emerald-700 bg-emerald-50'
                                  }`}>
                                    {h.predicted_difficulty}
                                  </span>
                                  <span className="text-slate-400 font-mono">
                                    {(h.difficulty_score !== undefined) ? `${Math.round(h.difficulty_score * 100)}%` : ''}
                                  </span>
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default InstructorStudentDetail;

