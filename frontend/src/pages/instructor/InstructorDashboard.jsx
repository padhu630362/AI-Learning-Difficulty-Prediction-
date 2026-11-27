import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import axiosClient from '../../api/axiosClient';
import StatCard from '../../components/StatCard';
import TiltCard from '../../components/TiltCard';
import MagneticButton from '../../components/MagneticButton';
import DraggableDashboardGrid from '../../components/DraggableDashboardGrid';
import { CardSkeleton } from '../../components/LoadingSkeleton';
import SmartPdfImportModal from '../../components/SmartPdfImportModal';
import { useToast } from '../../context/ToastContext';
import {
  Users,
  BookOpen,
  AlertTriangle,
  ClipboardCheck,
  ChevronRight,
  ChevronDown,
  ShieldAlert,
  ArrowRight,
  Sparkles,
  RefreshCw
} from 'lucide-react';

const InstructorDashboard = () => {
  const toast = useToast();
  const [loading, setLoading] = useState(true);
  const [students, setStudents] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [scanning, setScanning] = useState(false);
  const [isPdfModalOpen, setIsPdfModalOpen] = useState(false);
  const [expandedSubjectIds, setExpandedSubjectIds] = useState([]);

  useEffect(() => {
    fetchInstructorData();
  }, []);

  const fetchInstructorData = async () => {
    setLoading(true);
    try {
      const [studentsRes, subjectsRes, alertsRes] = await Promise.all([
        axiosClient.get('/users/students'),
        axiosClient.get('/subjects?only_mine=true&include_topics=true'),
        axiosClient.get('/alerts?is_reviewed=false'),
      ]);

      setStudents(studentsRes.data.students || []);
      setSubjects(subjectsRes.data.subjects || []);
      setAlerts(alertsRes.data.alerts || []);
    } catch (err) {
      console.error('Failed to load instructor dashboard:', err);
    } finally {
      setLoading(false);
    }
  };

  const toggleSubjectExpand = (subId) => {
    setExpandedSubjectIds((prev) =>
      prev.includes(subId) ? prev.filter((id) => id !== subId) : [...prev, subId]
    );
  };

  const handleRunAlertScan = async () => {
    if (subjects.length === 0) return;
    setScanning(true);
    try {
      let count = 0;
      for (const sub of subjects) {
        const res = await axiosClient.post('/alerts/scan', { subject_id: sub.id });
        count += res.data.new_alerts_count || 0;
      }
      toast.success(`Early support scan completed! ${count} new alerts generated.`);
      fetchInstructorData();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Scan failed.');
    } finally {
      setScanning(false);
    }
  };

  if (loading) {
    return (
      <div className="p-4 sm:p-6 lg:p-8 space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <CardSkeleton /><CardSkeleton /><CardSkeleton /><CardSkeleton />
        </div>
      </div>
    );
  }

  const criticalAlertsCount = alerts.filter((a) => a.severity === 'critical' || a.severity === 'high').length;

  const instructorWidgets = [
    {
      id: 'students_cohort',
      title: 'Enrolled Student Cohort',
      sectionLabel: 'Student Cohort',
      colSpan: 'lg:col-span-2',
      component: (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 sm:p-6 shadow-xs h-full">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base sm:text-lg font-bold font-serif text-forest-950 dark:text-forest-100">
                Enrolled Student Cohort
              </h2>
              <p className="text-xs text-forest-500 dark:text-forest-400">
                Select a student to view their performance analysis
              </p>
            </div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-forest-100/70 dark:bg-forest-900 border border-forest-200 dark:border-forest-800 text-forest-700 dark:text-forest-300">
              {students.length} Total
            </span>
          </div>

          <div className="overflow-x-auto -mx-5 sm:mx-0 px-5 sm:px-0">
            <table className="w-full text-left text-sm min-w-[500px]">
              <thead>
                <tr className="border-b border-forest-200 dark:border-forest-800/80 text-[11px] font-bold text-forest-500 dark:text-forest-400 uppercase tracking-wider">
                  <th className="pb-3">Student Name</th>
                  <th className="pb-3">Username</th>
                  <th className="pb-3">Email</th>
                  <th className="pb-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-forest-100 dark:divide-forest-900/60 text-forest-800 dark:text-forest-200">
                {students.map((student) => (
                  <tr key={student.id} className="hover:bg-forest-50/50 dark:hover:bg-forest-900/30 transition-colors">
                    <td className="py-3 font-semibold text-forest-950 dark:text-forest-100 flex items-center space-x-2.5">
                      <div className="h-8 w-8 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300 font-bold text-xs flex items-center justify-center border border-emerald-200 dark:border-emerald-800 shrink-0">
                        {student.full_name ? student.full_name.charAt(0) : 'S'}
                      </div>
                      <span className="truncate">{student.full_name}</span>
                    </td>
                    <td className="py-3 text-xs text-forest-600 dark:text-forest-400 font-mono">@{student.username}</td>
                    <td className="py-3 text-xs text-forest-600 dark:text-forest-400 truncate max-w-[180px]">{student.email}</td>
                    <td className="py-3 text-right">
                      <Link
                        to={`/instructor/students/${student.id}`}
                        className="inline-flex items-center text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline"
                      >
                        <span>Profile</span>
                        <ChevronRight className="w-3.5 h-3.5 ml-0.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )
    },
    {
      id: 'unreviewed_alerts',
      title: 'Unreviewed Early Support Alerts',
      sectionLabel: 'Early Support Warnings',
      colSpan: 'lg:col-span-1',
      component: (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 sm:p-6 shadow-xs h-full flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center space-x-2">
                <AlertTriangle className="w-5 h-5 text-rose-500" />
                <h2 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">
                  Unreviewed Alerts
                </h2>
              </div>
              <Link to="/instructor/alerts" className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline">
                All Alerts
              </Link>
            </div>

            {alerts.length === 0 ? (
              <div className="p-5 text-center bg-emerald-50/70 dark:bg-emerald-950/40 rounded-xl border border-emerald-200/80 dark:border-emerald-800/80">
                <Sparkles className="w-5 h-5 text-emerald-600 dark:text-emerald-400 mx-auto mb-1.5" />
                <p className="text-xs font-bold text-emerald-900 dark:text-emerald-200">No Pending Alerts</p>
                <p className="text-[11px] text-emerald-700 dark:text-emerald-400 mt-0.5">
                  All early support warnings have been reviewed or no current student risk detected.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {alerts.slice(0, 5).map((a) => (
                  <TiltCard key={a.id} maxTilt={4}>
                    <div
                      className="p-3.5 rounded-xl border border-forest-200/80 dark:border-forest-800/80 bg-ivory-50/50 dark:bg-forest-900/40 hover:bg-forest-50/80 dark:hover:bg-forest-900/60 transition-colors"
                    >
                      <div className="flex justify-between items-start mb-1 gap-2">
                        <span className="font-semibold text-xs text-forest-950 dark:text-forest-100 truncate">{a.student_name}</span>
                        <span
                          className={`text-[10px] font-bold uppercase px-1.5 py-0.5 rounded shrink-0 ${
                            a.severity === 'critical' || a.severity === 'high'
                              ? 'bg-rose-100 text-rose-700 border border-rose-200 dark:bg-rose-950 dark:text-rose-300 dark:border-rose-800'
                              : 'bg-amber-100 text-amber-700 border border-amber-200 dark:bg-amber-950 dark:text-amber-300 dark:border-amber-800'
                          }`}
                        >
                          {a.severity}
                        </span>
                      </div>
                      <p className="text-xs font-semibold text-forest-900 dark:text-forest-200">{a.title}</p>
                      <p className="text-[11px] text-forest-600 dark:text-forest-400 mt-0.5 line-clamp-2">{a.description}</p>
                      <div className="mt-2.5 pt-2 border-t border-forest-200/60 dark:border-forest-800/60 flex justify-between items-center text-xs">
                        <span className="text-[10px] text-forest-500 dark:text-forest-400 font-mono">{new Date(a.created_at).toLocaleDateString()}</span>
                        <Link
                          to="/instructor/alerts"
                          className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline"
                        >
                          Review →
                        </Link>
                      </div>
                    </div>
                  </TiltCard>
                ))}
              </div>
            )}
          </div>
        </div>
      )
    },
    {
      id: 'assigned_subjects',
      title: 'Your Assigned Subjects',
      sectionLabel: 'Curriculum & Topics',
      colSpan: 'lg:col-span-3',
      component: (
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-5 sm:p-6 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base sm:text-lg font-bold font-serif text-forest-950 dark:text-forest-100">
                Your Assigned Subjects
              </h2>
              <p className="text-xs text-forest-500 dark:text-forest-400">
                Active curriculum syllabus and student learning modules
              </p>
            </div>
            <Link to="/instructor/subjects" className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline">
              Manage Topics →
            </Link>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {subjects.map((sub) => {
              const isExpanded = expandedSubjectIds.includes(sub.id);
              return (
                <TiltCard key={sub.id} maxTilt={5} className="h-full">
                  <div className="p-4 rounded-xl border border-forest-200/70 dark:border-forest-800/80 bg-ivory-50/50 dark:bg-forest-900/40 hover:border-emerald-500/50 transition-colors h-full flex flex-col justify-between">
                    <div>
                      <span className="text-xs font-bold text-emerald-800 dark:text-gold-400 bg-forest-100/70 dark:bg-forest-900 px-2 py-0.5 rounded border border-forest-200 dark:border-forest-800">
                        {sub.code}
                      </span>
                      <h3 className="font-bold text-forest-950 dark:text-forest-100 text-sm mt-2">{sub.name}</h3>
                      <p className="text-xs text-forest-600 dark:text-forest-400 mt-1 line-clamp-2">{sub.description}</p>
                    </div>

                    <div className="mt-3 pt-2 border-t border-forest-200/60 dark:border-forest-800/60">
                      <div className="flex items-center justify-between text-xs text-forest-500 dark:text-forest-400">
                        <span>{sub.topic_count || (sub.topics ? sub.topics.length : 0)} Topics</span>
                        <div className="flex items-center space-x-2">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              toggleSubjectExpand(sub.id);
                            }}
                            className="text-forest-600 dark:text-forest-300 font-semibold hover:underline flex items-center cursor-pointer"
                          >
                            <span>{isExpanded ? 'Hide' : 'Topics'}</span>
                            <ChevronDown className={`w-3 h-3 ml-0.5 transition-transform duration-200 ${isExpanded ? 'rotate-180' : ''}`} />
                          </button>
                          <Link to="/instructor/assessments" className="text-emerald-700 dark:text-gold-400 font-semibold hover:underline">
                            Quizzes →
                          </Link>
                        </div>
                      </div>

                      {/* Expandable Topic Drawer */}
                      {isExpanded && (
                        <div className="mt-2.5 pt-2 border-t border-forest-100 dark:border-forest-800/60 space-y-1 animate-fade-in max-h-36 overflow-y-auto">
                          {sub.topics && sub.topics.length > 0 ? (
                            sub.topics.map((t) => (
                              <div key={t.id} className="text-[11px] py-1 px-2 rounded-lg bg-white/80 dark:bg-forest-950/70 border border-forest-100 dark:border-forest-800 text-forest-800 dark:text-forest-200 truncate">
                                {t.name}
                              </div>
                            ))
                          ) : (
                            <p className="text-[11px] text-forest-400 italic">No topics created yet.</p>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                </TiltCard>
              );
            })}
          </div>
        </div>
      )
    }
  ];

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-6 sm:space-y-8">
      {/* Header with trigger button */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold font-serif text-forest-950 dark:text-forest-50 tracking-tight">
            Instructor Command Center
          </h1>
          <p className="text-xs sm:text-sm text-forest-600 dark:text-forest-400 mt-1 max-w-2xl">
            Student learning overview, curriculum syllabus management, and academic difficulty forecasting.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <MagneticButton
            as="button"
            pullDistance={3}
            onClick={() => setIsPdfModalOpen(true)}
            className="inline-flex items-center justify-center space-x-2 bg-gradient-to-r from-emerald-700 via-emerald-800 to-forest-900 hover:from-emerald-600 hover:to-forest-800 text-white px-4 py-2.5 rounded-xl font-semibold text-xs shadow-xs transition-all shrink-0 cursor-pointer border border-emerald-500/30"
          >
            <Sparkles className="w-3.5 h-3.5 text-amber-300" />
            <span>Smart PDF Import</span>
          </MagneticButton>

          <MagneticButton
            as="button"
            pullDistance={3}
            onClick={handleRunAlertScan}
            disabled={scanning}
            className="inline-flex items-center justify-center space-x-2 bg-forest-800 hover:bg-forest-700 dark:bg-forest-700 dark:hover:bg-forest-600 text-white px-4 py-2.5 rounded-xl font-semibold text-xs shadow-xs transition-colors disabled:opacity-50 shrink-0 cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${scanning ? 'animate-spin' : ''}`} />
            <span>{scanning ? 'Scanning Cohort...' : 'Scan Early Support Alerts'}</span>
          </MagneticButton>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Active Students"
          value={students.length}
          subtitle="Enrolled in class cohorts"
          icon={Users}
          color="emerald"
        />
        <StatCard
          title="Managed Subjects"
          value={subjects.length}
          subtitle="Active curriculum modules"
          icon={BookOpen}
          color="forest"
        />
        <StatCard
          title="Pending Support Alerts"
          value={alerts.length}
          subtitle={`${criticalAlertsCount} high / critical priority`}
          icon={AlertTriangle}
          color={alerts.length > 0 ? 'rose' : 'emerald'}
        />
        <StatCard
          title="Early Interventions"
          value={alerts.filter(a => a.follow_ups_count > 0).length}
          subtitle="Support actions logged"
          icon={ClipboardCheck}
          color="gold"
        />
      </div>

      {/* Reorderable Interactive Widgets Grid */}
      <DraggableDashboardGrid
        storageKey="edupredict_instructor_dashboard_widgets"
        widgets={instructorWidgets}
        className="grid grid-cols-1 lg:grid-cols-3 gap-6 sm:gap-8"
      />

      {/* Smart PDF Import Modal */}
      <SmartPdfImportModal
        isOpen={isPdfModalOpen}
        onClose={() => setIsPdfModalOpen(false)}
        onCurriculumImported={() => {
          fetchInstructorData();
        }}
      />
    </div>
  );
};

export default InstructorDashboard;
