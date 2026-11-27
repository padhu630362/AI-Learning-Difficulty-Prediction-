import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import axiosClient from '../../api/axiosClient';
import StatCard from '../../components/StatCard';
import TiltCard from '../../components/TiltCard';
import MagneticButton from '../../components/MagneticButton';
import DraggableDashboardGrid from '../../components/DraggableDashboardGrid';
import ExpandableCard from '../../components/ExpandableCard';
import { CardSkeleton } from '../../components/LoadingSkeleton';
import UploadMaterialModal from '../../components/UploadMaterialModal';
import {
  GraduationCap,
  BookOpen,
  AlertTriangle,
  Lightbulb,
  ArrowRight,
  CheckCircle2,
  Clock,
  Sparkles,
  ChevronRight,
  ChevronDown,
  Plus,
  UploadCloud,
  ClipboardList,
  Target,
  Award,
  HelpCircle,
  BrainCircuit
} from 'lucide-react';

const StudentDashboard = () => {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [subjects, setSubjects] = useState([]);
  const [results, setResults] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [availableAssessments, setAvailableAssessments] = useState([]);
  const [practiceQuizzes, setPracticeQuizzes] = useState([]);
  const [completingId, setCompletingId] = useState(null);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [expandedSubjectIds, setExpandedSubjectIds] = useState([]);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    setLoading(true);
    try {
      const [subsRes, resRes, predsRes, recsRes, availRes, practiceRes] = await Promise.all([
        axiosClient.get('/subjects?include_topics=true'),
        axiosClient.get('/assessments/my-results'),
        axiosClient.get('/predictions/my-predictions'),
        axiosClient.get('/recommendations/my-recommendations?status=pending'),
        axiosClient.get('/assessments/student-available').catch(() => ({ data: { assessments: [] } })),
        axiosClient.get('/assessments/practice-quiz/history').catch(() => ({ data: { attempts: [] } }))
      ]);

      setSubjects(subsRes.data.subjects || []);
      setResults(resRes.data.results || []);
      setPredictions(predsRes.data.predictions || []);
      setRecommendations(recsRes.data.recommendations || []);
      setAvailableAssessments(availRes.data.assessments || []);
      setPracticeQuizzes(practiceRes.data.attempts || []);
    } catch (err) {
      console.error('Failed to load dashboard data:', err);
    } finally {
      setLoading(false);
    }
  };

  const toggleSubjectExpand = (subId) => {
    setExpandedSubjectIds((prev) =>
      prev.includes(subId) ? prev.filter((id) => id !== subId) : [...prev, subId]
    );
  };

  const handleMarkCompleted = async (recId) => {
    setCompletingId(recId);
    try {
      await axiosClient.put(`/recommendations/${recId}/complete`);
      setRecommendations((prev) => prev.filter((r) => r.id !== recId));
    } catch (err) {
      console.error('Failed to mark recommendation completed:', err);
    } finally {
      setCompletingId(null);
    }
  };

  // Calculations
  const formalAvgScore = results.length > 0
    ? Math.round(results.reduce((acc, r) => acc + r.percentage, 0) / results.length)
    : null;

  const practiceAvgScore = practiceQuizzes.length > 0
    ? Math.round(practiceQuizzes.reduce((acc, p) => acc + p.percentage, 0) / practiceQuizzes.length)
    : null;

  const displayScore = formalAvgScore !== null ? `${formalAvgScore}%` : practiceAvgScore !== null ? `${practiceAvgScore}%` : '0%';
  const displayScoreSubtitle = formalAvgScore !== null
    ? `Formal average across ${results.length} evaluations`
    : practiceAvgScore !== null
    ? `Practice average across ${practiceQuizzes.length} AI quizzes`
    : 'No assessment scores recorded yet';

  const highDifficultyCount = predictions.filter((p) => p.predicted_difficulty === 'High').length;
  const completedAssignedCount = availableAssessments.filter((a) => a.status === 'completed').length;

  const getDifficultyBadge = (difficulty) => {
    switch (difficulty) {
      case 'High':
        return 'bg-rose-100 text-rose-700 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-900';
      case 'Moderate':
        return 'bg-amber-100 text-amber-700 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-900';
      case 'Low':
      default:
        return 'bg-emerald-100 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-900';
    }
  };

  if (loading) {
    return (
      <div className="p-6 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <CardSkeleton /><CardSkeleton /><CardSkeleton /><CardSkeleton />
        </div>
      </div>
    );
  }

  const studentWidgets = [
    {
      id: 'assigned_assessments',
      title: 'Assigned Quizzes & Course Assessments',
      sectionLabel: 'Coursework & Evaluations',
      colSpan: 'lg:col-span-2',
      component: (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center space-x-2">
              <ClipboardList className="w-5 h-5 text-emerald-600 dark:text-gold-400" />
              <div>
                <h2 className="text-base sm:text-lg font-bold text-forest-950 dark:text-forest-100 font-serif">
                  Assigned Quizzes & Course Assessments
                </h2>
                <p className="text-xs text-forest-500 dark:text-forest-400">
                  Formal assessments assigned by instructors for your enrolled curriculum
                </p>
              </div>
            </div>
            <Link to="/student/progress" className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline flex items-center shrink-0">
              View All <ChevronRight className="w-3.5 h-3.5 ml-0.5" />
            </Link>
          </div>

          {availableAssessments.length === 0 ? (
            <div className="p-6 text-center bg-forest-50/40 dark:bg-forest-900/20 rounded-xl border border-dashed border-forest-200 dark:border-forest-800">
              <ClipboardList className="w-8 h-8 text-forest-400 mx-auto mb-2" />
              <p className="text-sm font-semibold text-forest-800 dark:text-forest-200">
                No pending assessments currently scheduled
              </p>
              <p className="text-xs text-forest-500 dark:text-forest-400 mt-1 max-w-md mx-auto">
                When course faculty schedule quizzes or assignments for your subjects, they will appear here. You can also self-test using Practice Quizzes below anytime!
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              {availableAssessments.slice(0, 4).map((a) => {
                const isDone = a.status === 'completed';
                return (
                  <TiltCard key={a.id} maxTilt={5} className="h-full">
                    <div className="p-3.5 rounded-xl border border-forest-200/80 dark:border-forest-800 bg-ivory-50/50 dark:bg-forest-900/30 flex flex-col justify-between space-y-2 hover:border-emerald-500/50 transition-colors h-full">
                      <div>
                        <div className="flex items-center justify-between text-[11px] mb-1">
                          <span className="font-bold text-emerald-700 dark:text-gold-400 uppercase">
                            {a.subject_name}
                          </span>
                          <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                            isDone
                              ? 'bg-emerald-100 text-emerald-700 border-emerald-300 dark:bg-emerald-950 dark:text-emerald-300'
                              : 'bg-amber-100 text-amber-800 border-amber-300 dark:bg-amber-950 dark:text-amber-300'
                          }`}>
                            {isDone ? 'Completed' : 'Pending'}
                          </span>
                        </div>
                        <h4 className="text-sm font-bold text-forest-950 dark:text-forest-100">
                          {a.title}
                        </h4>
                        <p className="text-xs text-forest-500 dark:text-forest-400 mt-0.5">
                          Topic: {a.topic_name} &bull; Max Marks: {a.max_marks}
                        </p>
                      </div>

                      <div className="pt-2 border-t border-forest-100 dark:border-forest-800 flex items-center justify-between">
                        {a.my_submission ? (
                          <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400">
                            Score: {a.my_submission.marks_obtained}/{a.max_marks} ({a.my_submission.percentage}%)
                          </span>
                        ) : (
                          <span className="text-[11px] text-forest-500">Not attempted yet</span>
                        )}

                        <Link
                          to="/student/progress"
                          className="px-2.5 py-1 bg-emerald-700 hover:bg-emerald-600 text-white rounded-lg text-xs font-bold transition-all shadow-xs flex items-center space-x-1"
                        >
                          <span>{isDone ? 'Review' : 'Start'}</span>
                          <ArrowRight className="w-3 h-3" />
                        </Link>
                      </div>
                    </div>
                  </TiltCard>
                );
              })}
            </div>
          )}
        </div>
      )
    },
    {
      id: 'study_recommendations',
      title: 'Study Recommendations',
      sectionLabel: 'Personalized Guidance',
      colSpan: 'lg:col-span-1',
      component: (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs h-full flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center space-x-2">
                <Lightbulb className="w-5 h-5 text-gold-500" />
                <h2 className="text-base font-bold text-forest-950 dark:text-forest-100 font-serif">Study Recommendations</h2>
              </div>
              <Link to="/student/recommendations" className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline">
                View All
              </Link>
            </div>

            {recommendations.length === 0 ? (
              <div className="p-4 rounded-xl bg-forest-50 dark:bg-forest-900/50 border border-forest-200 dark:border-forest-800 text-center">
                <CheckCircle2 className="w-6 h-6 text-emerald-600 dark:text-emerald-400 mx-auto mb-1" />
                <p className="text-xs font-semibold text-forest-900 dark:text-forest-100">You are all caught up!</p>
                <p className="text-[11px] text-forest-600 dark:text-forest-400 mt-0.5">No pending recommendations at this time.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {recommendations.slice(0, 4).map((rec) => (
                  <TiltCard key={rec.id} maxTilt={4}>
                    <div
                      className="p-3.5 rounded-xl border border-forest-200/70 dark:border-forest-800/80 bg-ivory-50/50 dark:bg-forest-900/40 hover:bg-forest-50/50 dark:hover:bg-forest-900/70 transition-colors flex flex-col justify-between"
                    >
                      <div>
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-white dark:bg-forest-800 border border-forest-200 dark:border-forest-700 text-forest-700 dark:text-forest-300">
                            {rec.topic_name || rec.subject_name}
                          </span>
                          <span className={`text-[10px] font-bold uppercase px-1.5 py-0.5 rounded ${
                            rec.priority === 'high' ? 'bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300' : 'bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300'
                          }`}>
                            {rec.priority}
                          </span>
                        </div>
                        <p className="text-xs font-semibold text-forest-900 dark:text-forest-100 mt-1">{rec.suggested_action}</p>
                        <p className="text-[11px] text-forest-600 dark:text-forest-400 mt-1">{rec.reason}</p>
                      </div>

                      <div className="mt-3 pt-2 border-t border-forest-100 dark:border-forest-800/60 flex items-center justify-between">
                        {rec.resource_url ? (
                          <a
                            href={rec.resource_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-[11px] font-medium text-emerald-700 dark:text-gold-400 hover:underline"
                          >
                            View Resource ↗
                          </a>
                        ) : <span />}

                        <button
                          onClick={() => handleMarkCompleted(rec.id)}
                          disabled={completingId === rec.id}
                          className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:text-emerald-800 dark:hover:text-gold-300 flex items-center space-x-1 cursor-pointer"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>{completingId === rec.id ? 'Marking...' : 'Done'}</span>
                        </button>
                      </div>
                    </div>
                  </TiltCard>
                ))}
              </div>
            )}
          </div>
        </div>
      )
    },
    {
      id: 'practice_quizzes',
      title: 'Practice Quizzes',
      sectionLabel: 'Self-Directed Formative Practice',
      colSpan: 'lg:col-span-2',
      component: (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center space-x-2">
              <Sparkles className="w-5 h-5 text-gold-500" />
              <div>
                <h2 className="text-base sm:text-lg font-bold text-forest-950 dark:text-forest-100 font-serif">
                  Practice Quizzes
                </h2>
                <p className="text-xs text-forest-500 dark:text-forest-400">
                  Formative self-assessments generated dynamically to sharpen your understanding
                </p>
              </div>
            </div>
            <Link
              to="/student/subjects"
              className="px-3 py-1.5 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-bold transition-all shadow-xs flex items-center space-x-1 shrink-0"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>New AI Quiz</span>
            </Link>
          </div>

          {practiceQuizzes.length === 0 ? (
            <div className="p-6 text-center bg-forest-50/40 dark:bg-forest-900/20 rounded-xl border border-dashed border-forest-200 dark:border-forest-800">
              <BrainCircuit className="w-8 h-8 text-gold-500 mx-auto mb-2" />
              <p className="text-sm font-semibold text-forest-800 dark:text-forest-200">
                No practice quizzes taken yet
              </p>
              <p className="text-xs text-forest-500 dark:text-forest-400 mt-1 max-w-md mx-auto">
                Practice independently at your own pace. Select any topic in My Subjects, choose your difficulty, and let AI practice quizzes test and explain your concepts!
              </p>
              <Link
                to="/student/subjects"
                className="mt-3 inline-flex items-center space-x-1.5 text-xs font-bold text-emerald-800 dark:text-gold-300 bg-gold-400/20 hover:bg-gold-400/30 px-3.5 py-1.5 rounded-lg border border-gold-500/30 transition-colors"
              >
                <Sparkles className="w-3.5 h-3.5 text-gold-500" />
                <span>Generate Your First AI Quiz</span>
              </Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm min-w-[460px]">
                <thead>
                  <tr className="border-b border-forest-200/70 dark:border-forest-800/80 text-[11px] font-bold text-forest-500 uppercase tracking-wider">
                    <th className="pb-2.5">Topic & Subject</th>
                    <th className="pb-2.5">Difficulty</th>
                    <th className="pb-2.5">Score</th>
                    <th className="pb-2.5">Outcome</th>
                    <th className="pb-2.5">Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-forest-100 dark:divide-forest-800/60 text-xs text-forest-800 dark:text-forest-200">
                  {practiceQuizzes.slice(0, 5).map((q) => (
                    <tr key={q.id} className="hover:bg-forest-50/50 dark:hover:bg-forest-900/40">
                      <td className="py-2.5 font-medium text-forest-950 dark:text-forest-100">
                        {q.topic_name}
                        <span className="block text-[10px] text-forest-400">{q.subject_name}</span>
                      </td>
                      <td className="py-2.5">
                        <span className="capitalize text-[10px] font-semibold px-2 py-0.5 rounded-md bg-forest-100 dark:bg-forest-900 text-forest-700 dark:text-forest-300">
                          {q.difficulty}
                        </span>
                      </td>
                      <td className="py-2.5 font-mono font-semibold">
                        {(q.correct_count ?? q.marks_obtained ?? 0)}/{(q.question_count ?? q.max_marks ?? 0)} ({q.percentage}%)
                      </td>
                      <td className="py-2.5">
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded ${
                          q.is_pass
                            ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                            : 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                        }`}>
                          {q.is_pass ? 'PASSED' : 'NEEDS PRACTICE'}
                        </span>
                      </td>
                      <td className="py-2.5 text-forest-400 text-[11px]">
                        {q.created_at ? q.created_at.split('T')[0] : 'Recent'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )
    },
    {
      id: 'recent_predictions',
      title: 'ML Difficulty Predictions',
      sectionLabel: 'AI Analytics',
      colSpan: 'lg:col-span-1',
      component: (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs h-full flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-base font-bold text-forest-950 dark:text-forest-100 font-serif">ML Difficulty Predictions</h2>
                <p className="text-[11px] text-forest-500 dark:text-forest-400">Model evaluations from student analytics</p>
              </div>
              <Link to="/student/analysis" className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline flex items-center">
                Analyze <ChevronRight className="w-3.5 h-3.5 ml-0.5" />
              </Link>
            </div>

            {predictions.length === 0 ? (
              <div className="text-center py-6 bg-ivory-50/50 dark:bg-forest-900/30 rounded-xl border border-dashed border-forest-200 dark:border-forest-800">
                <Sparkles className="w-6 h-6 text-forest-400 mx-auto mb-1.5" />
                <p className="text-xs font-medium text-forest-700 dark:text-forest-300">No predictions recorded yet</p>
                <p className="text-[11px] text-forest-500 dark:text-forest-400 mt-0.5">Run an analysis to evaluate difficulty.</p>
                <Link
                  to="/student/analysis"
                  className="mt-2.5 inline-block text-xs font-semibold text-emerald-700 dark:text-gold-400 bg-forest-100 dark:bg-forest-800 px-3 py-1 rounded-lg hover:bg-forest-200 dark:hover:bg-forest-700"
                >
                  Generate Prediction
                </Link>
              </div>
            ) : (
              <div className="divide-y divide-forest-100 dark:divide-forest-800/60">
                {predictions.slice(0, 4).map((p) => (
                  <div key={p.id} className="py-2.5 flex items-center justify-between">
                    <div>
                      <p className="text-xs font-bold text-forest-900 dark:text-forest-100">{p.topic_name}</p>
                      <p className="text-[10px] text-forest-500">{p.subject_name} &bull; {Math.round(p.difficulty_score * 100)}% severity</p>
                    </div>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${getDifficultyBadge(p.predicted_difficulty)}`}>
                      {p.predicted_difficulty}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )
    },
    {
      id: 'tracked_subjects',
      title: 'Enrolled Subjects Overview',
      sectionLabel: 'Curriculum & Topics',
      colSpan: 'lg:col-span-3',
      component: (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs">
          <div className="flex items-center justify-between mb-5">
            <div>
              <h2 className="text-base sm:text-lg font-bold text-forest-950 dark:text-forest-100 font-serif">Enrolled Subjects</h2>
              <p className="text-xs text-forest-500 dark:text-forest-400">Curriculum subjects and current topic counts</p>
            </div>
            <div className="flex items-center space-x-3">
              <Link to="/student/subjects" className="text-xs font-bold text-emerald-700 dark:text-emerald-400 hover:underline flex items-center">
                <Plus className="w-3.5 h-3.5 mr-1" /> Add Subject
              </Link>
              <Link to="/student/subjects" className="text-xs font-semibold text-forest-600 dark:text-gold-400 hover:underline flex items-center">
                View All <ChevronRight className="w-3.5 h-3.5 ml-0.5" />
              </Link>
            </div>
          </div>

          {subjects.length === 0 ? (
            <div className="p-6 text-center bg-forest-50/40 dark:bg-forest-900/20 rounded-xl border border-dashed border-forest-200 dark:border-forest-800">
              <BookOpen className="w-8 h-8 text-forest-400 mx-auto mb-2" />
              <p className="text-sm font-semibold text-forest-800 dark:text-forest-200">No subjects enrolled yet</p>
              <p className="text-xs text-forest-500 dark:text-forest-400 mt-1">Enroll in curriculum subjects to view topics and take quizzes.</p>
              <Link
                to="/student/subjects"
                className="mt-3 inline-block text-xs font-semibold text-white bg-emerald-700 hover:bg-emerald-600 px-3.5 py-1.5 rounded-lg"
              >
                + Add Enrolled Subject
              </Link>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {subjects.map((sub) => {
                const subResults = results.filter((r) => r.subject_id === sub.id);
                const subAvg = subResults.length > 0
                  ? Math.round(subResults.reduce((a, b) => a + b.percentage, 0) / subResults.length)
                  : null;
                const isExpanded = expandedSubjectIds.includes(sub.id);

                return (
                  <TiltCard key={sub.id} maxTilt={5} className="h-full">
                    <div className="border border-forest-200/70 dark:border-forest-800/80 rounded-xl p-4 hover:border-emerald-500/50 transition-all bg-ivory-50/50 dark:bg-forest-900/40 h-full flex flex-col justify-between">
                      <div>
                        <div className="flex justify-between items-start">
                          <span className="text-xs font-bold text-emerald-700 dark:text-gold-400 bg-forest-100/70 dark:bg-forest-900 px-2 py-0.5 rounded-md border border-forest-200/60 dark:border-forest-800">
                            {sub.code}
                          </span>
                          {subAvg !== null && (
                            <span className="text-xs font-semibold text-forest-700 dark:text-forest-300">
                              Avg: {subAvg}%
                            </span>
                          )}
                        </div>
                        <h3 className="font-semibold text-forest-900 dark:text-forest-100 text-sm mt-2">{sub.name}</h3>
                        <p className="text-xs text-forest-600 dark:text-forest-400 line-clamp-2 mt-1">{sub.description}</p>
                      </div>

                      <div className="mt-4 pt-3 border-t border-forest-100 dark:border-forest-800/60">
                        <div className="flex items-center justify-between text-xs text-forest-500 dark:text-forest-400">
                          <span>{sub.topic_count || (sub.topics ? sub.topics.length : 0)} Topics</span>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              toggleSubjectExpand(sub.id);
                            }}
                            className="text-emerald-700 dark:text-gold-400 font-semibold hover:underline flex items-center cursor-pointer"
                          >
                            <span>{isExpanded ? 'Hide Topics' : 'View Topics'}</span>
                            <ChevronDown className={`w-3.5 h-3.5 ml-0.5 transition-transform duration-200 ${isExpanded ? 'rotate-180' : ''}`} />
                          </button>
                        </div>

                        {/* Expandable Topic Drawer */}
                        {isExpanded && (
                          <div className="mt-2.5 pt-2 border-t border-forest-100 dark:border-forest-800/60 space-y-1.5 animate-fade-in max-h-40 overflow-y-auto">
                            {sub.topics && sub.topics.length > 0 ? (
                              sub.topics.map((t) => (
                                <div key={t.id} className="flex items-center justify-between text-[11px] py-1 px-2 rounded-lg bg-white/80 dark:bg-forest-950/70 border border-forest-100 dark:border-forest-800">
                                  <span className="text-forest-800 dark:text-forest-200 truncate font-medium">{t.name}</span>
                                  <Link
                                    to="/student/subjects"
                                    className="text-emerald-700 dark:text-gold-400 font-bold hover:underline shrink-0 ml-2"
                                  >
                                    Practice →
                                  </Link>
                                </div>
                              ))
                            ) : (
                              <p className="text-[11px] text-forest-400 italic">No topics created yet.</p>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  </TiltCard>
                );
              })}
            </div>
          )}
        </div>
      )
    }
  ];

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-8">
      {/* Welcome banner */}
      <div className="bg-gradient-to-r from-forest-950 via-forest-900 to-forest-800 rounded-2xl p-6 sm:p-8 text-white shadow-card-morning dark:shadow-card-night border border-gold-500/30 flex flex-col md:flex-row justify-between items-start md:items-center space-y-4 md:space-y-0">
        <div>
          <div className="flex items-center space-x-2 text-gold-300 text-xs font-semibold uppercase tracking-wider mb-1">
            <Sparkles className="w-4 h-4 text-gold-400" />
            <span>AI Learning Analytics</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold font-serif tracking-tight text-white">
            Welcome back, {user?.full_name}!
          </h1>
          <p className="text-forest-200 text-sm mt-1 max-w-xl">
            Academic learning status, instructor course evaluations, and personalized practice quizzes.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 sm:gap-2.5 shrink-0">
          <MagneticButton
            as="button"
            pullDistance={3}
            onClick={() => setIsUploadModalOpen(true)}
            className="inline-flex items-center space-x-1.5 bg-white/10 hover:bg-white/20 border border-white/20 text-white px-3.5 py-2.5 rounded-xl font-semibold text-xs sm:text-sm shadow-xs transition-colors cursor-pointer"
          >
            <UploadCloud className="w-4 h-4 text-gold-300" />
            <span>Upload Material</span>
          </MagneticButton>

          <MagneticButton
            as={Link}
            to="/student/subjects"
            pullDistance={3}
            className="inline-flex items-center space-x-1.5 bg-emerald-700 hover:bg-emerald-600 text-white px-3.5 py-2.5 rounded-xl font-semibold text-xs sm:text-sm shadow-xs transition-colors cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>Add Subject</span>
          </MagneticButton>

          <MagneticButton
            as={Link}
            to="/student/analysis"
            pullDistance={3}
            className="inline-flex items-center space-x-1.5 bg-gold-500 hover:bg-gold-400 text-forest-950 px-3.5 py-2.5 rounded-xl font-semibold text-xs sm:text-sm shadow-xs transition-colors cursor-pointer"
          >
            <span>Run Analysis</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </MagneticButton>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Performance Average"
          value={displayScore}
          subtitle={displayScoreSubtitle}
          icon={GraduationCap}
          color="emerald"
        />
        <StatCard
          title="Tracked Subjects"
          value={subjects.length}
          subtitle={`${subjects.reduce((sum, s) => sum + (s.topic_count || 0), 0)} active topics total`}
          icon={BookOpen}
          color="forest"
        />
        <StatCard
          title="Assigned Assessments"
          value={availableAssessments.length}
          subtitle={`${completedAssignedCount} submitted & evaluated`}
          icon={ClipboardList}
          color={availableAssessments.length > completedAssignedCount ? 'amber' : 'emerald'}
        />
        <StatCard
          title="Pending Study Tasks"
          value={recommendations.length}
          subtitle="Targeted recommendations"
          icon={Lightbulb}
          color="amber"
        />
      </div>

      {/* Reorderable Interactive Widgets Grid */}
      <DraggableDashboardGrid
        storageKey="edupredict_student_dashboard_widgets"
        widgets={studentWidgets}
        className="grid grid-cols-1 lg:grid-cols-3 gap-6 sm:gap-8"
      />

      {/* General Upload Learning Material Modal */}
      <UploadMaterialModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onUploadSuccess={fetchDashboardData}
      />
    </div>
  );
};

export default StudentDashboard;
