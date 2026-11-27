import React, { useState, useEffect } from 'react';
import axiosClient from '../../api/axiosClient';
import Modal from '../../components/Modal';
import { useToast } from '../../context/ToastContext';
import {
  Plus,
  Upload,
  CheckCircle2,
  AlertCircle,
  FileSpreadsheet,
  Clock,
  User,
  Download,
  Trash2,
  Sparkles,
  Layers,
  BookOpen,
  Code,
  FileText,
  Check,
  Copy,
  Terminal,
  ChevronRight,
  ChevronDown,
  Award,
  Edit3,
  Save,
  HelpCircle,
  X
} from 'lucide-react';

const InstructorAssessments = () => {
  const toast = useToast();
  const [assessments, setAssessments] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [students, setStudents] = useState([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadingTopics, setLoadingTopics] = useState(false);
  const [apiError, setApiError] = useState(null);

  // Create assessment modal
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [newAssessment, setNewAssessment] = useState({
    target_student_id: '',
    subject_id: '',
    topic_id: '',
    title: '',
    assessment_type: 'quiz',
    max_marks: 100,
    passing_marks: 40,
    weightage: 1.0,
    assessment_date: new Date().toISOString().split('T')[0],
    instructions: '',
    questions: []
  });
  const [availableTopics, setAvailableTopics] = useState([]);

  // Manual result entry modal (quick override)
  const [isResultModalOpen, setIsResultModalOpen] = useState(false);
  const [selectedAssessment, setSelectedAssessment] = useState(null);
  const [resultForm, setResultForm] = useState({
    student_id: '',
    marks_obtained: '',
    study_time_minutes: 60,
    attempt_count: 1,
    repeated_errors_count: 0,
    completion_status: 'completed',
    remarks: '',
  });

  // CSV Import Modal
  const [isImportModalOpen, setIsImportModalOpen] = useState(false);
  const [csvFile, setCsvFile] = useState(null);
  const [importSummary, setImportSummary] = useState(null);
  const [importing, setImporting] = useState(false);

  // View Submissions Modal
  const [isViewSubmissionsOpen, setIsViewSubmissionsOpen] = useState(false);
  const [loadingSubmissions, setLoadingSubmissions] = useState(false);
  const [submissionsList, setSubmissionsList] = useState([]);

  // Detailed Review & Grade Modal
  const [isGradingModalOpen, setIsGradingModalOpen] = useState(false);
  const [selectedSubmission, setSelectedSubmission] = useState(null);
  const [gradeScores, setGradeScores] = useState({});
  const [gradeRemarks, setGradeRemarks] = useState('');
  const [savingGrade, setSavingGrade] = useState(false);
  const [copiedCodeIdx, setCopiedCodeIdx] = useState(null);

  const handleViewSubmissions = async (assessment) => {
    setSelectedAssessment(assessment);
    setIsViewSubmissionsOpen(true);
    setLoadingSubmissions(true);
    try {
      const res = await axiosClient.get(`/assessments/${assessment.id}`);
      setSubmissionsList(res.data.assessment?.submissions || []);
    } catch (err) {
      toast.error('Failed to load submissions for assessment.');
      setSubmissionsList([]);
    } finally {
      setLoadingSubmissions(false);
    }
  };

  const handleOpenGradingModal = (sub) => {
    setSelectedSubmission(sub);
    const reviewList = sub.submission_answers?.review || [];
    const initialScores = {};
    reviewList.forEach((it) => {
      initialScores[it.id] = it.marks_obtained !== undefined ? it.marks_obtained : 0;
    });
    setGradeScores(initialScores);
    setGradeRemarks(sub.remarks || '');
    setIsGradingModalOpen(true);
  };

  const handleSaveGrade = async (e) => {
    e.preventDefault();
    if (!selectedSubmission) return;
    setSavingGrade(true);
    try {
      const reviewList = selectedSubmission.submission_answers?.review || [];
      let totalEarned = 0;
      let totalPossible = 0;
      reviewList.forEach((it) => {
        const score = gradeScores[it.id] !== undefined ? parseFloat(gradeScores[it.id]) : (it.marks_obtained || 0);
        totalEarned += score;
        totalPossible += (it.max_marks || 1);
      });

      const maxAssessmentMarks = selectedAssessment?.max_marks || 100;
      const scaledMarks = totalPossible > 0
        ? Math.round((totalEarned / totalPossible) * maxAssessmentMarks * 100) / 100
        : totalEarned;

      const payload = {
        question_scores: gradeScores,
        remarks: gradeRemarks,
        marks_obtained: scaledMarks
      };

      await axiosClient.post(`/assessments/results/${selectedSubmission.id}/grade`, payload);
      toast.success('Grades saved and published to student successfully!');
      setIsGradingModalOpen(false);

      // Refresh submissions list
      const res = await axiosClient.get(`/assessments/${selectedAssessment.id}`);
      setSubmissionsList(res.data.assessment?.submissions || []);
      fetchInitialData();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to update grades');
    } finally {
      setSavingGrade(false);
    }
  };

  useEffect(() => {
    fetchInitialData();
  }, []);

  const fetchInitialData = async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [subsRes, studRes, assRes] = await Promise.all([
        axiosClient.get('/subjects'),
        axiosClient.get('/users/students'),
        axiosClient.get('/assessments'),
      ]);

      setSubjects(subsRes.data.subjects || []);
      setStudents(studRes.data.students || []);
      setAssessments(assRes.data.assessments || []);
    } catch (err) {
      console.error('Error fetching assessment data:', err);
      const msg = err.response?.data?.error || 'Failed to fetch authorized subjects or assessments.';
      setApiError(msg);
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleSubjectChange = async (subId) => {
    const parsedId = subId ? parseInt(subId) : '';
    setNewAssessment((prev) => ({ ...prev, subject_id: parsedId, topic_id: '' }));
    if (!subId) {
      setAvailableTopics([]);
      return;
    }
    setLoadingTopics(true);
    try {
      const res = await axiosClient.get(`/subjects/${subId}/topics`);
      setAvailableTopics(res.data.topics || []);
    } catch (err) {
      console.error('Error fetching topics:', err);
      setAvailableTopics([]);
      toast.error(err.response?.data?.error || 'Failed to load curriculum topics for selected subject');
    } finally {
      setLoadingTopics(false);
    }
  };

  const resetNewAssessment = () => {
    setNewAssessment({
      target_student_id: '',
      subject_id: '',
      topic_id: '',
      title: '',
      assessment_type: 'quiz',
      max_marks: 100,
      passing_marks: 40,
      weightage: 1.0,
      assessment_date: new Date().toISOString().split('T')[0],
      instructions: '',
      questions: []
    });
    setAvailableTopics([]);
  };

  // ---------------- Question Builder Handlers ----------------

  const handleAddQuestion = (type = 'mcq') => {
    const nextId = (newAssessment.questions?.length || 0) + 1;
    let newQ = {
      id: nextId,
      question_type: type,
      question: '',
      marks: type === 'programming' ? 20 : (type === 'descriptive' ? 10 : 5),
      explanation: ''
    };

    if (type === 'mcq') {
      newQ.options = ['', '', '', ''];
      newQ.correct_option = 'A';
    } else if (type === 'short_answer') {
      newQ.sample_answer = '';
      newQ.acceptable_answers = '';
      newQ.keywords = '';
    } else if (type === 'descriptive') {
      newQ.sample_answer = '';
      newQ.key_points = '';
    } else if (type === 'programming') {
      newQ.problem_statement = '';
      newQ.input_format = 'Standard input';
      newQ.output_format = 'Standard output';
      newQ.constraints = '1 <= n <= 1000';
      newQ.supported_languages = ['python', 'cpp', 'c', 'java'];
      newQ.sample_test_cases = [
        { input: '', output: '', explanation: '' }
      ];
      newQ.hidden_test_cases = [
        { input: '', output: '' }
      ];
    }

    setNewAssessment((prev) => ({
      ...prev,
      questions: [...(prev.questions || []), newQ]
    }));
  };

  const handleQuestionTypeChange = (idx, newType) => {
    const updated = [...(newAssessment.questions || [])];
    const prevQ = updated[idx];
    let newQ = {
      ...prevQ,
      question_type: newType,
      marks: newType === 'programming' ? 20 : (newType === 'descriptive' ? 10 : 5)
    };

    if (newType === 'mcq') {
      newQ.options = prevQ.options || ['', '', '', ''];
      newQ.correct_option = prevQ.correct_option || 'A';
    } else if (newType === 'short_answer') {
      newQ.sample_answer = prevQ.sample_answer || '';
      newQ.acceptable_answers = prevQ.acceptable_answers || '';
      newQ.keywords = prevQ.keywords || '';
    } else if (newType === 'descriptive') {
      newQ.sample_answer = prevQ.sample_answer || '';
      newQ.key_points = prevQ.key_points || '';
    } else if (newType === 'programming') {
      newQ.problem_statement = prevQ.problem_statement || prevQ.question || '';
      newQ.input_format = prevQ.input_format || 'Standard input';
      newQ.output_format = prevQ.output_format || 'Standard output';
      newQ.constraints = prevQ.constraints || '1 <= n <= 1000';
      newQ.supported_languages = prevQ.supported_languages || ['python', 'cpp', 'c', 'java'];
      newQ.sample_test_cases = prevQ.sample_test_cases?.length > 0
        ? prevQ.sample_test_cases
        : [{ input: '', output: '', explanation: '' }];
      newQ.hidden_test_cases = prevQ.hidden_test_cases?.length > 0
        ? prevQ.hidden_test_cases
        : [{ input: '', output: '' }];
    }

    updated[idx] = newQ;
    setNewAssessment((prev) => ({ ...prev, questions: updated }));
  };

  const handleRemoveQuestion = (idx) => {
    const updated = newAssessment.questions.filter((_, i) => i !== idx);
    setNewAssessment((prev) => ({ ...prev, questions: updated }));
  };

  const handleQuestionChange = (idx, field, value) => {
    const updated = [...(newAssessment.questions || [])];
    updated[idx] = { ...updated[idx], [field]: value };
    setNewAssessment((prev) => ({ ...prev, questions: updated }));
  };

  const handleOptionChange = (qIdx, optIdx, value) => {
    const updated = [...(newAssessment.questions || [])];
    const opts = [...(updated[qIdx].options || ['', '', '', ''])];
    opts[optIdx] = value;
    updated[qIdx] = { ...updated[qIdx], options: opts };
    setNewAssessment((prev) => ({ ...prev, questions: updated }));
  };

  // Programming test cases handlers
  const handleAddSampleCase = (qIdx) => {
    const updated = [...(newAssessment.questions || [])];
    const cases = [...(updated[qIdx].sample_test_cases || [])];
    cases.push({ input: '', output: '', explanation: '' });
    updated[qIdx] = { ...updated[qIdx], sample_test_cases: cases };
    setNewAssessment((prev) => ({ ...prev, questions: updated }));
  };

  const handleRemoveSampleCase = (qIdx, cIdx) => {
    const updated = [...(newAssessment.questions || [])];
    const cases = (updated[qIdx].sample_test_cases || []).filter((_, i) => i !== cIdx);
    updated[qIdx] = { ...updated[qIdx], sample_test_cases: cases };
    setNewAssessment((prev) => ({ ...prev, questions: updated }));
  };

  const handleSampleCaseChange = (qIdx, cIdx, field, val) => {
    const updated = [...(newAssessment.questions || [])];
    const cases = [...(updated[qIdx].sample_test_cases || [])];
    cases[cIdx] = { ...cases[cIdx], [field]: val };
    updated[qIdx] = { ...updated[qIdx], sample_test_cases: cases };
    setNewAssessment((prev) => ({ ...prev, questions: updated }));
  };

  const handleAddHiddenCase = (qIdx) => {
    const updated = [...(newAssessment.questions || [])];
    const cases = [...(updated[qIdx].hidden_test_cases || [])];
    cases.push({ input: '', output: '' });
    updated[qIdx] = { ...updated[qIdx], hidden_test_cases: cases };
    setNewAssessment((prev) => ({ ...prev, questions: updated }));
  };

  const handleRemoveHiddenCase = (qIdx, cIdx) => {
    const updated = [...(newAssessment.questions || [])];
    const cases = (updated[qIdx].hidden_test_cases || []).filter((_, i) => i !== cIdx);
    updated[qIdx] = { ...updated[qIdx], hidden_test_cases: cases };
    setNewAssessment((prev) => ({ ...prev, questions: updated }));
  };

  const handleHiddenCaseChange = (qIdx, cIdx, field, val) => {
    const updated = [...(newAssessment.questions || [])];
    const cases = [...(updated[qIdx].hidden_test_cases || [])];
    cases[cIdx] = { ...cases[cIdx], [field]: val };
    updated[qIdx] = { ...updated[qIdx], hidden_test_cases: cases };
    setNewAssessment((prev) => ({ ...prev, questions: updated }));
  };

  const totalQuestionMarks = (newAssessment.questions || []).reduce((acc, q) => acc + (parseFloat(q.marks) || 0), 0);

  const handleSyncMaxMarks = () => {
    if (totalQuestionMarks > 0) {
      setNewAssessment((prev) => ({
        ...prev,
        max_marks: totalQuestionMarks,
        passing_marks: Math.round(totalQuestionMarks * 0.4)
      }));
      toast.info(`Updated Max Marks to ${totalQuestionMarks} and Passing Marks to ${Math.round(totalQuestionMarks * 0.4)}.`);
    }
  };

  // ---------------- Create Assessment Submission ----------------

  const handleCreateAssessment = async (e) => {
    e.preventDefault();

    if (!newAssessment.subject_id) {
      toast.warning('Please select an authorized subject.');
      return;
    }

    if (!newAssessment.title.trim()) {
      toast.warning('Assessment title is required.');
      return;
    }

    const qList = newAssessment.questions || [];
    if (newAssessment.assessment_type === 'quiz' || newAssessment.assessment_type === 'exam') {
      if (qList.length === 0) {
        toast.warning('Please add at least one question (MCQ, Short Answer, Descriptive, or Programming).');
        return;
      }
      for (let i = 0; i < qList.length; i++) {
        const q = qList[i];
        const qNum = i + 1;
        const qType = q.question_type || 'mcq';

        if (!q.question || !q.question.trim()) {
          toast.warning(`Question #${qNum} is missing prompt/title text.`);
          return;
        }

        if (qType === 'mcq') {
          if (!q.options || q.options.some((o) => !o || !o.trim())) {
            toast.warning(`Please provide all 4 options for Multiple Choice Question #${qNum}.`);
            return;
          }
          if (!q.correct_option) {
            toast.warning(`Please designate the correct answer for Multiple Choice Question #${qNum}.`);
            return;
          }
        } else if (qType === 'short_answer') {
          if (!q.sample_answer?.trim() && !q.acceptable_answers?.trim()) {
            toast.warning(`Please provide a sample answer or acceptable alternatives for Short Answer Question #${qNum}.`);
            return;
          }
        } else if (qType === 'descriptive') {
          if (!q.sample_answer?.trim()) {
            toast.warning(`Please provide a sample answer or grading rubric for Descriptive Question #${qNum}.`);
            return;
          }
        } else if (qType === 'programming') {
          const sampleCases = q.sample_test_cases || [];
          if (sampleCases.length === 0 || !sampleCases[0].input?.trim() || !sampleCases[0].output?.trim()) {
            toast.warning(`Please provide at least one sample test case with input and expected output for Programming Question #${qNum}.`);
            return;
          }
        }
      }
    }

    try {
      const formattedQuestions = qList.map((q, idx) => {
        const qType = q.question_type || 'mcq';
        const base = {
          id: idx + 1,
          question_type: qType,
          question: q.question.trim(),
          marks: parseFloat(q.marks) || 10,
          explanation: q.explanation?.trim() || ''
        };

        if (qType === 'mcq') {
          return {
            ...base,
            options: (q.options || ['', '', '', '']).map((o) => o.trim()),
            correct_option: q.correct_option || 'A'
          };
        } else if (qType === 'short_answer') {
          const acceptable = typeof q.acceptable_answers === 'string'
            ? q.acceptable_answers.split(',').map((s) => s.trim()).filter(Boolean)
            : (q.acceptable_answers || []);
          const keywords = typeof q.keywords === 'string'
            ? q.keywords.split(',').map((s) => s.trim()).filter(Boolean)
            : (q.keywords || []);
          return {
            ...base,
            sample_answer: q.sample_answer?.trim() || '',
            acceptable_answers: acceptable.length > 0 ? acceptable : [q.sample_answer?.trim() || ''],
            keywords
          };
        } else if (qType === 'descriptive') {
          const keyPoints = typeof q.key_points === 'string'
            ? q.key_points.split(/[\n,]+/).map((s) => s.trim()).filter(Boolean)
            : (q.key_points || []);
          return {
            ...base,
            sample_answer: q.sample_answer?.trim() || '',
            key_points: keyPoints
          };
        } else if (qType === 'programming') {
          return {
            ...base,
            problem_statement: q.problem_statement?.trim() || q.question.trim(),
            input_format: q.input_format?.trim() || 'Standard Input',
            output_format: q.output_format?.trim() || 'Standard Output',
            constraints: q.constraints?.trim() || '',
            supported_languages: q.supported_languages || ['python', 'cpp', 'c', 'java'],
            sample_test_cases: (q.sample_test_cases || []).map((sc) => ({
              input: sc.input || '',
              output: sc.output || '',
              explanation: sc.explanation || ''
            })),
            hidden_test_cases: (q.hidden_test_cases || []).map((hc) => ({
              input: hc.input || '',
              output: hc.output || ''
            }))
          };
        }
        return base;
      });

      const payload = {
        subject_id: parseInt(newAssessment.subject_id),
        topic_id: newAssessment.topic_id ? parseInt(newAssessment.topic_id) : null,
        target_student_id: newAssessment.target_student_id ? parseInt(newAssessment.target_student_id) : null,
        title: newAssessment.title.trim(),
        assessment_type: newAssessment.assessment_type,
        max_marks: parseFloat(newAssessment.max_marks),
        passing_marks: parseFloat(newAssessment.passing_marks),
        weightage: parseFloat(newAssessment.weightage) || 1.0,
        assessment_date: newAssessment.assessment_date,
        instructions: newAssessment.instructions?.trim() || '',
        questions: (newAssessment.assessment_type === 'quiz' || newAssessment.assessment_type === 'exam')
          ? formattedQuestions
          : undefined
      };

      await axiosClient.post('/assessments', payload);
      setIsCreateModalOpen(false);
      resetNewAssessment();
      toast.success('Assessment published successfully to authorized students!');
      const res = await axiosClient.get('/assessments');
      setAssessments(res.data.assessments || []);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to create assessment');
    }
  };

  const handleRecordResult = async (e) => {
    e.preventDefault();
    try {
      await axiosClient.post(`/assessments/${selectedAssessment.id}/results`, resultForm);
      setIsResultModalOpen(false);
      toast.success('Student score saved successfully!');
      fetchInitialData();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to record student result');
    }
  };

  const handleCsvImport = async (e) => {
    e.preventDefault();
    if (!csvFile || !selectedAssessment) return;
    setImporting(true);
    setImportSummary(null);

    const formData = new FormData();
    formData.append('file', csvFile);

    try {
      const res = await axiosClient.post(`/assessments/${selectedAssessment.id}/import-results`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setImportSummary(res.data);
      toast.success(`Import complete: ${res.data.imported_count} scores recorded!`);
      fetchInitialData();
    } catch (err) {
      toast.error(err.response?.data?.error || 'CSV import failed');
    } finally {
      setImporting(false);
    }
  };

  const filteredAssessments = selectedSubjectId
    ? assessments.filter((a) => a.subject_id === parseInt(selectedSubjectId))
    : assessments;

  const filteredModalSubjects = newAssessment.target_student_id
    ? subjects.filter((s) => s.student_id === parseInt(newAssessment.target_student_id) || s.student_id == null)
    : subjects;

  const handleDownloadTemplate = async () => {
    try {
      const url = selectedSubjectId
        ? `/assessments/template.csv?subject_id=${selectedSubjectId}`
        : '/assessments/template.csv';
      const response = await axiosClient.get(url, {
        responseType: 'blob',
      });
      const urlBlob = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = urlBlob;
      link.setAttribute('download', 'gradebook_template.csv');
      document.body.appendChild(link);
      link.click();
      link.parentNode.removeChild(link);
      toast.success('Gradebook CSV template downloaded');
    } catch (err) {
      toast.error('Failed to download CSV template');
    }
  };

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold font-serif text-forest-950 dark:text-forest-100 tracking-tight">
            Assessments & Gradebook
          </h1>
          <p className="text-xs sm:text-sm text-forest-600 dark:text-forest-400 mt-1 max-w-2xl">
            Publish quizzes with MCQs, short answers, descriptive essays, and coding challenges. Review submissions and award grades.
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <button
            onClick={handleDownloadTemplate}
            className="inline-flex items-center space-x-1.5 px-3.5 py-2.5 bg-white dark:bg-forest-950 hover:bg-forest-50 dark:hover:bg-forest-900 text-forest-700 dark:text-forest-300 border border-forest-200 dark:border-forest-800 rounded-xl text-xs font-semibold shadow-xs transition-colors shrink-0 cursor-pointer"
            title="Download CSV Gradebook Template"
          >
            <Download className="w-4 h-4 text-forest-500" />
            <span>CSV Template</span>
          </button>
          <button
            onClick={() => {
              resetNewAssessment();
              setIsCreateModalOpen(true);
            }}
            className="inline-flex items-center space-x-1.5 px-4 py-2.5 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold shadow-xs transition-colors shrink-0 cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>New Assessment</span>
          </button>
        </div>
      </div>

      {/* API Error Alert if subjects/assessments failed */}
      {apiError && (
        <div className="p-4 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 rounded-2xl flex items-center justify-between text-xs text-rose-800 dark:text-rose-200">
          <div className="flex items-center space-x-2">
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
            <span>{apiError}</span>
          </div>
          <button
            onClick={fetchInitialData}
            className="px-3 py-1 bg-rose-100 hover:bg-rose-200 text-rose-900 rounded-lg font-bold"
          >
            Retry
          </button>
        </div>
      )}

      {/* Filter bar */}
      <div className="flex flex-col sm:flex-row sm:items-center gap-3 bg-white dark:bg-forest-950 p-3 sm:p-4 rounded-2xl border border-forest-200/80 dark:border-forest-800/80">
        <label className="text-xs font-semibold text-forest-600 dark:text-forest-400 uppercase tracking-wider pl-1">
          Filter by Subject:
        </label>
        <select
          value={selectedSubjectId}
          onChange={(e) => setSelectedSubjectId(e.target.value)}
          className="px-3 py-1.5 rounded-lg border border-forest-200 dark:border-forest-800 text-xs font-medium text-forest-800 dark:text-forest-200 bg-ivory-50/70 dark:bg-forest-900/60 focus:outline-none"
        >
          <option value="">All Authorized Subjects</option>
          {subjects.map((s) => (
            <option key={s.id} value={s.id}>
              {s.code} - {s.name} {s.student_name ? `(${s.student_name})` : '(Class)'}
            </option>
          ))}
        </select>
      </div>

      {/* Assessment Table */}
      <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm min-w-[650px]">
            <thead>
              <tr className="border-b border-forest-200 dark:border-forest-800/80 bg-forest-50/50 dark:bg-forest-900/40 text-[11px] font-bold text-forest-500 dark:text-forest-400 uppercase tracking-wider">
                <th className="px-5 py-3.5">Title & Subject</th>
                <th className="px-5 py-3.5">Type</th>
                <th className="px-5 py-3.5">Date</th>
                <th className="px-5 py-3.5">Max Marks</th>
                <th className="px-5 py-3.5">Submissions</th>
                <th className="px-5 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-forest-100 dark:divide-forest-900/60 text-forest-800 dark:text-forest-200">
              {filteredAssessments.map((a) => (
                <tr key={a.id} className="hover:bg-forest-50/50 dark:hover:bg-forest-900/30 transition-colors">
                  <td className="px-5 py-3.5">
                    <p className="font-semibold text-forest-950 dark:text-forest-100">{a.title}</p>
                    <p className="text-xs text-forest-500 dark:text-forest-400">{a.subject_name} • {a.topic_name}</p>
                  </td>
                  <td className="px-5 py-3.5">
                    <span className="capitalize text-xs font-semibold px-2.5 py-1 rounded-full bg-forest-100/70 dark:bg-forest-900 text-forest-700 dark:text-forest-300 border border-forest-200 dark:border-forest-800">
                      {a.assessment_type}
                    </span>
                  </td>
                  <td className="px-5 py-3.5 text-xs text-forest-600 dark:text-forest-400">{a.assessment_date}</td>
                  <td className="px-5 py-3.5 font-mono text-xs">{a.max_marks} pts</td>
                  <td className="px-5 py-3.5">
                    <span className="text-xs font-semibold bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 px-2.5 py-0.5 rounded-md">
                      {a.submissions_count} submitted
                    </span>
                  </td>
                  <td className="px-6 py-4 text-right space-x-2">
                    <button
                      onClick={() => handleViewSubmissions(a)}
                      className="px-2.5 py-1.5 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800 border border-emerald-200 text-xs font-semibold rounded-lg transition-colors inline-flex items-center space-x-1"
                      title="View Student Submissions & Auto-Graded Scores"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
                      <span>Submissions ({a.submissions_count})</span>
                    </button>
                    <button
                      onClick={() => {
                        setSelectedAssessment(a);
                        setResultForm({
                          student_id: students.length > 0 ? students[0].id : '',
                          marks_obtained: '',
                          study_time_minutes: 60,
                          attempt_count: 1,
                          repeated_errors_count: 0,
                          completion_status: 'completed',
                          remarks: '',
                        });
                        setIsResultModalOpen(true);
                      }}
                      className="px-2.5 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-lg transition-colors"
                    >
                      Record Grade
                    </button>
                    <button
                      onClick={() => {
                        setSelectedAssessment(a);
                        setCsvFile(null);
                        setImportSummary(null);
                        setIsImportModalOpen(true);
                      }}
                      className="px-2.5 py-1.5 bg-forest-50 hover:bg-forest-100 text-forest-800 border border-forest-200 dark:bg-forest-900 dark:text-forest-200 dark:border-forest-750 text-xs font-semibold rounded-lg transition-colors inline-flex items-center space-x-1"
                    >
                      <Upload className="w-3 h-3" />
                      <span>CSV Import</span>
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create Assessment Modal */}
      <Modal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        title="Create New Assessment"
        maxWidth="max-w-4xl"
      >
        <form onSubmit={handleCreateAssessment} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Assign to Student / Class
            </label>
            <select
              value={newAssessment.target_student_id || ''}
              onChange={(e) => {
                const sId = e.target.value;
                setNewAssessment((prev) => ({
                  ...prev,
                  target_student_id: sId,
                  subject_id: '',
                  topic_id: ''
                }));
                setAvailableTopics([]);
              }}
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            >
              <option value="">All Assigned Students (Course-wide)</option>
              {students.map((st) => (
                <option key={st.id} value={st.id}>
                  {st.full_name} ({st.email})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Subject *
            </label>
            <select
              value={newAssessment.subject_id}
              onChange={(e) => handleSubjectChange(e.target.value)}
              required
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            >
              <option value="">Select authorized subject...</option>
              {filteredModalSubjects.map((s) => {
                const ownerNote = s.student_name ? ` (Student: ${s.student_name})` : ' (Course-wide)';
                return (
                  <option key={s.id} value={s.id}>
                    {s.code} - {s.name}{ownerNote}
                  </option>
                );
              })}
            </select>
            {filteredModalSubjects.length === 0 && (
              <p className="text-[11px] text-amber-600 dark:text-amber-400 mt-1">
                No authorized subjects found. Create a subject or have an assigned student create one.
              </p>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Curriculum Topic
            </label>
            <select
              value={newAssessment.topic_id}
              onChange={(e) => setNewAssessment({ ...newAssessment, topic_id: e.target.value })}
              disabled={!newAssessment.subject_id || loadingTopics}
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 disabled:opacity-50 disabled:bg-forest-50/50"
            >
              {!newAssessment.subject_id ? (
                <option value="">-- Select a Subject first --</option>
              ) : loadingTopics ? (
                <option value="">Loading curriculum topics...</option>
              ) : availableTopics.length === 0 ? (
                <option value="">General Subject Assessment (No syllabus topics found)</option>
              ) : (
                <>
                  <option value="">General Subject Assessment (or select topic)</option>
                  {availableTopics.map((t) => (
                    <option key={t.id} value={t.id}>{t.name}</option>
                  ))}
                </>
              )}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Assessment Title *
            </label>
            <input
              type="text"
              value={newAssessment.title}
              onChange={(e) => setNewAssessment({ ...newAssessment, title: e.target.value })}
              placeholder="e.g. Quiz 1: Algorithms & Data Structures"
              required
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Assessment Type
              </label>
              <select
                value={newAssessment.assessment_type}
                onChange={(e) => setNewAssessment({ ...newAssessment, assessment_type: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              >
                <option value="quiz">Quiz (Interactive / Formative)</option>
                <option value="exam">Examination (Formal Assessment)</option>
                <option value="assignment">Assignment</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Assessment Date *
              </label>
              <input
                type="date"
                value={newAssessment.assessment_date}
                onChange={(e) => setNewAssessment({ ...newAssessment, assessment_date: e.target.value })}
                required
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Max Marks *
              </label>
              <input
                type="number"
                value={newAssessment.max_marks}
                onChange={(e) => setNewAssessment({ ...newAssessment, max_marks: parseFloat(e.target.value) || 100 })}
                min={1}
                required
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Passing Marks *
              </label>
              <input
                type="number"
                value={newAssessment.passing_marks}
                onChange={(e) => setNewAssessment({ ...newAssessment, passing_marks: parseFloat(e.target.value) || 40 })}
                min={0}
                required
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Instructions & Syllabus Topics (Optional)
            </label>
            <textarea
              rows={2}
              value={newAssessment.instructions || ''}
              onChange={(e) => setNewAssessment({ ...newAssessment, instructions: e.target.value })}
              placeholder="e.g. Topics covered: DFS, BFS, and Dijkstra algorithm."
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          {/* Question Builder for Quizzes and Examinations */}
          {(newAssessment.assessment_type === 'quiz' || newAssessment.assessment_type === 'exam') && (
            <div className="space-y-4 pt-3 border-t border-forest-100 dark:border-forest-800">
              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2">
                <div>
                  <h4 className="text-sm font-bold font-serif text-forest-950 dark:text-forest-100 flex items-center space-x-1.5">
                    <Sparkles className="w-4 h-4 text-emerald-600" />
                    <span>Assessment Questions ({newAssessment.questions?.length || 0})</span>
                  </h4>
                  <p className="text-[11px] text-forest-500">
                    Add multiple-choice, short-answer, descriptive essays, or coding questions with auto-grading.
                  </p>
                </div>

                <div className="flex items-center gap-1.5 flex-wrap">
                  <button
                    type="button"
                    onClick={() => handleAddQuestion('mcq')}
                    className="px-2.5 py-1 text-xs font-bold rounded-lg bg-emerald-50 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 hover:bg-emerald-100 transition-colors flex items-center space-x-1 cursor-pointer"
                  >
                    <Plus className="w-3 h-3" />
                    <span>+ MCQ</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => handleAddQuestion('short_answer')}
                    className="px-2.5 py-1 text-xs font-bold rounded-lg bg-forest-50 dark:bg-forest-900/60 text-forest-800 dark:text-forest-200 border border-forest-200 dark:border-forest-750 hover:bg-forest-100 transition-colors flex items-center space-x-1 cursor-pointer"
                  >
                    <Plus className="w-3 h-3" />
                    <span>+ Short Ans</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => handleAddQuestion('descriptive')}
                    className="px-2.5 py-1 text-xs font-bold rounded-lg bg-gold-50 dark:bg-gold-950/60 text-gold-800 dark:text-gold-300 border border-gold-300 dark:border-gold-800 hover:bg-gold-100 transition-colors flex items-center space-x-1 cursor-pointer"
                  >
                    <Plus className="w-3 h-3" />
                    <span>+ Descriptive</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => handleAddQuestion('programming')}
                    className="px-2.5 py-1 text-xs font-bold rounded-lg bg-amber-50 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300 border border-amber-200 dark:border-amber-800 hover:bg-amber-100 transition-colors flex items-center space-x-1 cursor-pointer"
                  >
                    <Code className="w-3 h-3" />
                    <span>+ Coding</span>
                  </button>
                </div>
              </div>

              {/* Question summary & sync banner */}
              {newAssessment.questions?.length > 0 && (
                <div className="flex items-center justify-between p-2.5 bg-forest-50 dark:bg-forest-900/40 rounded-xl border border-forest-200 dark:border-forest-800 text-xs">
                  <div className="flex items-center space-x-2">
                    <span className="text-forest-600 dark:text-forest-400">Total Question Marks:</span>
                    <strong className="text-emerald-700 dark:text-emerald-300 font-mono text-sm">{totalQuestionMarks} pts</strong>
                    <span className="text-forest-400">/ Max Marks: {newAssessment.max_marks} pts</span>
                  </div>
                  {totalQuestionMarks !== newAssessment.max_marks && (
                    <button
                      type="button"
                      onClick={handleSyncMaxMarks}
                      className="px-2.5 py-1 bg-white dark:bg-forest-950 border border-forest-200 dark:border-forest-750 text-forest-700 dark:text-forest-300 hover:bg-forest-100 dark:hover:bg-forest-900 rounded-lg text-[11px] font-semibold transition-colors"
                    >
                      Sync Max Marks ({totalQuestionMarks} pts)
                    </button>
                  )}
                </div>
              )}

              {(!newAssessment.questions || newAssessment.questions.length === 0) ? (
                <div className="p-8 bg-forest-50/50 dark:bg-forest-900/30 rounded-xl border border-dashed border-forest-200 dark:border-forest-800 text-center space-y-2">
                  <BookOpen className="w-8 h-8 text-forest-400 mx-auto" />
                  <p className="text-xs text-forest-600 dark:text-forest-400 font-medium">
                    No questions added yet. Use the buttons above to add Multiple-Choice, Short Answer, Descriptive, or Coding questions.
                  </p>
                </div>
              ) : (
                <div className="space-y-4 max-h-[480px] overflow-y-auto pr-1">
                  {newAssessment.questions.map((q, qIdx) => {
                    const qType = q.question_type || 'mcq';
                    return (
                      <div
                        key={qIdx}
                        className="p-4 bg-forest-50/50 dark:bg-forest-900/40 rounded-xl border border-forest-200 dark:border-forest-800 space-y-3"
                      >
                        {/* Question Card Header */}
                        <div className="flex flex-wrap justify-between items-center gap-2">
                          <div className="flex items-center space-x-2">
                            <span className="text-xs font-bold text-forest-800 dark:text-forest-200 font-mono">
                              #{qIdx + 1}
                            </span>
                            <select
                              value={qType}
                              onChange={(e) => handleQuestionTypeChange(qIdx, e.target.value)}
                              className="px-2.5 py-1 rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-xs font-semibold text-forest-800 dark:text-forest-200 focus:outline-none"
                            >
                              <option value="mcq">Multiple Choice (MCQ)</option>
                              <option value="short_answer">Short Answer</option>
                              <option value="descriptive">Descriptive Answer / Essay</option>
                              <option value="programming">Programming Problem</option>
                            </select>
                          </div>

                          <div className="flex items-center space-x-2">
                            <div className="flex items-center space-x-1">
                              <label className="text-[11px] text-forest-500 font-semibold">Marks:</label>
                              <input
                                type="number"
                                min="1"
                                value={q.marks || 10}
                                onChange={(e) => handleQuestionChange(qIdx, 'marks', parseFloat(e.target.value) || 0)}
                                className="w-14 px-2 py-0.5 text-xs rounded border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 font-mono text-center"
                              />
                            </div>
                            <button
                              type="button"
                              onClick={() => handleRemoveQuestion(qIdx)}
                              className="p-1 text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40 rounded transition-colors"
                              title="Remove Question"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </div>

                        {/* Question Prompt / Problem Statement */}
                        <div>
                          <label className="block text-[11px] font-semibold text-forest-700 dark:text-forest-300 mb-1">
                            {qType === 'programming' ? 'Problem Title / Concept' : 'Question Prompt *'}
                          </label>
                          <input
                            type="text"
                            value={q.question || ''}
                            onChange={(e) => handleQuestionChange(qIdx, 'question', e.target.value)}
                            placeholder={qType === 'programming' ? 'e.g. Factorial of Large Numbers' : 'Enter question prompt...'}
                            required
                            className="w-full px-3 py-2 text-xs rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-1 focus:ring-emerald-600"
                          />
                        </div>

                        {/* --- MCQ UI --- */}
                        {qType === 'mcq' && (
                          <div className="space-y-1.5 pt-1">
                            <span className="text-[11px] font-semibold text-forest-600 dark:text-forest-400">
                              Options (Select radio for the correct answer key):
                            </span>
                            {['A', 'B', 'C', 'D'].map((letter, optIdx) => {
                              const isCorrect = (q.correct_option || 'A').toUpperCase() === letter;
                              return (
                                <div key={optIdx} className="flex items-center space-x-2">
                                  <label className="flex items-center space-x-1 cursor-pointer">
                                    <input
                                      type="radio"
                                      name={`correct_option_${qIdx}`}
                                      checked={isCorrect}
                                      onChange={() => handleQuestionChange(qIdx, 'correct_option', letter)}
                                      className="text-emerald-600 focus:ring-emerald-500"
                                    />
                                    <span className="text-xs font-bold text-forest-700 dark:text-forest-300 w-4">
                                      {letter}
                                    </span>
                                  </label>
                                  <input
                                    type="text"
                                    value={q.options?.[optIdx] || ''}
                                    onChange={(e) => handleOptionChange(qIdx, optIdx, e.target.value)}
                                    placeholder={`Option ${letter} text...`}
                                    required
                                    className={`w-full px-2.5 py-1.5 text-xs rounded-lg border bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none ${
                                      isCorrect
                                        ? 'border-emerald-500 ring-1 ring-emerald-500 font-semibold'
                                        : 'border-forest-200 dark:border-forest-750'
                                    }`}
                                  />
                                </div>
                              );
                            })}
                          </div>
                        )}

                        {/* --- Short Answer UI --- */}
                        {qType === 'short_answer' && (
                          <div className="space-y-2 pt-1">
                            <div>
                              <label className="block text-[11px] font-semibold text-forest-700 dark:text-forest-300 mb-1">
                                Primary Model / Sample Answer *
                              </label>
                              <input
                                type="text"
                                value={q.sample_answer || ''}
                                onChange={(e) => handleQuestionChange(qIdx, 'sample_answer', e.target.value)}
                                placeholder="e.g. O(log n)"
                                required
                                className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none"
                              />
                            </div>
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                              <div>
                                <label className="block text-[11px] font-semibold text-forest-600 dark:text-forest-400 mb-1">
                                  Acceptable Variations (Comma-separated)
                                </label>
                                <input
                                  type="text"
                                  value={q.acceptable_answers || ''}
                                  onChange={(e) => handleQuestionChange(qIdx, 'acceptable_answers', e.target.value)}
                                  placeholder="e.g. logarithmic, log n, O(logn)"
                                  className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none"
                                />
                              </div>
                              <div>
                                <label className="block text-[11px] font-semibold text-forest-600 dark:text-forest-400 mb-1">
                                  Keywords for Partial Grading
                                </label>
                                <input
                                  type="text"
                                  value={q.keywords || ''}
                                  onChange={(e) => handleQuestionChange(qIdx, 'keywords', e.target.value)}
                                  placeholder="e.g. binary search, divide, half"
                                  className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none"
                                />
                              </div>
                            </div>
                          </div>
                        )}

                        {/* --- Descriptive UI --- */}
                        {qType === 'descriptive' && (
                          <div className="space-y-2 pt-1">
                            <div>
                              <label className="block text-[11px] font-semibold text-forest-700 dark:text-forest-300 mb-1">
                                Model Answer / Grading Rubric *
                              </label>
                              <textarea
                                rows={2}
                                value={q.sample_answer || ''}
                                onChange={(e) => handleQuestionChange(qIdx, 'sample_answer', e.target.value)}
                                placeholder="Explain the expected key arguments, core concepts, and rubric criteria..."
                                required
                                className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none"
                              />
                            </div>
                            <div>
                              <label className="block text-[11px] font-semibold text-forest-600 dark:text-forest-400 mb-1">
                                Key Grading Points (Comma or newline-separated criteria)
                              </label>
                              <input
                                type="text"
                                value={q.key_points || ''}
                                onChange={(e) => handleQuestionChange(qIdx, 'key_points', e.target.value)}
                                placeholder="e.g. Base case, Recursive step, Stack overflow prevention, Space complexity"
                                className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none"
                              />
                            </div>
                          </div>
                        )}

                        {/* --- Programming UI --- */}
                        {qType === 'programming' && (
                          <div className="space-y-3 pt-1">
                            <div>
                              <label className="block text-[11px] font-semibold text-forest-700 dark:text-forest-300 mb-1">
                                Detailed Problem Statement *
                              </label>
                              <textarea
                                rows={3}
                                value={q.problem_statement || ''}
                                onChange={(e) => handleQuestionChange(qIdx, 'problem_statement', e.target.value)}
                                placeholder="Given an integer n, compute and return n factorial (n!)..."
                                required
                                className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none"
                              />
                            </div>

                            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                              <div>
                                <label className="block text-[10px] font-semibold text-forest-600 dark:text-forest-400 mb-1">
                                  Input Format
                                </label>
                                <input
                                  type="text"
                                  value={q.input_format || ''}
                                  onChange={(e) => handleQuestionChange(qIdx, 'input_format', e.target.value)}
                                  placeholder="e.g. Single integer n"
                                  className="w-full px-2 py-1 text-xs rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none"
                                />
                              </div>
                              <div>
                                <label className="block text-[10px] font-semibold text-forest-600 dark:text-forest-400 mb-1">
                                  Output Format
                                </label>
                                <input
                                  type="text"
                                  value={q.output_format || ''}
                                  onChange={(e) => handleQuestionChange(qIdx, 'output_format', e.target.value)}
                                  placeholder="e.g. A single integer result"
                                  className="w-full px-2 py-1 text-xs rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none"
                                />
                              </div>
                              <div>
                                <label className="block text-[10px] font-semibold text-forest-600 dark:text-forest-400 mb-1">
                                  Constraints
                                </label>
                                <input
                                  type="text"
                                  value={q.constraints || ''}
                                  onChange={(e) => handleQuestionChange(qIdx, 'constraints', e.target.value)}
                                  placeholder="e.g. 1 <= n <= 20"
                                  className="w-full px-2 py-1 text-xs rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-950 dark:text-forest-100 focus:outline-none"
                                />
                              </div>
                            </div>

                            {/* Sample Test Cases */}
                            <div className="space-y-2 pt-1 border-t border-forest-100 dark:border-forest-800">
                              <div className="flex justify-between items-center">
                                <span className="text-[11px] font-bold text-forest-800 dark:text-forest-200 flex items-center space-x-1">
                                  <Terminal className="w-3.5 h-3.5 text-emerald-600" />
                                  <span>Sample Test Cases (Visible to Students)</span>
                                </span>
                                <button
                                  type="button"
                                  onClick={() => handleAddSampleCase(qIdx)}
                                  className="text-[10px] font-bold text-emerald-700 hover:text-emerald-800 dark:text-emerald-400 flex items-center space-x-0.5"
                                >
                                  <Plus className="w-3 h-3" />
                                  <span>Add Sample Case</span>
                                </button>
                              </div>

                              {(q.sample_test_cases || []).map((sc, scIdx) => (
                                <div key={scIdx} className="p-2.5 bg-white dark:bg-forest-950 rounded-lg border border-forest-200 dark:border-forest-800 space-y-1.5">
                                  <div className="flex justify-between items-center text-[10px] font-semibold text-forest-500">
                                    <span>Sample Case #{scIdx + 1}</span>
                                    {q.sample_test_cases.length > 1 && (
                                      <button
                                        type="button"
                                        onClick={() => handleRemoveSampleCase(qIdx, scIdx)}
                                        className="text-rose-500 hover:text-rose-600"
                                      >
                                        Remove
                                      </button>
                                    )}
                                  </div>
                                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 font-mono">
                                    <textarea
                                      rows={2}
                                      value={sc.input || ''}
                                      onChange={(e) => handleSampleCaseChange(qIdx, scIdx, 'input', e.target.value)}
                                      placeholder="Input (stdin)..."
                                      required
                                      className="w-full p-1.5 text-xs rounded border border-forest-200 dark:border-forest-750 bg-forest-50/50 dark:bg-forest-900 text-forest-950 dark:text-forest-100"
                                    />
                                    <textarea
                                      rows={2}
                                      value={sc.output || ''}
                                      onChange={(e) => handleSampleCaseChange(qIdx, scIdx, 'output', e.target.value)}
                                      placeholder="Expected Output (stdout)..."
                                      required
                                      className="w-full p-1.5 text-xs rounded border border-forest-200 dark:border-forest-750 bg-forest-50/50 dark:bg-forest-900 text-forest-950 dark:text-forest-100"
                                    />
                                  </div>
                                  <input
                                    type="text"
                                    value={sc.explanation || ''}
                                    onChange={(e) => handleSampleCaseChange(qIdx, scIdx, 'explanation', e.target.value)}
                                    placeholder="Explanation (e.g. 5! = 120)..."
                                    className="w-full px-2 py-1 text-[11px] rounded border border-forest-200 dark:border-forest-750 bg-forest-50/50 dark:bg-forest-900 text-forest-800 dark:text-forest-200"
                                  />
                                </div>
                              ))}
                            </div>

                            {/* Hidden Test Cases */}
                            <div className="space-y-2 pt-1 border-t border-forest-100 dark:border-forest-800">
                              <div className="flex justify-between items-center">
                                <span className="text-[11px] font-bold text-forest-800 dark:text-forest-200 flex items-center space-x-1">
                                  <Sparkles className="w-3.5 h-3.5 text-amber-600" />
                                  <span>Hidden Test Cases (Used for Auto-Grading)</span>
                                </span>
                                <button
                                  type="button"
                                  onClick={() => handleAddHiddenCase(qIdx)}
                                  className="text-[10px] font-bold text-amber-700 hover:text-amber-800 dark:text-amber-400 flex items-center space-x-0.5"
                                >
                                  <Plus className="w-3 h-3" />
                                  <span>Add Hidden Case</span>
                                </button>
                              </div>

                              {(q.hidden_test_cases || []).map((hc, hcIdx) => (
                                <div key={hcIdx} className="p-2.5 bg-white dark:bg-forest-950 rounded-lg border border-forest-200 dark:border-forest-800 space-y-1.5">
                                  <div className="flex justify-between items-center text-[10px] font-semibold text-forest-500">
                                    <span>Hidden Case #{hcIdx + 1}</span>
                                    {q.hidden_test_cases.length > 1 && (
                                      <button
                                        type="button"
                                        onClick={() => handleRemoveHiddenCase(qIdx, hcIdx)}
                                        className="text-rose-500 hover:text-rose-600"
                                      >
                                        Remove
                                      </button>
                                    )}
                                  </div>
                                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 font-mono">
                                    <textarea
                                      rows={2}
                                      value={hc.input || ''}
                                      onChange={(e) => handleHiddenCaseChange(qIdx, hcIdx, 'input', e.target.value)}
                                      placeholder="Hidden Input (stdin)..."
                                      required
                                      className="w-full p-1.5 text-xs rounded border border-forest-200 dark:border-forest-750 bg-forest-50/50 dark:bg-forest-900 text-forest-950 dark:text-forest-100"
                                    />
                                    <textarea
                                      rows={2}
                                      value={hc.output || ''}
                                      onChange={(e) => handleHiddenCaseChange(qIdx, hcIdx, 'output', e.target.value)}
                                      placeholder="Expected Hidden Output (stdout)..."
                                      required
                                      className="w-full p-1.5 text-xs rounded border border-forest-200 dark:border-forest-750 bg-forest-50/50 dark:bg-forest-900 text-forest-950 dark:text-forest-100"
                                    />
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Explanation / Feedback Note */}
                        <div>
                          <input
                            type="text"
                            value={q.explanation || ''}
                            onChange={(e) => handleQuestionChange(qIdx, 'explanation', e.target.value)}
                            placeholder="Explanation / feedback (shown to student after auto-grading)..."
                            className="w-full px-2.5 py-1.5 text-[11px] rounded-lg border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-950 text-forest-800 dark:text-forest-200 focus:outline-none"
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          <div className="flex justify-end space-x-2 pt-2 border-t border-forest-100 dark:border-forest-800">
            <button
              type="button"
              onClick={() => setIsCreateModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-100 dark:hover:bg-forest-900"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold shadow-xs"
            >
              Publish Assessment
            </button>
          </div>
        </form>
      </Modal>

      {/* Record Result Modal (Quick Grade Override) */}
      <Modal
        isOpen={isResultModalOpen}
        onClose={() => setIsResultModalOpen(false)}
        title={`Record Student Result: ${selectedAssessment?.title}`}
      >
        <form onSubmit={handleRecordResult} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
              Select Student
            </label>
            <select
              value={resultForm.student_id}
              onChange={(e) => setResultForm({ ...resultForm, student_id: parseInt(e.target.value) })}
              required
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            >
              <option value="">Select student...</option>
              {students.map((s) => (
                <option key={s.id} value={s.id}>{s.full_name} ({s.username})</option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Marks Obtained (Max: {selectedAssessment?.max_marks})
              </label>
              <input
                type="number"
                step="0.5"
                value={resultForm.marks_obtained}
                onChange={(e) => setResultForm({ ...resultForm, marks_obtained: e.target.value })}
                min={0}
                max={selectedAssessment?.max_marks}
                required
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Study Time (Minutes)
              </label>
              <input
                type="number"
                value={resultForm.study_time_minutes}
                onChange={(e) => setResultForm({ ...resultForm, study_time_minutes: parseFloat(e.target.value) || 60 })}
                min={0}
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
                Attempt Count
              </label>
              <input
                type="number"
                value={resultForm.attempt_count}
                onChange={(e) => setResultForm({ ...resultForm, attempt_count: parseInt(e.target.value) || 1 })}
                min={1}
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Repeated Error Count
              </label>
              <input
                type="number"
                value={resultForm.repeated_errors_count}
                onChange={(e) => setResultForm({ ...resultForm, repeated_errors_count: parseInt(e.target.value) || 0 })}
                min={0}
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Instructor Remarks
            </label>
            <input
              type="text"
              value={resultForm.remarks}
              onChange={(e) => setResultForm({ ...resultForm, remarks: e.target.value })}
              placeholder="e.g. Struggled with base cases, good effort"
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={() => setIsResultModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-600 hover:bg-forest-100 dark:text-forest-300 dark:hover:bg-forest-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 bg-forest-900 hover:bg-forest-800 dark:bg-emerald-700 dark:hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold"
            >
              Save Result
            </button>
          </div>
        </form>
      </Modal>

      {/* CSV Import Modal */}
      <Modal
        isOpen={isImportModalOpen}
        onClose={() => setIsImportModalOpen(false)}
        title={`Bulk CSV Import: ${selectedAssessment?.title}`}
      >
        <div className="space-y-4">
          <div className="p-3.5 bg-forest-50 dark:bg-forest-900/60 border border-forest-200 dark:border-forest-750 rounded-xl text-xs text-forest-900 dark:text-forest-100">
            <p className="font-semibold mb-1">Expected CSV Column Headers:</p>
            <p className="font-mono text-[11px] text-emerald-800 dark:text-gold-300">
              student_email, marks_obtained, study_time_minutes, attempt_count, repeated_errors_count, completion_status, remarks
            </p>
          </div>

          <form onSubmit={handleCsvImport} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Choose CSV File
              </label>
              <input
                type="file"
                accept=".csv"
                onChange={(e) => setCsvFile(e.target.files[0])}
                required
                className="w-full text-xs text-forest-600 dark:text-forest-400 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-emerald-50 file:text-emerald-800 hover:file:bg-emerald-100"
              />
            </div>

            <div className="flex justify-end space-x-2 pt-2">
              <button
                type="button"
                onClick={() => setIsImportModalOpen(false)}
                className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-600 hover:bg-forest-100 dark:text-forest-300 dark:hover:bg-forest-800"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={importing || !csvFile}
                className="px-4 py-2 bg-forest-900 hover:bg-forest-800 dark:bg-emerald-700 dark:hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold disabled:opacity-50"
              >
                {importing ? 'Processing CSV...' : 'Start Import'}
              </button>
            </div>
          </form>

          {importSummary && (
            <div className="mt-4 p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-2 text-xs">
              <p className="font-bold text-slate-800">{importSummary.message}</p>
              <div className="flex space-x-4">
                <span className="text-emerald-600 font-semibold">Success: {importSummary.success_count}</span>
                <span className="text-rose-600 font-semibold">Errors: {importSummary.rejected_count}</span>
              </div>
              {importSummary.errors && importSummary.errors.length > 0 && (
                <div className="mt-2 text-[11px] text-rose-700 space-y-1 max-h-32 overflow-y-auto">
                  {importSummary.errors.map((err, i) => (
                    <p key={i}>• {err}</p>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </Modal>

      {/* View Submissions & Gradebook Detail Modal */}
      <Modal
        isOpen={isViewSubmissionsOpen}
        onClose={() => setIsViewSubmissionsOpen(false)}
        title={`Student Submissions: ${selectedAssessment?.title || 'Assessment'}`}
        maxWidth="max-w-4xl"
      >
        <div className="space-y-4">
          <div className="p-3 bg-forest-50 dark:bg-forest-900/40 rounded-xl border border-forest-200/80 dark:border-forest-800 flex flex-wrap justify-between items-center text-xs gap-2">
            <div>
              <span className="font-bold text-forest-950 dark:text-forest-100">{selectedAssessment?.subject_name}</span>
              <span className="text-forest-400 mx-1.5">&bull;</span>
              <span className="text-forest-600 dark:text-forest-400">{selectedAssessment?.topic_name || 'General Subject'}</span>
            </div>
            <div className="flex items-center space-x-3 text-forest-700 dark:text-forest-300">
              <span>Max Marks: <strong>{selectedAssessment?.max_marks}</strong></span>
              <span>Passing: <strong>{selectedAssessment?.passing_marks}</strong></span>
            </div>
          </div>

          {loadingSubmissions ? (
            <div className="py-8 text-center text-forest-500">
              <div className="w-8 h-8 border-3 border-emerald-600 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
              <p className="text-xs">Loading submissions...</p>
            </div>
          ) : submissionsList.length === 0 ? (
            <div className="py-8 text-center text-forest-500 dark:text-forest-400 bg-ivory-50/50 dark:bg-forest-900/20 rounded-xl border border-dashed border-forest-200 dark:border-forest-800">
              <p className="text-sm font-semibold">No student submissions recorded yet.</p>
              <p className="text-xs mt-1">Students assigned to this course will appear here once they complete or submit their work.</p>
            </div>
          ) : (
            <div className="overflow-x-auto max-h-96">
              <table className="w-full text-left text-xs min-w-[600px]">
                <thead>
                  <tr className="border-b border-forest-200 dark:border-forest-800 bg-forest-50/50 dark:bg-forest-900/40 text-[11px] font-bold text-forest-500 uppercase tracking-wider">
                    <th className="px-4 py-2.5">Student</th>
                    <th className="px-4 py-2.5">Score</th>
                    <th className="px-4 py-2.5">Percentage</th>
                    <th className="px-4 py-2.5">Date</th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-forest-100 dark:divide-forest-850 text-forest-800 dark:text-forest-200">
                  {submissionsList.map((sub) => {
                    const isPass = sub.marks_obtained >= (selectedAssessment?.passing_marks || 40);
                    const isPending = sub.completion_status === 'pending_review';
                    const hasReview = sub.submission_answers?.review?.length > 0;

                    return (
                      <tr key={sub.id} className="hover:bg-forest-50/40 dark:hover:bg-forest-900/20">
                        <td className="px-4 py-3">
                          <p className="font-bold text-forest-950 dark:text-forest-100">{sub.student_name || `Student #${sub.student_id}`}</p>
                          <p className="text-[11px] text-forest-500 font-mono">ID: {sub.student_id}</p>
                        </td>
                        <td className="px-4 py-3 font-semibold">
                          {sub.marks_obtained} / {sub.max_marks}
                        </td>
                        <td className="px-4 py-3">
                          <span className={`px-2 py-0.5 rounded font-bold text-[10px] ${
                            isPass
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                              : 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                          }`}>
                            {sub.percentage}%
                          </span>
                        </td>
                        <td className="px-4 py-3 text-forest-500">{sub.submission_date || sub.created_at?.split('T')[0] || 'Recent'}</td>
                        <td className="px-4 py-3">
                          <span className={`capitalize text-[10px] font-semibold px-2 py-0.5 rounded ${
                            isPending
                              ? 'bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300 border border-amber-200 dark:border-amber-800'
                              : 'bg-forest-100 dark:bg-forest-800 text-forest-700 dark:text-forest-300'
                          }`}>
                            {isPending ? 'Pending Review' : sub.completion_status}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-right space-x-1.5">
                          {hasReview && (
                            <button
                              onClick={() => handleOpenGradingModal(sub)}
                              className="px-2.5 py-1 bg-emerald-700 hover:bg-emerald-600 text-white rounded text-[11px] font-semibold transition-colors inline-flex items-center space-x-1"
                            >
                              <Edit3 className="w-3 h-3" />
                              <span>Review & Grade</span>
                            </button>
                          )}
                          <button
                            onClick={() => {
                              setResultForm({
                                student_id: sub.student_id,
                                marks_obtained: sub.marks_obtained,
                                study_time_minutes: sub.study_time_minutes || 60,
                                attempt_count: sub.attempt_count || 1,
                                repeated_errors_count: sub.repeated_errors_count || 0,
                                completion_status: sub.completion_status || 'completed',
                                remarks: sub.remarks || '',
                              });
                              setIsResultModalOpen(true);
                            }}
                            className="px-2 py-1 bg-forest-100 dark:bg-forest-800 hover:bg-forest-200 dark:hover:bg-forest-700 text-forest-800 dark:text-forest-200 rounded text-[11px] font-semibold transition-colors"
                          >
                            Quick Edit
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          <div className="flex justify-end pt-3 border-t border-forest-100 dark:border-forest-800">
            <button
              type="button"
              onClick={() => setIsViewSubmissionsOpen(false)}
              className="px-4 py-2 bg-forest-100 hover:bg-forest-200 dark:bg-forest-800 dark:hover:bg-forest-700 text-forest-900 dark:text-forest-100 rounded-xl text-xs font-semibold"
            >
              Close
            </button>
          </div>
        </div>
      </Modal>

      {/* Detailed Grading & Submission Review Modal */}
      <Modal
        isOpen={isGradingModalOpen}
        onClose={() => setIsGradingModalOpen(false)}
        title={`Grading & Submission Review: ${selectedSubmission?.student_name || 'Student'}`}
        maxWidth="max-w-4xl"
      >
        {selectedSubmission && (
          <form onSubmit={handleSaveGrade} className="space-y-4">
            {/* Student & Assessment Header Banner */}
            <div className="p-3.5 bg-forest-50 dark:bg-forest-900/40 rounded-xl border border-forest-200 dark:border-forest-800 flex flex-wrap justify-between items-center text-xs gap-3">
              <div>
                <p className="font-bold text-forest-950 dark:text-forest-100 text-sm">
                  {selectedSubmission.student_name}
                </p>
                <p className="text-forest-500 font-mono text-[11px]">
                  Student ID: {selectedSubmission.student_id} &bull; Assessment: {selectedAssessment?.title}
                </p>
              </div>
              <div className="flex items-center space-x-3 font-mono">
                <span>Assessment Max: <strong>{selectedAssessment?.max_marks} pts</strong></span>
                <span>Current Score: <strong className="text-emerald-700 dark:text-emerald-400">{selectedSubmission.marks_obtained} pts</strong> ({selectedSubmission.percentage}%)</span>
              </div>
            </div>

            {selectedSubmission.completion_status === 'pending_review' && (
              <div className="p-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900 rounded-xl flex items-center space-x-2 text-xs text-amber-800 dark:text-amber-200">
                <AlertCircle className="w-4 h-4 text-amber-600 shrink-0" />
                <span>
                  This submission includes descriptive written answers or coding tasks awaiting instructor evaluation. Adjust question marks below and finalize the grade.
                </span>
              </div>
            )}

            {/* Questions Grading List */}
            <div className="space-y-4 max-h-[420px] overflow-y-auto pr-1">
              {(selectedSubmission.submission_answers?.review || []).map((revItem, revIdx) => {
                const qType = revItem.question_type || 'mcq';
                const currentScore = gradeScores[revItem.id] !== undefined ? gradeScores[revItem.id] : (revItem.marks_obtained || 0);

                return (
                  <div
                    key={revIdx}
                    className="p-4 bg-forest-50/50 dark:bg-forest-900/30 rounded-xl border border-forest-200 dark:border-forest-800 space-y-3"
                  >
                    {/* Header */}
                    <div className="flex justify-between items-start gap-2">
                      <div className="flex items-center space-x-2">
                        <span className="text-xs font-bold text-forest-800 dark:text-forest-200 font-mono">
                          Q{revIdx + 1}
                        </span>
                        <span className="text-[10px] uppercase font-bold px-2 py-0.5 rounded bg-white dark:bg-forest-950 border border-forest-200 dark:border-forest-800 text-forest-700 dark:text-forest-300">
                          {qType.replace('_', ' ')}
                        </span>
                        {revItem.instructor_graded && (
                          <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-gold-100 text-gold-900 dark:bg-gold-950 dark:text-gold-300 border border-gold-300/80 dark:border-gold-800">
                            Instructor Graded
                          </span>
                        )}
                      </div>

                      {/* Marks Input */}
                      <div className="flex items-center space-x-1.5 shrink-0 bg-white dark:bg-forest-950 px-2.5 py-1 rounded-lg border border-forest-200 dark:border-forest-750">
                        <label className="text-[11px] font-bold text-forest-600 dark:text-forest-400">Award:</label>
                        <input
                          type="number"
                          step="0.5"
                          min="0"
                          max={revItem.max_marks || 20}
                          value={currentScore}
                          onChange={(e) => {
                            const val = parseFloat(e.target.value) || 0;
                            setGradeScores((prev) => ({ ...prev, [revItem.id]: val }));
                          }}
                          className="w-16 px-1.5 py-0.5 text-xs font-mono font-bold text-center rounded border border-forest-200 dark:border-forest-750 bg-forest-50 dark:bg-forest-900 text-emerald-700 dark:text-emerald-400"
                        />
                        <span className="text-[11px] font-mono text-forest-500">/ {revItem.max_marks || 1} pts</span>
                      </div>
                    </div>

                    {/* Question Prompt */}
                    <p className="text-xs font-medium text-forest-950 dark:text-forest-100">
                      {revItem.question}
                    </p>

                    {/* --- MCQ Student Answer --- */}
                    {qType === 'mcq' && (
                      <div className="p-3 bg-white dark:bg-forest-950 rounded-lg border border-forest-200 dark:border-forest-800 space-y-1.5 text-xs">
                        <div className="flex items-center justify-between">
                          <span>Student Selected: <strong className="font-mono text-forest-900 dark:text-forest-100">{revItem.student_answer || 'No answer'}</strong></span>
                          <span className={`text-[10px] font-bold px-2 py-0.5 rounded ${
                            revItem.is_correct
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                              : 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                          }`}>
                            {revItem.is_correct ? 'Correct' : 'Incorrect'}
                          </span>
                        </div>
                        <p className="text-[11px] text-emerald-700 dark:text-emerald-400 font-medium">
                          Answer Key: {revItem.correct_answer}
                        </p>
                      </div>
                    )}

                    {/* --- Short Answer Student Response --- */}
                    {qType === 'short_answer' && (
                      <div className="p-3 bg-white dark:bg-forest-950 rounded-lg border border-forest-200 dark:border-forest-800 space-y-2 text-xs">
                        <div>
                          <span className="text-[10px] uppercase font-bold text-forest-500">Student Response:</span>
                          <p className="mt-0.5 p-2 rounded bg-forest-50 dark:bg-forest-900 font-mono text-forest-900 dark:text-forest-100 text-xs">
                            {revItem.student_answer || 'No answer provided'}
                          </p>
                        </div>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px] text-forest-600 dark:text-forest-400">
                          <div>
                            <span className="font-semibold text-emerald-700 dark:text-emerald-400">Model Answer:</span>
                            <p>{revItem.sample_answer || 'None specified'}</p>
                          </div>
                          <div>
                            <span className="font-semibold text-forest-700 dark:text-forest-300">Acceptable Alternatives:</span>
                            <p>{Array.isArray(revItem.acceptable_answers) ? revItem.acceptable_answers.join(', ') : (revItem.acceptable_answers || 'None')}</p>
                          </div>
                        </div>
                      </div>
                    )}

                    {/* --- Descriptive Essay Student Response --- */}
                    {qType === 'descriptive' && (
                      <div className="p-3 bg-white dark:bg-forest-950 rounded-lg border border-forest-200 dark:border-forest-800 space-y-2 text-xs">
                        <div>
                          <span className="text-[10px] uppercase font-bold text-forest-500">Student Written Answer:</span>
                          <p className="mt-0.5 p-2.5 rounded bg-forest-50 dark:bg-forest-900 text-forest-900 dark:text-forest-100 text-xs whitespace-pre-wrap leading-relaxed">
                            {revItem.student_answer || 'No answer provided'}
                          </p>
                        </div>
                        {revItem.sample_answer && (
                          <div className="text-[11px] p-2 rounded bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-100 dark:border-emerald-900/60">
                            <span className="font-bold text-emerald-800 dark:text-emerald-300">Grading Rubric / Model Answer:</span>
                            <p className="text-forest-700 dark:text-forest-300 mt-0.5">{revItem.sample_answer}</p>
                          </div>
                        )}
                        {revItem.key_points && revItem.key_points.length > 0 && (
                          <div className="text-[11px]">
                            <span className="font-semibold text-forest-600 dark:text-forest-400">Key Points Evaluated: </span>
                            <span className="text-forest-800 dark:text-forest-200">{revItem.key_points.join(' • ')}</span>
                          </div>
                        )}
                      </div>
                    )}

                    {/* --- Programming Question Student Code & Tests --- */}
                    {qType === 'programming' && (
                      <div className="p-3 bg-white dark:bg-forest-950 rounded-lg border border-forest-200 dark:border-forest-800 space-y-2.5 text-xs">
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-semibold text-forest-700 dark:text-forest-300">
                            Language: <span className="uppercase font-mono text-emerald-700 dark:text-emerald-400">{revItem.language || 'Python'}</span>
                          </span>
                          <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
                            {revItem.tests_passed !== undefined ? `${revItem.tests_passed} / ${revItem.tests_total} Hidden Tests Passed` : 'Evaluated'}
                          </span>
                        </div>

                        {/* Code Display with Copy Button */}
                        <div className="relative">
                          <div className="flex justify-between items-center px-3 py-1.5 bg-forest-950 text-forest-400 rounded-t-lg text-[10px] font-mono border-b border-forest-800">
                            <span>Student Solution</span>
                            <button
                              type="button"
                              onClick={() => {
                                navigator.clipboard.writeText(revItem.student_code || revItem.student_answer || '');
                                setCopiedCodeIdx(revIdx);
                                setTimeout(() => setCopiedCodeIdx(null), 2000);
                              }}
                              className="hover:text-white flex items-center space-x-1"
                            >
                              {copiedCodeIdx === revIdx ? (
                                <>
                                  <Check className="w-3 h-3 text-emerald-400" />
                                  <span className="text-emerald-400">Copied</span>
                                </>
                              ) : (
                                <>
                                  <Copy className="w-3 h-3" />
                                  <span>Copy</span>
                                </>
                              )}
                            </button>
                          </div>
                          <pre className="p-3 rounded-b-lg bg-forest-950 text-emerald-300 font-mono text-xs overflow-x-auto max-h-48 leading-relaxed whitespace-pre">
                            {revItem.student_code || revItem.student_answer || '// No code submitted'}
                          </pre>
                        </div>

                        {/* Test Results Breakdown */}
                        {revItem.test_results && revItem.test_results.length > 0 && (
                          <div className="space-y-1">
                            <span className="text-[10px] uppercase font-bold text-forest-500">Hidden Test Cases Breakdown:</span>
                            <div className="space-y-1 max-h-32 overflow-y-auto pr-1">
                              {revItem.test_results.map((tr, trIdx) => (
                                <div
                                  key={trIdx}
                                  className={`p-2 rounded text-[11px] flex justify-between items-center font-mono ${
                                    tr.passed
                                      ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300'
                                      : 'bg-rose-50 dark:bg-rose-950/40 text-rose-800 dark:text-rose-300'
                                  }`}
                                >
                                  <span>Test Case #{tr.test_case || trIdx + 1}: {tr.status || (tr.passed ? 'PASSED' : 'FAILED')}</span>
                                  <span>{tr.execution_time_ms ? `${tr.execution_time_ms}ms` : ''}</span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Overall Remarks */}
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Instructor Remarks & Feedback
              </label>
              <textarea
                rows={2}
                value={gradeRemarks}
                onChange={(e) => setGradeRemarks(e.target.value)}
                placeholder="Provide constructive feedback for the student..."
                className="w-full px-3 py-2 rounded-xl border border-forest-200 dark:border-forest-750 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              />
            </div>

            <div className="flex justify-end space-x-2 pt-2 border-t border-forest-100 dark:border-forest-800">
              <button
                type="button"
                onClick={() => setIsGradingModalOpen(false)}
                className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-100 dark:hover:bg-forest-900"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={savingGrade}
                className="px-5 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold shadow-xs disabled:opacity-50 inline-flex items-center space-x-1.5 cursor-pointer"
              >
                <Save className="w-3.5 h-3.5" />
                <span>{savingGrade ? 'Saving...' : 'Finalize & Save Grades'}</span>
              </button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
};

export default InstructorAssessments;
