import React, { useState, useEffect } from 'react';
import axiosClient from '../api/axiosClient';
import TiltCard from './TiltCard';
import MagneticButton from './MagneticButton';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import {
  FileText,
  Upload,
  Download,
  Trash2,
  BookOpen,
  Clock,
  BarChart,
  Lightbulb,
  CheckCircle,
  AlertCircle,
  FileSpreadsheet,
  ChevronDown,
  ChevronUp,
  Sparkles
} from 'lucide-react';

const TopicMaterialManager = ({ topicId, topicName, canManage = false }) => {
  const toast = useToast();
  const { user } = useAuth();

  const [materials, setMaterials] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedMaterial, setSelectedMaterial] = useState(null);

  // Upload state
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgressText, setUploadProgressText] = useState('');
  const [showTextPreview, setShowTextPreview] = useState(false);

  useEffect(() => {
    if (topicId) {
      fetchMaterials();
    }
  }, [topicId]);

  const fetchMaterials = async () => {
    setLoading(true);
    try {
      const res = await axiosClient.get(`/topics/${topicId}/materials`);
      const list = res.data.materials || [];
      setMaterials(list);
      if (list.length > 0) {
        setSelectedMaterial(list[0]);
      } else {
        setSelectedMaterial(null);
      }
    } catch (err) {
      console.error('Failed to load topic materials:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      const ext = file.name.split('.').pop()?.toLowerCase();
      if (!['txt', 'pdf', 'docx', 'csv', 'xlsx'].includes(ext)) {
        toast.error('Only .txt, .pdf, .docx, .csv, and .xlsx files are supported.');
        return;
      }
      if (file.size > 16 * 1024 * 1024) {
        toast.error('File size cannot exceed 16 MB.');
        return;
      }
      setSelectedFile(file);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      toast.warning('Please select a document file (.pdf, .docx, .txt, .csv, .xlsx) before clicking Upload & Analyze.');
      const fileInput = document.getElementById('topic-material-file-input');
      if (fileInput) fileInput.click();
      return;
    }

    setUploading(true);
    setUploadProgressText('Uploading document & extracting content...');

    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const res = await axiosClient.post(`/topics/${topicId}/materials`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      toast.success(res.data.message || 'Material uploaded and analyzed successfully!');
      setSelectedFile(null);
      // Reset input element
      const fileInput = document.getElementById('topic-material-file-input');
      if (fileInput) fileInput.value = '';

      const newMaterial = res.data.material;
      setMaterials((prev) => [newMaterial, ...prev]);
      setSelectedMaterial(newMaterial);
    } catch (err) {
      const errMsg = err.response?.data?.error || 'Failed to upload and analyze document.';
      toast.error(errMsg);
    } finally {
      setUploading(false);
      setUploadProgressText('');
    }
  };

  const handleDownload = async (material) => {
    try {
      toast.info(`Downloading ${material.original_filename}...`);
      const res = await axiosClient.get(`/materials/${material.id}/download`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', material.original_filename);
      document.body.appendChild(link);
      link.click();
      link.parentNode.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to download material.');
    }
  };

  const handleDelete = async (materialId, filename) => {
    if (!window.confirm(`Are you sure you want to delete '${filename}'?`)) {
      return;
    }

    try {
      await axiosClient.delete(`/materials/${materialId}`);
      toast.success('Document deleted successfully.');
      setMaterials((prev) => prev.filter((m) => m.id !== materialId));
      if (selectedMaterial?.id === materialId) {
        const remaining = materials.filter((m) => m.id !== materialId);
        setSelectedMaterial(remaining.length > 0 ? remaining[0] : null);
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to delete material.');
    }
  };

  const getDifficultyBadge = (difficulty) => {
    switch (difficulty) {
      case 'High':
        return 'bg-rose-500/10 text-rose-700 dark:text-rose-300 border-rose-500/30';
      case 'Moderate':
        return 'bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/30';
      case 'Low':
      default:
        return 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-forest-200/80 dark:border-forest-800 gap-2">
        <div>
          <h2 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100 flex items-center space-x-2">
            <BookOpen className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
            <span>Learning Materials & Content Analysis</span>
          </h2>
          <p className="text-xs text-forest-600 dark:text-forest-400 mt-0.5">
            Module: <strong className="text-forest-900 dark:text-forest-200">{topicName || 'Selected Topic'}</strong>
          </p>
        </div>
      </div>

      {/* Upload Zone (For Instructors, Admins, or Students) */}
      <div className="p-4 rounded-xl border border-dashed border-forest-300 dark:border-forest-700 bg-forest-50/50 dark:bg-forest-900/30">
        <form onSubmit={handleUpload} className="flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center space-x-3 w-full sm:w-auto">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 flex items-center justify-center shrink-0">
              <Upload className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <button
                  type="button"
                  onClick={() => document.getElementById('topic-material-file-input')?.click()}
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-700 hover:bg-emerald-600 text-white flex items-center space-x-1.5 transition-colors cursor-pointer shrink-0"
                >
                  <FileText className="w-3.5 h-3.5" />
                  <span>{selectedFile ? 'Change File' : 'Choose Document'}</span>
                </button>
                <span className="text-xs font-semibold text-forest-900 dark:text-forest-100 truncate max-w-[200px] sm:max-w-xs">
                  {selectedFile ? selectedFile.name : 'No file selected yet'}
                </span>
                <input
                  id="topic-material-file-input"
                  type="file"
                  accept=".txt,.pdf,.docx,.csv,.xlsx"
                  onChange={handleFileChange}
                  className="hidden"
                  disabled={uploading}
                />
              </div>
              <p className="text-[11px] text-forest-500 dark:text-forest-400 mt-1">
                Supported formats: PDF, DOCX, TXT, CSV, XLSX (Max 16 MB) &bull; Automatic readability & concept extraction
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2 w-full sm:w-auto justify-end">
            {selectedFile && (
              <button
                type="button"
                onClick={() => {
                  setSelectedFile(null);
                  const fileInput = document.getElementById('topic-material-file-input');
                  if (fileInput) fileInput.value = '';
                }}
                className="px-2.5 py-1.5 text-xs text-forest-500 hover:text-rose-600 cursor-pointer"
                disabled={uploading}
              >
                Clear
              </button>
            )}
            <MagneticButton
              as="button"
              type="submit"
              pullDistance={3}
              disabled={uploading}
              className="px-4 py-2 rounded-xl text-xs font-bold text-forest-950 bg-gradient-to-r from-gold-400 to-gold-300 hover:from-gold-300 hover:to-gold-200 transition-all cursor-pointer shadow-xs shrink-0 flex items-center space-x-1.5"
            >
              {uploading ? (
                <>
                  <svg className="animate-spin -ml-1 mr-1.5 h-3.5 w-3.5 text-forest-950" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  <span>Analyzing...</span>
                </>
              ) : (
                <>
                  <Upload className="w-3.5 h-3.5" />
                  <span>Upload & Analyze</span>
                </>
              )}
            </MagneticButton>
          </div>
        </form>
        {uploading && (
          <div className="mt-2 text-center text-xs font-semibold text-emerald-600 dark:text-emerald-400 animate-pulse">
            {uploadProgressText}
          </div>
        )}
      </div>

      {/* Materials List & Content Analysis Split */}
      {loading ? (
        <div className="py-8 text-center text-xs text-forest-500">
          Loading learning materials and analyses...
        </div>
      ) : materials.length === 0 ? (
        <div className="py-8 text-center rounded-xl border border-forest-200 dark:border-forest-800 bg-white/50 dark:bg-forest-950/40 p-6">
          <FileText className="w-8 h-8 text-forest-300 dark:text-forest-700 mx-auto mb-2" />
          <h4 className="text-xs font-bold text-forest-700 dark:text-forest-300">No Learning Materials Uploaded Yet</h4>
          <p className="text-[11px] text-forest-500 dark:text-forest-400 mt-1 max-w-sm mx-auto">
            Upload course slides, reading assignments, or lecture notes (.pdf, .docx, .txt) to generate real content readability and difficulty insights.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left Column: Material Selector Cards (4 cols) */}
          <div className="lg:col-span-4 space-y-2.5">
            <h3 className="text-xs font-bold uppercase tracking-wider text-forest-500 mb-2">
              Uploaded Documents ({materials.length})
            </h3>
            {materials.map((m) => {
              const isSelected = selectedMaterial?.id === m.id;
              const canDelete = canManage || m.user_id === user?.id || user?.role === 'admin';

              return (
                <TiltCard key={m.id} maxTilt={3}>
                  <div
                    onClick={() => setSelectedMaterial(m)}
                    className={`p-3 rounded-xl border text-xs cursor-pointer transition-all ${
                      isSelected
                        ? 'bg-emerald-500/10 border-emerald-500/50 shadow-xs'
                        : 'bg-white dark:bg-forest-950/60 border-forest-200/80 dark:border-forest-800 hover:border-emerald-300'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-start space-x-2 truncate">
                        <FileText className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />
                        <div className="truncate">
                          <p className="font-semibold text-forest-950 dark:text-forest-100 truncate">
                            {m.original_filename}
                          </p>
                          <p className="text-[10px] text-forest-500 mt-0.5">
                            {m.file_type.toUpperCase()} &bull; {m.file_size_formatted}
                          </p>
                        </div>
                      </div>

                      <span className={`px-2 py-0.5 rounded-md border text-[10px] font-bold shrink-0 ${getDifficultyBadge(m.estimated_difficulty)}`}>
                        {m.estimated_difficulty}
                      </span>
                    </div>

                    <div className="flex items-center justify-between mt-2.5 pt-2 border-t border-forest-100 dark:border-forest-900 text-[10px] text-forest-400">
                      <span>Uploaded by {m.uploader_name || 'Instructor'}</span>
                      <div className="flex items-center space-x-2">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDownload(m);
                          }}
                          title="Download file"
                          className="text-forest-500 hover:text-forest-900 dark:hover:text-forest-100 cursor-pointer"
                        >
                          <Download className="w-3.5 h-3.5" />
                        </button>
                        {canDelete && (
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleDelete(m.id, m.original_filename);
                            }}
                            title="Delete material"
                            className="text-forest-400 hover:text-rose-600 cursor-pointer"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                </TiltCard>
              );
            })}
          </div>

          {/* Right Column: Real Content Analysis Display (8 cols) */}
          <div className="lg:col-span-8">
            {selectedMaterial ? (
              <div className="bg-white dark:bg-forest-950/80 rounded-2xl border border-forest-200/80 dark:border-forest-800 p-5 space-y-5 shadow-xs">
                {/* Analysis Header */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-forest-200/80 dark:border-forest-800 gap-2">
                  <div>
                    <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
                      Algorithmic Content Analysis
                    </span>
                    <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100 mt-0.5">
                      {selectedMaterial.original_filename}
                    </h3>
                  </div>
                  <div className="flex items-center space-x-2">
                    <span className={`px-2.5 py-1 rounded-lg border text-xs font-bold ${getDifficultyBadge(selectedMaterial.estimated_difficulty)}`}>
                      {selectedMaterial.estimated_difficulty} Complexity
                    </span>
                  </div>
                </div>

                {/* Metrics Grid */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="p-3 rounded-xl bg-forest-50 dark:bg-forest-900/40 border border-forest-200/60 dark:border-forest-800/80 text-center">
                    <p className="text-[10px] uppercase font-bold text-forest-500">Word Count</p>
                    <p className="text-base font-extrabold text-forest-950 dark:text-forest-50 mt-0.5">
                      {selectedMaterial.word_count.toLocaleString()}
                    </p>
                  </div>

                  <div className="p-3 rounded-xl bg-forest-50 dark:bg-forest-900/40 border border-forest-200/60 dark:border-forest-800/80 text-center">
                    <p className="text-[10px] uppercase font-bold text-forest-500">Est. Reading Time</p>
                    <p className="text-base font-extrabold text-forest-950 dark:text-forest-50 mt-0.5">
                      {selectedMaterial.reading_time_minutes} min
                    </p>
                  </div>

                  <div className="p-3 rounded-xl bg-forest-50 dark:bg-forest-900/40 border border-forest-200/60 dark:border-forest-800/80 text-center">
                    <p className="text-[10px] uppercase font-bold text-forest-500">Flesch Reading Ease</p>
                    <p className="text-base font-extrabold text-forest-950 dark:text-forest-50 mt-0.5">
                      {selectedMaterial.readability_score ?? 'N/A'}<span className="text-xs font-normal text-forest-400">/100</span>
                    </p>
                  </div>

                  <div className="p-3 rounded-xl bg-forest-50 dark:bg-forest-900/40 border border-forest-200/60 dark:border-forest-800/80 text-center">
                    <p className="text-[10px] uppercase font-bold text-forest-500">File Type</p>
                    <p className="text-base font-extrabold text-forest-950 dark:text-forest-50 mt-0.5 uppercase">
                      {selectedMaterial.file_type}
                    </p>
                  </div>
                </div>

                {/* Key Concepts Extracted */}
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200 mb-2 flex items-center space-x-1.5">
                    <Sparkles className="w-3.5 h-3.5 text-gold-500" />
                    <span>Identified Key Concepts & Terminology</span>
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedMaterial.key_concepts && selectedMaterial.key_concepts.length > 0 ? (
                      selectedMaterial.key_concepts.map((concept, idx) => (
                        <span
                          key={idx}
                          className="px-2.5 py-1 rounded-lg text-xs font-medium bg-emerald-500/10 text-emerald-800 dark:text-emerald-300 border border-emerald-500/20"
                        >
                          {concept}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-forest-400 italic">No specific terminology isolated.</span>
                    )}
                  </div>
                </div>

                {/* Objective Extractive Summary */}
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200 mb-1.5 flex items-center space-x-1.5">
                    <FileText className="w-3.5 h-3.5 text-forest-500" />
                    <span>Document Executive Summary</span>
                  </h4>
                  <div className="p-3.5 rounded-xl bg-forest-50/70 dark:bg-forest-900/30 border border-forest-200/80 dark:border-forest-800/80 text-xs text-forest-800 dark:text-forest-200 leading-relaxed font-sans">
                    {selectedMaterial.summary || 'Summary unavailable for this document.'}
                  </div>
                </div>

                {/* Actionable Study Recommendations */}
                {selectedMaterial.study_recommendations && selectedMaterial.study_recommendations.length > 0 && (
                  <div>
                    <h4 className="text-xs font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200 mb-2 flex items-center space-x-1.5">
                      <Lightbulb className="w-3.5 h-3.5 text-gold-500" />
                      <span>Targeted Study Recommendations</span>
                    </h4>
                    <ul className="space-y-2">
                      {selectedMaterial.study_recommendations.map((rec, idx) => (
                        <li
                          key={idx}
                          className="p-2.5 rounded-xl bg-gold-500/5 dark:bg-gold-500/10 border border-gold-500/20 text-xs text-forest-900 dark:text-forest-100 flex items-start space-x-2"
                        >
                          <span className="w-4 h-4 rounded-full bg-gold-500/20 text-gold-700 dark:text-gold-300 flex items-center justify-center font-bold text-[10px] shrink-0 mt-0.5">
                            {idx + 1}
                          </span>
                          <span className="leading-relaxed">{rec}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Raw Text Preview Toggle */}
                {selectedMaterial.extracted_text_preview && (
                  <div className="pt-2 border-t border-forest-100 dark:border-forest-900">
                    <button
                      type="button"
                      onClick={() => setShowTextPreview((prev) => !prev)}
                      className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 hover:underline flex items-center space-x-1"
                    >
                      <span>{showTextPreview ? 'Hide document text sample' : 'Inspect extracted document text'}</span>
                      {showTextPreview ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                    </button>
                    {showTextPreview && (
                      <pre className="mt-2 p-3 rounded-xl bg-forest-900/10 dark:bg-forest-900/60 text-[11px] font-mono text-forest-800 dark:text-forest-300 overflow-x-auto max-h-48 whitespace-pre-wrap">
                        {selectedMaterial.extracted_text_preview}
                      </pre>
                    )}
                  </div>
                )}
              </div>
            ) : (
              <div className="h-64 flex items-center justify-center border border-dashed border-forest-200 dark:border-forest-800 rounded-2xl text-xs text-forest-400">
                Select a document from the left to inspect its content analysis.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default TopicMaterialManager;

