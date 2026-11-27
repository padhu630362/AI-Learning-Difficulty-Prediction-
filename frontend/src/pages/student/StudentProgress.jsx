import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import axiosClient from '../../api/axiosClient';
import Modal from '../../components/Modal';
import CodeEditor from '../../components/CodeEditor';
import TiltCard from '../../components/TiltCard';
import MagneticButton from '../../components/MagneticButton';
import { useToast } from '../../context/ToastContext';
import {
  LineChart, Line, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts';
import {
  TrendingUp,
  Award,
  CheckCircle2,
  XCircle,
  History,
  ClipboardList,
  Sparkles,
  Clock,
  BookOpen,
  ArrowRight,
  HelpCircle,
  FileText,
  ChevronLeft,
  ChevronRight,
  RotateCcw,
  AlertTriangle,
  Code2
} from 'lucide-react';

const StudentProgress = () => {
  const toast = useToast();
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);

  // Available Assessments State
  const [availableAssessments, setAvailableAssessments] = useState([]);
  const [loadingAssessments, setLoadingAssessments] = useState(false);

  // Taking / Submitting Assessment Modal State
  const [activeQuizAssessment, setActiveQuizAssessment] = useState(null);
  const [currentAssessmentIndex, setCurrentAssessmentIndex] = useState(0);
  const [quizAnswers, setQuizAnswers] = useState({});
  const [assignmentNotes, setAssignmentNotes] = useState('');
  const [studyTimeMinutes, setStudyTimeMinutes] = useState(45);
  const [submitting, setSubmitting] = useState(false);
  const [submissionFeedback, setSubmissionFeedback] = useState(null);

  // Recommendations State (TASK 6)
  const [recommendations, setRecommendations] = useState([]);
  const [loadingRecommendations, setLoadingRecommendations] = useState(false);
  const [completingRecId, setCompletingRecId] = useState(null);

  useEffect(() => {
    fetchProgress();
    fetchAvailableAssessments();
    fetchRecommendations();
  }, []);

  const fetchRecommendations = async () => {
    setLoadingRecommendations(true);
    try {
      const res = await axiosClient.get('/recommendations/my-recommendations');
      setRecommendations(res.data.recommendations || []);
    } catch (err) {
      console.error('Failed to load study recommendations:', err);
    } finally {
      setLoadingRecommendations(false);
    }
  };

  const handleCompleteRecommendation = async (recId) => {
    setCompletingRecId(recId);
    try {
      const res = await axiosClient.put(`/recommendations/${recId}/complete`);
      toast.success(res.data.message || 'Study recommendation marked as completed!');
      setRecommendations((prev) =>
        prev.map((r) => (r.id === recId ? { ...r, is_completed: true, completed_at: new Date().toISOString() } : r))
      );
      // Immediately reflect completion count on the dashboard KPI card
      setProgress((prev) => {
        if (!prev || !prev.recommendation_progress) return prev;
        const currentCompleted = prev.recommendation_progress.completed || 0;
        const total = Math.max(1, prev.recommendation_progress.total || 1);
        const newCompleted = currentCompleted + 1;
        return {
          ...prev,
          recommendation_progress: {
            ...prev.recommendation_progress,
            completed: newCompleted,
            completion_rate: Math.min(100, Math.round((newCompleted / total) * 100)),
          },
        };
      });
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to complete recommendation.');
    } finally {
      setCompletingRecId(null);
    }
  };

  const fetchProgress = async () => {
    setLoading(true);
    try {
      const res = await axiosClient.get('/progress/my-progress');
      setProgress(res.data.progress);
    } catch (err) {
      console.error('Failed to fetch student progress:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchAvailableAssessments = async () => {
    setLoadingAssessments(true);
    try {
      const res = await axiosClient.get('/assessments/student-available');
      setAvailableAssessments(res.data.assessments || []);
    } catch (err) {
      console.error('Failed to load available assessments:', err);
    } finally {
      setLoadingAssessments(false);
    }
  };

  const handleOpenTakeAssessment = (assessment) => {
    setActiveQuizAssessment(assessment);
    setCurrentAssessmentIndex(0);
    const initialAnswers = {};
    (assessment.questions || []).forEach((q) => {
      if (q.question_type === 'programming') {
        initialAnswers[String(q.id)] = {
          language: 'python',
          code: q.starter_code?.python || ''
        };
      }
    });
    setQuizAnswers(initialAnswers);
    setAssignmentNotes('');
    setStudyTimeMinutes(45);
    setSubmissionFeedback(null);
  };

  const handleRunAssessmentCode = async ({ language, code, customInput }) => {
    if (!activeQuizAssessment) return null;
    const currentQ = activeQuizAssessment.questions[currentAssessmentIndex];
    const res = await axiosClient.post('/assessments/run-code', {
      assessment_id: activeQuizAssessment.id,
      question_id: currentQ.id,
      language,
      code,
      custom_input: customInput
    });
    return res.data;
  };

  const handleSubmitAssessment = async (e) => {
    e.preventDefault();
    if (!activeQuizAssessment) return;

    setSubmitting(true);
    try {
      const answersPayload = activeQuizAssessment.has_questions
        ? quizAnswers
        : { text_submission: assignmentNotes };

      const res = await axiosClient.post(`/assessments/${activeQuizAssessment.id}/submit`, {
        answers: answersPayload,
        study_time_minutes: studyTimeMinutes
      });

      toast.success(res.data.message || 'Submission successful!');
      setSubmissionFeedback(res.data.result);
      await Promise.all([fetchProgress(), fetchAvailableAssessments()]);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to submit assessment.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading || !progress) {
    return (
      <div className="p-8 text-center text-forest-500 dark:text-forest-400">
        <div className="w-8 h-8 border-4 border-emerald-600 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
        <p className="text-xs">Compiling longitudinal learning progress...</p>
      </div>
    );
  }

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-8">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-forest-950 dark:text-forest-100 tracking-tight">
          Learning Progress & Performance Tracking
        </h1>
        <p className="text-xs sm:text-sm text-forest-600 dark:text-forest-400 mt-1 max-w-2xl">
          Learning progress tracking of assessment performance, recommendation completion, and academic difficulty trajectories over time.
        </p>
      </div>

      {/* Top Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <TiltCard maxTilt={5} className="h-full">
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 shadow-xs h-full flex flex-col justify-between">
            <div>
              <p className="text-xs font-semibold text-forest-500 dark:text-forest-400 uppercase tracking-wider">
                Recommendations Completed
              </p>
              <p className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-1">
                {progress.recommendation_progress.completed} / {progress.recommendation_progress.total}
              </p>
              <div className="w-full bg-forest-100 dark:bg-forest-900 rounded-full h-2 mt-3 overflow-hidden">
                <div
                  className="bg-emerald-600 h-2 rounded-full transition-all"
                  style={{ width: `${progress.recommendation_progress.completion_rate}%` }}
                />
              </div>
            </div>
            <p className="text-xs text-forest-600 dark:text-forest-400 mt-2">
              {progress.recommendation_progress.completion_rate}% overall completion rate
            </p>
          </div>
        </TiltCard>

        <TiltCard maxTilt={5} className="h-full">
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 shadow-xs h-full flex flex-col justify-between">
            <div>
              <p className="text-xs font-semibold text-forest-500 dark:text-forest-400 uppercase tracking-wider">
                Total Assessments Evaluated
              </p>
              <p className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-1">
                {progress.timeline.length}
              </p>
            </div>
            <p className="text-xs text-forest-600 dark:text-forest-400 mt-3">
              Quizzes, assignments & verified course tasks
            </p>
          </div>
        </TiltCard>

        <TiltCard maxTilt={5} className="h-full">
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 shadow-xs h-full flex flex-col justify-between">
            <div>
              <p className="text-xs font-semibold text-forest-500 dark:text-forest-400 uppercase tracking-wider">
                Curriculum Mastery Status
              </p>
              <p className="text-2xl font-bold font-serif text-emerald-600 dark:text-emerald-400 mt-1">
                {progress.difficulty_breakdown.Low} Modules Performing Well
              </p>
            </div>
            <p className="text-xs text-forest-600 dark:text-forest-400 mt-3">
              {progress.difficulty_breakdown.High} topics currently flagged for focused revision
            </p>
          </div>
        </TiltCard>
      </div>

      {/* Active Study Recommendations Section (TASK 6) */}
      <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-forest-100 dark:border-forest-800/80 pb-4">
          <div className="flex items-center space-x-2.5">
            <div className="w-9 h-9 rounded-xl bg-gold-400/20 text-gold-600 dark:text-gold-400 flex items-center justify-center border border-gold-400/30">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h2 className="text-lg font-bold font-serif text-forest-950 dark:text-forest-100">
                  Targeted Study Recommendations
                </h2>
                <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
                  Actionable Guidance
                </span>
              </div>
              <p className="text-xs text-forest-500 dark:text-forest-400">
                Personalized pedagogical recommendations generated from your difficulty evaluations. Complete each recommendation to boost your learning progress.
              </p>
            </div>
          </div>
          <span className="text-xs font-semibold text-forest-600 dark:text-forest-400 self-start sm:self-auto">
            {recommendations.filter((r) => !r.is_completed).length} Pending &bull; {recommendations.filter((r) => r.is_completed).length} Completed
          </span>
        </div>

        {recommendations.length === 0 ? (
          <div className="p-6 text-center text-forest-500 dark:text-forest-400 bg-forest-50/30 dark:bg-forest-900/20 rounded-xl border border-dashed border-forest-200 dark:border-forest-800">
            <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto mb-2" />
            <p className="text-xs font-semibold">No active study recommendations at this time.</p>
            <p className="text-[11px] mt-0.5">Recommendations will be generated automatically when you complete assessments or practice quizzes.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {recommendations.map((rec) => (
              <div
                key={rec.id}
                className={`p-4 rounded-xl border text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-all ${
                  rec.is_completed
                    ? 'bg-forest-50/40 dark:bg-forest-900/20 border-forest-200/50 dark:border-forest-800/50 opacity-80'
                    : 'bg-white dark:bg-forest-900/40 border-forest-200 dark:border-forest-800 shadow-xs'
                }`}
              >
                <div className="space-y-1 max-w-2xl">
                  <div className="flex items-center space-x-2 flex-wrap gap-y-1">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700 dark:text-gold-400">
                      {rec.topic_name || 'Curriculum Module'}
                    </span>
                    <span className={`text-[10px] font-semibold px-2 py-0.5 rounded ${
                      rec.priority === 'High'
                        ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
                        : rec.priority === 'Medium'
                        ? 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                        : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                    }`}>
                      {rec.priority || 'Standard'} Priority
                    </span>
                    {rec.is_completed && (
                      <span className="inline-flex items-center text-[10px] font-bold text-emerald-600 dark:text-emerald-400">
                        <CheckCircle2 className="w-3 h-3 mr-1" /> Completed
                      </span>
                    )}
                  </div>
                  <p className="text-xs font-medium text-forest-900 dark:text-forest-100 leading-relaxed">
                    {rec.recommendation_text}
                  </p>
                </div>

                <div className="shrink-0 self-start sm:self-center">
                  {!rec.is_completed ? (
                    <button
                      onClick={() => handleCompleteRecommendation(rec.id)}
                      disabled={completingRecId === rec.id}
                      className="px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-bold transition-all shadow-xs flex items-center space-x-1.5 cursor-pointer disabled:opacity-50"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5 text-gold-300" />
                      <span>{completingRecId === rec.id ? 'Updating...' : 'Mark as Completed'}</span>
                    </button>
                  ) : (
                    <span className="px-3 py-1.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 text-[11px] font-semibold border border-emerald-200 dark:border-emerald-800">
                      Finished
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Available / Assigned Assessments Section */}
      <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-forest-100 dark:border-forest-800/80 pb-4">
          <div>
            <h2 className="text-lg font-bold font-serif text-forest-950 dark:text-forest-100 flex items-center space-x-2">
              <ClipboardList className="w-5 h-5 text-emerald-600 dark:text-gold-400" />
              <span>Assigned Quizzes & Assessments</span>
            </h2>
            <p className="text-xs text-forest-500 dark:text-forest-400">
              Complete assigned syllabus quizzes and submit coursework to update your empirical ML performance features.
            </p>
          </div>
          <span className="text-xs font-semibold text-forest-600 dark:text-forest-400 bg-forest-50 dark:bg-forest-900 px-3 py-1 rounded-lg border border-forest-200 dark:border-forest-800 self-start sm:self-auto">
            {availableAssessments.length} Available
          </span>
        </div>

        {availableAssessments.length === 0 ? (
          <div className="p-8 text-center text-forest-500 dark:text-forest-400">
            <p className="text-sm font-semibold">No pending assessments currently scheduled.</p>
            <p className="text-xs mt-1">Check back later or view course topics in My Subjects.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {availableAssessments.map((a) => {
              const isCompleted = a.status === 'completed';
              const isSubmitted = a.status === 'submitted';
              return (
                <div
                  key={a.id}
                  className="p-4 rounded-xl border border-forest-200/80 dark:border-forest-800/80 bg-forest-50/40 dark:bg-forest-900/30 flex flex-col justify-between space-y-3 hover:border-emerald-500/50 transition-all"
                >
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-forest-500 dark:text-forest-400">
                        {a.subject_name || 'Course'}
                      </span>
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                        isCompleted
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-300'
                          : isSubmitted
                          ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300 border-amber-300'
                          : 'bg-forest-100 text-forest-800 dark:bg-forest-800 dark:text-forest-200 border-forest-300'
                      }`}>
                        {isCompleted ? 'Completed' : isSubmitted ? 'Pending Evaluation' : 'To Do'}
                      </span>
                    </div>

                    <h4 className="text-sm font-bold text-forest-950 dark:text-forest-100">
                      {a.title}
                    </h4>
                    <p className="text-xs text-forest-600 dark:text-forest-400">
                      Topic: <span className="font-semibold">{a.topic_name}</span> &bull; Max Marks: {a.max_marks}
                    </p>

                    {a.my_submission && (
                      <div className="p-2.5 bg-white dark:bg-forest-950 rounded-lg border border-forest-200 dark:border-forest-800 text-xs space-y-0.5 mt-2">
                        <div className="flex justify-between font-semibold text-forest-900 dark:text-forest-100">
                          <span>My Score:</span>
                          <span className={a.my_submission.percentage >= a.passing_marks ? 'text-emerald-600' : 'text-rose-600'}>
                            {a.my_submission.marks_obtained} / {a.max_marks} ({a.my_submission.percentage}%)
                          </span>
                        </div>
                        {a.my_submission.remarks && (
                          <p className="text-[11px] text-forest-500 italic mt-0.5">
                            "{a.my_submission.remarks}"
                          </p>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="pt-2 border-t border-forest-100 dark:border-forest-800/60 flex items-center justify-between">
                    <span className="text-[11px] text-forest-500 capitalize">
                      Type: {a.assessment_type}
                    </span>
                    <button
                      onClick={() => handleOpenTakeAssessment(a)}
                      className="px-3 py-1.5 bg-emerald-700 hover:bg-emerald-600 text-white rounded-lg text-xs font-bold transition-all shadow-xs flex items-center space-x-1 cursor-pointer"
                    >
                      <span>{isCompleted ? 'Retake Quiz' : isSubmitted ? 'Update Submission' : 'Start Assessment'}</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Formative Personalized Practice Quizzes Section */}
      <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-forest-100 dark:border-forest-800/80 pb-4">
          <div className="flex items-center space-x-2.5">
            <div className="w-9 h-9 rounded-xl bg-gold-400/20 text-gold-600 dark:text-gold-400 flex items-center justify-center border border-gold-400/30">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h2 className="text-lg font-bold font-serif text-forest-950 dark:text-forest-100">
                  Personalized Practice Quizzes
                </h2>
                <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-gold-400/20 text-gold-700 dark:text-gold-300 border border-gold-400/30">
                  Formative Self-Assessment
                </span>
              </div>
              <p className="text-xs text-forest-500 dark:text-forest-400">
                Self-directed practice sessions with instant pedagogical explanations. These refine your model parameters without altering formal instructor grades.
              </p>
            </div>
          </div>

          <Link
            to="/student/subjects"
            className="px-3.5 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-bold transition-all shadow-xs flex items-center space-x-1.5 self-start sm:self-auto shrink-0"
          >
            <Sparkles className="w-3.5 h-3.5 text-gold-300" />
            <span>Start New Practice Quiz</span>
          </Link>
        </div>

        {/* Practice Quick Metrics */}
        {progress.practice_quiz_progress && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 py-1">
            <div className="p-3 bg-forest-50/50 dark:bg-forest-900/30 rounded-xl border border-forest-200/60 dark:border-forest-800">
              <span className="text-[10px] font-semibold text-forest-500 uppercase tracking-wider block">Total Attempts</span>
              <span className="text-xl font-bold font-serif text-forest-950 dark:text-forest-100">
                {progress.practice_quiz_progress.total_taken}
              </span>
            </div>
            <div className="p-3 bg-forest-50/50 dark:bg-forest-900/30 rounded-xl border border-forest-200/60 dark:border-forest-800">
              <span className="text-[10px] font-semibold text-forest-500 uppercase tracking-wider block">Mastered (Passed)</span>
              <span className="text-xl font-bold font-serif text-emerald-600 dark:text-emerald-400">
                {progress.practice_quiz_progress.total_passed}
              </span>
            </div>
            <div className="p-3 bg-forest-50/50 dark:bg-forest-900/30 rounded-xl border border-forest-200/60 dark:border-forest-800">
              <span className="text-[10px] font-semibold text-forest-500 uppercase tracking-wider block">Pass Rate</span>
              <span className="text-xl font-bold font-serif text-forest-950 dark:text-forest-100">
                {progress.practice_quiz_progress.pass_rate}%
              </span>
            </div>
            <div className="p-3 bg-forest-50/50 dark:bg-forest-900/30 rounded-xl border border-forest-200/60 dark:border-forest-800">
              <span className="text-[10px] font-semibold text-forest-500 uppercase tracking-wider block">Average Score</span>
              <span className="text-xl font-bold font-serif text-gold-600 dark:text-gold-400">
                {progress.practice_quiz_progress.average_score}%
              </span>
            </div>
          </div>
        )}

        {/* Practice Attempts Table */}
        {(!progress.practice_quiz_progress || progress.practice_quiz_progress.total_taken === 0) ? (
          <div className="p-6 text-center text-forest-500 dark:text-forest-400 bg-forest-50/30 dark:bg-forest-900/20 rounded-xl border border-dashed border-forest-200 dark:border-forest-800">
            <p className="text-xs font-semibold">No personalized practice quiz attempts recorded yet.</p>
            <p className="text-[11px] mt-0.5">Select any topic in My Subjects to generate an AI quiz and practice with zero pressure!</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs min-w-[550px]">
              <thead>
                <tr className="border-b border-forest-200 dark:border-forest-800 text-[10px] font-bold text-forest-500 uppercase tracking-wider">
                  <th className="pb-2.5">Topic & Subject</th>
                  <th className="pb-2.5">Difficulty</th>
                  <th className="pb-2.5">Score</th>
                  <th className="pb-2.5">Status</th>
                  <th className="pb-2.5">Study Duration</th>
                  <th className="pb-2.5">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-forest-100 dark:divide-forest-850 text-forest-800 dark:text-forest-200">
                {progress.practice_quiz_progress.recent_attempts.map((attempt) => (
                  <tr key={attempt.id} className="hover:bg-forest-50/50 dark:hover:bg-forest-900/30">
                    <td className="py-2.5 font-medium text-forest-950 dark:text-forest-100">
                      {attempt.topic_name}
                      <span className="block text-[10px] text-forest-400">{attempt.subject_name}</span>
                    </td>
                    <td className="py-2.5">
                      <span className="capitalize text-[10px] font-semibold px-2 py-0.5 rounded bg-forest-100 dark:bg-forest-800 text-forest-700 dark:text-forest-300">
                        {attempt.difficulty}
                      </span>
                    </td>
                    <td className="py-2.5 font-mono font-semibold">
                      {(attempt.correct_count ?? attempt.marks_obtained ?? 0)} / {(attempt.question_count ?? attempt.max_marks ?? 0)} ({attempt.percentage}%)
                    </td>
                    <td className="py-2.5">
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded ${
                        attempt.is_pass
                          ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                          : 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                      }`}>
                        {attempt.is_pass ? 'PASSED' : 'NEEDS PRACTICE'}
                      </span>
                    </td>
                    <td className="py-2.5 text-forest-500">
                      {attempt.study_time_minutes} min
                    </td>
                    <td className="py-2.5 text-forest-400">
                      {attempt.created_at ? attempt.created_at.split('T')[0] : 'Recent'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Main Longitudinal Visualizations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Score Trajectory Line Chart */}
        <TiltCard maxTilt={3} className="h-full">
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs min-w-0 h-full flex flex-col justify-between">
            <div>
              <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100 mb-1 flex items-center justify-between">
                <span>Assessment Score Trajectory</span>
                <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700 dark:text-gold-400 bg-forest-100/70 dark:bg-forest-900 px-2 py-0.5 rounded border border-forest-200 dark:border-forest-800">
                  Chronological
                </span>
              </h3>
              <p className="text-xs text-forest-500 dark:text-forest-400 mb-6">
                Percentage scores recorded across chronological submissions
              </p>
            </div>

            <div className="h-64 w-full min-w-0">
              {progress.timeline.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={progress.timeline} margin={{ top: 5, right: 10, left: -20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.3} vertical={false} />
                    <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#64748b' }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#64748b' }} />
                    <Tooltip
                      cursor={{ stroke: '#cfa237', strokeWidth: 1.5, strokeDasharray: '4 4' }}
                      content={({ active, payload }) => {
                        if (active && payload && payload.length) {
                          const d = payload[0].payload;
                          return (
                            <div className="bg-forest-950 text-white text-xs p-3 rounded-xl shadow-xl border border-gold-500/40">
                              <p className="font-bold text-forest-100">{d.assessment_title}</p>
                              <p className="text-forest-300 text-[11px] mt-0.5">{d.subject_name}</p>
                              <div className="mt-2 pt-1.5 border-t border-forest-800/80 flex items-center justify-between">
                                <span className="text-[11px] text-forest-400">Score:</span>
                                <span className="text-gold-400 font-bold text-sm font-mono">{d.percentage}%</span>
                              </div>
                            </div>
                          );
                        }
                        return null;
                      }}
                    />
                    <Line
                      type="monotone"
                      dataKey="percentage"
                      stroke="#10b981"
                      strokeWidth={2.5}
                      dot={{ fill: '#10b981', r: 4, stroke: '#064e3b', strokeWidth: 1 }}
                      activeDot={{ r: 7, stroke: '#cfa237', strokeWidth: 2, fill: '#10b981' }}
                      isAnimationActive={true}
                      animationDuration={900}
                      animationEasing="ease-out"
                    />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-full flex items-center justify-center text-xs text-forest-400">
                  No chronological assessment records recorded yet. Complete assigned quizzes above to populate.
                </div>
              )}
            </div>
          </div>
        </TiltCard>

        {/* Subject Performance Comparison Bar Chart */}
        <TiltCard maxTilt={3} className="h-full">
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs min-w-0 h-full flex flex-col justify-between">
            <div>
              <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100 mb-1 flex items-center justify-between">
                <span>Subject-Wise Academic Performance</span>
                <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700 dark:text-gold-400 bg-forest-100/70 dark:bg-forest-900 px-2 py-0.5 rounded border border-forest-200 dark:border-forest-800">
                  Comparative
                </span>
              </h3>
              <p className="text-xs text-forest-500 dark:text-forest-400 mb-6">
                Mean percentage score across curriculum subjects
              </p>
            </div>

            <div className="h-64 w-full min-w-0">
              {progress.subject_summary.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={progress.subject_summary} margin={{ top: 5, right: 10, left: -20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.3} vertical={false} />
                    <XAxis dataKey="subject_name" tick={{ fontSize: 10, fill: '#64748b' }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#64748b' }} />
                    <Tooltip
                      cursor={{ fill: 'rgba(207, 162, 55, 0.08)' }}
                      content={({ active, payload }) => {
                        if (active && payload && payload.length) {
                          const d = payload[0].payload;
                          return (
                            <div className="bg-forest-950 text-white text-xs p-3 rounded-xl shadow-xl border border-gold-500/40">
                              <p className="font-bold text-forest-100">{d.subject_name}</p>
                              <div className="mt-2 pt-1.5 border-t border-forest-800/80 space-y-1">
                                <div className="flex items-center justify-between">
                                  <span className="text-[11px] text-forest-400">Average:</span>
                                  <span className="text-gold-400 font-bold text-xs font-mono">{d.average_score}%</span>
                                </div>
                                <div className="flex items-center justify-between">
                                  <span className="text-[11px] text-forest-400">Latest:</span>
                                  <span className="text-emerald-400 font-bold text-xs font-mono">{d.latest_score}%</span>
                                </div>
                              </div>
                            </div>
                          );
                        }
                        return null;
                      }}
                    />
                    <Bar
                      dataKey="average_score"
                      fill="#047857"
                      radius={[6, 6, 0, 0]}
                      isAnimationActive={true}
                      animationDuration={900}
                      animationEasing="ease-out"
                    />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-full flex items-center justify-center text-xs text-forest-400">
                  No subject records available
                </div>
              )}
            </div>
          </div>
        </TiltCard>
      </div>

      {/* Historical AI Prediction Log */}
      <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs">
        <div className="flex items-center space-x-2 mb-4">
          <History className="w-5 h-5 text-emerald-600 dark:text-gold-400" />
          <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">
            Historical AI Model Prediction Log
          </h3>
        </div>

        {progress.prediction_timeline.length === 0 ? (
          <p className="text-xs text-forest-400 italic">No historical prediction logs recorded.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm min-w-[600px]">
              <thead>
                <tr className="border-b border-forest-200 dark:border-forest-800 text-[11px] font-bold text-forest-500 uppercase tracking-wider">
                  <th className="pb-3">Date</th>
                  <th className="pb-3">Subject</th>
                  <th className="pb-3">Topic</th>
                  <th className="pb-3">Difficulty Prediction</th>
                  <th className="pb-3">Severity Score</th>
                  <th className="pb-3">High Risk Prob</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-forest-100 dark:divide-forest-850 text-forest-800 dark:text-forest-200 text-xs">
                {progress.prediction_timeline.map((item, idx) => (
                  <tr key={idx} className="hover:bg-forest-50/50 dark:hover:bg-forest-900/40 transition-colors">
                    <td className="py-3 text-forest-500">{item.date}</td>
                    <td className="py-3 font-semibold text-forest-950 dark:text-forest-100">{item.subject_name}</td>
                    <td className="py-3">{item.topic_name}</td>
                    <td className="py-3">
                      <span
                        className={`px-2 py-0.5 rounded font-semibold text-[10px] border ${
                          item.predicted_difficulty === 'High'
                            ? 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300 border-rose-200'
                            : item.predicted_difficulty === 'Moderate'
                            ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300 border-amber-200'
                            : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-200'
                        }`}
                      >
                        {item.predicted_difficulty}
                      </span>
                    </td>
                    <td className="py-3 font-mono">{item.difficulty_score}%</td>
                    <td className="py-3 font-mono">{item.probability_high}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Take Assessment / Submit Modal */}
      <Modal
        isOpen={Boolean(activeQuizAssessment)}
        onClose={() => setActiveQuizAssessment(null)}
        title={activeQuizAssessment ? `Assessment: ${activeQuizAssessment.title}` : ''}
        maxWidth="max-w-4xl"
      >
        {activeQuizAssessment && (
          <div className="space-y-6">
            {!submissionFeedback ? (
              <form onSubmit={handleSubmitAssessment} className="space-y-5">
                <div className="p-3.5 bg-forest-50 dark:bg-forest-900/40 rounded-xl border border-forest-200 dark:border-forest-750 text-xs flex flex-wrap justify-between items-center gap-2">
                  <div>
                    <span className="font-semibold text-forest-900 dark:text-forest-100">
                      {activeQuizAssessment.subject_name} &bull; {activeQuizAssessment.topic_name || 'General Curriculum'}
                    </span>
                    <p className="text-forest-500 mt-0.5">
                      Max Marks: <strong>{activeQuizAssessment.max_marks}</strong> &bull; Passing Marks: <strong>{activeQuizAssessment.passing_marks}</strong>
                    </p>
                  </div>
                  <span className="px-2.5 py-1 bg-white dark:bg-forest-950 rounded-lg text-emerald-700 dark:text-emerald-400 font-bold uppercase tracking-wider text-[10px] border border-forest-200 dark:border-forest-800">
                    {activeQuizAssessment.assessment_type}
                  </span>
                </div>

                {activeQuizAssessment.instructions && (
                  <div className="p-3 bg-white dark:bg-forest-950 rounded-xl border border-forest-200/80 dark:border-forest-800 text-xs text-forest-700 dark:text-forest-300 space-y-1">
                    <span className="font-bold uppercase tracking-wider text-forest-500 flex items-center space-x-1">
                      <HelpCircle className="w-3.5 h-3.5" />
                      <span>Instructions</span>
                    </span>
                    <p>{activeQuizAssessment.instructions}</p>
                  </div>
                )}

                {/* Multimodal Questions with Single-Question Navigation */}
                {activeQuizAssessment.has_questions && activeQuizAssessment.questions.length > 0 ? (
                  (() => {
                    const questions = activeQuizAssessment.questions;
                    const totalQ = questions.length;
                    const currentQ = questions[currentAssessmentIndex] || questions[0];
                    const currentQId = String(currentQ?.id || currentAssessmentIndex);
                    const currentQType = currentQ?.question_type || 'mcq';

                    const isAnswered = (q, idx) => {
                      const val = quizAnswers[String(q.id || idx)];
                      if (!val) return false;
                      if (q.question_type === 'programming') {
                        return Boolean(val.code && val.code.trim().length > 0);
                      }
                      return String(val).trim().length > 0;
                    };

                    const answeredCount = questions.filter(isAnswered).length;
                    const progressPercent = Math.round(((currentAssessmentIndex + 1) / Math.max(1, totalQ)) * 100);

                    return (
                      <div className="space-y-4">
                        {/* Progress Bar & Question Navigator */}
                        <div className="space-y-2">
                          <div className="flex justify-between items-center text-[11px] font-semibold text-forest-600 dark:text-forest-400">
                            <span>Question {currentAssessmentIndex + 1} of {totalQ}</span>
                            <span>Answered: {answeredCount} / {totalQ} ({progressPercent}%)</span>
                          </div>
                          <div className="w-full h-1.5 bg-forest-100 dark:bg-forest-800 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-emerald-600 transition-all duration-300"
                              style={{ width: `${progressPercent}%` }}
                            />
                          </div>

                          {/* Question Pills */}
                          <div className="flex flex-wrap gap-1.5 pt-1">
                            {questions.map((q, idx) => {
                              const answered = isAnswered(q, idx);
                              const isCurrent = idx === currentAssessmentIndex;
                              return (
                                <button
                                  key={idx}
                                  type="button"
                                  onClick={() => setCurrentAssessmentIndex(idx)}
                                  className={`w-7 h-7 rounded-lg text-xs font-bold transition-all flex items-center justify-center ${
                                    isCurrent
                                      ? 'bg-emerald-700 text-white ring-2 ring-emerald-500 ring-offset-1 dark:ring-offset-forest-900'
                                      : answered
                                      ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800'
                                      : 'bg-forest-100 text-forest-600 dark:bg-forest-800 dark:text-forest-400 hover:bg-forest-200'
                                  }`}
                                >
                                  {idx + 1}
                                </button>
                              );
                            })}
                          </div>
                        </div>

                        {/* Current Question Body */}
                        {currentQ && (
                          <div className="p-4 bg-white dark:bg-forest-950 rounded-xl border border-forest-200 dark:border-forest-800 space-y-4">
                            <div className="flex justify-between items-start gap-2">
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-forest-100 dark:bg-forest-800 text-forest-800 dark:text-forest-200">
                                {currentQType.replace('_', ' ')}
                              </span>
                              <span className="text-xs font-semibold text-forest-500">
                                {currentQ.marks || 1} marks
                              </span>
                            </div>

                            <p className="text-sm font-semibold text-forest-950 dark:text-forest-100 leading-snug">
                              {currentAssessmentIndex + 1}. {currentQ.question || currentQ.text}
                            </p>

                            {/* MCQ Question */}
                            {currentQType === 'mcq' && (
                              <div className="space-y-2 pt-1">
                                {(currentQ.options || ['A', 'B', 'C', 'D']).map((opt, oIdx) => {
                                  const optKey = typeof opt === 'string' ? opt : opt.key || opt.text;
                                  const isSelected = quizAnswers[currentQId] === optKey;
                                  return (
                                    <label
                                      key={oIdx}
                                      className={`flex items-center space-x-3 p-3 rounded-xl border text-xs cursor-pointer transition-all ${
                                        isSelected
                                          ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-600 text-emerald-900 dark:text-emerald-200 font-semibold ring-1 ring-emerald-600'
                                          : 'border-forest-200 dark:border-forest-800 hover:bg-forest-50/50 dark:hover:bg-forest-900/30 text-forest-800 dark:text-forest-200'
                                      }`}
                                    >
                                      <input
                                        type="radio"
                                        name={`question_${currentQId}`}
                                        value={optKey}
                                        checked={isSelected}
                                        onChange={() =>
                                          setQuizAnswers({
                                            ...quizAnswers,
                                            [currentQId]: optKey
                                          })
                                        }
                                        className="text-emerald-600 focus:ring-emerald-500"
                                      />
                                      <span>{optKey}</span>
                                    </label>
                                  );
                                })}
                              </div>
                            )}

                            {/* Short Answer Question */}
                            {currentQType === 'short_answer' && (
                              <div className="space-y-2 pt-1">
                                <label className="block text-xs font-medium text-forest-700 dark:text-forest-300">
                                  Your Short Answer:
                                </label>
                                <input
                                  type="text"
                                  value={quizAnswers[currentQId] || ''}
                                  onChange={(e) =>
                                    setQuizAnswers({
                                      ...quizAnswers,
                                      [currentQId]: e.target.value
                                    })
                                  }
                                  placeholder={currentQ.placeholder || "Enter your short answer..."}
                                  className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-forest-50/30 dark:bg-forest-900/50 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
                                />
                              </div>
                            )}

                            {/* Descriptive Question */}
                            {currentQType === 'descriptive' && (
                              <div className="space-y-2 pt-1">
                                <div className="flex justify-between items-center">
                                  <label className="block text-xs font-medium text-forest-700 dark:text-forest-300">
                                    Your Detailed Response:
                                  </label>
                                  <span className="text-[10px] text-forest-500 font-mono">
                                    {(quizAnswers[currentQId] || '').split(/\s+/).filter(Boolean).length} words
                                  </span>
                                </div>
                                <textarea
                                  rows={6}
                                  value={quizAnswers[currentQId] || ''}
                                  onChange={(e) =>
                                    setQuizAnswers({
                                      ...quizAnswers,
                                      [currentQId]: e.target.value
                                    })
                                  }
                                  placeholder={currentQ.placeholder || "Write your comprehensive explanation here..."}
                                  className="w-full p-3 rounded-xl border border-forest-200 dark:border-forest-750 bg-forest-50/30 dark:bg-forest-900/50 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none leading-relaxed"
                                />
                              </div>
                            )}

                            {/* Programming Question */}
                            {currentQType === 'programming' && (
                              <div className="pt-1">
                                <CodeEditor
                                  language={quizAnswers[currentQId]?.language || 'python'}
                                  onLanguageChange={(newLang) =>
                                    setQuizAnswers({
                                      ...quizAnswers,
                                      [currentQId]: {
                                        language: newLang,
                                        code: currentQ.starter_code?.[newLang] || ''
                                      }
                                    })
                                  }
                                  code={quizAnswers[currentQId]?.code ?? (currentQ.starter_code?.python || '')}
                                  onChange={(newCode) =>
                                    setQuizAnswers({
                                      ...quizAnswers,
                                      [currentQId]: {
                                        language: quizAnswers[currentQId]?.language || 'python',
                                        code: newCode
                                      }
                                    })
                                  }
                                  problemStatement={currentQ.problem_statement}
                                  inputFormat={currentQ.input_format}
                                  outputFormat={currentQ.output_format}
                                  constraints={currentQ.constraints}
                                  sampleTestCases={currentQ.sample_test_cases}
                                  starterCode={currentQ.starter_code}
                                  onRunSampleCases={handleRunAssessmentCode}
                                  compilerStatus={activeQuizAssessment.compiler_env}
                                />
                              </div>
                            )}
                          </div>
                        )}

                        {/* Navigation controls */}
                        <div className="flex items-center justify-between pt-1">
                          <button
                            type="button"
                            disabled={currentAssessmentIndex === 0}
                            onClick={() => setCurrentAssessmentIndex((prev) => Math.max(0, prev - 1))}
                            className="px-3.5 py-1.5 rounded-xl border border-forest-200 dark:border-forest-750 text-xs font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-1"
                          >
                            <ChevronLeft className="w-3.5 h-3.5" />
                            <span>Previous</span>
                          </button>
                          <button
                            type="button"
                            disabled={currentAssessmentIndex >= totalQ - 1}
                            onClick={() => setCurrentAssessmentIndex((prev) => Math.min(totalQ - 1, prev + 1))}
                            className="px-3.5 py-1.5 rounded-xl border border-forest-200 dark:border-forest-750 text-xs font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-1"
                          >
                            <span>Next</span>
                            <ChevronRight className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                    );
                  })()
                ) : (
                  /* Descriptive assignment input */
                  <div className="space-y-2">
                    <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300">
                      Assignment Submission Response *
                    </label>
                    <textarea
                      rows={5}
                      value={assignmentNotes}
                      onChange={(e) => setAssignmentNotes(e.target.value)}
                      placeholder="Write your solution, essay, or link your completed assignment..."
                      className="w-full p-3.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
                      required
                    />
                  </div>
                )}

                {/* Study Time Input */}
                <div className="p-3.5 bg-forest-50/60 dark:bg-forest-900/30 rounded-xl border border-forest-200/80 dark:border-forest-800 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2">
                  <div>
                    <label className="text-xs font-bold text-forest-800 dark:text-forest-200 flex items-center space-x-1.5">
                      <Clock className="w-3.5 h-3.5 text-emerald-600" />
                      <span>Study / Preparation Time</span>
                    </label>
                    <p className="text-[11px] text-forest-500">Recorded for empirical ML pacing analytics</p>
                  </div>
                  <div className="flex items-center space-x-2">
                    <input
                      type="number"
                      min="5"
                      max="600"
                      value={studyTimeMinutes}
                      onChange={(e) => setStudyTimeMinutes(parseFloat(e.target.value) || 45)}
                      className="w-20 px-2.5 py-1.5 rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-xs font-semibold text-forest-950 dark:text-forest-100 text-right focus:outline-none"
                    />
                    <span className="text-xs font-semibold text-forest-600 dark:text-forest-400">minutes</span>
                  </div>
                </div>

                <div className="flex justify-end space-x-3 pt-3 border-t border-forest-100 dark:border-forest-800">
                  <button
                    type="button"
                    onClick={() => setActiveQuizAssessment(null)}
                    disabled={submitting}
                    className="px-4 py-2 rounded-xl text-sm font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-100 dark:hover:bg-forest-900"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="px-5 py-2.5 rounded-xl text-sm font-bold text-white bg-emerald-700 hover:bg-emerald-600 shadow-xs flex items-center space-x-1.5 disabled:opacity-50"
                  >
                    <Sparkles className="w-4 h-4 text-gold-300" />
                    <span>{submitting ? 'Submitting & Scoring...' : 'Submit Assessment'}</span>
                  </button>
                </div>
              </form>
            ) : (
              /* Submission Result & Instant Feedback */
              <div className="space-y-5 text-center p-4">
                <div className={`w-14 h-14 rounded-2xl flex items-center justify-center mx-auto shadow-xs ${
                  submissionFeedback.is_pass
                    ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-400'
                    : 'bg-amber-100 dark:bg-amber-950 text-amber-600 dark:text-amber-400'
                }`}>
                  <CheckCircle2 className="w-8 h-8" />
                </div>
                <div>
                  <h4 className="text-xl font-bold font-serif text-forest-950 dark:text-forest-100">
                    Submission Evaluated
                  </h4>
                  <p className="text-xs text-forest-600 dark:text-forest-400 mt-1">
                    {submissionFeedback.remarks}
                  </p>
                </div>

                <div className="p-4 bg-forest-50 dark:bg-forest-900/40 rounded-xl border border-forest-200/80 dark:border-forest-800 max-w-sm mx-auto">
                  <span className="text-xs font-semibold text-forest-500 uppercase">Evaluated Score</span>
                  <p className="text-3xl font-bold font-serif text-emerald-700 dark:text-emerald-400 mt-1">
                    {submissionFeedback.marks_obtained}
                    <span className="text-sm font-normal text-forest-500"> / {submissionFeedback.max_marks}</span>
                  </p>
                  <span className="text-xs font-semibold text-forest-600 dark:text-forest-400">
                    ({submissionFeedback.percentage}%) — {submissionFeedback.is_pass ? 'PASSED' : 'NEEDS PRACTICE'}
                  </span>
                </div>

                {/* Auto Prediction Badge if generated */}
                {submissionFeedback.auto_prediction && (
                  <div className="p-3 bg-gold-50 dark:bg-forest-900/60 rounded-xl border border-gold-200 dark:border-forest-750 text-left max-w-md mx-auto">
                    <div className="flex items-center space-x-2 text-xs font-bold text-forest-900 dark:text-gold-300">
                      <Sparkles className="w-4 h-4 text-gold-600 shrink-0" />
                      <span>AI Learning Difficulty Evaluated</span>
                    </div>
                    <p className="text-xs text-forest-700 dark:text-forest-300 mt-1">
                      Assigned difficulty level: <span className="font-bold">{submissionFeedback.auto_prediction.predicted_difficulty}</span> ({Math.round(submissionFeedback.auto_prediction.confidence_score * 100)}% model confidence). New recommendations generated.
                    </p>
                  </div>
                )}

                {/* Question-by-Question Review */}
                {submissionFeedback.review && submissionFeedback.review.length > 0 && (
                  <div className="text-left space-y-3 max-w-2xl mx-auto pt-2">
                    <h5 className="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300">
                      Question Breakdown & Explanations ({submissionFeedback.review.length})
                    </h5>
                    <div className="space-y-3 max-h-80 overflow-y-auto pr-1">
                      {submissionFeedback.review.map((item, rIdx) => {
                        const qType = item.question_type || 'mcq';
                        return (
                          <div
                            key={rIdx}
                            className={`p-3.5 rounded-xl border text-xs space-y-2 ${
                              item.is_correct
                                ? 'bg-emerald-50/50 dark:bg-emerald-950/20 border-emerald-200 dark:border-emerald-800/80 text-forest-900 dark:text-forest-200'
                                : 'bg-rose-50/50 dark:bg-rose-950/20 border-rose-200 dark:border-rose-900/60 text-forest-900 dark:text-forest-200'
                            }`}
                          >
                            <div className="flex items-start justify-between gap-2">
                              <div>
                                <span className="text-[10px] uppercase font-bold px-1.5 py-0.5 rounded bg-white dark:bg-forest-900 border border-forest-200 dark:border-forest-750 mr-1.5">
                                  {qType.replace('_', ' ')}
                                </span>
                                <span className="font-semibold">
                                  {rIdx + 1}. {item.question}
                                </span>
                              </div>
                              <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase shrink-0 ${
                                item.is_correct
                                  ? 'text-emerald-700 dark:text-emerald-400 bg-emerald-100 dark:bg-emerald-900/60'
                                  : 'text-rose-700 dark:text-rose-400 bg-rose-100 dark:bg-rose-900/60'
                              }`}>
                                {item.is_correct ? 'Correct' : 'Needs Review'} ({item.marks_obtained ?? 0}/{item.max_marks ?? 1})
                              </span>
                            </div>

                            {/* Coding breakdown */}
                            {qType === 'programming' && (
                              <div className="space-y-1 pt-1 font-mono text-[11px]">
                                <div className="text-forest-600 dark:text-forest-400">
                                  Language: {item.language} &bull; Tests passed: {item.test_cases_passed}/{item.total_test_cases}
                                </div>
                                {item.student_code && (
                                  <pre className="p-2 rounded bg-forest-950 text-emerald-300 text-[10px] max-h-28 overflow-y-auto whitespace-pre-wrap">
                                    {item.student_code}
                                  </pre>
                                )}
                              </div>
                            )}

                            {/* Written or MCQ breakdown */}
                            {qType !== 'programming' && (
                              <div className="text-[11px] text-forest-600 dark:text-forest-400 space-y-1">
                                <p>Your Answer: <strong className="font-mono text-forest-800 dark:text-forest-200">{item.student_answer || 'None'}</strong></p>
                                {!item.is_correct && item.correct_answer && (
                                  <p className="text-emerald-700 dark:text-emerald-400 font-semibold">
                                    Correct Answer: {item.correct_answer}
                                  </p>
                                )}
                              </div>
                            )}

                            {item.explanation && (
                              <p className="text-[11px] text-forest-500 dark:text-forest-400 italic pt-1 border-t border-forest-100 dark:border-forest-800">
                                Explanation: {item.explanation}
                              </p>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                <button
                  onClick={() => setActiveQuizAssessment(null)}
                  className="px-6 py-2.5 bg-forest-900 text-white font-bold rounded-xl text-xs hover:bg-forest-800 transition-colors shadow-xs"
                >
                  Return to Dashboard
                </button>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default StudentProgress;
