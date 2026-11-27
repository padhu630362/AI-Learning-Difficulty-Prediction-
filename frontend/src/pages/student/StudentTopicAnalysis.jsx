import React, { useState, useEffect } from 'react';
import axiosClient from '../../api/axiosClient';
import UploadMaterialModal from '../../components/UploadMaterialModal';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell
} from 'recharts';
import {
  Sparkles,
  AlertCircle,
  Info,
  ExternalLink,
  ShieldAlert,
  CheckCircle,
  UploadCloud,
  FileText,
  BookOpen
} from 'lucide-react';

const StudentTopicAnalysis = () => {
  const [predictions, setPredictions] = useState([]);
  const [selectedPrediction, setSelectedPrediction] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);

  useEffect(() => {
    fetchPredictions();
  }, []);

  const fetchPredictions = async () => {
    setLoading(true);
    try {
      const res = await axiosClient.get('/predictions/my-predictions');
      const data = res.data.predictions || [];
      setPredictions(data);
      if (data.length > 0) {
        setSelectedPrediction(data[0]);
      }
    } catch (err) {
      console.error('Failed to fetch predictions:', err);
    } finally {
      setLoading(false);
    }
  };

  const getDifficultyColor = (diff) => {
    if (diff === 'High') return '#f43f5e'; // rose-500
    if (diff === 'Moderate') return '#f59e0b'; // amber-500
    return '#10b981'; // emerald-500
  };

  const chartData = predictions.map((p) => ({
    name: p.topic_name ? (p.topic_name.length > 14 ? p.topic_name.substring(0, 14) + '...' : p.topic_name) : 'Topic',
    fullName: p.topic_name,
    difficultyScore: Math.round(p.difficulty_score * 100),
    category: p.predicted_difficulty,
    raw: p,
  }));

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-8">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold font-serif text-forest-950 dark:text-forest-100 tracking-tight">
            Topic Difficulty & Knowledge Gaps Analysis
          </h1>
          <p className="text-xs sm:text-sm text-forest-600 dark:text-forest-400 mt-1 max-w-2xl">
            Interpretable AI explanations highlighting potential concept misconceptions and actionable academic guidance.
          </p>
        </div>

        <button
          onClick={() => setIsUploadModalOpen(true)}
          className="px-4 py-2.5 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs sm:text-sm font-bold shadow-xs transition-all flex items-center space-x-2 shrink-0 self-start md:self-auto cursor-pointer"
        >
          <UploadCloud className="w-4 h-4" />
          <span>Upload Material for AI Insight</span>
        </button>
      </div>

      {predictions.length === 0 ? (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-12 text-center shadow-xs">
          <Sparkles className="w-10 h-10 text-forest-300 dark:text-forest-700 mx-auto mb-3" />
          <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">No predictions recorded yet</h3>
          <p className="text-xs text-forest-500 dark:text-forest-400 mt-1 max-w-sm mx-auto">
            Upload study materials above or navigate to Curriculum & Topics to run machine learning predictions on your subjects.
          </p>
          <button
            onClick={() => setIsUploadModalOpen(true)}
            className="mt-4 px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white text-xs font-bold rounded-xl shadow-xs inline-flex items-center space-x-1.5"
          >
            <UploadCloud className="w-4 h-4" />
            <span>Upload Learning Material</span>
          </button>
        </div>
      ) : (
        <>
          {/* Chart Section */}
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-4 sm:p-6 shadow-xs min-w-0">
            <h2 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100 mb-1">
              Topic-wise Predicted Difficulty Index (0 - 100%)
            </h2>
            <p className="text-xs text-forest-500 dark:text-forest-400 mb-4 sm:mb-6">
              Higher score indicates greater predicted learning difficulty. Click on a bar to inspect details.
            </p>

            <div className="h-64 w-full min-w-0">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.3} vertical={false} />
                  <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#64748b' }} interval="preserveStartEnd" />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#64748b' }} />
                  <Tooltip
                    content={({ active, payload }) => {
                      if (active && payload && payload.length) {
                        const d = payload[0].payload;
                        return (
                          <div className="bg-forest-950 text-white text-xs p-3 rounded-xl shadow-lg border border-forest-800">
                            <p className="font-bold">{d.fullName}</p>
                            <p className="text-forest-300 mt-0.5">
                              Severity Score: <span className="font-semibold text-white">{d.difficultyScore}%</span>
                            </p>
                            <p className="text-forest-300">
                              Difficulty: <span className="font-semibold text-white">{d.category}</span>
                            </p>
                          </div>
                        );
                      }
                      return null;
                    }}
                  />
                  <Bar
                    dataKey="difficultyScore"
                    radius={[6, 6, 0, 0]}
                    onClick={(entry) => setSelectedPrediction(entry.raw)}
                    className="cursor-pointer"
                  >
                    {chartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={getDifficultyColor(entry.category)} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="flex items-center justify-center space-x-6 mt-4 pt-4 border-t border-forest-100 dark:border-forest-800/80 text-xs">
              <div className="flex items-center space-x-2">
                <span className="w-3 h-3 rounded-full bg-emerald-500" />
                <span className="text-forest-600 dark:text-forest-400 font-medium">Low Difficulty (&lt; 28%)</span>
              </div>
              <div className="flex items-center space-x-2">
                <span className="w-3 h-3 rounded-full bg-amber-500" />
                <span className="text-forest-600 dark:text-forest-400 font-medium">Moderate Difficulty (28 - 46%)</span>
              </div>
              <div className="flex items-center space-x-2">
                <span className="w-3 h-3 rounded-full bg-rose-500" />
                <span className="text-forest-600 dark:text-forest-400 font-medium">High Difficulty (&gt; 46%)</span>
              </div>
            </div>
          </div>

          {/* Deep Dive Breakdown */}
          {selectedPrediction && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Left 2 Cols: Contributing Factors */}
              <div className="lg:col-span-2 bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs space-y-6">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-forest-100 dark:border-forest-800/80 space-y-2 sm:space-y-0">
                  <div>
                    <span className="text-xs font-semibold text-emerald-700 dark:text-gold-400">{selectedPrediction.subject_name}</span>
                    <h3 className="text-xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-0.5">{selectedPrediction.topic_name}</h3>
                    <p className="text-xs text-forest-500 dark:text-forest-400">
                      Evaluated on: {new Date(selectedPrediction.created_at).toLocaleDateString()} &bull; Assessment: {selectedPrediction.predicted_difficulty} Difficulty
                    </p>
                  </div>
                  <span
                    className={`px-3 py-1.5 rounded-full text-xs font-bold border inline-block ${
                      selectedPrediction.predicted_difficulty === 'High'
                        ? 'bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300 border-rose-200'
                        : selectedPrediction.predicted_difficulty === 'Moderate'
                        ? 'bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300 border-amber-200'
                        : 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-200'
                    }`}
                  >
                    {selectedPrediction.predicted_difficulty} Difficulty Level
                  </span>
                </div>

                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-3">
                    Identified Contributing Performance Indicators
                  </h4>
                  <div className="space-y-3">
                    {selectedPrediction.contributing_factors?.map((f, i) => (
                      <div
                        key={i}
                        className="p-4 rounded-xl border border-forest-200/80 dark:border-forest-800 bg-forest-50/50 dark:bg-forest-900/40 flex items-start space-x-3"
                      >
                        {f.impact === 'High Risk' ? (
                          <ShieldAlert className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
                        ) : f.impact === 'Moderate Risk' ? (
                          <AlertCircle className="w-5 h-5 text-amber-500 shrink-0 mt-0.5" />
                        ) : (
                          <CheckCircle className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
                        )}
                        <div>
                          <p className="text-xs font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200">
                            {f.feature.replace('_', ' ')} &bull; <span className={f.impact === 'High Risk' ? 'text-rose-600' : 'text-amber-600'}>{f.impact}</span>
                          </p>
                          <p className="text-xs text-forest-600 dark:text-forest-400 mt-1">{f.description}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-forest-50 dark:bg-forest-900/40 border border-forest-200 dark:border-forest-800 text-xs text-forest-800 dark:text-forest-300 flex items-start space-x-2">
                  <Info className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                  <p>
                    <strong>Pedagogical Context:</strong> This prediction models relationships between quiz attempts, study pacing, and difficulty risk. Uploading detailed course materials enables concept-specific diagnostic guidance.
                  </p>
                </div>
              </div>

              {/* Right Col: Calibrated Probabilities & Actions */}
              <div className="space-y-6">
                <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-4">
                    Prediction Confidence Breakdown
                  </h4>
                  <div className="space-y-3">
                    <div>
                      <div className="flex justify-between text-xs font-semibold mb-1">
                        <span className="text-emerald-700 dark:text-emerald-400">Low Difficulty</span>
                        <span className="text-forest-900 dark:text-forest-100">{Math.round(selectedPrediction.probability_low * 100)}%</span>
                      </div>
                      <div className="w-full bg-forest-100 dark:bg-forest-900 rounded-full h-2 overflow-hidden">
                        <div
                          className="bg-emerald-500 h-2 rounded-full"
                          style={{ width: `${Math.round(selectedPrediction.probability_low * 100)}%` }}
                        />
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between text-xs font-semibold mb-1">
                        <span className="text-amber-700 dark:text-amber-400">Moderate Difficulty</span>
                        <span className="text-forest-900 dark:text-forest-100">{Math.round(selectedPrediction.probability_moderate * 100)}%</span>
                      </div>
                      <div className="w-full bg-forest-100 dark:bg-forest-900 rounded-full h-2 overflow-hidden">
                        <div
                          className="bg-amber-500 h-2 rounded-full"
                          style={{ width: `${Math.round(selectedPrediction.probability_moderate * 100)}%` }}
                        />
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between text-xs font-semibold mb-1">
                        <span className="text-rose-700 dark:text-rose-400">High Difficulty</span>
                        <span className="text-forest-900 dark:text-forest-100">{Math.round(selectedPrediction.probability_high * 100)}%</span>
                      </div>
                      <div className="w-full bg-forest-100 dark:bg-forest-900 rounded-full h-2 overflow-hidden">
                        <div
                          className="bg-rose-500 h-2 rounded-full"
                          style={{ width: `${Math.round(selectedPrediction.probability_high * 100)}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </div>

                <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs space-y-3">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300">
                    Suggested Next Actions
                  </h4>
                  <ul className="text-xs text-forest-600 dark:text-forest-400 space-y-2 list-disc pl-4">
                    <li>Upload the latest lecture slides or PDF notes to evaluate readability.</li>
                    <li>Attempt chapter formative quizzes in My Progress.</li>
                    <li>Message your instructor if you encounter persistent conceptual roadblocks.</li>
                  </ul>
                  <button
                    onClick={() => setIsUploadModalOpen(true)}
                    className="w-full mt-2 py-2 bg-emerald-50 hover:bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 rounded-xl text-xs font-bold transition-colors flex items-center justify-center space-x-1.5 cursor-pointer"
                  >
                    <UploadCloud className="w-3.5 h-3.5" />
                    <span>Upload Learning Material</span>
                  </button>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      {/* Upload Material Modal */}
      <UploadMaterialModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onUploadSuccess={fetchPredictions}
      />
    </div>
  );
};

export default StudentTopicAnalysis;
