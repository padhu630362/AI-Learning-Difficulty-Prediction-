import React, { useState, useEffect } from 'react';
import axiosClient from '../api/axiosClient';
import Modal from './Modal';
import { useToast } from '../context/ToastContext';
import {
  UploadCloud,
  FileText,
  FileSpreadsheet,
  CheckCircle2,
  AlertCircle,
  Clock,
  BookOpen,
  Sparkles,
  HelpCircle,
  ArrowRight,
  Layers,
  X
} from 'lucide-react';

const UploadMaterialModal = ({ isOpen, onClose, onUploadSuccess, initialSubjectId = null, initialTopicId = null }) => {
  const toast = useToast();

  const [subjects, setSubjects] = useState([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState(initialSubjectId || '');
  const [topics, setTopics] = useState([]);
  const [selectedTopicId, setSelectedTopicId] = useState(initialTopicId || '');

  const [file, setFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadStatusText, setUploadStatusText] = useState('');
  const [analysisResult, setAnalysisResult] = useState(null);

  // Prediction integration state
  const [evaluatingML, setEvaluatingML] = useState(false);
  const [mlResult, setMlResult] = useState(null);

  useEffect(() => {
    if (isOpen) {
      fetchSubjects();
      setAnalysisResult(null);
      setMlResult(null);
      setFile(null);
      setUploadProgress(0);
      if (initialSubjectId) {
        setSelectedSubjectId(initialSubjectId);
        fetchTopicsForSubject(initialSubjectId, initialTopicId);
      } else {
        setSelectedTopicId('');
      }
    }
  }, [isOpen, initialSubjectId, initialTopicId]);

  useEffect(() => {
    if (selectedSubjectId) {
      fetchTopicsForSubject(selectedSubjectId, initialTopicId);
    } else {
      setTopics([]);
      setSelectedTopicId('');
    }
  }, [selectedSubjectId]);

  const fetchSubjects = async () => {
    try {
      const res = await axiosClient.get('/subjects');
      const list = res.data.subjects || [];
      setSubjects(list);
      if (!selectedSubjectId && list.length > 0) {
        setSelectedSubjectId(list[0].id);
      }
    } catch (err) {
      console.error('Failed to load subjects for upload:', err);
    }
  };

  const fetchTopicsForSubject = async (subId, preferredTopicId = null) => {
    try {
      const res = await axiosClient.get(`/subjects/${subId}/topics`);
      const list = res.data.topics || [];
      setTopics(list);
      const candidateId = preferredTopicId !== null && preferredTopicId !== undefined ? preferredTopicId : selectedTopicId;
      const exists = list.some((t) => String(t.id) === String(candidateId));
      if (exists) {
        setSelectedTopicId(candidateId);
      } else {
        // Clear stale selection if topic does not belong to this subject
        setSelectedTopicId('');
      }
    } catch (err) {
      console.error('Failed to load topics:', err);
      setTopics([]);
      setSelectedTopicId('');
    }
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSetFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files[0]) {
      validateAndSetFile(e.target.files[0]);
    }
  };

  const validateAndSetFile = (selected) => {
    const ext = selected.name.split('.').pop()?.toLowerCase();
    if (!['pdf', 'docx', 'txt', 'csv', 'xlsx'].includes(ext)) {
      toast.error('Unsupported file format. Please upload PDF, DOCX, TXT, CSV, or XLSX.');
      return;
    }
    if (selected.size > 16 * 1024 * 1024) {
      toast.error('File size exceeds the 16 MB maximum limit.');
      return;
    }
    setFile(selected);
    setAnalysisResult(null);
    setMlResult(null);
  };

  const handleUploadAndAnalyze = async (e) => {
    e.preventDefault();
    if (!file) {
      toast.warning('Please select a learning material file.');
      return;
    }
    if (!selectedSubjectId) {
      toast.warning('Please choose a subject for this learning material.');
      return;
    }

    setUploading(true);
    setUploadProgress(20);
    setUploadStatusText('Transmitting document to server...');

    const formData = new FormData();
    formData.append('file', file);
    formData.append('subject_id', selectedSubjectId);
    if (selectedTopicId) {
      formData.append('topic_id', selectedTopicId);
    }

    try {
      setTimeout(() => {
        setUploadProgress(50);
        setUploadStatusText('Extracting text and structured tabular data...');
      }, 500);

      setTimeout(() => {
        setUploadProgress(75);
        setUploadStatusText('Executing NLP Readability, Concept Extraction & Difficulty Scoring...');
      }, 1000);

      const res = await axiosClient.post('/materials/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      setUploadProgress(100);
      setUploadStatusText('Analysis complete!');
      toast.success(res.data.message || 'Material uploaded and analyzed successfully!');
      setAnalysisResult(res.data);
      if (onUploadSuccess) onUploadSuccess(res.data);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Document upload or content analysis failed.');
      setUploadProgress(0);
      setUploadStatusText('');
    } finally {
      setUploading(false);
    }
  };

  const handleEvaluateML = async () => {
    if (!analysisResult?.material?.id) return;
    setEvaluatingML(true);
    try {
      const res = await axiosClient.post('/predictions/material-insight', {
        material_id: analysisResult.material.id
      });
      setMlResult(res.data);
      toast.success('Empirical AI Difficulty Evaluation completed!');
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to compute ML evaluation.');
    } finally {
      setEvaluatingML(false);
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

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Upload Learning Material & AI Content Analysis"
      maxWidth="max-w-2xl"
    >
      <div className="space-y-6">
        {!analysisResult ? (
          <form onSubmit={handleUploadAndAnalyze} className="space-y-5">
            {/* Subject and Topic Selectors */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1.5">
                  Subject *
                </label>
                <select
                  value={selectedSubjectId}
                  onChange={(e) => {
                    setSelectedSubjectId(e.target.value);
                    setSelectedTopicId('');
                  }}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
                  required
                  disabled={uploading}
                >
                  <option value="">-- Choose Subject --</option>
                  {subjects.map((sub) => (
                    <option key={sub.id} value={sub.id}>
                      {sub.code ? `${sub.code} — ` : ''}{sub.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1.5">
                  Topic Module (Optional)
                </label>
                <select
                  value={selectedTopicId}
                  onChange={(e) => setSelectedTopicId(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
                  disabled={uploading}
                >
                  <option value="">General Subject Materials</option>
                  {topics.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.order_index}. {t.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Drag and Drop Zone */}
            <div
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
              className={`relative border-2 border-dashed rounded-2xl p-6 text-center transition-all ${
                dragActive
                  ? 'border-emerald-600 bg-emerald-50/60 dark:bg-emerald-950/20'
                  : 'border-forest-200 dark:border-forest-800 bg-forest-50/50 dark:bg-forest-900/30 hover:border-emerald-500'
              }`}
            >
              <input
                id="modal-material-upload-input"
                type="file"
                accept=".pdf,.docx,.txt,.csv,.xlsx"
                onChange={handleFileSelect}
                className="hidden"
                disabled={uploading}
              />

              <label
                htmlFor="modal-material-upload-input"
                className="flex flex-col items-center justify-center cursor-pointer space-y-3"
              >
                <div className="w-12 h-12 rounded-2xl bg-emerald-100 dark:bg-emerald-900/40 text-emerald-700 dark:text-emerald-400 flex items-center justify-center shadow-xs">
                  <UploadCloud className="w-6 h-6" />
                </div>
                <div>
                  <p className="text-sm font-bold text-forest-950 dark:text-forest-100">
                    {file ? file.name : 'Click to select or drag and drop document'}
                  </p>
                  <p className="text-xs text-forest-600 dark:text-forest-400 mt-1">
                    Supported: PDF, DOCX, TXT, CSV, XLSX (Max 16 MB)
                  </p>
                </div>
              </label>

              {file && (
                <div className="mt-3 inline-flex items-center space-x-2 px-3 py-1 bg-white dark:bg-forest-950 rounded-lg border border-forest-200 dark:border-forest-800 text-xs text-forest-800 dark:text-forest-200">
                  <FileText className="w-3.5 h-3.5 text-emerald-600" />
                  <span className="font-semibold">{file.name}</span>
                  <span className="text-forest-400">({(file.size / 1024).toFixed(1)} KB)</span>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      setFile(null);
                    }}
                    className="text-forest-400 hover:text-rose-600 ml-1"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              )}
            </div>

            {/* Upload Progress Bar */}
            {uploading && (
              <div className="space-y-2">
                <div className="flex justify-between text-xs font-semibold text-forest-700 dark:text-forest-300">
                  <span>{uploadStatusText}</span>
                  <span>{uploadProgress}%</span>
                </div>
                <div className="w-full bg-forest-100 dark:bg-forest-800 rounded-full h-2 overflow-hidden">
                  <div
                    className="bg-emerald-600 h-2 rounded-full transition-all duration-300 ease-out"
                    style={{ width: `${uploadProgress}%` }}
                  />
                </div>
              </div>
            )}

            {/* Submit Action */}
            <div className="flex justify-end space-x-3 pt-2 border-t border-forest-100 dark:border-forest-800">
              <button
                type="button"
                onClick={onClose}
                disabled={uploading}
                className="px-4 py-2 rounded-xl text-sm font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-100 dark:hover:bg-forest-900 transition-colors"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={!file || !selectedSubjectId || uploading}
                className="px-5 py-2.5 rounded-xl text-sm font-bold text-forest-950 bg-gradient-to-r from-gold-400 to-gold-300 hover:from-gold-300 hover:to-gold-200 disabled:opacity-40 transition-all shadow-xs flex items-center space-x-2"
              >
                <Sparkles className="w-4 h-4 text-forest-950" />
                <span>{uploading ? 'Processing AI Analysis...' : 'Upload & Analyze Material'}</span>
              </button>
            </div>
          </form>
        ) : (
          /* Analysis Result Display */
          <div className="space-y-6 animate-fade-in-up">
            <div className="bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800/80 rounded-2xl p-4 flex items-start space-x-3">
              <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />
              <div>
                <h4 className="text-sm font-bold text-emerald-950 dark:text-emerald-200">
                  Document Analyzed Successfully
                </h4>
                <p className="text-xs text-emerald-800 dark:text-emerald-300 mt-0.5">
                  Extracted text and structured concepts from <span className="font-semibold">{analysisResult.material.original_filename}</span>.
                </p>
              </div>
            </div>

            {/* Metrics Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3.5 bg-forest-50/60 dark:bg-forest-900/40 rounded-xl border border-forest-200/80 dark:border-forest-800">
                <span className="text-[11px] font-bold uppercase text-forest-500">Readability</span>
                <p className="text-lg font-bold font-serif text-forest-950 dark:text-forest-100 mt-0.5">
                  {analysisResult.material.readability_score ?? 'N/A'}
                  <span className="text-xs font-normal text-forest-500 ml-1">/ 100</span>
                </p>
              </div>

              <div className="p-3.5 bg-forest-50/60 dark:bg-forest-900/40 rounded-xl border border-forest-200/80 dark:border-forest-800">
                <span className="text-[11px] font-bold uppercase text-forest-500">Content Difficulty</span>
                <div className="mt-1">
                  <span className={`px-2 py-0.5 rounded-md text-xs font-bold border ${getDifficultyBadge(analysisResult.material.estimated_difficulty)}`}>
                    {analysisResult.material.estimated_difficulty}
                  </span>
                </div>
              </div>

              <div className="p-3.5 bg-forest-50/60 dark:bg-forest-900/40 rounded-xl border border-forest-200/80 dark:border-forest-800">
                <span className="text-[11px] font-bold uppercase text-forest-500">Word Count</span>
                <p className="text-lg font-bold font-serif text-forest-950 dark:text-forest-100 mt-0.5">
                  {analysisResult.material.word_count.toLocaleString()}
                </p>
              </div>

              <div className="p-3.5 bg-forest-50/60 dark:bg-forest-900/40 rounded-xl border border-forest-200/80 dark:border-forest-800">
                <span className="text-[11px] font-bold uppercase text-forest-500">Est. Read Time</span>
                <p className="text-lg font-bold font-serif text-forest-950 dark:text-forest-100 mt-0.5">
                  {analysisResult.material.reading_time_minutes} <span className="text-xs font-normal text-forest-500">mins</span>
                </p>
              </div>
            </div>

            {/* Extractive Summary */}
            {analysisResult.material.summary && (
              <div className="p-4 bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800 space-y-1.5 shadow-xs">
                <h5 className="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 flex items-center space-x-1.5">
                  <BookOpen className="w-3.5 h-3.5 text-emerald-600" />
                  <span>Executive Content Summary</span>
                </h5>
                <p className="text-xs sm:text-sm text-forest-800 dark:text-forest-200 leading-relaxed">
                  {analysisResult.material.summary}
                </p>
              </div>
            )}

            {/* Key Concepts */}
            {analysisResult.material.key_concepts && analysisResult.material.key_concepts.length > 0 && (
              <div className="space-y-2">
                <h5 className="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300">
                  Extracted Curriculum Concepts
                </h5>
                <div className="flex flex-wrap gap-1.5">
                  {analysisResult.material.key_concepts.map((concept, idx) => (
                    <span
                      key={idx}
                      className="px-2.5 py-1 bg-emerald-50 dark:bg-forest-900 text-emerald-800 dark:text-emerald-300 rounded-lg text-xs font-semibold border border-emerald-200 dark:border-forest-750"
                    >
                      {concept}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Challenging Concepts & Practice Questions */}
            {analysisResult.analysis?.challenging_concepts && analysisResult.analysis.challenging_concepts.length > 0 && (
              <div className="p-3.5 bg-amber-50/50 dark:bg-amber-950/20 rounded-xl border border-amber-200/70 dark:border-amber-800/60 space-y-2">
                <h5 className="text-xs font-bold uppercase tracking-wider text-amber-900 dark:text-amber-300 flex items-center space-x-1.5">
                  <AlertCircle className="w-3.5 h-3.5 text-amber-600" />
                  <span>Challenging Concepts Flagged for Review</span>
                </h5>
                <div className="flex flex-wrap gap-1.5">
                  {analysisResult.analysis.challenging_concepts.map((c, i) => (
                    <span
                      key={i}
                      className="px-2.5 py-0.5 bg-amber-100 dark:bg-amber-900/40 text-amber-800 dark:text-amber-200 rounded-md text-xs font-bold border border-amber-300 dark:border-amber-700"
                    >
                      {c}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Integrated ML Evaluation Panel */}
            <div className="p-4 bg-gradient-to-r from-forest-950 to-forest-900 rounded-2xl border border-gold-500/30 text-white space-y-3">
              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2">
                <div>
                  <h5 className="text-sm font-bold text-gold-300 flex items-center space-x-1.5">
                    <Sparkles className="w-4 h-4 text-gold-400" />
                    <span>Personalized AI Learning Difficulty Prediction</span>
                  </h5>
                  <p className="text-xs text-forest-200 mt-0.5">
                    Evaluate this material against your academic history to estimate potential learning difficulty.
                  </p>
                </div>
                {!mlResult && (
                  <button
                    onClick={handleEvaluateML}
                    disabled={evaluatingML}
                    className="px-4 py-2 bg-gold-500 hover:bg-gold-400 text-forest-950 rounded-xl text-xs font-bold shadow-xs transition-all shrink-0 flex items-center space-x-1.5"
                  >
                    <span>{evaluatingML ? 'Evaluating ML Model...' : 'Predict Difficulty'}</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>

              {mlResult && (
                <div className="mt-3 pt-3 border-t border-forest-800 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-forest-300">Empirical Difficulty:</span>
                    {mlResult.ml_prediction?.predicted_difficulty ? (
                      <span className={`px-2.5 py-0.5 rounded-md text-xs font-bold border ${getDifficultyBadge(mlResult.ml_prediction.predicted_difficulty)}`}>
                        {mlResult.ml_prediction.predicted_difficulty}
                      </span>
                    ) : (
                      <span className="text-xs text-gold-400 font-semibold">Baseline Readiness</span>
                    )}
                  </div>
                  <p className="text-xs text-forest-200 italic">
                    {mlResult.guidance}
                  </p>

                  {mlResult.recommendations && mlResult.recommendations.length > 0 && (
                    <div className="space-y-1.5 pt-2">
                      <span className="text-[11px] font-bold uppercase text-gold-400">Tailored Action Items:</span>
                      <ul className="text-xs space-y-1 text-forest-100 list-disc list-inside">
                        {mlResult.recommendations.slice(0, 3).map((rec, i) => (
                          <li key={i}>{rec.suggested_action}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Modal Actions */}
            <div className="flex justify-between items-center pt-3 border-t border-forest-100 dark:border-forest-800">
              <button
                type="button"
                onClick={() => {
                  setAnalysisResult(null);
                  setMlResult(null);
                  setFile(null);
                }}
                className="text-xs font-bold text-emerald-700 dark:text-emerald-400 hover:underline"
              >
                Upload Another Document
              </button>
              <button
                type="button"
                onClick={onClose}
                className="px-5 py-2 rounded-xl text-sm font-bold bg-forest-900 text-white hover:bg-forest-800 transition-colors shadow-xs"
              >
                Done
              </button>
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
};

export default UploadMaterialModal;

