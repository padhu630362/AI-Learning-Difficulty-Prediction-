import React, { useState, useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import axiosClient from '../../api/axiosClient';
import Modal from '../../components/Modal';
import ConfirmDialog from '../../components/ConfirmDialog';
import SmartPdfImportModal from '../../components/SmartPdfImportModal';
import TiltCard from '../../components/TiltCard';
import MagneticButton from '../../components/MagneticButton';
import { useToast } from '../../context/ToastContext';
import { Plus, BookOpen, Layers, Edit, Trash2, Sparkles, ExternalLink, X, ArrowRight, FileText } from 'lucide-react';

const InstructorSubjects = () => {
  const toast = useToast();
  const location = useLocation();
  const [subjects, setSubjects] = useState([]);
  const [selectedSubject, setSelectedSubject] = useState(null);
  const [topics, setTopics] = useState([]);
  const [loading, setLoading] = useState(true);

  // Modals state
  const [isPdfModalOpen, setIsPdfModalOpen] = useState(false);
  const [isSubjectModalOpen, setIsSubjectModalOpen] = useState(false);
  const [isTopicModalOpen, setIsTopicModalOpen] = useState(false);
  const [topicToDelete, setTopicToDelete] = useState(null);
  const [isDeletingTopic, setIsDeletingTopic] = useState(false);
  const [subjectForm, setSubjectForm] = useState({ code: '', name: '', description: '' });
  const [topicForm, setTopicForm] = useState({
    name: '',
    description: '',
    learning_objectives: '',
    difficulty_level: 'intermediate',
    order_index: 1,
    resources: '',
  });
  const [editingTopicId, setEditingTopicId] = useState(null);
  const [batchPredictingId, setBatchPredictingId] = useState(null);
  const [cohortResults, setCohortResults] = useState(null);
  const [isCohortModalOpen, setIsCohortModalOpen] = useState(false);

  useEffect(() => {
    fetchSubjects();
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    if (params.get('import') === 'pdf') {
      setIsPdfModalOpen(true);
    }
  }, [location.search]);

  const fetchSubjects = async () => {
    setLoading(true);
    try {
      const res = await axiosClient.get('/subjects');
      const data = res.data.subjects || [];
      setSubjects(data);
      if (data.length > 0) {
        selectSubject(data[0].id);
      }
    } catch (err) {
      console.error('Error fetching subjects:', err);
    } finally {
      setLoading(false);
    }
  };

  const selectSubject = async (subId) => {
    try {
      const res = await axiosClient.get(`/subjects/${subId}`);
      setSelectedSubject(res.data.subject);
      setTopics(res.data.subject.topics || []);
    } catch (err) {
      console.error('Error loading subject details:', err);
    }
  };

  const handleCreateSubject = async (e) => {
    e.preventDefault();
    try {
      const res = await axiosClient.post('/subjects', subjectForm);
      setIsSubjectModalOpen(false);
      setSubjectForm({ code: '', name: '', description: '' });
      toast.success('Subject created successfully!');
      fetchSubjects();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to create subject');
    }
  };

  const handleSaveTopic = async (e) => {
    e.preventDefault();
    try {
      if (editingTopicId) {
        await axiosClient.put(`/subjects/topics/${editingTopicId}`, topicForm);
        toast.success('Topic updated successfully!');
      } else {
        await axiosClient.post(`/subjects/${selectedSubject.id}/topics`, topicForm);
        toast.success('Topic added successfully!');
      }
      setIsTopicModalOpen(false);
      setEditingTopicId(null);
      setTopicForm({
        name: '',
        description: '',
        learning_objectives: '',
        difficulty_level: 'intermediate',
        order_index: 1,
        resources: '',
      });
      selectSubject(selectedSubject.id);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to save topic');
    }
  };

  const handleEditTopic = (topic) => {
    setEditingTopicId(topic.id);
    setTopicForm({
      name: topic.name,
      description: topic.description || '',
      learning_objectives: topic.learning_objectives || '',
      difficulty_level: topic.difficulty_level || 'intermediate',
      order_index: topic.order_index || 1,
      resources: topic.resources || '',
    });
    setIsTopicModalOpen(true);
  };

  const confirmDeleteTopic = async () => {
    if (!topicToDelete) return;
    setIsDeletingTopic(true);
    try {
      await axiosClient.delete(`/subjects/topics/${topicToDelete.id}`);
      toast.success('Topic deleted successfully');
      setTopicToDelete(null);
      selectSubject(selectedSubject.id);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to delete topic');
    } finally {
      setIsDeletingTopic(false);
    }
  };

  const handleBatchPredict = async (topicId) => {
    setBatchPredictingId(topicId);
    try {
      const res = await axiosClient.post(`/predictions/batch-predict-topic/${topicId}`);
      toast.success(res.data.message || 'Cohort AI predictions generated successfully!');
      if (res.data.predictions && res.data.predictions.length > 0) {
        setCohortResults(res.data.predictions);
        setIsCohortModalOpen(true);
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Batch prediction failed.');
    } finally {
      setBatchPredictingId(null);
    }
  };

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between space-y-4 sm:space-y-0">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Subject & Topic Management</h1>
          <p className="text-sm text-slate-500 mt-1">
            Configure learning objectives, syllabus hierarchy, and trigger cohort-wide AI difficulty evaluations.
          </p>
        </div>

        <div className="flex items-center space-x-2.5">
          <MagneticButton
            as="button"
            pullDistance={3}
            onClick={() => setIsPdfModalOpen(true)}
            className="inline-flex items-center space-x-1.5 px-4 py-2.5 bg-gradient-to-r from-emerald-700 via-emerald-800 to-forest-900 hover:from-emerald-600 hover:to-forest-800 text-white rounded-xl text-xs font-semibold shadow-xs transition-all shrink-0 cursor-pointer border border-emerald-600/40"
          >
            <Sparkles className="w-4 h-4 text-amber-300" />
            <span>Smart PDF Import</span>
          </MagneticButton>

          <MagneticButton
            as="button"
            pullDistance={3}
            onClick={() => setIsSubjectModalOpen(true)}
            className="inline-flex items-center space-x-1.5 px-4 py-2.5 bg-forest-800 hover:bg-forest-700 text-white rounded-xl text-xs font-semibold shadow-xs transition-colors shrink-0 cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>New Subject</span>
          </MagneticButton>
        </div>
      </div>

      {/* Subject Tabs */}
      <div className="flex space-x-2 border-b border-forest-200 dark:border-forest-800 overflow-x-auto pb-2">
        {subjects.map((sub) => (
          <button
            key={sub.id}
            onClick={() => selectSubject(sub.id)}
            className={`px-4 py-2.5 rounded-xl text-sm font-semibold whitespace-nowrap transition-all ${
              selectedSubject?.id === sub.id
                ? 'bg-forest-900 text-gold-300 dark:bg-emerald-700 dark:text-white shadow-xs'
                : 'bg-white dark:bg-forest-950 text-forest-700 dark:text-forest-300 border border-forest-200 dark:border-forest-800 hover:bg-forest-50 dark:hover:bg-forest-900'
            }`}
          >
            {sub.code} - {sub.name}
          </button>
        ))}
      </div>

      {selectedSubject && (
        <div className="space-y-6">
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200 dark:border-forest-800 p-6 shadow-xs flex flex-col md:flex-row justify-between items-start md:items-center space-y-4 md:space-y-0">
            <div>
              <span className="text-xs font-bold text-emerald-800 dark:text-gold-400 bg-emerald-50 dark:bg-forest-900 px-2 py-0.5 rounded border border-emerald-200 dark:border-forest-750">
                {selectedSubject.code}
              </span>
              <h2 className="text-xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-2">{selectedSubject.name}</h2>
              <p className="text-xs text-forest-600 dark:text-forest-400 mt-1 max-w-xl">{selectedSubject.description}</p>
            </div>

            <button
              onClick={() => {
                setEditingTopicId(null);
                setTopicForm({
                  name: '',
                  description: '',
                  learning_objectives: '',
                  difficulty_level: 'intermediate',
                  order_index: topics.length + 1,
                  resources: '',
                });
                setIsTopicModalOpen(true);
              }}
              className="inline-flex items-center space-x-1.5 px-4 py-2 bg-forest-900 hover:bg-forest-800 dark:bg-emerald-700 dark:hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold shadow-xs transition-colors shrink-0"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Add Topic</span>
            </button>
          </div>

          {/* Topics Table / List */}
          <div className="space-y-3">
            <h3 className="text-base font-bold text-slate-900">Topics & Curriculum Modules ({topics.length})</h3>

            {topics.length === 0 ? (
              <div className="p-8 bg-white rounded-2xl border border-dashed border-slate-200 text-center">
                <Layers className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                <p className="text-sm font-semibold text-slate-700">No topics created yet</p>
                <p className="text-xs text-slate-400 mt-1">Add syllabus topics to attach assessments and run predictions.</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-3">
                {topics.map((t) => (
                  <TiltCard key={t.id} maxTilt={3}>
                    <div
                      className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 shadow-xs flex flex-col md:flex-row justify-between items-start md:items-center space-y-4 md:space-y-0 hover:border-emerald-500/50 transition-colors"
                    >
                      <div className="space-y-1 max-w-2xl">
                        <div className="flex items-center space-x-2">
                          <span className="h-6 w-6 rounded-full bg-forest-100 dark:bg-forest-900 text-forest-700 dark:text-forest-300 font-bold text-xs flex items-center justify-center border border-forest-200 dark:border-forest-800">
                            {t.order_index}
                          </span>
                          <h4 className="text-base font-bold text-forest-950 dark:text-forest-100">{t.name}</h4>
                          <span className="capitalize text-[11px] font-semibold px-2 py-0.5 rounded bg-forest-100 dark:bg-forest-900 text-forest-700 dark:text-forest-300 border border-forest-200 dark:border-forest-800">
                            {t.difficulty_level}
                          </span>
                        </div>
                        <p className="text-xs text-forest-600 dark:text-forest-400">{t.description}</p>
                        {t.learning_objectives && (
                          <p className="text-xs text-forest-400">Objectives: {t.learning_objectives}</p>
                        )}
                      </div>

                      <div className="flex items-center space-x-2 shrink-0">
                        <MagneticButton
                          as="button"
                          pullDistance={3}
                          onClick={() => handleBatchPredict(t.id)}
                          disabled={batchPredictingId === t.id}
                          className="px-3 py-1.5 bg-forest-50 hover:bg-forest-100 text-forest-800 border border-forest-200 dark:bg-forest-900 dark:text-emerald-300 dark:border-forest-750 rounded-lg text-xs font-semibold flex items-center space-x-1 cursor-pointer"
                        >
                          <Sparkles className="w-3.5 h-3.5 text-gold-500" />
                          <span>{batchPredictingId === t.id ? 'Evaluating...' : 'Cohort AI Evaluation'}</span>
                        </MagneticButton>

                        <button
                          onClick={() => handleEditTopic(t)}
                          className="p-1.5 text-forest-500 hover:text-forest-700 hover:bg-forest-50 dark:hover:bg-forest-900 rounded-lg cursor-pointer"
                        >
                          <Edit className="w-4 h-4" />
                        </button>

                        <button
                          onClick={() => setTopicToDelete(t)}
                          className="p-1.5 text-forest-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg cursor-pointer"
                          title="Delete Topic"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  </TiltCard>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Subject Modal */}
      <Modal
        isOpen={isSubjectModalOpen}
        onClose={() => setIsSubjectModalOpen(false)}
        title="Create New Subject"
      >
        <form onSubmit={handleCreateSubject} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Subject Code
            </label>
            <input
              type="text"
              value={subjectForm.code}
              onChange={(e) => setSubjectForm({ ...subjectForm, code: e.target.value })}
              placeholder="e.g. CS102"
              required
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Subject Name
            </label>
            <input
              type="text"
              value={subjectForm.name}
              onChange={(e) => setSubjectForm({ ...subjectForm, name: e.target.value })}
              placeholder="e.g. Database Systems & SQL"
              required
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Description
            </label>
            <textarea
              value={subjectForm.description}
              onChange={(e) => setSubjectForm({ ...subjectForm, description: e.target.value })}
              placeholder="Brief course overview..."
              rows={3}
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={() => setIsSubjectModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-600 hover:bg-forest-100 dark:text-forest-300 dark:hover:bg-forest-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 bg-forest-900 hover:bg-forest-800 dark:bg-emerald-700 dark:hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold"
            >
              Create Subject
            </button>
          </div>
        </form>
      </Modal>

      {/* Topic Modal */}
      <Modal
        isOpen={isTopicModalOpen}
        onClose={() => setIsTopicModalOpen(false)}
        title={editingTopicId ? 'Edit Topic' : 'Add New Topic'}
      >
        <form onSubmit={handleSaveTopic} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Topic Name
            </label>
            <input
              type="text"
              value={topicForm.name}
              onChange={(e) => setTopicForm({ ...topicForm, name: e.target.value })}
              placeholder="e.g. Relational Normalization (3NF & BCNF)"
              required
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Difficulty Level
              </label>
              <select
                value={topicForm.difficulty_level}
                onChange={(e) => setTopicForm({ ...topicForm, difficulty_level: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              >
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Curriculum Order Index
              </label>
              <input
                type="number"
                value={topicForm.order_index}
                onChange={(e) => setTopicForm({ ...topicForm, order_index: parseInt(e.target.value) || 1 })}
                min={1}
                required
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Description
            </label>
            <textarea
              value={topicForm.description}
              onChange={(e) => setTopicForm({ ...topicForm, description: e.target.value })}
              placeholder="Topic description..."
              rows={2}
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Learning Objectives
            </label>
            <textarea
              value={topicForm.learning_objectives}
              onChange={(e) => setTopicForm({ ...topicForm, learning_objectives: e.target.value })}
              placeholder="What students should be able to do..."
              rows={2}
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Learning Resource Link (URL)
            </label>
            <input
              type="url"
              value={topicForm.resources}
              onChange={(e) => setTopicForm({ ...topicForm, resources: e.target.value })}
              placeholder="https://en.wikipedia.org/wiki/..."
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-300 dark:border-forest-700 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={() => setIsTopicModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-600 hover:bg-forest-100 dark:text-forest-300 dark:hover:bg-forest-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 bg-forest-900 hover:bg-forest-800 dark:bg-emerald-700 dark:hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold"
            >
              Save Topic
            </button>
          </div>
        </form>
      </Modal>

      {/* Cohort Evaluation Results Modal (TASK 5) */}
      {isCohortModalOpen && cohortResults && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-forest-950/70 dark:bg-forest-980/80 backdrop-blur-xs">
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200 dark:border-forest-800 w-full max-w-2xl p-6 shadow-xl space-y-5 animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-start justify-between pb-3 border-b border-forest-100 dark:border-forest-800">
              <div>
                <div className="flex items-center space-x-2">
                  <Sparkles className="w-5 h-5 text-gold-500" />
                  <h3 className="text-lg font-bold font-serif text-forest-950 dark:text-forest-50">
                    Cohort Evaluation Results
                  </h3>
                </div>
                <p className="text-xs text-forest-600 dark:text-forest-400 mt-0.5">
                  {cohortResults[0]?.subject_name} &bull; <span className="font-semibold text-forest-900 dark:text-forest-100">{cohortResults[0]?.topic_name}</span>
                </p>
              </div>
              <button
                onClick={() => setIsCohortModalOpen(false)}
                className="p-1 rounded-lg text-forest-400 hover:text-forest-600 hover:bg-forest-100 dark:hover:bg-forest-900 transition-colors cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Quick Cohort Summary */}
            <div className="grid grid-cols-3 gap-3">
              <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-center">
                <span className="text-[10px] uppercase font-bold text-emerald-800 dark:text-emerald-300 block">Low Difficulty</span>
                <span className="text-xl font-bold font-serif text-emerald-900 dark:text-emerald-200">
                  {cohortResults.filter((p) => p.predicted_difficulty === 'Low').length}
                </span>
              </div>
              <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 text-center">
                <span className="text-[10px] uppercase font-bold text-amber-800 dark:text-amber-300 block">Moderate</span>
                <span className="text-xl font-bold font-serif text-amber-900 dark:text-amber-200">
                  {cohortResults.filter((p) => p.predicted_difficulty === 'Moderate').length}
                </span>
              </div>
              <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-center">
                <span className="text-[10px] uppercase font-bold text-rose-800 dark:text-rose-300 block">High Difficulty</span>
                <span className="text-xl font-bold font-serif text-rose-900 dark:text-rose-200">
                  {cohortResults.filter((p) => p.predicted_difficulty === 'High').length}
                </span>
              </div>
            </div>

            {/* Students List */}
            <div className="max-h-72 overflow-y-auto divide-y divide-forest-100 dark:divide-forest-800 pr-1">
              {cohortResults.map((r) => (
                <div key={r.id || r.student_id} className="py-3 flex items-center justify-between gap-3 text-xs">
                  <div>
                    <p className="font-bold text-forest-950 dark:text-forest-100">{r.student_name}</p>
                    <p className="text-[11px] text-forest-500 dark:text-forest-400 font-mono">@{r.student_username || `student_${r.student_id}`}</p>
                  </div>
                  <div className="flex items-center space-x-3">
                    <span className={`px-2.5 py-1 rounded-full text-[11px] font-bold border ${
                      r.predicted_difficulty === 'High'
                        ? 'bg-rose-100 text-rose-800 border-rose-200'
                        : r.predicted_difficulty === 'Moderate'
                        ? 'bg-amber-100 text-amber-800 border-amber-200'
                        : 'bg-emerald-100 text-emerald-800 border-emerald-200'
                    }`}>
                      {r.predicted_difficulty} Difficulty
                    </span>
                    <Link
                      to={`/instructor/students/${r.student_id}`}
                      className="px-2.5 py-1 bg-forest-50 hover:bg-forest-100 dark:bg-forest-900 dark:hover:bg-forest-800 text-forest-800 dark:text-forest-200 rounded-lg font-semibold transition-colors flex items-center space-x-1"
                    >
                      <span>Profile</span>
                      <ArrowRight className="w-3 h-3" />
                    </Link>
                  </div>
                </div>
              ))}
            </div>

            <div className="pt-3 border-t border-forest-100 dark:border-forest-800 flex justify-end">
              <button
                onClick={() => setIsCohortModalOpen(false)}
                className="px-4 py-2 bg-forest-900 hover:bg-forest-800 dark:bg-emerald-700 dark:hover:bg-emerald-600 text-white rounded-xl text-xs font-bold transition-colors cursor-pointer"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Smart PDF Curriculum Import Modal */}
      <SmartPdfImportModal
        isOpen={isPdfModalOpen}
        onClose={() => setIsPdfModalOpen(false)}
        onCurriculumImported={(newSub) => {
          fetchSubjects();
          if (newSub?.id) {
            selectSubject(newSub.id);
          }
        }}
      />

      {/* Confirmation Dialog for Topic Deletion */}
      <ConfirmDialog
        isOpen={Boolean(topicToDelete)}
        title="Delete Topic"
        message={`Are you sure you want to delete "${topicToDelete?.name}"? All associated assessments and recorded results will be permanently removed.`}
        confirmText="Delete Topic"
        cancelText="Cancel"
        variant="danger"
        isLoading={isDeletingTopic}
        onConfirm={confirmDeleteTopic}
        onCancel={() => setTopicToDelete(null)}
      />
    </div>
  );
};

export default InstructorSubjects;

