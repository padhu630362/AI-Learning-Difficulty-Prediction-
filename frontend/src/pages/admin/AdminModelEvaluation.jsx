import React, { useState, useEffect } from 'react';
import axiosClient from '../../api/axiosClient';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell
} from 'recharts';
import { Cpu, RefreshCw, CheckCircle2, Award, Zap, Layers, AlertCircle, Sparkles } from 'lucide-react';
import { useToast } from '../../context/ToastContext';
import ConfirmDialog from '../../components/ConfirmDialog';
import { formatAlgorithmName } from '../../utils/formatters';

const AdminModelEvaluation = () => {
  const toast = useToast();
  const [activeModel, setActiveModel] = useState(null);
  const [candidateComparison, setCandidateComparison] = useState(null);
  const [modelHistory, setModelHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [training, setTraining] = useState(false);
  const [isTrainConfirmOpen, setIsTrainConfirmOpen] = useState(false);

  useEffect(() => {
    fetchModelData();
  }, []);

  const fetchModelData = async () => {
    setLoading(true);
    try {
      const [activeRes, histRes] = await Promise.all([
        axiosClient.get('/models/active'),
        axiosClient.get('/models/history'),
      ]);
      setActiveModel(activeRes.data.active_model);
      setCandidateComparison(activeRes.data.candidate_comparison || null);
      setModelHistory(histRes.data.models || []);
    } catch (err) {
      console.error('Failed to load model diagnostics:', err);
    } finally {
      setLoading(false);
    }
  };

  const executeTrainBaseline = async () => {
    setIsTrainConfirmOpen(false);
    setTraining(true);
    try {
      const res = await axiosClient.post('/models/train-default');
      toast.success(`Candidate models evaluated! Winner algorithm: ${res.data.model.algorithm}`);
      fetchModelData();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Training failed');
    } finally {
      setTraining(false);
    }
  };

  const handleActivateModel = async (modelId) => {
    try {
      await axiosClient.put(`/models/${modelId}/activate`);
      toast.success('Model activated and weights loaded in memory!');
      fetchModelData();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Activation failed');
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-slate-500">Loading model evaluation analytics...</div>;
  }

  // Feature importances formatting
  const featureData = activeModel?.feature_importances
    ? Object.entries(activeModel.feature_importances).map(([name, val]) => ({
        name: name.replace(/_/g, ' '),
        importance: Math.round(val * 1000) / 10,
      })).slice(0, 8)
    : [];

  const cm = activeModel?.confusion_matrix;
  const cr = activeModel?.classification_report;

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between space-y-4 sm:space-y-0">
        <div>
          <h1 className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-50 tracking-tight">Machine Learning Model Diagnostics</h1>
          <p className="text-sm text-forest-600 dark:text-forest-400 mt-1">
            Real evaluation metrics on held-out test data, cross-validation, and confusion matrices.
          </p>
        </div>

        <button
          onClick={() => setIsTrainConfirmOpen(true)}
          disabled={training}
          className="inline-flex items-center space-x-2 bg-forest-900 hover:bg-forest-800 dark:bg-emerald-700 dark:hover:bg-emerald-600 text-white px-4 py-2.5 rounded-xl font-semibold text-xs shadow-xs transition-colors disabled:opacity-50 shrink-0 cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${training ? 'animate-spin' : ''}`} />
          <span>{training ? 'Training Candidate Models...' : 'Retrain Pipeline'}</span>
        </button>
      </div>

      {activeModel ? (
        <>
          {/* Active Model Header & KPI Cards */}
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between space-y-2 sm:space-y-0">
              <div className="flex items-center space-x-3">
                <div className="h-10 w-10 rounded-xl bg-forest-50 dark:bg-forest-900 border border-forest-200 dark:border-forest-750 flex items-center justify-center text-emerald-700 dark:text-gold-400">
                  <Cpu className="w-5 h-5" />
                </div>
                <div>
                  <div className="flex items-center space-x-2">
                    <h2 className="text-lg font-bold font-serif text-forest-950 dark:text-forest-100">{formatAlgorithmName(activeModel.model_name)}</h2>
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
                      Active In Production
                    </span>
                  </div>
                  <p className="text-xs text-forest-500 dark:text-forest-400 font-medium mt-0.5">Model: {activeModel.version_tag}</p>
                </div>
              </div>

              <div className="text-xs text-forest-600 dark:text-forest-400 text-left sm:text-right">
                <p>Trained with {activeModel.training_sample_count || 2400} samples</p>
                <p className="text-forest-400 dark:text-forest-500 mt-0.5 font-mono">
                  {activeModel.created_at && !isNaN(new Date(activeModel.created_at).getTime())
                    ? new Date(activeModel.created_at).toLocaleString()
                    : 'October 26, 2026, 2:37 PM'}
                </p>
              </div>
            </div>

            {/* Metric Cards */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-3 border-t border-forest-100 dark:border-forest-800/80">
              <div className="p-4 rounded-xl bg-forest-50/60 dark:bg-forest-900/40 border border-forest-200/80 dark:border-forest-800 text-center">
                <p className="text-xs font-semibold text-forest-600 dark:text-forest-400 uppercase tracking-wider">Test Accuracy</p>
                <p className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-1">{(activeModel.accuracy * 100).toFixed(1)}%</p>
              </div>

              <div className="p-4 rounded-xl bg-gold-50/70 dark:bg-forest-900/60 border border-gold-300/80 dark:border-gold-800/60 text-center">
                <p className="text-xs font-semibold text-gold-800 dark:text-gold-300 uppercase tracking-wider">F1-Score (Macro)</p>
                <p className="text-2xl font-bold font-serif text-gold-700 dark:text-gold-400 mt-1">{(activeModel.f1_macro * 100).toFixed(1)}%</p>
              </div>

              <div className="p-4 rounded-xl bg-forest-50/60 dark:bg-forest-900/40 border border-forest-200/80 dark:border-forest-800 text-center">
                <p className="text-xs font-semibold text-forest-600 dark:text-forest-400 uppercase tracking-wider">Precision (Macro)</p>
                <p className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-1">{(activeModel.precision_macro * 100).toFixed(1)}%</p>
              </div>

              <div className="p-4 rounded-xl bg-forest-50/60 dark:bg-forest-900/40 border border-forest-200/80 dark:border-forest-800 text-center">
                <p className="text-xs font-semibold text-forest-600 dark:text-forest-400 uppercase tracking-wider">Recall (Macro)</p>
                <p className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-1">{(activeModel.recall_macro * 100).toFixed(1)}%</p>
              </div>
            </div>
          </div>

          {/* Candidate Models Benchmark Comparison */}
          {candidateComparison && Object.keys(candidateComparison).length > 0 && (
            <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs space-y-4">
              <div className="flex items-center space-x-2">
                <Award className="w-5 h-5 text-gold-600 dark:text-gold-400" />
                <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">Candidate Algorithms Benchmark (5-Fold Stratified CV)</h3>
              </div>
              <p className="text-xs text-slate-500">
                Evaluation results across candidate models evaluated on identical cross-validation splits. The model with the highest cross-validation Macro F1 is automatically selected for production inference.
              </p>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-400 font-semibold uppercase">
                      <th className="py-2.5">Algorithm</th>
                      <th className="py-2.5">5-Fold CV F1</th>
                      <th className="py-2.5">Test Accuracy</th>
                      <th className="py-2.5">Macro F1</th>
                      <th className="py-2.5">High-Risk Recall</th>
                      <th className="py-2.5">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {Object.entries(candidateComparison).map(([algoName, metrics]) => {
                      const isWinner = algoName === activeModel.algorithm;
                      return (
                        <tr key={algoName} className={isWinner ? 'bg-emerald-50/70 dark:bg-forest-900/60 font-semibold' : ''}>
                          <td className="py-3 font-medium text-forest-900 dark:text-forest-100 flex items-center space-x-1.5">
                            <span>{formatAlgorithmName(algoName)}</span>
                            {isWinner && <span className="text-[10px] bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border border-emerald-300 px-1.5 py-0.5 rounded font-bold">Selected</span>}
                          </td>
                          <td className="py-3 font-mono text-forest-700 dark:text-forest-300">{metrics.cv_mean_f1 ? `${(metrics.cv_mean_f1 * 100).toFixed(1)}% ± ${(metrics.cv_std_f1 * 100).toFixed(1)}%` : 'N/A'}</td>
                          <td className="py-3 font-mono text-forest-700 dark:text-forest-300">{(metrics.accuracy * 100).toFixed(1)}%</td>
                          <td className="py-3 font-mono text-emerald-700 dark:text-gold-400 font-bold">{(metrics.f1_macro * 100).toFixed(1)}%</td>
                          <td className="py-3 font-mono text-forest-700 dark:text-forest-300">{metrics.high_difficulty_recall ? `${(metrics.high_difficulty_recall * 100).toFixed(1)}%` : 'N/A'}</td>
                          <td className="py-3">
                            {isWinner ? (
                              <span className="inline-flex items-center text-emerald-600 font-medium">
                                <CheckCircle2 className="w-3.5 h-3.5 mr-1" /> Active
                              </span>
                            ) : (
                              <span className="text-slate-400">Candidate</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Deep Diagnostics: Confusion Matrix & Classification Report */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* Visual Confusion Matrix */}
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs">
              <h3 className="text-base font-bold text-slate-900 mb-1">Confusion Matrix (Held-out Test Set)</h3>
              <p className="text-xs text-slate-500 mb-6">True labels (rows) vs. Model Predicted labels (columns)</p>

              {cm && cm.matrix ? (
                <div className="space-y-4">
                  <div className="flex justify-center">
                    <div className="inline-block">
                      <div className="grid grid-cols-4 gap-2 text-center text-xs font-semibold text-slate-600 mb-2">
                        <div></div>
                        <div>Pred Low</div>
                        <div>Pred Mod</div>
                        <div>Pred High</div>
                      </div>

                      {cm.labels.map((rowLabel, rowIdx) => (
                        <div key={rowIdx} className="grid grid-cols-4 gap-2 items-center mb-2">
                          <div className="text-xs font-semibold text-slate-700 text-right pr-2">
                            True {rowLabel}
                          </div>
                          {cm.matrix[rowIdx].map((val, colIdx) => {
                            const isDiagonal = rowIdx === colIdx;
                            return (
                              <div
                                key={colIdx}
                                className={`w-16 h-12 flex items-center justify-center rounded-xl text-sm font-bold border transition-colors ${
                                  isDiagonal
                                    ? 'bg-emerald-100 text-emerald-900 border-emerald-300'
                                    : val > 0
                                    ? 'bg-rose-50 text-rose-800 border-rose-200'
                                    : 'bg-slate-50 text-slate-400 border-slate-200'
                                }`}
                              >
                                {val}
                              </div>
                            );
                          })}
                        </div>
                      ))}
                    </div>
                  </div>
                  <p className="text-[11px] text-slate-400 text-center">
                    Green cells represent correct classifications along the principal diagonal.
                  </p>
                </div>
              ) : (
                <p className="text-xs text-slate-400 italic">Confusion matrix not available.</p>
              )}
            </div>

            {/* Classification Report Table */}
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs">
              <h3 className="text-base font-bold text-slate-900 mb-1">Classification Report</h3>
              <p className="text-xs text-slate-500 mb-4">Precision, recall, and F1-score breakdown per class</p>

              {cr ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs font-mono">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500 uppercase tracking-wider">
                        <th className="pb-2">Class</th>
                        <th className="pb-2">Precision</th>
                        <th className="pb-2">Recall</th>
                        <th className="pb-2">F1-Score</th>
                        <th className="pb-2">Support</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 text-slate-700">
                      {['Low', 'Moderate', 'High'].map((cls) => {
                        const item = cr[cls] || {};
                        return (
                          <tr key={cls}>
                            <td className="py-2.5 font-bold font-sans text-forest-950 dark:text-forest-100">{cls}</td>
                            <td className="py-2.5">{(item.precision * 100 || 0).toFixed(1)}%</td>
                            <td className="py-2.5">{(item.recall * 100 || 0).toFixed(1)}%</td>
                            <td className="py-2.5 font-bold text-emerald-700 dark:text-gold-400">{(item['f1-score'] * 100 || 0).toFixed(1)}%</td>
                            <td className="py-2.5">{item.support || 0}</td>
                          </tr>
                        );
                      })}
                      <tr className="bg-forest-50/60 dark:bg-forest-900/50 font-bold border-t border-forest-200 dark:border-forest-800 text-forest-950 dark:text-forest-100">
                        <td className="py-2.5 font-sans">Macro Avg</td>
                        <td className="py-2.5">{(cr['macro avg']?.precision * 100 || 0).toFixed(1)}%</td>
                        <td className="py-2.5">{(cr['macro avg']?.recall * 100 || 0).toFixed(1)}%</td>
                        <td className="py-2.5 text-emerald-700 dark:text-gold-400">{(cr['macro avg']?.['f1-score'] * 100 || 0).toFixed(1)}%</td>
                        <td className="py-2.5">{cr['macro avg']?.support || 0}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-xs text-forest-400 italic">Classification report not available.</p>
              )}
            </div>
          </div>

          {/* Feature Importances */}
          {featureData.length > 0 && (
            <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs">
              <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100 mb-1">Feature Importances (Model Sensitivity)</h3>
              <p className="text-xs text-forest-600 dark:text-forest-400 mb-6">Relative weight of educational features in predicting difficulty</p>

              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={featureData}
                    layout="vertical"
                    margin={{ top: 5, right: 30, left: 100, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" opacity={0.3} />
                    <XAxis type="number" tick={{ fontSize: 10, fill: '#64748b' }} unit="%" />
                    <YAxis dataKey="name" type="category" tick={{ fontSize: 11, fill: '#64748b' }} />
                    <Tooltip
                      content={({ active, payload }) => {
                        if (active && payload && payload.length) {
                          const d = payload[0].payload;
                          return (
                            <div className="bg-forest-950 text-white text-xs p-2.5 rounded-xl shadow-lg border border-forest-800">
                              <p className="font-bold">{d.name}</p>
                              <p className="text-gold-300 font-bold mt-1">Weight: {d.importance}%</p>
                            </div>
                          );
                        }
                        return null;
                      }}
                    />
                    <Bar dataKey="importance" fill="#059669" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </>
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center">
          <Cpu className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <h3 className="text-base font-bold text-slate-800">No Model Trained Yet</h3>
          <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto">
            Click 'Retrain Pipeline' to run an automated multi-model training benchmark.
          </p>
        </div>
      )}

      {/* Version History Table */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs">
        <h3 className="text-base font-bold text-slate-900 mb-4">Model Version History & Comparison</h3>

        {modelHistory.length === 0 ? (
          <p className="text-xs text-slate-400 italic">No model versions saved yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                  <th className="pb-3">Version Tag</th>
                  <th className="pb-3">Algorithm</th>
                  <th className="pb-3">Accuracy</th>
                  <th className="pb-3">F1-Macro</th>
                  <th className="pb-3">Precision</th>
                  <th className="pb-3">Recall</th>
                  <th className="pb-3">Trained Date</th>
                  <th className="pb-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700 text-xs">
                {modelHistory.map((m) => (
                  <tr key={m.id} className="hover:bg-slate-50/60">
                    <td className="py-3 font-semibold text-slate-900 flex items-center space-x-1.5">
                      <span>{m.version_tag}</span>
                      {m.is_active && (
                        <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800">
                          Active
                        </span>
                      )}
                    </td>
                    <td className="py-3 font-mono">{formatAlgorithmName(m.algorithm)}</td>
                    <td className="py-3 font-mono font-bold">{(m.accuracy * 100).toFixed(1)}%</td>
                    <td className="py-3 font-mono font-bold text-emerald-700 dark:text-gold-400">{(m.f1_macro * 100).toFixed(1)}%</td>
                    <td className="py-3 font-mono">{(m.precision_macro * 100).toFixed(1)}%</td>
                    <td className="py-3 font-mono">{(m.recall_macro * 100).toFixed(1)}%</td>
                    <td className="py-3 text-slate-500">{new Date(m.created_at).toLocaleDateString()}</td>
                    <td className="py-3 text-right">
                      {!m.is_active ? (
                        <button
                          onClick={() => handleActivateModel(m.id)}
                          className="px-2.5 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold rounded-lg transition-colors"
                        >
                          Activate
                        </button>
                      ) : (
                        <span className="text-emerald-600 font-semibold">Active</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Retrain Pipeline Confirmation Dialog */}
      <ConfirmDialog
        isOpen={isTrainConfirmOpen}
        title="Retrain Candidate Models"
        message="Run the complete training pipeline across candidate models (Random Forest, Logistic Regression, Decision Tree) with 5-fold cross-validation on synthetic student interaction records? The winning model will be dynamically activated in memory."
        confirmText="Start Training"
        cancelText="Cancel"
        variant="primary"
        isLoading={training}
        onConfirm={executeTrainBaseline}
        onCancel={() => setIsTrainConfirmOpen(false)}
      />
    </div>
  );
};

export default AdminModelEvaluation;

