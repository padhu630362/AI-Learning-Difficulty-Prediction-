import React, { useState } from 'react';
import axiosClient from '../api/axiosClient';
import { useToast } from '../context/ToastContext';
import {
  UploadCloud,
  FileText,
  Sparkles,
  CheckCircle2,
  AlertTriangle,
  Trash2,
  Plus,
  X,
  ChevronRight,
  ArrowLeft,
  BookOpen,
  Layers,
  HelpCircle,
  Clock,
  ShieldCheck,
  Send,
  Loader2
} from 'lucide-react';

const SmartPdfImportModal = ({ isOpen, onClose, onCurriculumImported }) => {
  const toast = useToast();

  // Multi-step modal state: 1: Upload, 2: Review Curriculum, 3: Generate Questions & Publish
  const [step, setStep] = useState(1);

  // File upload state
  const [file, setFile] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const [isExtracting, setIsExtracting] = useState(false);

  // Extracted curriculum state
  const [extractedData, setExtractedData] = useState(null);
  const [duplicateCheck, setDuplicateCheck] = useState(null);
  const [importMode, setImportMode] = useState('create_new'); // 'create_new' or 'append_to_existing'

  // Editable curriculum form
  const [subjectName, setSubjectName] = useState('');
  const [subjectCode, setSubjectCode] = useState('');
  const [subjectDescription, setSubjectDescription] = useState('');
  const [topics, setTopics] = useState([]);
  const [selectedTopicIndices, setSelectedTopicIndices] = useState(new Set());
  const [isSavingCurriculum, setIsSavingCurriculum] = useState(false);
  const [savedSubject, setSavedSubject] = useState(null);

  // Question generation state
  const [selectedTopicForQuiz, setSelectedTopicForQuiz] = useState('');
  const [quizDifficulty, setQuizDifficulty] = useState('Hard');
  const [questionCount, setQuestionCount] = useState(5);
  const [isGeneratingQuiz, setIsGeneratingQuiz] = useState(false);
  const [generatedQuestions, setGeneratedQuestions] = useState([]);
  const [quizTitle, setQuizTitle] = useState('');
  const [maxMarks, setMaxMarks] = useState(100);
  const [passingMarks, setPassingMarks] = useState(40);
  const [isPublishingQuiz, setIsPublishingQuiz] = useState(false);
  const [quizPublished, setQuizPublished] = useState(false);

  if (!isOpen) return null;

  // --- Handlers for Step 1: Upload & Extract ---
  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    if (selected) {
      validateAndSetFile(selected);
    }
  };

  const validateAndSetFile = (f) => {
    if (!f.name.toLowerCase().endsWith('.pdf')) {
      toast.error('Invalid file format. Please upload a PDF document (.pdf).');
      return;
    }
    if (f.size > 16 * 1024 * 1024) {
      toast.error('File size exceeds the 16 MB limit.');
      return;
    }
    setFile(f);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSetFile(e.dataTransfer.files[0]);
    }
  };

  const handleExtract = async () => {
    if (!file) {
      toast.error('Please select an educational PDF file to extract.');
      return;
    }

    setIsExtracting(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await axiosClient.post('/instructor/pdf-import/upload-and-extract', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      const data = res.data.curriculum;
      const dup = res.data.duplicate_check;

      setExtractedData(data);
      setDuplicateCheck(dup);

      // Hydrate editable state
      setSubjectName(data.subject_name || '');
      setSubjectCode(data.subject_code || '');
      setSubjectDescription(data.description || '');

      const initialTopics = (data.topics || []).map((t, idx) => ({
        id: `extracted-${idx}`,
        name: t.name || '',
        description: t.description || '',
        learning_objectives: t.learning_objectives || '',
        difficulty_level: t.difficulty_level || 'intermediate',
        order_index: idx + 1,
        subtopics: t.subtopics || [],
        key_concepts: t.key_concepts || []
      }));
      setTopics(initialTopics);

      // Set initial selected topics (exclude exact duplicate topic names if appending)
      const conflicting = new Set(dup?.conflicting_topics?.map((name) => name.toLowerCase()) || []);
      const selected = new Set();
      initialTopics.forEach((t, i) => {
        if (!conflicting.has(t.name.toLowerCase())) {
          selected.add(i);
        }
      });
      setSelectedTopicIndices(selected);

      // Determine initial mode
      if (dup?.has_matching_subject) {
        setImportMode('append_to_existing');
      } else {
        setImportMode('create_new');
      }

      toast.success(res.data.message || 'Curriculum extracted successfully!');
      setStep(2);
    } catch (err) {
      toast.error(err.response?.data?.error || 'PDF extraction failed. Please check the document.');
    } finally {
      setIsExtracting(false);
    }
  };

  // --- Handlers for Step 2: Review & Commit Curriculum ---
  const toggleTopicSelection = (idx) => {
    setSelectedTopicIndices((prev) => {
      const next = new Set(prev);
      if (next.has(idx)) {
        next.delete(idx);
      } else {
        next.add(idx);
      }
      return next;
    });
  };

  const toggleSelectAll = () => {
    if (selectedTopicIndices.size === topics.length) {
      setSelectedTopicIndices(new Set());
    } else {
      setSelectedTopicIndices(new Set(topics.map((_, i) => i)));
    }
  };

  const handleUpdateTopic = (idx, field, value) => {
    setTopics((prev) => {
      const updated = [...prev];
      updated[idx] = { ...updated[idx], [field]: value };
      return updated;
    });
  };

  const handleRemoveTopic = (idx) => {
    setTopics((prev) => prev.filter((_, i) => i !== idx));
    setSelectedTopicIndices((prev) => {
      const next = new Set();
      Array.from(prev).forEach((val) => {
        if (val < idx) next.add(val);
        else if (val > idx) next.add(val - 1);
      });
      return next;
    });
  };

  const handleAddCustomTopic = () => {
    const newIdx = topics.length;
    const newTopic = {
      id: `custom-${Date.now()}`,
      name: `New Topic ${newIdx + 1}`,
      description: 'Custom topic added to this course curriculum.',
      learning_objectives: 'Understand key concepts and applications.',
      difficulty_level: 'intermediate',
      order_index: newIdx + 1,
      subtopics: [],
      key_concepts: []
    };
    setTopics((prev) => [...prev, newTopic]);
    setSelectedTopicIndices((prev) => new Set([...prev, newIdx]));
  };

  const handleSaveCurriculum = async () => {
    if (importMode === 'create_new' && !subjectName.trim()) {
      toast.error('Please enter a valid Subject Name.');
      return;
    }

    const selectedTopics = topics.filter((_, idx) => selectedTopicIndices.has(idx));
    if (selectedTopics.length === 0) {
      toast.error('Please select at least one topic to import.');
      return;
    }

    setIsSavingCurriculum(true);
    try {
      const payload = {
        mode: importMode,
        existing_subject_id: importMode === 'append_to_existing' ? duplicateCheck?.matching_subject?.id : null,
        subject_name: subjectName.trim(),
        subject_code: subjectCode.trim(),
        description: subjectDescription.trim(),
        topics: selectedTopics
      };

      const res = await axiosClient.post('/instructor/pdf-import/commit', payload);
      toast.success(res.data.message || 'Curriculum saved successfully!');

      setSavedSubject(res.data.subject);
      setSelectedTopicForQuiz(selectedTopics[0]?.name || '');
      setQuizTitle(`${selectedTopics[0]?.name || 'Curriculum'} — Diagnostic Practice Quiz`);

      if (onCurriculumImported) {
        onCurriculumImported(res.data.subject);
      }

      setStep(3);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to save curriculum.');
    } finally {
      setIsSavingCurriculum(false);
    }
  };

  // --- Handlers for Step 3: MCQ Generation & Publish ---
  const handleGenerateQuestions = async () => {
    if (!selectedTopicForQuiz) {
      toast.error('Please select a topic for question generation.');
      return;
    }

    setIsGeneratingQuiz(true);
    try {
      const payload = {
        file_path: extractedData?.file_path,
        topic_name: selectedTopicForQuiz,
        difficulty: quizDifficulty,
        count: Number(questionCount)
      };

      const res = await axiosClient.post('/instructor/pdf-import/generate-questions', payload);
      setGeneratedQuestions(res.data.questions || []);
      setQuizTitle(`${selectedTopicForQuiz} — Diagnostic Practice Assessment`);
      toast.success(`Generated ${res.data.questions?.length || 0} grounded questions!`);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to generate questions from document.');
    } finally {
      setIsGeneratingQuiz(false);
    }
  };

  const handleUpdateQuestion = (qIdx, field, value) => {
    setGeneratedQuestions((prev) => {
      const updated = [...prev];
      updated[qIdx] = { ...updated[qIdx], [field]: value };
      return updated;
    });
  };

  const handleUpdateOption = (qIdx, optIdx, value) => {
    setGeneratedQuestions((prev) => {
      const updated = [...prev];
      const opts = [...updated[qIdx].options];
      opts[optIdx] = value;
      updated[qIdx].options = opts;
      return updated;
    });
  };

  const handleRemoveQuestion = (qIdx) => {
    setGeneratedQuestions((prev) => prev.filter((_, i) => i !== qIdx));
  };

  const handlePublishAssessment = async () => {
    if (generatedQuestions.length === 0) {
      toast.error('Please generate or add questions before publishing.');
      return;
    }
    if (!quizTitle.trim()) {
      toast.error('Assessment title is required.');
      return;
    }

    setIsPublishingQuiz(true);
    try {
      // Find matching topic ID if available
      const matchingTopic = savedSubject?.topics?.find(
        (t) => t.name.toLowerCase() === selectedTopicForQuiz.toLowerCase()
      );

      const payload = {
        subject_id: savedSubject.id,
        topic_id: matchingTopic ? matchingTopic.id : null,
        title: quizTitle.trim(),
        assessment_type: 'quiz',
        max_marks: Number(maxMarks),
        passing_marks: Number(passingMarks),
        assessment_date: new Date().toISOString().split('T')[0],
        questions: generatedQuestions
      };

      const res = await axiosClient.post('/instructor/pdf-import/publish-assessment', payload);
      toast.success(res.data.message || 'Assessment successfully published!');
      setQuizPublished(true);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to publish assessment.');
    } finally {
      setIsPublishingQuiz(false);
    }
  };

  const handleResetModal = () => {
    setStep(1);
    setFile(null);
    setExtractedData(null);
    setDuplicateCheck(null);
    setTopics([]);
    setGeneratedQuestions([]);
    setQuizPublished(false);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-forest-950/70 dark:bg-forest-980/80 backdrop-blur-xs flex items-center justify-center p-3 sm:p-6 animate-modal-backdrop">
      <div className="bg-white dark:bg-forest-900 border border-forest-200 dark:border-forest-700/60 rounded-2xl shadow-2xl w-full max-w-4xl overflow-hidden flex flex-col max-h-[92vh] animate-modal-content">
        {/* Header */}
        <div className="px-6 py-4.5 bg-gradient-to-r from-emerald-800 via-forest-900 to-forest-950 text-white flex items-center justify-between shrink-0 border-b border-emerald-700/40">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/20 border border-emerald-400/30 flex items-center justify-center text-emerald-300">
              <Sparkles className="w-5 h-5 text-amber-300" />
            </div>
            <div>
              <h2 className="text-lg font-bold font-serif tracking-tight text-white flex items-center gap-2">
                Smart PDF Curriculum & Topic Import
                <span className="text-[10px] font-sans font-medium px-2 py-0.5 rounded-full bg-amber-400/20 text-amber-300 border border-amber-400/30">
                  AI-Powered
                </span>
              </h2>
              <p className="text-xs text-emerald-200/80">
                Extract syllabus courses, units, topics, and generate grounded diagnostic questions.
              </p>
            </div>
          </div>
          <button
            onClick={handleResetModal}
            className="p-1.5 rounded-lg text-emerald-300/70 hover:text-white hover:bg-white/10 hover:rotate-90 active:scale-90 transition-all duration-200 cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Multi-Step Stepper Progress Bar */}
        <div className="px-6 py-3 bg-forest-50/70 dark:bg-forest-950/40 border-b border-forest-100 dark:border-forest-800 flex items-center justify-between shrink-0 text-xs">
          <div className="flex items-center space-x-2">
            <div className={`w-6 h-6 rounded-full flex items-center justify-center font-bold ${
              step >= 1 ? 'bg-emerald-600 text-white' : 'bg-forest-200 dark:bg-forest-800 text-forest-500'
            }`}>
              1
            </div>
            <span className={`font-semibold ${step === 1 ? 'text-emerald-700 dark:text-emerald-400' : 'text-forest-600 dark:text-forest-400'}`}>
              Upload PDF
            </span>
          </div>

          <ChevronRight className="w-4 h-4 text-forest-400" />

          <div className="flex items-center space-x-2">
            <div className={`w-6 h-6 rounded-full flex items-center justify-center font-bold ${
              step >= 2 ? 'bg-emerald-600 text-white' : 'bg-forest-200 dark:bg-forest-800 text-forest-500'
            }`}>
              2
            </div>
            <span className={`font-semibold ${step === 2 ? 'text-emerald-700 dark:text-emerald-400' : 'text-forest-600 dark:text-forest-400'}`}>
              Review & Save Curriculum
            </span>
          </div>

          <ChevronRight className="w-4 h-4 text-forest-400" />

          <div className="flex items-center space-x-2">
            <div className={`w-6 h-6 rounded-full flex items-center justify-center font-bold ${
              step >= 3 ? 'bg-emerald-600 text-white' : 'bg-forest-200 dark:bg-forest-800 text-forest-500'
            }`}>
              3
            </div>
            <span className={`font-semibold ${step === 3 ? 'text-emerald-700 dark:text-emerald-400' : 'text-forest-600 dark:text-forest-400'}`}>
              Generate MCQs & Publish
            </span>
          </div>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto grow space-y-6">
          {/* ============================================================== */}
          {/* STEP 1: UPLOAD PDF                                             */}
          {/* ============================================================== */}
          {step === 1 && (
            <div className="space-y-6">
              <div
                onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                onDragLeave={() => setDragOver(false)}
                onDrop={handleDrop}
                className={`border-2 border-dashed rounded-2xl p-8 text-center transition-all cursor-pointer ${
                  dragOver
                    ? 'border-emerald-500 bg-emerald-50/50 dark:bg-emerald-950/20'
                    : 'border-forest-200 dark:border-forest-700 hover:border-emerald-400 bg-forest-50/30 dark:bg-forest-950/20'
                }`}
                onClick={() => document.getElementById('smart-pdf-file-input')?.click()}
              >
                <input
                  id="smart-pdf-file-input"
                  type="file"
                  accept=".pdf"
                  className="hidden"
                  onChange={handleFileChange}
                />
                <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-emerald-100 dark:bg-emerald-900/40 border border-emerald-200 dark:border-emerald-700/50 flex items-center justify-center text-emerald-600 dark:text-emerald-400">
                  <UploadCloud className="w-8 h-8" />
                </div>
                <h3 className="text-base font-bold text-forest-900 dark:text-forest-100 mb-1">
                  {file ? file.name : 'Choose an educational PDF or drag and drop'}
                </h3>
                <p className="text-xs text-forest-500 dark:text-forest-400 max-w-md mx-auto">
                  {file
                    ? `Selected: ${(file.size / (1024 * 1024)).toFixed(2)} MB • Ready for AI extraction`
                    : 'Upload course syllabi, lecture notes, textbook chapters, or academic study guides (PDF up to 16 MB).'}
                </p>

                {file && (
                  <div className="mt-4 inline-flex items-center space-x-2 px-3 py-1.5 rounded-full bg-emerald-100 dark:bg-emerald-900/50 text-emerald-800 dark:text-emerald-200 text-xs font-semibold">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                    <span>File validated successfully</span>
                  </div>
                )}
              </div>

              {/* Supported Materials Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                <div className="p-3.5 rounded-xl border border-forest-100 dark:border-forest-800 bg-white dark:bg-forest-800/40">
                  <div className="flex items-center space-x-2 font-bold text-forest-800 dark:text-forest-200 mb-1">
                    <BookOpen className="w-4 h-4 text-emerald-600" />
                    <span>Course Syllabus</span>
                  </div>
                  <p className="text-forest-500 dark:text-forest-400">
                    Extracts subject title, course code, unit breakdowns, and sequential topics.
                  </p>
                </div>

                <div className="p-3.5 rounded-xl border border-forest-100 dark:border-forest-800 bg-white dark:bg-forest-800/40">
                  <div className="flex items-center space-x-2 font-bold text-forest-800 dark:text-forest-200 mb-1">
                    <Layers className="w-4 h-4 text-emerald-600" />
                    <span>Lecture Notes & Chapters</span>
                  </div>
                  <p className="text-forest-500 dark:text-forest-400">
                    Discovers subtopics, core principles, and grounded conceptual learning goals.
                  </p>
                </div>

                <div className="p-3.5 rounded-xl border border-forest-100 dark:border-forest-800 bg-white dark:bg-forest-800/40">
                  <div className="flex items-center space-x-2 font-bold text-forest-800 dark:text-forest-200 mb-1">
                    <HelpCircle className="w-4 h-4 text-emerald-600" />
                    <span>Diagnostic Question Prep</span>
                  </div>
                  <p className="text-forest-500 dark:text-forest-400">
                    Instantly powers subsequent MCQ generation grounded directly in the document text.
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* ============================================================== */}
          {/* STEP 2: REVIEW & EDIT CURRICULUM                               */}
          {/* ============================================================== */}
          {step === 2 && (
            <div className="space-y-6">
              {/* Duplicate Detection Alert Banner */}
              {duplicateCheck?.has_matching_subject && (
                <div className="p-4 rounded-xl border border-amber-200 dark:border-amber-800/60 bg-amber-50/80 dark:bg-amber-950/30 text-amber-900 dark:text-amber-200 space-y-2.5">
                  <div className="flex items-center space-x-2">
                    <AlertTriangle className="w-5 h-5 text-amber-600 dark:text-amber-400 shrink-0" />
                    <span className="font-bold text-sm">
                      Matching Subject Detected: {duplicateCheck.matching_subject.name} ({duplicateCheck.matching_subject.code})
                    </span>
                  </div>
                  <p className="text-xs text-amber-800 dark:text-amber-300">
                    You already teach this subject with {duplicateCheck.matching_subject.topic_count} existing topic(s).
                    {duplicateCheck.conflicting_topics?.length > 0 && (
                      <span className="block mt-1 font-semibold text-amber-900 dark:text-amber-200">
                        {duplicateCheck.conflicting_topics.length} extracted topic(s) already exist and will be safeguarded against duplication.
                      </span>
                    )}
                  </p>
                  <div className="flex flex-wrap gap-3 pt-1">
                    <label className="flex items-center space-x-2 text-xs font-semibold cursor-pointer">
                      <input
                        type="radio"
                        name="importMode"
                        value="append_to_existing"
                        checked={importMode === 'append_to_existing'}
                        onChange={() => setImportMode('append_to_existing')}
                        className="text-emerald-600 focus:ring-emerald-500"
                      />
                      <span>Append new topics to existing subject</span>
                    </label>

                    <label className="flex items-center space-x-2 text-xs font-semibold cursor-pointer">
                      <input
                        type="radio"
                        name="importMode"
                        value="create_new"
                        checked={importMode === 'create_new'}
                        onChange={() => setImportMode('create_new')}
                        className="text-emerald-600 focus:ring-emerald-500"
                      />
                      <span>Create as separate new subject (modify name below)</span>
                    </label>
                  </div>
                </div>
              )}

              {/* Subject Details (Editable) */}
              <div className="p-4 rounded-xl border border-forest-100 dark:border-forest-800 bg-forest-50/40 dark:bg-forest-950/20 space-y-3">
                <h4 className="text-xs font-bold uppercase tracking-wider text-forest-600 dark:text-forest-400">
                  {importMode === 'append_to_existing' ? 'Target Subject' : 'Course & Subject Information'}
                </h4>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="sm:col-span-2 space-y-1">
                    <label className="text-xs font-semibold text-forest-700 dark:text-forest-300">
                      Subject Name
                    </label>
                    <input
                      type="text"
                      value={subjectName}
                      disabled={importMode === 'append_to_existing'}
                      onChange={(e) => setSubjectName(e.target.value)}
                      placeholder="e.g. Distributed Operating Systems"
                      className="w-full text-xs px-3 py-2 rounded-lg border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100 focus:ring-2 focus:ring-emerald-500 disabled:opacity-60"
                    />
                  </div>

                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-forest-700 dark:text-forest-300">
                      Subject Code
                    </label>
                    <input
                      type="text"
                      value={subjectCode}
                      disabled={importMode === 'append_to_existing'}
                      onChange={(e) => setSubjectCode(e.target.value.toUpperCase())}
                      placeholder="e.g. CS401"
                      className="w-full text-xs px-3 py-2 rounded-lg border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100 focus:ring-2 focus:ring-emerald-500 disabled:opacity-60 font-mono"
                    />
                  </div>
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-semibold text-forest-700 dark:text-forest-300">
                    Subject Description
                  </label>
                  <textarea
                    rows={2}
                    value={subjectDescription}
                    disabled={importMode === 'append_to_existing'}
                    onChange={(e) => setSubjectDescription(e.target.value)}
                    placeholder="Brief description of the course content and scope..."
                    className="w-full text-xs px-3 py-2 rounded-lg border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100 focus:ring-2 focus:ring-emerald-500 disabled:opacity-60"
                  />
                </div>
              </div>

              {/* Extracted Topics List */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="text-sm font-bold text-forest-900 dark:text-forest-100">
                      Extracted Topics ({selectedTopicIndices.size} of {topics.length} selected for import)
                    </h4>
                    <p className="text-[11px] text-forest-500 dark:text-forest-400">
                      Review, edit names, adjust difficulty, or select which topics to save.
                    </p>
                  </div>

                  <div className="flex items-center space-x-2">
                    <button
                      type="button"
                      onClick={toggleSelectAll}
                      className="text-xs font-semibold text-emerald-700 dark:text-emerald-400 hover:underline cursor-pointer"
                    >
                      {selectedTopicIndices.size === topics.length ? 'Deselect All' : 'Select All'}
                    </button>
                    <button
                      type="button"
                      onClick={handleAddCustomTopic}
                      className="inline-flex items-center space-x-1 text-xs px-2.5 py-1.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 hover:bg-emerald-100 transition-colors cursor-pointer"
                    >
                      <Plus className="w-3.5 h-3.5" />
                      <span>Add Topic</span>
                    </button>
                  </div>
                </div>

                <div className="space-y-3 max-h-96 overflow-y-auto pr-1">
                  {topics.map((topic, idx) => {
                    const isSelected = selectedTopicIndices.has(idx);
                    const isConflicting = duplicateCheck?.conflicting_topics?.some(
                      (name) => name.toLowerCase() === topic.name.toLowerCase()
                    );

                    return (
                      <div
                        key={topic.id}
                        className={`p-3.5 rounded-xl border transition-all ${
                          isSelected
                            ? 'border-emerald-300 dark:border-emerald-700/60 bg-white dark:bg-forest-850 shadow-xs'
                            : 'border-forest-200 dark:border-forest-800 bg-forest-50/20 dark:bg-forest-900/30 opacity-70'
                        }`}
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div className="flex items-center space-x-3 pt-1">
                            <input
                              type="checkbox"
                              checked={isSelected}
                              onChange={() => toggleTopicSelection(idx)}
                              className="w-4 h-4 rounded-sm text-emerald-600 focus:ring-emerald-500 cursor-pointer"
                            />
                            <span className="text-xs font-bold text-forest-500 dark:text-forest-400 font-mono">
                              #{idx + 1}
                            </span>
                          </div>

                          <div className="grow space-y-2">
                            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                              <input
                                type="text"
                                value={topic.name}
                                onChange={(e) => handleUpdateTopic(idx, 'name', e.target.value)}
                                className="text-xs font-bold px-2.5 py-1 rounded-md border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100 focus:ring-2 focus:ring-emerald-500 grow"
                              />

                              <div className="flex items-center space-x-2 shrink-0">
                                {isConflicting && (
                                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-100 dark:bg-amber-900/50 text-amber-800 dark:text-amber-200 border border-amber-300 dark:border-amber-700">
                                    Existing in Subject
                                  </span>
                                )}

                                <select
                                  value={topic.difficulty_level}
                                  onChange={(e) => handleUpdateTopic(idx, 'difficulty_level', e.target.value)}
                                  className="text-[11px] font-medium px-2 py-1 rounded-md border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-700 dark:text-forest-300 cursor-pointer"
                                >
                                  <option value="easy">Easy</option>
                                  <option value="intermediate">Intermediate</option>
                                  <option value="advanced">Advanced</option>
                                </select>
                              </div>
                            </div>

                            <textarea
                              rows={1}
                              value={topic.description}
                              onChange={(e) => handleUpdateTopic(idx, 'description', e.target.value)}
                              placeholder="Topic description..."
                              className="w-full text-[11px] px-2.5 py-1 rounded-md border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-600 dark:text-forest-300"
                            />

                            {/* Subtopics chips if present */}
                            {topic.subtopics?.length > 0 && (
                              <div className="flex flex-wrap gap-1.5 pt-0.5">
                                {topic.subtopics.map((sub, sIdx) => (
                                  <span
                                    key={sIdx}
                                    className="text-[10px] px-2 py-0.5 rounded-md bg-forest-100 dark:bg-forest-800 text-forest-700 dark:text-forest-300"
                                  >
                                    {sub}
                                  </span>
                                ))}
                              </div>
                            )}
                          </div>

                          <button
                            type="button"
                            onClick={() => handleRemoveTopic(idx)}
                            className="p-1 text-forest-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-950/30 rounded-md transition-colors cursor-pointer"
                            title="Remove topic"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          )}

          {/* ============================================================== */}
          {/* STEP 3: GENERATE GROUNDED QUESTIONS & PUBLISH                 */}
          {/* ============================================================== */}
          {step === 3 && (
            <div className="space-y-6">
              {/* Success Banner */}
              <div className="p-4 rounded-xl border border-emerald-200 dark:border-emerald-800/60 bg-emerald-50/80 dark:bg-emerald-950/30 text-emerald-900 dark:text-emerald-200 flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  <div>
                    <h4 className="text-xs font-bold">
                      Curriculum Saved: {savedSubject?.name} ({savedSubject?.code})
                    </h4>
                    <p className="text-[11px] text-emerald-700 dark:text-emerald-300">
                      Approved topics are now live in the curriculum. You can now generate difficult MCQs directly from the material.
                    </p>
                  </div>
                </div>
              </div>

              {/* MCQ Generation Controls */}
              <div className="p-4 rounded-xl border border-forest-100 dark:border-forest-800 bg-forest-50/30 dark:bg-forest-950/20 space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 flex items-center gap-1.5">
                    <Sparkles className="w-4 h-4 text-amber-500" />
                    Generate Diagnostic MCQs Grounded in PDF
                  </h4>
                  <span className="text-[10px] text-forest-500 dark:text-forest-400">
                    Source: {extractedData?.original_filename}
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-forest-700 dark:text-forest-300">
                      Select Topic / Unit
                    </label>
                    <select
                      value={selectedTopicForQuiz}
                      onChange={(e) => setSelectedTopicForQuiz(e.target.value)}
                      className="w-full text-xs px-3 py-2 rounded-lg border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100 cursor-pointer"
                    >
                      {topics.map((t, i) => (
                        <option key={i} value={t.name}>
                          {t.name}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-forest-700 dark:text-forest-300">
                      Target Difficulty
                    </label>
                    <select
                      value={quizDifficulty}
                      onChange={(e) => setQuizDifficulty(e.target.value)}
                      className="w-full text-xs px-3 py-2 rounded-lg border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100 cursor-pointer font-semibold text-amber-700 dark:text-amber-400"
                    >
                      <option value="Hard">Hard (Diagnostic Rigor)</option>
                      <option value="Medium">Medium (Standard Conceptual)</option>
                      <option value="Easy">Easy (Foundational Terms)</option>
                    </select>
                  </div>

                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-forest-700 dark:text-forest-300">
                      Question Count
                    </label>
                    <select
                      value={questionCount}
                      onChange={(e) => setQuestionCount(Number(e.target.value))}
                      className="w-full text-xs px-3 py-2 rounded-lg border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100 cursor-pointer"
                    >
                      <option value={3}>3 Questions</option>
                      <option value={5}>5 Questions</option>
                      <option value={10}>10 Questions</option>
                    </select>
                  </div>
                </div>

                <div className="pt-2 flex justify-end">
                  <button
                    type="button"
                    onClick={handleGenerateQuestions}
                    disabled={isGeneratingQuiz}
                    className="inline-flex items-center space-x-2 px-4 py-2 rounded-xl bg-emerald-700 hover:bg-emerald-600 dark:bg-emerald-600 dark:hover:bg-emerald-500 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-colors cursor-pointer"
                  >
                    {isGeneratingQuiz ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin text-amber-300" />
                        <span>Generating Grounded MCQs...</span>
                      </>
                    ) : (
                      <>
                        <Sparkles className="w-4 h-4 text-amber-300" />
                        <span>Generate Grounded Questions</span>
                      </>
                    )}
                  </button>
                </div>
              </div>

              {/* Review & Edit Generated Questions */}
              {generatedQuestions.length > 0 && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-bold text-forest-900 dark:text-forest-100">
                      Review Questions ({generatedQuestions.length})
                    </h4>
                    <span className="text-[11px] text-emerald-700 dark:text-emerald-400 font-semibold bg-emerald-50 dark:bg-emerald-950/40 px-2.5 py-1 rounded-full border border-emerald-200 dark:border-emerald-800">
                      Grounded in Material
                    </span>
                  </div>

                  <div className="space-y-4 max-h-80 overflow-y-auto pr-1">
                    {generatedQuestions.map((q, qIdx) => (
                      <div
                        key={qIdx}
                        className="p-4 rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-850 space-y-3 shadow-xs"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <span className="w-6 h-6 rounded-full bg-emerald-100 dark:bg-emerald-900/50 text-emerald-800 dark:text-emerald-300 text-xs font-bold flex items-center justify-center shrink-0">
                            {qIdx + 1}
                          </span>
                          <textarea
                            rows={2}
                            value={q.question}
                            onChange={(e) => handleUpdateQuestion(qIdx, 'question', e.target.value)}
                            className="w-full text-xs font-semibold px-2.5 py-1.5 rounded-lg border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100"
                          />
                          <button
                            type="button"
                            onClick={() => handleRemoveQuestion(qIdx)}
                            className="p-1 text-forest-400 hover:text-red-500 rounded-md transition-colors"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>

                        {/* Options */}
                        <div className="space-y-1.5 pl-8">
                          {['A', 'B', 'C', 'D'].map((letter, optIdx) => (
                            <div key={letter} className="flex items-center space-x-2">
                              <label className="flex items-center space-x-1.5 cursor-pointer shrink-0">
                                <input
                                  type="radio"
                                  name={`correct-${qIdx}`}
                                  value={letter}
                                  checked={q.correct_option === letter}
                                  onChange={() => handleUpdateQuestion(qIdx, 'correct_option', letter)}
                                  className="text-emerald-600 focus:ring-emerald-500"
                                />
                                <span className={`text-xs font-bold ${
                                  q.correct_option === letter ? 'text-emerald-700 dark:text-emerald-400' : 'text-forest-500'
                                }`}>
                                  Option {letter}:
                                </span>
                              </label>
                              <input
                                type="text"
                                value={q.options?.[optIdx] || ''}
                                onChange={(e) => handleUpdateOption(qIdx, optIdx, e.target.value)}
                                className="w-full text-xs px-2.5 py-1 rounded-md border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-800 dark:text-forest-200"
                              />
                            </div>
                          ))}
                        </div>

                        {/* Explanation */}
                        <div className="pl-8 pt-1">
                          <label className="text-[10px] font-bold text-forest-500 dark:text-forest-400 block mb-0.5">
                            Explanation & Pedagogical Rationale
                          </label>
                          <textarea
                            rows={2}
                            value={q.explanation}
                            onChange={(e) => handleUpdateQuestion(qIdx, 'explanation', e.target.value)}
                            className="w-full text-[11px] px-2.5 py-1 rounded-md border border-forest-200 dark:border-forest-700 bg-forest-50/50 dark:bg-forest-900/40 text-forest-700 dark:text-forest-300"
                          />
                        </div>
                      </div>
                    ))}
                  </div>

                  {/* Publish Section */}
                  <div className="p-4 rounded-xl border border-forest-200 dark:border-forest-800 bg-forest-50/40 dark:bg-forest-950/30 space-y-3">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300">
                      Assessment Publishing Parameters
                    </h4>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <div className="sm:col-span-2 space-y-1">
                        <label className="text-xs font-semibold text-forest-700 dark:text-forest-300">
                          Assessment Title
                        </label>
                        <input
                          type="text"
                          value={quizTitle}
                          onChange={(e) => setQuizTitle(e.target.value)}
                          className="w-full text-xs px-3 py-2 rounded-lg border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100"
                        />
                      </div>
                      <div className="grid grid-cols-2 gap-2">
                        <div className="space-y-1">
                          <label className="text-xs font-semibold text-forest-700 dark:text-forest-300">
                            Max Marks
                          </label>
                          <input
                            type="number"
                            value={maxMarks}
                            onChange={(e) => setMaxMarks(e.target.value)}
                            className="w-full text-xs px-2.5 py-2 rounded-lg border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100"
                          />
                        </div>
                        <div className="space-y-1">
                          <label className="text-xs font-semibold text-forest-700 dark:text-forest-300">
                            Pass Marks
                          </label>
                          <input
                            type="number"
                            value={passingMarks}
                            onChange={(e) => setPassingMarks(e.target.value)}
                            className="w-full text-xs px-2.5 py-2 rounded-lg border border-forest-200 dark:border-forest-700 bg-white dark:bg-forest-800 text-forest-900 dark:text-forest-100"
                          />
                        </div>
                      </div>
                    </div>

                    <div className="pt-2 flex justify-end">
                      <button
                        type="button"
                        onClick={handlePublishAssessment}
                        disabled={isPublishingQuiz || quizPublished}
                        className="inline-flex items-center space-x-2 px-5 py-2.5 rounded-xl bg-emerald-700 hover:bg-emerald-600 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-colors cursor-pointer"
                      >
                        {isPublishingQuiz ? (
                          <>
                            <Loader2 className="w-4 h-4 animate-spin text-amber-300" />
                            <span>Publishing to Student Portal...</span>
                          </>
                        ) : quizPublished ? (
                          <>
                            <Check className="w-4 h-4 text-emerald-300" />
                            <span>Published to Students!</span>
                          </>
                        ) : (
                          <>
                            <Send className="w-4 h-4 text-amber-300" />
                            <span>Publish Assessment to Assigned Students</span>
                          </>
                        )}
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Modal Footer Controls */}
        <div className="px-6 py-4 bg-forest-50/70 dark:bg-forest-950/50 border-t border-forest-100 dark:border-forest-800 flex items-center justify-between shrink-0">
          <div>
            {step === 2 && (
              <button
                type="button"
                onClick={() => setStep(1)}
                className="inline-flex items-center space-x-1.5 text-xs font-semibold text-forest-600 dark:text-forest-400 hover:text-forest-900 dark:hover:text-forest-100 cursor-pointer"
              >
                <ArrowLeft className="w-4 h-4" />
                <span>Back to Upload</span>
              </button>
            )}
            {step === 3 && (
              <button
                type="button"
                onClick={() => setStep(2)}
                className="inline-flex items-center space-x-1.5 text-xs font-semibold text-forest-600 dark:text-forest-400 hover:text-forest-900 dark:hover:text-forest-100 cursor-pointer"
              >
                <ArrowLeft className="w-4 h-4" />
                <span>Back to Curriculum</span>
              </button>
            )}
          </div>

          <div className="flex items-center space-x-3">
            <button
              type="button"
              onClick={handleResetModal}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-600 dark:text-forest-400 hover:bg-forest-100 dark:hover:bg-forest-800 transition-colors cursor-pointer"
            >
              {step === 3 ? 'Close & Done' : 'Cancel'}
            </button>

            {step === 1 && (
              <button
                type="button"
                onClick={handleExtract}
                disabled={!file || isExtracting}
                className="inline-flex items-center space-x-2 px-5 py-2.5 rounded-xl bg-emerald-700 hover:bg-emerald-600 dark:bg-emerald-600 dark:hover:bg-emerald-500 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-colors cursor-pointer"
              >
                {isExtracting ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin text-amber-300" />
                    <span>Extracting Curriculum with AI...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4 text-amber-300" />
                    <span>Extract Curriculum & Topics</span>
                  </>
                )}
              </button>
            )}

            {step === 2 && (
              <button
                type="button"
                onClick={handleSaveCurriculum}
                disabled={isSavingCurriculum || selectedTopicIndices.size === 0}
                className="inline-flex items-center space-x-2 px-5 py-2.5 rounded-xl bg-emerald-700 hover:bg-emerald-600 dark:bg-emerald-600 dark:hover:bg-emerald-500 text-white text-xs font-semibold shadow-xs disabled:opacity-50 transition-colors cursor-pointer"
              >
                {isSavingCurriculum ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin text-amber-300" />
                    <span>Saving Curriculum...</span>
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="w-4 h-4 text-amber-300" />
                    <span>Approve & Save ({selectedTopicIndices.size} Topics)</span>
                  </>
                )}
              </button>
            )}

            {step === 3 && (
              <button
                type="button"
                onClick={handleResetModal}
                className="inline-flex items-center space-x-2 px-5 py-2.5 rounded-xl bg-emerald-700 hover:bg-emerald-600 text-white text-xs font-semibold shadow-xs transition-colors cursor-pointer"
              >
                <Check className="w-4 h-4 text-white" />
                <span>Finish & Return to Dashboard</span>
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default SmartPdfImportModal;

