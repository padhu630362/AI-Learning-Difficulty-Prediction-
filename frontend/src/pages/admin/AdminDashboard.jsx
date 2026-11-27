import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import axiosClient from '../../api/axiosClient';
import StatCard from '../../components/StatCard';
import TiltCard from '../../components/TiltCard';
import MagneticButton from '../../components/MagneticButton';
import DraggableDashboardGrid from '../../components/DraggableDashboardGrid';
import { CardSkeleton } from '../../components/LoadingSkeleton';
import { formatAlgorithmName } from '../../utils/formatters';
import {
  Users,
  Database,
  Cpu,
  Layers,
  Sparkles,
  ShieldCheck,
  ChevronRight,
  TrendingUp,
  Activity
} from 'lucide-react';

const AdminDashboard = () => {
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAdminOverview();
  }, []);

  const fetchAdminOverview = async () => {
    setLoading(true);
    try {
      const res = await axiosClient.get('/admin/overview');
      setOverview(res.data);
    } catch (err) {
      console.error('Failed to load admin overview:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading || !overview) {
    return (
      <div className="p-4 sm:p-6 lg:p-8 space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <CardSkeleton /><CardSkeleton /><CardSkeleton /><CardSkeleton />
        </div>
      </div>
    );
  }

  const { users, academics, predictions, alerts, active_model, datasets_count } = overview;

  const adminWidgets = [
    {
      id: 'model_snapshot',
      title: 'Current Production ML Model',
      sectionLabel: 'Machine Learning Versioning',
      colSpan: 'lg:col-span-2',
      component: (
        <TiltCard maxTilt={4} className="h-full">
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 sm:p-6 shadow-xs space-y-5 sm:space-y-6 h-full flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center space-x-2">
                  <Cpu className="w-5 h-5 text-emerald-600 dark:text-gold-400" />
                  <h2 className="text-base sm:text-lg font-bold font-serif text-forest-950 dark:text-forest-100">
                    Current Production ML Model
                  </h2>
                </div>
                <Link
                  to="/admin/models"
                  className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline flex items-center"
                >
                  Full Evaluation Report <ChevronRight className="w-3.5 h-3.5 ml-1" />
                </Link>
              </div>

              {active_model ? (
                <div className="space-y-4">
                  <div className="p-4 rounded-xl bg-ivory-50/70 dark:bg-forest-900/40 border border-forest-200/80 dark:border-forest-800/80 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
                    <div>
                      <div className="flex items-center space-x-2">
                        <span className="font-bold text-forest-950 dark:text-forest-100 text-sm sm:text-base">
                          {formatAlgorithmName(active_model.model_name)}
                        </span>
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">
                          Active
                        </span>
                      </div>
                      <p className="text-xs text-forest-500 dark:text-forest-400 font-mono mt-0.5">
                        Version: {active_model.version_tag}
                      </p>
                    </div>
                    <div className="text-xs text-forest-600 dark:text-forest-400 text-left sm:text-right">
                      <p>Trained on {active_model.training_sample_count} student samples</p>
                      <p className="text-forest-400 dark:text-forest-500 mt-0.5 font-mono">
                        {new Date(active_model.created_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>

                  {/* Metrics Grid */}
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <div className="p-3 rounded-xl border border-forest-200/70 dark:border-forest-800/80 bg-white dark:bg-forest-900/30 text-center">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-forest-500 dark:text-forest-400">Accuracy</p>
                      <p className="text-lg sm:text-xl font-bold text-forest-900 dark:text-forest-100 mt-1">
                        {(active_model.accuracy * 100).toFixed(1)}%
                      </p>
                    </div>
                    <div className="p-3 rounded-xl border border-forest-200/70 dark:border-forest-800/80 bg-white dark:bg-forest-900/30 text-center">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-forest-500 dark:text-forest-400">F1-Macro</p>
                      <p className="text-lg sm:text-xl font-bold text-gold-600 dark:text-gold-400 mt-1">
                        {(active_model.f1_macro * 100).toFixed(1)}%
                      </p>
                    </div>
                    <div className="p-3 rounded-xl border border-forest-200/70 dark:border-forest-800/80 bg-white dark:bg-forest-900/30 text-center">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-forest-500 dark:text-forest-400">Precision</p>
                      <p className="text-lg sm:text-xl font-bold text-forest-900 dark:text-forest-100 mt-1">
                        {(active_model.precision_macro * 100).toFixed(1)}%
                      </p>
                    </div>
                    <div className="p-3 rounded-xl border border-forest-200/70 dark:border-forest-800/80 bg-white dark:bg-forest-900/30 text-center">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-forest-500 dark:text-forest-400">Recall</p>
                      <p className="text-lg sm:text-xl font-bold text-forest-900 dark:text-forest-100 mt-1">
                        {(active_model.recall_macro * 100).toFixed(1)}%
                      </p>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="p-8 text-center bg-forest-50/50 dark:bg-forest-900/30 rounded-xl border border-dashed border-forest-200 dark:border-forest-800">
                  <p className="text-sm font-semibold text-forest-800 dark:text-forest-200">No Model Currently Active</p>
                  <p className="text-xs text-forest-500 dark:text-forest-400 mt-1">Train a baseline model or upload a verified dataset.</p>
                  <Link
                    to="/admin/models"
                    className="mt-3 inline-block px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold"
                  >
                    Go to Model Training
                  </Link>
                </div>
              )}
            </div>
          </div>
        </TiltCard>
      )
    },
    {
      id: 'admin_portals',
      title: 'Administration Portals',
      sectionLabel: 'System Portals',
      colSpan: 'lg:col-span-1',
      component: (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 sm:p-6 shadow-xs h-full">
          <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100 mb-3.5">
            Administration Portals
          </h3>
          <div className="space-y-2.5">
            <MagneticButton
              as={Link}
              to="/admin/users"
              pullDistance={3}
              className="p-3 rounded-xl border border-forest-200/70 dark:border-forest-800/80 bg-ivory-50/50 dark:bg-forest-900/30 hover:bg-forest-50 dark:hover:bg-forest-900/60 hover:-translate-y-0.5 active:scale-[0.98] flex items-center justify-between text-xs font-semibold text-forest-800 dark:text-forest-200 transition-all duration-150 w-full"
            >
              <div className="flex items-center space-x-2.5 min-w-0">
                <Users className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                <span className="truncate">Manage Users & Roles ({users.total})</span>
              </div>
              <ChevronRight className="w-4 h-4 text-forest-400 shrink-0" />
            </MagneticButton>

            <MagneticButton
              as={Link}
              to="/admin/datasets"
              pullDistance={3}
              className="p-3 rounded-xl border border-forest-200/70 dark:border-forest-800/80 bg-ivory-50/50 dark:bg-forest-900/30 hover:bg-forest-50 dark:hover:bg-forest-900/60 hover:-translate-y-0.5 active:scale-[0.98] flex items-center justify-between text-xs font-semibold text-forest-800 dark:text-forest-200 transition-all duration-150 w-full"
            >
              <div className="flex items-center space-x-2.5 min-w-0">
                <Database className="w-4 h-4 text-gold-600 dark:text-gold-400 shrink-0" />
                <span className="truncate">Datasets & Validation ({datasets_count})</span>
              </div>
              <ChevronRight className="w-4 h-4 text-forest-400 shrink-0" />
            </MagneticButton>

            <MagneticButton
              as={Link}
              to="/admin/models"
              pullDistance={3}
              className="p-3 rounded-xl border border-forest-200/70 dark:border-forest-800/80 bg-ivory-50/50 dark:bg-forest-900/30 hover:bg-forest-50 dark:hover:bg-forest-900/60 hover:-translate-y-0.5 active:scale-[0.98] flex items-center justify-between text-xs font-semibold text-forest-800 dark:text-forest-200 transition-all duration-150 w-full"
            >
              <div className="flex items-center space-x-2.5 min-w-0">
                <Cpu className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                <span className="truncate">Model Pipeline & Diagnostics</span>
              </div>
              <ChevronRight className="w-4 h-4 text-forest-400 shrink-0" />
            </MagneticButton>
          </div>
        </div>
      )
    },
    {
      id: 'early_support_status',
      title: 'Early Support Status',
      sectionLabel: 'Cohort Risk Status',
      colSpan: 'lg:col-span-3',
      component: (
        <TiltCard maxTilt={3}>
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 sm:p-6 shadow-xs">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h3 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">
                  Early Support Status & Alert Monitoring
                </h3>
                <p className="text-xs text-forest-500 dark:text-forest-400">
                  Institution-wide student intervention workflow metrics
                </p>
              </div>
              <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">
                Live Status
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
              <div className="p-3.5 rounded-xl bg-ivory-50/70 dark:bg-forest-900/40 border border-forest-100 dark:border-forest-800 flex items-center justify-between">
                <div>
                  <p className="text-[11px] font-semibold text-forest-500 dark:text-forest-400 uppercase tracking-wider">Total Alerts Raised</p>
                  <p className="text-xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-1">{alerts.total}</p>
                </div>
                <Activity className="w-6 h-6 text-forest-400" />
              </div>

              <div className="p-3.5 rounded-xl bg-ivory-50/70 dark:bg-forest-900/40 border border-forest-100 dark:border-forest-800 flex items-center justify-between">
                <div>
                  <p className="text-[11px] font-semibold text-rose-500 uppercase tracking-wider">Unreviewed Pending</p>
                  <p className="text-xl font-bold font-serif text-rose-600 dark:text-rose-400 mt-1">{alerts.pending}</p>
                </div>
                <Activity className="w-6 h-6 text-rose-400" />
              </div>

              <div className="p-3.5 rounded-xl bg-ivory-50/70 dark:bg-forest-900/40 border border-forest-100 dark:border-forest-800 flex items-center justify-between">
                <div>
                  <p className="text-[11px] font-semibold text-emerald-600 uppercase tracking-wider">Resolved / Followed-up</p>
                  <p className="text-xl font-bold font-serif text-emerald-600 dark:text-emerald-400 mt-1">{alerts.reviewed}</p>
                </div>
                <Activity className="w-6 h-6 text-emerald-500" />
              </div>
            </div>
          </div>
        </TiltCard>
      )
    }
  ];

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-6 sm:space-y-8">
      <div>
        <h1 className="text-2xl sm:text-3xl font-bold font-serif text-forest-950 dark:text-forest-50 tracking-tight">
          System Administration & AI Control
        </h1>
        <p className="text-xs sm:text-sm text-forest-600 dark:text-forest-400 mt-1 max-w-2xl">
          Platform-level metrics, dataset repositories, user authorization, and machine learning model versioning.
        </p>
      </div>

      {/* Primary KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total Users"
          value={users.total}
          subtitle={`${users.students} Students • ${users.instructors} Instructors`}
          icon={Users}
          color="emerald"
        />
        <StatCard
          title="Curriculum Topics"
          value={academics.topics}
          subtitle={`Across ${academics.subjects} active subjects`}
          icon={Layers}
          color="forest"
        />
        <StatCard
          title="AI Predictions Logged"
          value={predictions.total}
          subtitle={`${predictions.high} High • ${predictions.moderate} Moderate • ${predictions.low} Low`}
          icon={Sparkles}
          color="gold"
        />
        <StatCard
          title="Active ML Model"
          value={active_model ? formatAlgorithmName(active_model.model_name) : 'No Model'}
          subtitle={active_model ? `F1: ${(active_model.f1_macro * 100).toFixed(1)}% • ${active_model.version_tag}` : 'Train a model'}
          icon={Cpu}
          color={active_model ? 'emerald' : 'rose'}
        />
      </div>

      {/* Reorderable Interactive Admin Widgets */}
      <DraggableDashboardGrid
        storageKey="edupredict_admin_dashboard_widgets"
        widgets={adminWidgets}
        className="grid grid-cols-1 lg:grid-cols-3 gap-6 sm:gap-8"
      />
    </div>
  );
};

export default AdminDashboard;
