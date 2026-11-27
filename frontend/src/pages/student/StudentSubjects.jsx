import React, { useState, useEffect } from 'react';
import axiosClient from '../../api/axiosClient';
import Modal from '../../components/Modal';
import ConfirmDialog from '../../components/ConfirmDialog';
import TopicMaterialManager from '../../components/TopicMaterialManager';
import UploadMaterialModal from '../../components/UploadMaterialModal';
import CodeEditor from '../../components/CodeEditor';
import TiltCard from '../../components/TiltCard';
import MagneticButton from '../../components/MagneticButton';
import { useToast } from '../../context/ToastContext';
import { useAuth } from '../../context/AuthContext';
import {
  BookOpen,
  Plus,
  Edit2,
  Trash2,
  Sparkles,
  AlertTriangle,
  CheckCircle2,
  ChevronRight,
  ChevronLeft,
  Layers,
  FileText,
  UploadCloud,
  GraduationCap,
  Calendar,
  Info,
  AlertCircle,
  Brain,
  RotateCcw,
  Check,
  Code2,
  Terminal
} from 'lucide-react';

const StudentSubjects = () => {
  const toast = useToast();
  const { user } = useAuth();

  const [subjects, setSubjects] = useState([]);
  const [selectedSubject, setSelectedSubject] = useState(null);
  const [topics, setTopics] = useState([]);
  const [loading, setLoading] = useState(true);

  // Subject Modal State (Create / Edit)
  const [isSubjectModalOpen, setIsSubjectModalOpen] = useState(false);
  const [subjectFormMode, setSubjectFormMode] = useState('create'); // 'create' | 'edit'
  const [subjectFormData, setSubjectFormData] = useState({
    id: null,
    name: '',
    code: '',
    academic_term: '',
    description: ''
  });
  const [savingSubject, setSavingSubject] = useState(false);

  // Topic Modal State (Create / Edit)
  const [isTopicModalOpen, setIsTopicModalOpen] = useState(false);
  const [topicFormMode, setTopicFormMode] = useState('create');
  const [topicFormData, setTopicFormData] = useState({
    id: null,
    name: '',
    difficulty_level: 'intermediate',
    order_index: 1,
    learning_objectives: '',
    description: ''
  });
  const [savingTopic, setSavingTopic] = useState(false);

  // Deletion Confirm Dialog
  const [confirmDialog, setConfirmDialog] = useState({
    isOpen: false,
    title: '',
    message: '',
    onConfirm: null,
    isDanger: true,
    forceOption: false
  });

  // General Upload Material Modal
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);

  // Topic Material View Modal
  const [activeMaterialTopic, setActiveMaterialTopic] = useState(null);

  // Prediction State
  const [predictingTopicId, setPredictingTopicId] = useState(null);
  const [predictionResult, setPredictionResult] = useState(null);
  const [isPredictionModalOpen, setIsPredictionModalOpen] = useState(false);

  // AI Practice Quiz Modal State
  const [isPracticeModalOpen, setIsPracticeModalOpen] = useState(false);
  const [activePracticeTopic, setActivePracticeTopic] = useState(null);
  const [practiceConfig, setPracticeConfig] = useState({
    subject_id: '',
    topic_id: '',
    difficulty: 'Medium',
    question_count: 5,
    question_type: 'mixed'
  });
  const [practiceQuizData, setPracticeQuizData] = useState(null);
  const [currentPracticeIndex, setCurrentPracticeIndex] = useState(0);
  const [practiceAnswers, setPracticeAnswers] = useState({});
  const [practiceResult, setPracticeResult] = useState(null);
  const [practiceError, setPracticeError] = useState(null);
  const [loadingPractice, setLoadingPractice] = useState(false);
  const [submittingPractice, setSubmittingPractice] = useState(false);

  useEffect(() => {
    fetchSubjects();
  }, []);

  const fetchSubjects = async () => {
    setLoading(true);
    try {
      const res = await axiosClient.get('/subjects');
      const data = res.data.subjects || [];
      setSubjects(data);
      if (data.length > 0) {
        // Keep current selected subject if it still exists, else pick first
        const currentId = selectedSubject?.id;
        const exists = data.find((s) => s.id === currentId);
        selectSubject(exists ? exists.id : data[0].id);
      } else {
        setSelectedSubject(null);
        setTopics([]);
      }
    } catch (err) {
      console.error('Error fetching subjects:', err);
    } finally {
      setLoading(false);
    }
  };

  const selectSubject = async (subjectId) => {
    try {
      const res = await axiosClient.get(`/subjects/${subjectId}`);
      setSelectedSubject(res.data.subject);
      setTopics(res.data.subject.topics || []);
    } catch (err) {
      console.error('Error fetching subject details:', err);
    }
  };

  // --- Subject Management ---

  const handleOpenAddSubject = () => {
    setSubjectFormMode('create');
    setSubjectFormData({
      id: null,
      name: '',
      code: '',
      academic_term: '',
      description: ''
    });
    setIsSubjectModalOpen(true);
  };

  const handleOpenEditSubject = (subj) => {
    setSubjectFormMode('edit');
    setSubjectFormData({
      id: subj.id,
      name: subj.name,
      code: subj.code,
      academic_term: subj.academic_term || '',
      description: subj.description || ''
    });
    setIsSubjectModalOpen(true);
  };

  const handleSaveSubject = async (e) => {
    e.preventDefault();
    if (!subjectFormData.name.trim()) {
      toast.warning('Subject name is required.');
      return;
    }

    setSavingSubject(true);
    try {
      if (subjectFormMode === 'create') {
        const res = await axiosClient.post('/subjects', {
          name: subjectFormData.name.trim(),
          code: subjectFormData.code.trim(),
          academic_term: subjectFormData.academic_term.trim(),
          description: subjectFormData.description.trim()
        });
        toast.success('Subject added successfully!');
        setIsSubjectModalOpen(false);
        await fetchSubjects();
        if (res.data?.subject?.id) {
          selectSubject(res.data.subject.id);
        }
      } else {
        await axiosClient.put(`/subjects/${subjectFormData.id}`, {
          name: subjectFormData.name.trim(),
          code: subjectFormData.code.trim(),
          academic_term: subjectFormData.academic_term.trim(),
          description: subjectFormData.description.trim()
        });
        toast.success('Subject updated successfully!');
        setIsSubjectModalOpen(false);
        await fetchSubjects();
        selectSubject(subjectFormData.id);
      }
    } catch (err) {
      if (err.response?.status === 409) {
        toast.error(err.response?.data?.error || 'A subject with this name or code already exists.');
      } else {
        toast.error(err.response?.data?.error || 'Failed to save subject.');
      }
    } finally {
      setSavingSubject(false);
    }
  };

  const handleDeleteSubject = (subj) => {
    setConfirmDialog({
      isOpen: true,
      title: `Delete Subject: ${subj.name}`,
      message: `Are you sure you want to delete '${subj.name}'? This will remove all associated study topics and uploaded notes.`,
      isDanger: true,
      onConfirm: async (force = false) => {
        try {
          await axiosClient.delete(`/subjects/${subj.id}${force ? '?force=true' : ''}`);
          toast.success(`Subject '${subj.name}' deleted.`);
          setConfirmDialog((prev) => ({ ...prev, isOpen: false }));
          await fetchSubjects();
        } catch (err) {
          if (err.response?.data?.has_linked_records) {
            setConfirmDialog({
              isOpen: true,
              title: 'Linked Records Detected',
              message: err.response.data.error,
              isDanger: true,
              forceOption: true,
              onConfirm: () => handleDeleteSubjectForce(subj.id)
            });
          } else {
            toast.error(err.response?.data?.error || 'Failed to delete subject.');
          }
        }
      }
    });
  };

  const handleDeleteSubjectForce = async (subjId) => {
    try {
      await axiosClient.delete(`/subjects/${subjId}?force=true`);
      toast.success('Subject and linked records deleted.');
      setConfirmDialog((prev) => ({ ...prev, isOpen: false }));
      await fetchSubjects();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to delete subject.');
    }
  };

  // --- Topic Management ---

  const handleOpenAddTopic = () => {
    if (!selectedSubject) return;
    setTopicFormMode('create');
    setTopicFormData({
      id: null,
      name: '',
      difficulty_level: 'intermediate',
      order_index: topics.length + 1,
      learning_objectives: '',
      description: ''
    });
    setIsTopicModalOpen(true);
  };

  const handleOpenEditTopic = (topic) => {
    setTopicFormMode('edit');
    setTopicFormData({
      id: topic.id,
      name: topic.name,
      difficulty_level: topic.difficulty_level || 'intermediate',
      order_index: topic.order_index || 1,
      learning_objectives: topic.learning_objectives || '',
      description: topic.description || ''
    });
    setIsTopicModalOpen(true);
  };

  const handleSaveTopic = async (e) => {
    e.preventDefault();
    if (!topicFormData.name.trim()) {
      toast.warning('Topic name is required.');
      return;
    }

    setSavingTopic(true);
    try {
      if (topicFormMode === 'create') {
        await axiosClient.post(`/subjects/${selectedSubject.id}/topics`, {
          name: topicFormData.name.trim(),
          difficulty_level: topicFormData.difficulty_level,
          order_index: topicFormData.order_index,
          learning_objectives: topicFormData.learning_objectives.trim(),
          description: topicFormData.description.trim()
        });
        toast.success('Topic added to subject!');
      } else {
        await axiosClient.put(`/subjects/topics/${topicFormData.id}`, {
          name: topicFormData.name.trim(),
          difficulty_level: topicFormData.difficulty_level,
          order_index: topicFormData.order_index,
          learning_objectives: topicFormData.learning_objectives.trim(),
          description: topicFormData.description.trim()
        });
        toast.success('Topic updated successfully!');
      }
      setIsTopicModalOpen(false);
      selectSubject(selectedSubject.id);
    } catch (err) {
      if (err.response?.status === 409) {
        toast.error(err.response?.data?.error || 'A topic with this name already exists in this subject.');
      } else {
        toast.error(err.response?.data?.error || 'Failed to save topic.');
      }
    } finally {
      setSavingTopic(false);
    }
  };

  const handleDeleteTopic = (topic) => {
    setConfirmDialog({
      isOpen: true,
      title: `Delete Topic: ${topic.name}`,
      message: `Are you sure you want to remove '${topic.name}'?`,
      isDanger: true,
      onConfirm: async () => {
        try {
          await axiosClient.delete(`/subjects/topics/${topic.id}`);
          toast.success(`Topic '${topic.name}' removed.`);
          setConfirmDialog((prev) => ({ ...prev, isOpen: false }));
          if (activeMaterialTopic?.id === topic.id) {
            setActiveMaterialTopic(null);
          }
          if (predictionResult?.topic_id === topic.id) {
            setPredictionResult(null);
            setIsPredictionModalOpen(false);
          }
          selectSubject(selectedSubject.id);
        } catch (err) {
          toast.error(err.response?.data?.error || 'Failed to delete topic.');
        }
      }
    });
  };

  // --- Run ML Prediction ---

  const handleRunPrediction = async (topicId) => {
    setPredictingTopicId(topicId);
    try {
      const res = await axiosClient.post('/predictions/predict', { topic_id: topicId });
      setPredictionResult(res.data.prediction);
      setIsPredictionModalOpen(true);
      toast.success('AI difficulty evaluation generated!');
    } catch (err) {
      if (err.response?.status === 422) {
        toast.warning(err.response?.data?.error || 'Insufficient assessment data recorded for this topic yet.');
      } else {
        toast.error(err.response?.data?.error || 'Failed to generate prediction. Check if ML model is trained.');
      }
    } finally {
      setPredictingTopicId(null);
    }
  };

  // --- AI Practice Quiz Handlers ---
  const handleOpenPracticeQuiz = (topic) => {
    setActivePracticeTopic(topic);
    setPracticeConfig({
      subject_id: selectedSubject?.id || '',
      topic_id: topic.id,
      difficulty: 'Medium',
      question_count: 5,
      question_type: 'mixed'
    });
    setPracticeQuizData(null);
    setPracticeResult(null);
    setPracticeError(null);
    setPracticeAnswers({});
    setCurrentPracticeIndex(0);
    setIsPracticeModalOpen(true);
  };

  const handleGeneratePracticeQuiz = async () => {
    if (!practiceConfig.topic_id || !practiceConfig.subject_id) {
      toast.error('Please select both a subject and a topic.');
      return;
    }
    setLoadingPractice(true);
    setPracticeError(null);
    setPracticeQuizData(null);
    setPracticeResult(null);
    setPracticeAnswers({});
    setCurrentPracticeIndex(0);
    try {
      const res = await axiosClient.post('/assessments/practice-quiz', {
        topic_id: practiceConfig.topic_id,
        subject_id: practiceConfig.subject_id,
        difficulty: practiceConfig.difficulty,
        question_count: parseInt(practiceConfig.question_count),
        question_type: practiceConfig.question_type || 'mixed'
      });
      setPracticeQuizData(res.data);
      // Prepopulate starter code for coding questions
      const initAnswers = {};
      (res.data.questions || []).forEach((q) => {
        if (q.question_type === 'programming') {
          initAnswers[String(q.id)] = {
            language: 'python',
            code: q.starter_code?.python || ''
          };
        }
      });
      setPracticeAnswers(initAnswers);
      toast.success(`Generated ${res.data.question_count} practice questions!`);
    } catch (err) {
      const category = err.response?.data?.category || 'AI_QUIZ_ERROR';
      const errorMsg = err.response?.data?.error || 'Unable to generate quiz. Please try again.';
      setPracticeError({ category, message: errorMsg });
      toast.error(errorMsg);
    } finally {
      setLoadingPractice(false);
    }
  };

  const handleRunPracticeCode = async ({ language, code, customInput }) => {
    if (!practiceQuizData?.session_id) return null;
    const currentQ = practiceQuizData.questions[currentPracticeIndex];
    const res = await axiosClient.post('/assessments/practice-quiz/run-code', {
      session_id: practiceQuizData.session_id,
      question_id: currentQ.id,
      language,
      code,
      custom_input: customInput
    });
    return res.data;
  };

  const handleSubmitPracticeQuiz = async (e) => {
    e.preventDefault();
    if (!practiceQuizData?.session_id) {
      toast.error('Active quiz session not found.');
      return;
    }
    setSubmittingPractice(true);
    try {
      const res = await axiosClient.post('/assessments/practice-quiz/submit', {
        session_id: practiceQuizData.session_id,
        answers: practiceAnswers,
        study_time_minutes: 15
      });
      setPracticeResult(res.data);
      toast.success(res.data.message || 'Practice quiz evaluated!');
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to evaluate practice quiz.');
    } finally {
      setSubmittingPractice(false);
    }
  };

  const getDifficultyBadge = (difficulty) => {
    switch (difficulty) {
      case 'High':
        return 'bg-rose-100 text-rose-800 dark:bg-rose-950/60 dark:text-rose-300 border-rose-200 dark:border-rose-800';
      case 'Moderate':
        return 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300 border-amber-200 dark:border-amber-800';
      case 'Low':
      default:
        return 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800';
    }
  };

  const isOwner = selectedSubject && (selectedSubject.student_id === user?.id || selectedSubject.is_student_created);

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-6">
      {/* Top Header Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold font-serif text-forest-950 dark:text-forest-100 tracking-tight">
            My Subjects & Curriculum
          </h1>
          <p className="text-xs sm:text-sm text-forest-600 dark:text-forest-400 mt-1 max-w-2xl">
            Manually enter the subjects you study, organize topic modules, upload learning materials for NLP content analysis, and evaluate your AI difficulty rating.
          </p>
        </div>

        <div className="flex items-center space-x-3 shrink-0">
          <MagneticButton
            as="button"
            pullDistance={3}
            onClick={() => setIsUploadModalOpen(true)}
            className="px-4 py-2.5 bg-white dark:bg-forest-900 border border-forest-200 dark:border-forest-750 text-forest-800 dark:text-forest-200 hover:bg-forest-50 dark:hover:bg-forest-800/80 rounded-xl text-xs sm:text-sm font-semibold transition-all shadow-xs flex items-center space-x-2 cursor-pointer"
          >
            <UploadCloud className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
            <span>Upload Learning Material</span>
          </MagneticButton>

          <MagneticButton
            as="button"
            pullDistance={3}
            onClick={handleOpenAddSubject}
            className="px-4 py-2.5 bg-gradient-to-r from-emerald-700 to-forest-800 hover:from-emerald-600 hover:to-forest-700 text-white rounded-xl text-xs sm:text-sm font-bold shadow-xs transition-all flex items-center space-x-1.5 cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>Add Subject</span>
          </MagneticButton>
        </div>
      </div>

      {/* Empty State */}
      {!loading && subjects.length === 0 && (
        <div className="bg-white dark:bg-forest-950 rounded-3xl border border-dashed border-forest-200 dark:border-forest-800 p-8 sm:p-12 text-center max-w-xl mx-auto my-8 shadow-xs">
          <div className="w-14 h-14 rounded-2xl bg-emerald-50 dark:bg-forest-900 border border-emerald-200 dark:border-forest-750 flex items-center justify-center mx-auto mb-4 text-emerald-700 dark:text-emerald-400">
            <BookOpen className="w-7 h-7" />
          </div>
          <h3 className="text-lg font-bold font-serif text-forest-950 dark:text-forest-100">
            No subjects created yet. Click Add Subject to create your first subject.
          </h3>
          <p className="text-xs sm:text-sm text-forest-600 dark:text-forest-400 mt-2 max-w-md mx-auto">
            You have not added any subjects yet. Click "Add Subject" to create your first subject and start organizing syllabus topics and study notes.
          </p>
          <div className="mt-5">
            <button
              onClick={handleOpenAddSubject}
              className="px-5 py-2.5 bg-emerald-700 hover:bg-emerald-600 text-white text-xs sm:text-sm font-bold rounded-xl shadow-xs inline-flex items-center space-x-2"
            >
              <Plus className="w-4 h-4" />
              <span>Add Subject</span>
            </button>
          </div>
        </div>
      )}

      {/* Subject Tabs */}
      {subjects.length > 0 && (
        <div className="flex space-x-2 border-b border-forest-200 dark:border-forest-800/80 overflow-x-auto pb-2 scrollbar-thin">
          {subjects.map((sub) => {
            const isStudentSub = sub.student_id === user?.id || sub.is_student_created;
            const sourceLabel = isStudentSub
              ? '(Self-Created)'
              : (sub.instructor_name ? `(Assigned by ${sub.instructor_name})` : '(Assigned by Mentor)');
            return (
              <button
                key={sub.id}
                onClick={() => selectSubject(sub.id)}
                className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold whitespace-nowrap transition-all flex items-center space-x-2 cursor-pointer ${
                  selectedSubject?.id === sub.id
                    ? 'bg-emerald-700 text-white shadow-xs'
                    : 'bg-white dark:bg-forest-950 text-forest-700 dark:text-forest-300 border border-forest-200 dark:border-forest-800 hover:bg-forest-50 dark:hover:bg-forest-900/50'
                }`}
              >
                <span className="font-mono text-xs opacity-80">{sub.code}:</span>
                <span>{sub.name}</span>
                <span className={`text-[10px] px-2 py-0.5 rounded font-bold ${
                  selectedSubject?.id === sub.id
                    ? 'bg-emerald-800 text-emerald-200'
                    : 'bg-forest-100 text-forest-700 dark:bg-forest-900 dark:text-gold-300'
                }`}>
                  {sourceLabel}
                </span>
              </button>
            );
          })}
        </div>
      )}

      {/* Selected Subject Overview & Actions */}
      {selectedSubject && (
        <div className="space-y-6">
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 sm:p-6 shadow-xs">
            <div className="flex flex-col sm:flex-row justify-between items-start gap-4">
              <div className="space-y-2 max-w-2xl">
                <div className="flex items-center space-x-2 flex-wrap gap-y-1">
                  <span className="text-xs font-bold text-emerald-800 dark:text-gold-400 bg-forest-100/70 dark:bg-forest-900 px-2.5 py-0.5 rounded-md border border-forest-200 dark:border-forest-800">
                    {selectedSubject.code}
                  </span>
                  {selectedSubject.academic_term && (
                    <span className="text-xs font-semibold text-forest-700 dark:text-forest-300 bg-forest-50 dark:bg-forest-900/40 px-2.5 py-0.5 rounded-md border border-forest-200 dark:border-forest-800 flex items-center space-x-1">
                      <Calendar className="w-3 h-3 text-forest-400" />
                      <span>{selectedSubject.academic_term}</span>
                    </span>
                  )}
                  <span className="text-[11px] font-bold px-2 py-0.5 rounded-md bg-forest-100/60 dark:bg-forest-900 text-forest-700 dark:text-forest-300">
                    {isOwner
                      ? '(Self-Created)'
                      : (selectedSubject.instructor_name ? `(Assigned by ${selectedSubject.instructor_name})` : '(Assigned by Mentor)')}
                  </span>
                </div>

                <h2 className="text-xl sm:text-2xl font-bold font-serif text-forest-950 dark:text-forest-100">
                  {selectedSubject.name}
                </h2>
                <p className="text-xs sm:text-sm text-forest-600 dark:text-forest-400 leading-relaxed">
                  {selectedSubject.description || 'No subject description provided.'}
                </p>
              </div>

              {/* Actions for this subject */}
              <div className="flex items-center space-x-2 w-full sm:w-auto justify-end shrink-0 flex-wrap gap-y-2">
                <button
                  onClick={() => setIsUploadModalOpen(true)}
                  className="px-3.5 py-2 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300 rounded-xl text-xs font-semibold border border-emerald-200 dark:border-emerald-800 transition-colors flex items-center space-x-1.5 cursor-pointer"
                >
                  <UploadCloud className="w-3.5 h-3.5 text-emerald-600" />
                  <span>Upload Material</span>
                </button>

                {isOwner && (
                  <>
                    <button
                      onClick={() => handleOpenEditSubject(selectedSubject)}
                      className="px-3 py-2 bg-white dark:bg-forest-900 border border-forest-200 dark:border-forest-750 text-forest-700 dark:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-800 rounded-xl text-xs font-semibold transition-colors flex items-center space-x-1.5 cursor-pointer"
                      title="Edit Subject"
                    >
                      <Edit2 className="w-3.5 h-3.5" />
                      <span>Edit</span>
                    </button>

                    <button
                      onClick={() => handleDeleteSubject(selectedSubject)}
                      className="px-3 py-2 bg-white dark:bg-forest-900 border border-rose-200 dark:border-rose-900/50 text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30 rounded-xl text-xs font-semibold transition-colors flex items-center space-x-1.5 cursor-pointer"
                      title="Delete Subject"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                      <span>Delete</span>
                    </button>

                    <button
                      onClick={handleOpenAddTopic}
                      className="px-3.5 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-bold transition-colors flex items-center space-x-1.5 shadow-xs cursor-pointer"
                    >
                      <Plus className="w-3.5 h-3.5" />
                      <span>Add Topic</span>
                    </button>
                  </>
                )}
              </div>
            </div>
          </div>

          {/* Topics List Header & Grid */}
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="text-base sm:text-lg font-bold font-serif text-forest-950 dark:text-forest-100 flex items-center space-x-2">
                <Layers className="w-5 h-5 text-emerald-600 dark:text-gold-400" />
                <span>Syllabus Topics & Study Materials ({topics.length})</span>
              </h3>

              {isOwner && (
                <button
                  onClick={handleOpenAddTopic}
                  className="text-xs font-bold text-emerald-700 dark:text-emerald-400 hover:underline flex items-center space-x-1 cursor-pointer"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>Add Topic Module</span>
                </button>
              )}
            </div>

            {topics.length === 0 ? (
              <div className="p-8 sm:p-10 bg-white dark:bg-forest-950 rounded-2xl border border-dashed border-forest-200 dark:border-forest-800 text-center">
                <Layers className="w-8 h-8 text-forest-300 dark:text-forest-700 mx-auto mb-2" />
                <p className="text-sm font-semibold text-forest-800 dark:text-forest-200">
                  No topics added to this subject yet.
                </p>
                <p className="text-xs text-forest-500 dark:text-forest-400 mt-1">
                  Add topics to organize lecture notes, upload study files, and evaluate difficulty.
                </p>
                {isOwner && (
                  <button
                    onClick={handleOpenAddTopic}
                    className="mt-4 px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white text-xs font-bold rounded-xl shadow-xs inline-flex items-center space-x-1.5 cursor-pointer"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>Add First Topic</span>
                  </button>
                )}
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-3 sm:gap-4">
                {topics.map((t, idx) => (
                  <TiltCard key={t.id} maxTilt={3}>
                    <div
                      className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-4 sm:p-5 shadow-xs hover:border-emerald-500/50 transition-all flex flex-col md:flex-row justify-between items-start md:items-center gap-4"
                    >
                      <div className="space-y-1.5 max-w-2xl">
                        <div className="flex items-center space-x-2 flex-wrap gap-y-1">
                          <span className="h-6 w-6 rounded-full bg-forest-100 dark:bg-forest-900 text-forest-800 dark:text-forest-200 font-bold text-xs flex items-center justify-center border border-forest-200 dark:border-forest-800">
                            {t.order_index || idx + 1}
                          </span>
                          <h4 className="text-base font-bold text-forest-950 dark:text-forest-100">{t.name}</h4>
                          <span className={`capitalize text-[11px] font-semibold px-2 py-0.5 rounded border ${getDifficultyBadge(t.difficulty_level)}`}>
                            {t.difficulty_level}
                          </span>
                        </div>

                        {t.description && (
                          <p className="text-xs text-forest-600 dark:text-forest-400">{t.description}</p>
                        )}

                        {t.learning_objectives && (
                          <div className="text-xs text-forest-500 dark:text-forest-400 flex items-start space-x-1.5 mt-1">
                            <FileText className="w-3.5 h-3.5 mt-0.5 text-forest-400 shrink-0" />
                            <span>Objectives: {t.learning_objectives}</span>
                          </div>
                        )}
                      </div>

                      <div className="flex items-center space-x-2 shrink-0 flex-wrap gap-y-2">
                        <button
                          onClick={() => setActiveMaterialTopic(t)}
                          className="px-3 py-2 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300 text-xs font-semibold rounded-xl border border-emerald-200 dark:border-emerald-800 flex items-center space-x-1.5 transition-colors cursor-pointer"
                          title="View and upload study documents & content analysis"
                        >
                          <FileText className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
                          <span>Materials & Notes</span>
                        </button>

                        <button
                          onClick={() => handleOpenPracticeQuiz(t)}
                          className="px-3 py-2 bg-forest-100 hover:bg-forest-200 text-forest-900 dark:bg-forest-900 dark:text-gold-300 dark:border-forest-750 text-xs font-semibold rounded-xl border border-forest-200 flex items-center space-x-1.5 transition-colors cursor-pointer"
                          title="Take an AI practice quiz with instant explanations"
                        >
                          <Sparkles className="w-3.5 h-3.5 text-gold-500" />
                          <span>AI Practice Quiz</span>
                        </button>

                        <MagneticButton
                          as="button"
                          pullDistance={3}
                          onClick={() => handleRunPrediction(t.id)}
                          disabled={predictingTopicId === t.id}
                          className="px-4 py-2 bg-gold-500 hover:bg-gold-400 text-forest-950 text-xs font-bold rounded-xl shadow-xs flex items-center space-x-1.5 transition-colors disabled:opacity-50 cursor-pointer"
                        >
                          <Sparkles className="w-4 h-4 text-forest-950" />
                          <span>{predictingTopicId === t.id ? 'Evaluating...' : 'Predict Difficulty'}</span>
                        </MagneticButton>

                        {isOwner && (
                          <>
                            <button
                              onClick={() => handleOpenEditTopic(t)}
                              className="p-2 text-forest-500 hover:text-emerald-700 dark:hover:text-emerald-400 rounded-lg hover:bg-forest-50 dark:hover:bg-forest-900 transition-colors cursor-pointer"
                              title="Edit Topic"
                            >
                              <Edit2 className="w-3.5 h-3.5" />
                            </button>
                            <button
                              onClick={() => handleDeleteTopic(t)}
                              className="p-2 text-forest-500 hover:text-rose-600 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/30 transition-colors cursor-pointer"
                              title="Delete Topic"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                  </TiltCard>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Add / Edit Subject Modal */}
      <Modal
        isOpen={isSubjectModalOpen}
        onClose={() => setIsSubjectModalOpen(false)}
        title={subjectFormMode === 'create' ? 'Add Subject to Study Plan' : 'Edit Subject Details'}
        maxWidth="max-w-lg"
      >
        <form onSubmit={handleSaveSubject} className="space-y-4">
          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Subject Name *
            </label>
            <input
              type="text"
              value={subjectFormData.name}
              onChange={(e) => setSubjectFormData({ ...subjectFormData, name: e.target.value })}
              placeholder="e.g. Distributed Operating Systems"
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              required
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Course Code (Optional)
              </label>
              <input
                type="text"
                value={subjectFormData.code}
                onChange={(e) => setSubjectFormData({ ...subjectFormData, code: e.target.value.toUpperCase() })}
                placeholder="Auto-generated if blank"
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm font-mono focus:ring-2 focus:ring-emerald-600 focus:outline-none uppercase"
              />
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Semester / Term (Optional)
              </label>
              <input
                type="text"
                value={subjectFormData.academic_term}
                onChange={(e) => setSubjectFormData({ ...subjectFormData, academic_term: e.target.value })}
                placeholder="e.g. Fall 2026"
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Description (Optional)
            </label>
            <textarea
              rows={3}
              value={subjectFormData.description}
              onChange={(e) => setSubjectFormData({ ...subjectFormData, description: e.target.value })}
              placeholder="Key concepts, goals, and focus areas for this course..."
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
            />
          </div>

          <div className="flex justify-end space-x-3 pt-3 border-t border-forest-100 dark:border-forest-800">
            <button
              type="button"
              onClick={() => setIsSubjectModalOpen(false)}
              className="px-4 py-2 rounded-xl text-sm font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-100 dark:hover:bg-forest-900"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={savingSubject}
              className="px-5 py-2 rounded-xl text-sm font-bold text-white bg-emerald-700 hover:bg-emerald-600 shadow-xs disabled:opacity-50"
            >
              {savingSubject ? 'Saving...' : (subjectFormMode === 'create' ? 'Save Subject' : 'Update Subject')}
            </button>
          </div>
        </form>
      </Modal>

      {/* Add / Edit Topic Modal */}
      <Modal
        isOpen={isTopicModalOpen}
        onClose={() => setIsTopicModalOpen(false)}
        title={topicFormMode === 'create' ? `Add Topic to ${selectedSubject?.name || 'Subject'}` : 'Edit Topic Module'}
        maxWidth="max-w-lg"
      >
        <form onSubmit={handleSaveTopic} className="space-y-4">
          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Topic Name *
            </label>
            <input
              type="text"
              value={topicFormData.name}
              onChange={(e) => setTopicFormData({ ...topicFormData, name: e.target.value })}
              placeholder="e.g. Memory Hierarchy and Cache Coherence"
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              required
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Difficulty Level
              </label>
              <select
                value={topicFormData.difficulty_level}
                onChange={(e) => setTopicFormData({ ...topicFormData, difficulty_level: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              >
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Module Order
              </label>
              <input
                type="number"
                min="1"
                value={topicFormData.order_index}
                onChange={(e) => setTopicFormData({ ...topicFormData, order_index: parseInt(e.target.value) || 1 })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Learning Objectives (Optional)
            </label>
            <input
              type="text"
              value={topicFormData.learning_objectives}
              onChange={(e) => setTopicFormData({ ...topicFormData, learning_objectives: e.target.value })}
              placeholder="e.g. Understand snooping protocols and false sharing"
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Description (Optional)
            </label>
            <textarea
              rows={2}
              value={topicFormData.description}
              onChange={(e) => setTopicFormData({ ...topicFormData, description: e.target.value })}
              placeholder="Summary of module coverage..."
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
            />
          </div>

          <div className="flex justify-end space-x-3 pt-3 border-t border-forest-100 dark:border-forest-800">
            <button
              type="button"
              onClick={() => setIsTopicModalOpen(false)}
              className="px-4 py-2 rounded-xl text-sm font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-100 dark:hover:bg-forest-900"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={savingTopic}
              className="px-5 py-2 rounded-xl text-sm font-bold text-white bg-emerald-700 hover:bg-emerald-600 shadow-xs disabled:opacity-50"
            >
              {savingTopic ? 'Saving...' : (topicFormMode === 'create' ? 'Add Topic' : 'Update Topic')}
            </button>
          </div>
        </form>
      </Modal>

      {/* Upload Material Modal */}
      <UploadMaterialModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        initialSubjectId={selectedSubject?.id}
        onUploadSuccess={() => {
          if (selectedSubject) selectSubject(selectedSubject.id);
        }}
      />

      {/* Materials & Analysis Modal */}
      <Modal
        isOpen={Boolean(activeMaterialTopic)}
        onClose={() => setActiveMaterialTopic(null)}
        title={`Topic Materials & NLP Analysis: ${activeMaterialTopic?.name || ''}`}
        maxWidth="max-w-4xl"
      >
        {activeMaterialTopic && (
          <TopicMaterialManager
            topicId={activeMaterialTopic.id}
            topicName={activeMaterialTopic.name}
            canManage={true}
          />
        )}
      </Modal>

      {/* Prediction Result Modal */}
      <Modal
        isOpen={isPredictionModalOpen}
        onClose={() => setIsPredictionModalOpen(false)}
        title="AI Difficulty Prediction Result"
        maxWidth="max-w-2xl"
      >
        {predictionResult && (
          <div className="space-y-6">
            <div className="p-4 rounded-xl bg-forest-50/60 dark:bg-forest-900 border border-forest-200 dark:border-forest-750 flex items-center justify-between">
              <div>
                <p className="text-xs text-forest-500 uppercase font-semibold">Evaluated Topic</p>
                <h4 className="text-base font-bold text-forest-950 dark:text-forest-100">{predictionResult.topic_name}</h4>
                <p className="text-xs text-forest-500">{predictionResult.subject_name}</p>
              </div>

              <div className="text-right">
                <span className={`px-3 py-1 rounded-full text-xs font-bold border ${getDifficultyBadge(predictionResult.predicted_difficulty)}`}>
                  {predictionResult.predicted_difficulty} Predicted Difficulty
                </span>
                <p className="text-xs text-forest-500 mt-1">
                  Severity Score: {Math.round(predictionResult.difficulty_score * 100)}%
                </p>
              </div>
            </div>

            {/* Model Probabilities Bar */}
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-forest-500 mb-2">
                Prediction Confidence Breakdown
              </p>
              <div className="grid grid-cols-3 gap-3">
                <div className="p-3 rounded-xl bg-emerald-50 dark:bg-forest-900 border border-emerald-100 dark:border-forest-750 text-center">
                  <p className="text-xs font-semibold text-emerald-800 dark:text-emerald-300">Low</p>
                  <p className="text-lg font-bold text-emerald-700 dark:text-emerald-400">
                    {Math.round(predictionResult.probability_low * 100)}%
                  </p>
                </div>
                <div className="p-3 rounded-xl bg-amber-50 dark:bg-forest-900 border border-amber-100 dark:border-forest-750 text-center">
                  <p className="text-xs font-semibold text-amber-800 dark:text-amber-300">Moderate</p>
                  <p className="text-lg font-bold text-amber-700 dark:text-amber-400">
                    {Math.round(predictionResult.probability_moderate * 100)}%
                  </p>
                </div>
                <div className="p-3 rounded-xl bg-rose-50 dark:bg-forest-900 border border-rose-100 dark:border-forest-750 text-center">
                  <p className="text-xs font-semibold text-rose-800 dark:text-rose-300">High</p>
                  <p className="text-lg font-bold text-rose-700 dark:text-rose-400">
                    {Math.round(predictionResult.probability_high * 100)}%
                  </p>
                </div>
              </div>
            </div>

            {/* Contributing Factors */}
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-forest-500 mb-2">
                Contributing Academic Risk Factors
              </p>
              <div className="space-y-2">
                {predictionResult.contributing_factors?.map((f, i) => (
                  <div key={i} className="p-3 rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-xs flex items-start space-x-2">
                    <span className={`px-2 py-0.5 rounded font-semibold text-[10px] shrink-0 ${
                      f.impact === 'High Risk' ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300' : 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                    }`}>
                      {f.impact}
                    </span>
                    <span className="text-forest-700 dark:text-forest-300">{f.description}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Recommendations */}
            {predictionResult.recommendations && predictionResult.recommendations.length > 0 && (
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-forest-500 mb-2">
                  Targeted Learning Recommendations
                </p>
                <div className="space-y-2">
                  {predictionResult.recommendations.map((r, i) => (
                    <div key={i} className="p-3 rounded-xl bg-forest-50 dark:bg-forest-900 border border-forest-200 dark:border-forest-750 text-xs">
                      <p className="font-semibold text-emerald-900 dark:text-emerald-300">{r.suggested_action}</p>
                      <p className="text-forest-600 dark:text-forest-400 mt-0.5">{r.reason}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="text-right pt-3 border-t border-forest-100 dark:border-forest-800">
              <button
                onClick={() => setIsPredictionModalOpen(false)}
                className="px-4 py-2 bg-forest-900 text-white rounded-xl text-xs font-semibold hover:bg-forest-800"
              >
                Close Window
              </button>
            </div>
          </div>
        )}
      </Modal>

      {/* AI Practice Quiz Modal */}
      <Modal
        isOpen={isPracticeModalOpen}
        onClose={() => setIsPracticeModalOpen(false)}
        maxWidth="max-w-4xl"
        title={
          practiceResult
            ? `Quiz Results: ${practiceResult.topic_name || activePracticeTopic?.name || 'Topic'}`
            : practiceQuizData
            ? `AI Practice Quiz: ${practiceQuizData.topic_name || activePracticeTopic?.name || 'Topic'}`
            : `Generate AI Practice Quiz: ${activePracticeTopic?.name || 'Topic'}`
        }
      >
        {loadingPractice ? (
          <div className="p-8 text-center space-y-4">
            <div className="w-12 h-12 border-4 border-emerald-600 border-t-transparent rounded-full animate-spin mx-auto" />
            <div>
              <h4 className="text-sm font-bold font-serif text-forest-950 dark:text-forest-100 flex items-center justify-center space-x-1.5">
                <Sparkles className="w-4 h-4 text-gold-500 animate-pulse" />
                <span>Generating Practice Questions with AI...</span>
              </h4>
              <p className="text-xs text-forest-500 mt-1 max-w-sm mx-auto">
                Synthesizing university-level questions, written prompts, coding challenges, and pedagogical explanations for <strong>{activePracticeTopic?.name}</strong>.
              </p>
            </div>
          </div>
        ) : !practiceQuizData ? (
          /* Step 1: Quiz Configuration */
          <div className="space-y-4">
            <div className="p-3.5 bg-forest-50/70 dark:bg-forest-900/40 rounded-xl border border-forest-200/80 dark:border-forest-800 text-xs space-y-1">
              <div className="flex items-center space-x-2 text-forest-900 dark:text-forest-100 font-semibold">
                <Brain className="w-4 h-4 text-emerald-600 dark:text-gold-400" />
                <span>Smart Practice Quiz Generation</span>
              </div>
              <p className="text-forest-600 dark:text-forest-400 text-[11px]">
                Generate custom practice questions (MCQ, Short Answer, Descriptive, and Coding) tailored to your topic. Self-directed practice does not affect formal course GPA.
              </p>
            </div>

            {/* Error Category Banner */}
            {practiceError && (
              <div className="p-3.5 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 rounded-xl space-y-2 text-xs text-rose-800 dark:text-rose-200">
                <div className="flex items-center space-x-2">
                  <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
                  <span className="font-bold">Generation Error</span>
                  <span className="font-mono text-[10px] bg-rose-200/60 dark:bg-rose-900 px-1.5 py-0.5 rounded">
                    {practiceError.category}
                  </span>
                </div>
                <p className="text-[11px] text-rose-700 dark:text-rose-300">
                  {practiceError.message}
                </p>
                <div className="pt-1">
                  <button
                    type="button"
                    onClick={handleGeneratePracticeQuiz}
                    className="px-3 py-1 bg-rose-200 hover:bg-rose-300 dark:bg-rose-900 text-rose-950 dark:text-rose-100 rounded-lg text-xs font-semibold flex items-center space-x-1"
                  >
                    <RotateCcw className="w-3 h-3" />
                    <span>Retry Generation</span>
                  </button>
                </div>
              </div>
            )}

            <div className="space-y-3.5">
              {/* Question Format / Type Selection */}
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1.5">
                  Question Format
                </label>
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-xs font-semibold">
                  {[
                    { id: 'mixed', label: 'Mixed Format', desc: 'MCQ + Written + Code' },
                    { id: 'mcq', label: 'MCQ Only', desc: 'Multiple Choice' },
                    { id: 'short_answer', label: 'Short Answer', desc: 'Conceptual terms' },
                    { id: 'descriptive', label: 'Descriptive', desc: 'In-depth analysis' },
                    { id: 'programming', label: 'Coding Only', desc: 'Hands-on editor' }
                  ].map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setPracticeConfig({ ...practiceConfig, question_type: item.id })}
                      className={`p-2.5 rounded-xl border text-left transition-all ${
                        practiceConfig.question_type === item.id
                          ? 'bg-emerald-700 text-white border-emerald-700 shadow-xs'
                          : 'bg-white dark:bg-forest-950 text-forest-700 dark:text-forest-300 border-forest-200 dark:border-forest-800 hover:bg-forest-50 dark:hover:bg-forest-900'
                      }`}
                    >
                      <span className="block font-bold text-xs">{item.label}</span>
                      <span className={`block text-[10px] mt-0.5 ${practiceConfig.question_type === item.id ? 'text-emerald-100' : 'text-forest-500'}`}>
                        {item.desc}
                      </span>
                    </button>
                  ))}
                </div>
              </div>

              {/* Subject & Topic Confirmation */}
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                  Curriculum Topic
                </label>
                <select
                  value={practiceConfig.topic_id}
                  onChange={(e) => {
                    const top = topics.find((t) => String(t.id) === e.target.value);
                    setPracticeConfig({ ...practiceConfig, topic_id: e.target.value });
                    if (top) setActivePracticeTopic(top);
                  }}
                  className="w-full px-3 py-2 rounded-xl border border-forest-200 dark:border-forest-750 text-xs bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-1 focus:ring-emerald-600"
                >
                  {topics.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name} ({t.difficulty_level || 'Intermediate'})
                    </option>
                  ))}
                </select>
              </div>

              {/* Difficulty Selection */}
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                  Difficulty Level
                </label>
                <div className="grid grid-cols-3 gap-2">
                  {['Easy', 'Medium', 'Hard'].map((diff) => (
                    <button
                      key={diff}
                      type="button"
                      onClick={() => setPracticeConfig({ ...practiceConfig, difficulty: diff })}
                      className={`py-2 px-3 text-xs font-semibold rounded-xl border transition-all ${
                        practiceConfig.difficulty === diff
                          ? 'bg-emerald-700 text-white border-emerald-700 shadow-xs'
                          : 'bg-white dark:bg-forest-950 text-forest-700 dark:text-forest-300 border-forest-200 dark:border-forest-800 hover:bg-forest-50'
                      }`}
                    >
                      {diff}
                    </button>
                  ))}
                </div>
              </div>

              {/* Question Count Selection */}
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                  Question Count
                </label>
                <div className="grid grid-cols-3 gap-2">
                  {[3, 5, 10].map((num) => (
                    <button
                      key={num}
                      type="button"
                      onClick={() => setPracticeConfig({ ...practiceConfig, question_count: num })}
                      className={`py-2 px-3 text-xs font-semibold rounded-xl border transition-all ${
                        practiceConfig.question_count === num
                          ? 'bg-emerald-700 text-white border-emerald-700 shadow-xs'
                          : 'bg-white dark:bg-forest-950 text-forest-700 dark:text-forest-300 border-forest-200 dark:border-forest-800 hover:bg-forest-50'
                      }`}
                    >
                      {num} Questions
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div className="flex justify-between items-center pt-3 border-t border-forest-100 dark:border-forest-800">
              <button
                type="button"
                onClick={() => setIsPracticeModalOpen(false)}
                className="px-3.5 py-1.5 rounded-xl text-xs font-semibold text-forest-700 hover:bg-forest-100"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleGeneratePracticeQuiz}
                disabled={loadingPractice}
                className="px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white font-bold rounded-xl text-xs flex items-center space-x-1.5 shadow-xs disabled:opacity-50 cursor-pointer"
              >
                <Sparkles className="w-4 h-4 text-gold-300" />
                <span>Generate Practice Quiz</span>
              </button>
            </div>
          </div>
        ) : !practiceResult ? (
          /* Step 2: Taking the Quiz with Single-Question Navigation */
          (() => {
            const questions = practiceQuizData.questions || [];
            const totalQ = questions.length;
            const currentQ = questions[currentPracticeIndex] || questions[0];
            const currentQId = String(currentQ?.id || currentPracticeIndex + 1);
            const currentQType = currentQ?.question_type || 'mcq';

            // Check if question has an answer
            const isAnswered = (q) => {
              const val = practiceAnswers[String(q.id)];
              if (!val) return false;
              if (q.question_type === 'programming') {
                return Boolean(val.code && val.code.trim().length > 0);
              }
              return String(val).trim().length > 0;
            };

            const answeredCount = questions.filter(isAnswered).length;
            const progressPercent = Math.round(((currentPracticeIndex + 1) / Math.max(1, totalQ)) * 100);

            return (
              <form onSubmit={handleSubmitPracticeQuiz} className="space-y-4">
                {/* Header info */}
                <div className="p-3 bg-emerald-50 dark:bg-forest-900/50 rounded-xl border border-emerald-200 dark:border-forest-750 flex flex-wrap justify-between items-center gap-2 text-xs">
                  <div>
                    <span className="font-bold text-emerald-950 dark:text-emerald-200">
                      {practiceQuizData.title} &bull; {totalQ} Questions
                    </span>
                    <p className="text-[11px] text-forest-500">
                      Difficulty: <strong>{practiceQuizData.difficulty}</strong> &bull; Format: <strong>{practiceQuizData.question_type || 'Mixed'}</strong>
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-[11px] font-semibold text-emerald-800 dark:text-emerald-300">
                      Answered: {answeredCount} / {totalQ}
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        setPracticeQuizData(null);
                        setPracticeAnswers({});
                        setCurrentPracticeIndex(0);
                      }}
                      className="text-[11px] font-semibold text-emerald-700 dark:text-gold-400 hover:underline shrink-0"
                    >
                      Reconfigure
                    </button>
                  </div>
                </div>

                {/* Progress Bar & Question Navigator */}
                <div className="space-y-2">
                  <div className="flex justify-between items-center text-[11px] font-semibold text-forest-600 dark:text-forest-400">
                    <span>Question {currentPracticeIndex + 1} of {totalQ}</span>
                    <span>Progress: {progressPercent}%</span>
                  </div>
                  <div className="w-full h-1.5 bg-forest-100 dark:bg-forest-800 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-emerald-600 transition-all duration-500 ease-out"
                      style={{ width: `${progressPercent}%` }}
                    />
                  </div>

                  {/* Question Pills */}
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {questions.map((q, idx) => {
                      const answered = isAnswered(q);
                      const isCurrent = idx === currentPracticeIndex;
                      return (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => setCurrentPracticeIndex(idx)}
                          className={`w-7 h-7 rounded-lg text-xs font-bold active:scale-90 transition-all duration-150 flex items-center justify-center cursor-pointer ${
                            isCurrent
                              ? 'bg-emerald-700 text-white ring-2 ring-emerald-500 ring-offset-1 dark:ring-offset-forest-900 shadow-xs'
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

                {/* Current Question View */}
                {currentQ && (
                  <div key={currentPracticeIndex} className="p-4 bg-white dark:bg-forest-950 rounded-xl border border-forest-200 dark:border-forest-800 space-y-4 animate-fade-in-up">
                    <div className="flex justify-between items-start gap-2">
                      <div className="flex items-center gap-2">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-forest-100 dark:bg-forest-800 text-forest-800 dark:text-forest-200">
                          {currentQType.replace('_', ' ')}
                        </span>
                        <span className="text-xs font-semibold text-forest-500">
                          {currentQ.marks || (currentQType === 'programming' ? 10 : (currentQType === 'descriptive' ? 5 : (currentQType === 'short_answer' ? 2 : 1)))} marks
                        </span>
                      </div>
                    </div>

                    <h3 className="text-sm font-semibold text-forest-950 dark:text-forest-100 leading-snug">
                      {currentPracticeIndex + 1}. {currentQ.question}
                    </h3>

                    {/* Render by Question Type */}
                    {currentQType === 'mcq' && (
                      <div className="space-y-2 pt-1">
                        {(currentQ.options || []).map((opt, oIdx) => {
                          const letter = ['A', 'B', 'C', 'D'][oIdx];
                          const isSelected = practiceAnswers[currentQId] === letter || practiceAnswers[currentQId] === opt;
                          return (
                            <label
                              key={oIdx}
                              className={`flex items-center space-x-2.5 p-3 rounded-xl border text-xs cursor-pointer active:scale-[0.99] transition-all duration-150 ${
                                isSelected
                                  ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-600 text-emerald-900 dark:text-emerald-200 font-semibold ring-1 ring-emerald-600 shadow-xs'
                                  : 'border-forest-200 dark:border-forest-800 hover:bg-forest-50/50 dark:hover:bg-forest-900/30 text-forest-800 dark:text-forest-200'
                              }`}
                            >
                              <input
                                type="radio"
                                name={`practice_q_${currentQId}`}
                                value={letter}
                                checked={isSelected}
                                onChange={() =>
                                  setPracticeAnswers({
                                    ...practiceAnswers,
                                    [currentQId]: letter
                                  })
                                }
                                className="text-emerald-600 focus:ring-emerald-500"
                              />
                              <span className="font-bold text-forest-600 w-4">{letter}.</span>
                              <span>{opt}</span>
                            </label>
                          );
                        })}
                      </div>
                    )}

                    {currentQType === 'short_answer' && (
                      <div className="space-y-2 pt-1">
                        <label className="block text-xs font-medium text-forest-700 dark:text-forest-300">
                          Your Concise Answer:
                        </label>
                        <input
                          type="text"
                          value={practiceAnswers[currentQId] || ''}
                          onChange={(e) =>
                            setPracticeAnswers({
                              ...practiceAnswers,
                              [currentQId]: e.target.value
                            })
                          }
                          placeholder={currentQ.placeholder || "Type your short answer here..."}
                          className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-forest-50/30 dark:bg-forest-900/50 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
                        />
                      </div>
                    )}

                    {currentQType === 'descriptive' && (
                      <div className="space-y-2 pt-1">
                        <div className="flex justify-between items-center">
                          <label className="block text-xs font-medium text-forest-700 dark:text-forest-300">
                            Your Written Explanation:
                          </label>
                          <span className="text-[10px] text-forest-500 font-mono">
                            {(practiceAnswers[currentQId] || '').split(/\s+/).filter(Boolean).length} words
                          </span>
                        </div>
                        <textarea
                          rows={6}
                          value={practiceAnswers[currentQId] || ''}
                          onChange={(e) =>
                            setPracticeAnswers({
                              ...practiceAnswers,
                              [currentQId]: e.target.value
                            })
                          }
                          placeholder={currentQ.placeholder || "Explain key concepts, algorithmic trade-offs, and reasoning in detail..."}
                          className="w-full p-3 rounded-xl border border-forest-200 dark:border-forest-750 bg-forest-50/30 dark:bg-forest-900/50 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none leading-relaxed"
                        />
                      </div>
                    )}

                    {currentQType === 'programming' && (
                      <div className="pt-1">
                        <CodeEditor
                          language={practiceAnswers[currentQId]?.language || 'python'}
                          onLanguageChange={(newLang) =>
                            setPracticeAnswers({
                              ...practiceAnswers,
                              [currentQId]: {
                                language: newLang,
                                code: currentQ.starter_code?.[newLang] || ''
                              }
                            })
                          }
                          code={practiceAnswers[currentQId]?.code ?? (currentQ.starter_code?.python || '')}
                          onChange={(newCode) =>
                            setPracticeAnswers({
                              ...practiceAnswers,
                              [currentQId]: {
                                language: practiceAnswers[currentQId]?.language || 'python',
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
                          onRunSampleCases={handleRunPracticeCode}
                          compilerStatus={practiceQuizData.compiler_env}
                        />
                      </div>
                    )}
                  </div>
                )}

                {/* Navigation and Submit Bar */}
                <div className="flex flex-wrap justify-between items-center gap-3 pt-3 border-t border-forest-100 dark:border-forest-800">
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={currentPracticeIndex === 0}
                      onClick={() => setCurrentPracticeIndex((prev) => Math.max(0, prev - 1))}
                      className="px-3.5 py-1.5 rounded-xl border border-forest-200 dark:border-forest-750 text-xs font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900 active:scale-95 transition-all duration-150 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-1 cursor-pointer"
                    >
                      <ChevronLeft className="w-3.5 h-3.5" />
                      <span>Previous</span>
                    </button>
                    <button
                      type="button"
                      disabled={currentPracticeIndex >= totalQ - 1}
                      onClick={() => setCurrentPracticeIndex((prev) => Math.min(totalQ - 1, prev + 1))}
                      className="px-3.5 py-1.5 rounded-xl border border-forest-200 dark:border-forest-750 text-xs font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900 active:scale-95 transition-all duration-150 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-1 cursor-pointer"
                    >
                      <span>Next</span>
                      <ChevronRight className="w-3.5 h-3.5" />
                    </button>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setIsPracticeModalOpen(false)}
                      className="px-3.5 py-1.5 rounded-xl text-xs font-semibold text-forest-700 dark:text-forest-400 hover:bg-forest-100 active:scale-95 transition-all duration-150 cursor-pointer"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={submittingPractice}
                      className="px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white font-bold rounded-xl text-xs flex items-center space-x-1.5 shadow-xs active:scale-95 transition-all duration-150 disabled:opacity-50 cursor-pointer"
                    >
                      <Sparkles className="w-3.5 h-3.5 text-gold-300" />
                      <span>{submittingPractice ? 'Grading Answers...' : `Submit Practice Quiz (${answeredCount}/${totalQ})`}</span>
                    </button>
                  </div>
                </div>
              </form>
            );
          })()
        ) : (
          /* Step 3: Quiz Results & Detailed Explanations across all formats */
          <div className="space-y-4 text-center p-2 animate-fade-in-up">
            <div className={`w-12 h-12 rounded-2xl flex items-center justify-center mx-auto shadow-sm animate-pop ${
              practiceResult.is_pass
                ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-400'
                : 'bg-amber-100 dark:bg-amber-950 text-amber-600 dark:text-amber-400'
            }`}>
              {practiceResult.is_pass ? <CheckCircle2 className="w-6 h-6" /> : <AlertTriangle className="w-6 h-6" />}
            </div>
            <div>
              <h4 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">
                Score: {practiceResult.marks_obtained} / {practiceResult.max_marks} ({practiceResult.percentage}%)
              </h4>
              <p className="text-xs text-forest-500 mt-0.5">
                {practiceResult.is_pass
                  ? 'Excellent grasp of core curriculum concepts and implementation!'
                  : 'Review the detailed concept explanations and code test cases below to reinforce your understanding.'}
              </p>
              <p className="text-[11px] font-mono text-forest-400 mt-1">
                Generated & Graded by {practiceResult.ai_model || 'AI Practice Generator'} &bull; Formative attempt recorded in MongoDB
              </p>
            </div>

            <div className="space-y-3 text-left max-h-[460px] overflow-y-auto pr-1">
              {(practiceResult.review || []).map((rev, rIdx) => {
                const qType = rev.question_type || 'mcq';
                return (
                  <div
                    key={rIdx}
                    className={`p-4 rounded-xl border text-xs space-y-2.5 ${
                      rev.is_correct
                        ? 'bg-emerald-50/60 dark:bg-emerald-950/20 border-emerald-200 dark:border-emerald-800'
                        : 'bg-rose-50/60 dark:bg-rose-950/20 border-rose-200 dark:border-rose-900'
                    }`}
                  >
                    <div className="flex justify-between items-start font-semibold gap-2">
                      <div className="space-y-0.5">
                        <div className="flex items-center gap-1.5">
                          <span className="px-2 py-0.5 rounded text-[10px] uppercase font-bold bg-white dark:bg-forest-900 border border-forest-200 dark:border-forest-750">
                            {qType.replace('_', ' ')}
                          </span>
                          <span className="text-forest-950 dark:text-forest-100 font-bold">
                            {rIdx + 1}. {rev.question}
                          </span>
                        </div>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <span className="text-xs font-bold text-forest-800 dark:text-forest-200">
                          {rev.marks_obtained} / {rev.max_marks} marks
                        </span>
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                          rev.is_correct
                            ? 'bg-emerald-200/60 dark:bg-emerald-900 text-emerald-900 dark:text-emerald-200'
                            : 'bg-rose-200/60 dark:bg-rose-900 text-rose-900 dark:text-rose-200'
                        }`}>
                          {rev.is_correct ? 'Correct' : 'Needs Review'}
                        </span>
                      </div>
                    </div>

                    {/* MCQ Review */}
                    {qType === 'mcq' && (
                      <div className="text-[11px] space-y-1 text-forest-700 dark:text-forest-300">
                        <p>
                          Your answer: <strong>{rev.student_answer || 'No answer selected'}</strong>
                        </p>
                        {!rev.is_correct && (
                          <p className="text-emerald-700 dark:text-emerald-400 font-semibold">
                            Correct answer: {rev.correct_answer}
                          </p>
                        )}
                      </div>
                    )}

                    {/* Short Answer Review */}
                    {qType === 'short_answer' && (
                      <div className="text-[11px] space-y-1 text-forest-700 dark:text-forest-300">
                        <p>
                          Your answer: <strong>{rev.student_answer || 'No answer provided'}</strong>
                        </p>
                        <p className="text-emerald-700 dark:text-emerald-400 font-semibold">
                          Sample Answer: {rev.sample_answer}
                        </p>
                      </div>
                    )}

                    {/* Descriptive Review */}
                    {qType === 'descriptive' && (
                      <div className="text-[11px] space-y-1 text-forest-700 dark:text-forest-300">
                        <p>
                          Your explanation: <em>{rev.student_answer || 'No answer provided'}</em>
                        </p>
                        <div className="p-2 rounded bg-white dark:bg-forest-900/60 space-y-1">
                          <span className="font-semibold text-forest-900 dark:text-forest-100 block">Sample Academic Response:</span>
                          <p className="leading-relaxed">{rev.sample_answer}</p>
                        </div>
                        {rev.key_points && rev.key_points.length > 0 && (
                          <div className="text-[10px]">
                            <span className="font-semibold text-forest-800 dark:text-forest-200">Required concepts: </span>
                            <span>{rev.key_points.join(', ')}</span>
                          </div>
                        )}
                      </div>
                    )}

                    {/* Programming Review */}
                    {qType === 'programming' && (
                      <div className="space-y-2 pt-1">
                        <div className="flex items-center justify-between text-[11px]">
                          <span className="font-semibold text-forest-800 dark:text-forest-200">
                            Language: <strong>{rev.language || 'Python'}</strong> &bull; Test cases: <strong>{rev.test_cases_passed} / {rev.total_test_cases} passed</strong>
                          </span>
                          <span className="font-mono text-[10px] text-forest-500">
                            Status: {rev.execution_status}
                          </span>
                        </div>

                        {rev.student_code && (
                          <div>
                            <span className="text-[10px] text-forest-500 font-semibold block mb-0.5">Submitted Code:</span>
                            <pre className="p-2 rounded bg-forest-950 text-emerald-300 font-mono text-[10px] max-h-36 overflow-y-auto whitespace-pre-wrap">
                              {rev.student_code}
                            </pre>
                          </div>
                        )}
                      </div>
                    )}

                    {rev.explanation && (
                      <div className="p-2.5 bg-white/70 dark:bg-forest-900/70 rounded-lg text-[11px] text-forest-600 dark:text-forest-400 italic">
                        <strong className="not-italic text-forest-800 dark:text-forest-200">Educational Explanation: </strong>
                        {rev.explanation}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            <div className="flex justify-center space-x-3 pt-2">
              <button
                type="button"
                onClick={() => {
                  setPracticeResult(null);
                  setPracticeQuizData(null);
                  setPracticeAnswers({});
                  setCurrentPracticeIndex(0);
                }}
                className="px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white font-bold rounded-xl text-xs flex items-center space-x-1.5 shadow-xs"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Practice Another Quiz</span>
              </button>
              <button
                type="button"
                onClick={() => setIsPracticeModalOpen(false)}
                className="px-4 py-2 bg-forest-100 dark:bg-forest-800 hover:bg-forest-200 text-forest-800 dark:text-forest-200 font-semibold rounded-xl text-xs"
              >
                Close Window
              </button>
            </div>
          </div>
        )}
      </Modal>

      {/* Confirmation Dialog */}
      <ConfirmDialog
        isOpen={confirmDialog.isOpen}
        title={confirmDialog.title}
        message={confirmDialog.message}
        onConfirm={confirmDialog.onConfirm}
        onClose={() => setConfirmDialog((prev) => ({ ...prev, isOpen: false }))}
        isDanger={confirmDialog.isDanger}
        confirmText={confirmDialog.forceOption ? 'Force Delete All' : 'Confirm'}
      />
    </div>
  );
};

export default StudentSubjects;
