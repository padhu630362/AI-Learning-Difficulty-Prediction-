import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import {
  LayoutDashboard,
  BookOpen,
  LineChart,
  Lightbulb,
  TrendingUp,
  ClipboardCheck,
  AlertTriangle,
  Users,
  UserCheck,
  User,
  Database,
  Cpu,
  Sparkles,
  MessageSquare,
  X,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';

const Sidebar = ({ isOpen, onClose, isCollapsed = false, onToggleCollapse }) => {
  const { user } = useAuth();
  const { isDark } = useTheme();
  if (!user) return null;

  const role = user.role;

  const studentLinks = [
    { to: '/student/dashboard', label: 'My Dashboard', icon: LayoutDashboard },
    { to: '/student/subjects', label: 'Subjects & Topics', icon: BookOpen },
    { to: '/student/analysis', label: 'Difficulty Analysis', icon: LineChart },
    { to: '/student/recommendations', label: 'Study Recommendations', icon: Lightbulb },
    { to: '/student/progress', label: 'Progress Tracking', icon: TrendingUp },
    { to: '/student/profile', label: 'My Profile', icon: User },
    { to: '/chat', label: 'Messages & Chat', icon: MessageSquare },
  ];

  const instructorLinks = [
    { to: '/instructor/dashboard', label: 'Instructor Overview', icon: LayoutDashboard },
    { to: '/instructor/subjects', label: 'Manage Subjects', icon: BookOpen },
    { to: '/instructor/assessments', label: 'Assessments & Scores', icon: ClipboardCheck },
    { to: '/instructor/alerts', label: 'Early Support Alerts', icon: AlertTriangle },
    { to: '/instructor/profile', label: 'Faculty Profile', icon: User },
    { to: '/chat', label: 'Messages & Chat', icon: MessageSquare },
  ];

  const adminLinks = [
    { to: '/admin/dashboard', label: 'Admin Overview', icon: LayoutDashboard },
    { to: '/admin/users', label: 'User Directory', icon: Users },
    { to: '/admin/users?tab=assignments', label: 'Instructor Assignments', icon: UserCheck },
    { to: '/admin/subjects', label: 'Manage Subjects', icon: BookOpen },
    { to: '/admin/datasets', label: 'Dataset Management', icon: Database },
    { to: '/admin/models', label: 'Model Evaluation & ML', icon: Cpu },
    { to: '/chat', label: 'Messages & Chat', icon: MessageSquare },
  ];

  const links = role === 'admin' ? adminLinks : role === 'instructor' ? instructorLinks : studentLinks;

  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-forest-980/70 backdrop-blur-xs md:hidden animate-fade-in cursor-pointer"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Sidebar container:
          Mobile (<768px): fixed drawer sliding from left (w-64).
          Tablet (768px-1023px): compact icon-only rail (w-20).
          Desktop (>=1024px): full w-64 (or w-20 if user collapsed).
      */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 flex flex-col transition-all duration-300 ease-in-out border-r ${
          isOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'
        } ${
          isCollapsed ? 'w-64 md:w-20 lg:w-20' : 'w-64 md:w-20 lg:w-64'
        } ${
          isDark
            ? 'bg-forest-950 text-forest-200 border-forest-800/90 shadow-2xl md:shadow-none'
            : 'bg-white text-forest-900 border-ivory-300/80 shadow-xl md:shadow-none'
        }`}
        aria-label="Application Sidebar"
      >
        {/* Brand header */}
        <div className={`flex items-center justify-between h-16 border-b shrink-0 transition-all px-4 ${
          isCollapsed ? 'md:px-2 lg:px-4' : 'md:px-2 lg:px-6'
        } ${
          isDark ? 'border-forest-800/90' : 'border-ivory-300/80'
        }`}>
          <div className={`flex items-center ${isCollapsed ? 'md:justify-center lg:justify-center w-full' : 'md:justify-center lg:justify-start lg:space-x-2.5 w-full'}`}>
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-emerald-600 to-forest-800 flex items-center justify-center text-white border border-gold-500/30 shadow-sm shrink-0">
              <Sparkles className="w-4 h-4 text-gold-300" />
            </div>
            {/* Title visible on mobile drawer or desktop expanded */}
            <div className={`overflow-hidden transition-all ml-2.5 ${isCollapsed ? 'block md:hidden' : 'block md:hidden lg:block'}`}>
              <span className="font-bold font-serif tracking-tight text-forest-950 dark:text-white text-base">
                EduPredict
              </span>
              <span className="block text-[10px] uppercase font-bold tracking-wider text-emerald-700 dark:text-gold-400">
                Academic Hub
              </span>
            </div>
          </div>

          {/* Close button for mobile drawer */}
          <button
            onClick={onClose}
            className="p-1.5 rounded-xl text-forest-500 hover:text-forest-900 dark:hover:text-white md:hidden hover:bg-forest-100/60 dark:hover:bg-forest-900 transition-colors"
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation list */}
        <nav className="flex-1 overflow-y-auto px-2 md:px-2 lg:px-3 py-4 space-y-1.5 scrollbar-thin">
          <div className={`px-2 pb-1.5 text-[10px] font-bold uppercase tracking-wider text-forest-500 dark:text-forest-400 font-sans ${
            isCollapsed ? 'block md:hidden lg:hidden' : 'block md:hidden lg:block'
          }`}>
            Navigation
          </div>

          {links.map((link) => {
            const Icon = link.icon;
            return (
              <NavLink
                key={link.to}
                to={link.to}
                onClick={onClose}
                title={link.label}
                className={({ isActive }) =>
                  `group relative flex items-center rounded-xl text-xs sm:text-sm font-medium transition-all duration-150 active:scale-[0.98] ${
                    isCollapsed
                      ? 'px-3 py-2.5 md:justify-center md:px-0 md:py-2.5 space-x-3 md:space-x-0'
                      : 'px-3 py-2.5 md:justify-center md:px-0 lg:justify-start lg:px-3 space-x-3 md:space-x-0 lg:space-x-3'
                  } ${
                    isActive
                      ? isDark
                        ? 'bg-forest-900 text-gold-300 border border-gold-500/30 shadow-xs font-semibold'
                        : 'bg-emerald-50 text-emerald-800 border border-emerald-300/80 font-bold shadow-xs'
                      : isDark
                      ? 'text-forest-300 hover:bg-forest-900/60 hover:text-white'
                      : 'text-forest-800 hover:bg-forest-50 hover:text-forest-950'
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    {/* Active navigation indicator */}
                    {isActive && (
                      <span className="absolute left-0 top-1.5 bottom-1.5 w-1 rounded-r-full bg-gold-500 shadow-gold-glow animate-scale-in" />
                    )}
                    <Icon className="w-4 h-4 md:w-5 md:h-5 lg:w-4 lg:h-4 shrink-0 transition-transform duration-200 group-hover:scale-110" />
                    <span className={`truncate text-left leading-normal ${
                      isCollapsed ? 'block md:hidden' : 'block md:hidden lg:block'
                    }`}>
                      {link.label}
                    </span>

                    {/* Collapsed / Tablet Tooltip on hover */}
                    <div className={`hidden ${
                      isCollapsed ? 'md:group-hover:block' : 'md:group-hover:block lg:group-hover:hidden'
                    } absolute left-full ml-3 px-2.5 py-1 bg-forest-950 text-gold-200 text-xs font-semibold rounded-lg shadow-lg border border-gold-500/30 whitespace-nowrap z-50 pointer-events-none animate-fade-in`}>
                      {link.label}
                    </div>
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>

        {/* User preview footer in sidebar */}
        <div className={`p-2.5 md:p-2 lg:p-3 border-t shrink-0 ${isDark ? 'border-forest-800/90' : 'border-ivory-300/80'}`}>
          <div
            className={`rounded-xl border transition-all ${
              isCollapsed
                ? 'p-2 flex items-center md:justify-center space-x-2.5 md:space-x-0'
                : 'p-2 flex items-center md:justify-center lg:justify-start space-x-2.5 md:space-x-0 lg:space-x-2.5'
            } ${
              isDark
                ? 'bg-forest-900/50 border-forest-800/80 text-forest-200'
                : 'bg-ivory-100/70 border-ivory-300/80 text-forest-900'
            }`}
            title={`${user.full_name} (${user.role})`}
          >
            <div className="h-8 w-8 rounded-lg bg-emerald-700 dark:bg-emerald-800 flex items-center justify-center text-white font-bold text-xs border border-gold-500/30 shrink-0">
              {user.username ? user.username.charAt(0).toUpperCase() : 'U'}
            </div>
            <div className={`overflow-hidden min-w-0 flex-1 ml-2 ${isCollapsed ? 'block md:hidden' : 'block md:hidden lg:block'}`}>
              <p className="text-xs font-bold truncate text-forest-950 dark:text-white leading-tight">
                {user.full_name || user.username}
              </p>
              <p className="text-[10px] text-forest-600 dark:text-forest-400 capitalize truncate">
                {user.role} Portal
              </p>
            </div>
          </div>

          {/* Desktop Collapse/Expand Control */}
          {onToggleCollapse && (
            <button
              onClick={onToggleCollapse}
              className={`hidden lg:flex w-full mt-2 py-1.5 rounded-lg text-[11px] font-semibold text-forest-600 dark:text-forest-400 hover:bg-forest-100 dark:hover:bg-forest-900 hover:text-forest-950 dark:hover:text-white active:scale-95 transition-all duration-150 items-center cursor-pointer ${
                isCollapsed ? 'justify-center' : 'justify-between px-2'
              }`}
              title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {!isCollapsed && <span>Collapse Sidebar</span>}
              {isCollapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
            </button>
          )}
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
