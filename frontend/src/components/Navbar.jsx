import React, { useState, useRef, useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import ThemeToggle from './ThemeToggle';
import NotificationDropdown from './NotificationDropdown';
import {
  Menu,
  LogOut,
  Sparkles,
  Shield,
  GraduationCap,
  BookOpen,
  PanelLeftClose,
  PanelLeftOpen,
  User,
  LayoutDashboard,
  Sun,
  Moon
} from 'lucide-react';

const Navbar = ({ onToggleSidebar, onToggleCollapse, isCollapsed = false }) => {
  const { user, logout } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const location = useLocation();
  const isChatRoute = location.pathname === '/chat';

  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const mobileMenuRef = useRef(null);

  // Close mobile profile menu on click outside or Escape
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (mobileMenuRef.current && !mobileMenuRef.current.contains(e.target)) {
        setIsMobileMenuOpen(false);
      }
    };
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') setIsMobileMenuOpen(false);
    };

    if (isMobileMenuOpen) {
      document.addEventListener('mousedown', handleClickOutside);
      document.addEventListener('touchstart', handleClickOutside);
      document.addEventListener('keydown', handleKeyDown);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('touchstart', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [isMobileMenuOpen]);

  // Close mobile profile menu on route change
  useEffect(() => {
    setIsMobileMenuOpen(false);
  }, [location.pathname]);

  const getRoleBadge = (role) => {
    switch (role) {
      case 'admin':
        return {
          label: 'Admin',
          icon: Shield,
          style: 'bg-gold-50 text-gold-900 dark:bg-forest-900/80 dark:text-gold-300 border-gold-300/80 dark:border-gold-700/60'
        };
      case 'instructor':
        return {
          label: 'Instructor',
          icon: BookOpen,
          style: 'bg-emerald-50 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800'
        };
      case 'student':
      default:
        return {
          label: 'Student',
          icon: GraduationCap,
          style: 'bg-forest-50 text-forest-800 dark:bg-forest-900/60 dark:text-forest-200 border-forest-200 dark:border-forest-700'
        };
    }
  };

  const badge = getRoleBadge(user?.role);
  const BadgeIcon = badge.icon;

  const profileUrl =
    user?.role === 'student'
      ? '/student/profile'
      : user?.role === 'instructor'
      ? '/instructor/profile'
      : '/admin/users';

  const dashboardUrl =
    user?.role === 'admin'
      ? '/admin/dashboard'
      : user?.role === 'instructor'
      ? '/instructor/dashboard'
      : '/student/dashboard';

  return (
    <header
      className={`sticky top-0 z-40 backdrop-blur-md border-b transition-all duration-300 pl-0 md:pl-20 ${
        isCollapsed ? 'lg:pl-20' : 'lg:pl-64'
      } ${
        isDark
          ? 'bg-forest-950/90 border-forest-800/80 text-forest-100'
          : 'bg-ivory-50/95 border-ivory-300/80 text-forest-950 shadow-xs'
      }`}
    >
      <div className="flex items-center justify-between px-3 sm:px-6 lg:px-8 h-16">
        {/* Left Section: Mobile Drawer Toggle, Desktop Collapse Toggle, Branding */}
        <div className="flex items-center space-x-2 sm:space-x-3 min-w-0">
          {/* Mobile navigation drawer toggle */}
          <button
            onClick={onToggleSidebar}
            className="p-2 rounded-xl text-forest-600 dark:text-forest-400 hover:bg-forest-100 dark:hover:bg-forest-900 md:hidden focus:outline-none shrink-0 active:scale-90 transition-transform duration-150"
            aria-label="Toggle Navigation Drawer"
          >
            <Menu className="w-5 h-5" />
          </button>

          {/* Desktop sidebar collapse/expand toggle */}
          {onToggleCollapse && (
            <button
              onClick={onToggleCollapse}
              className="hidden lg:flex p-2 rounded-xl text-forest-600 dark:text-forest-400 hover:bg-forest-100 dark:hover:bg-forest-900 active:scale-90 transition-all duration-150 focus:outline-none shrink-0"
              aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {isCollapsed ? <PanelLeftOpen className="w-5 h-5" /> : <PanelLeftClose className="w-5 h-5" />}
            </button>
          )}

          {/* Branding */}
          <Link to="/" className="flex items-center space-x-2 group shrink-0">
            <div className="h-8 w-8 rounded-xl bg-gradient-to-br from-emerald-600 to-forest-800 dark:from-emerald-500 dark:to-forest-900 flex items-center justify-center text-white shadow-sm border border-gold-400/30 shrink-0">
              <Sparkles className="w-4 h-4 text-gold-300" />
            </div>
            <div className="flex items-center space-x-1.5">
              <span className="font-bold font-serif tracking-tight text-sm sm:text-base text-forest-950 dark:text-forest-100">
                EduPredict
              </span>
              <span className="hidden min-[380px]:inline-block text-[10px] px-1 py-0.5 rounded font-sans font-semibold bg-gold-500/15 text-gold-600 dark:text-gold-400 border border-gold-500/30">
                AI
              </span>
            </div>
          </Link>

          {/* Desktop portal breadcrumbs context */}
          <div className="hidden xl:flex items-center space-x-2 text-xs truncate min-w-0">
            <span className="text-forest-300 dark:text-forest-700">&bull;</span>
            <span className="font-serif font-bold text-sm text-forest-950 dark:text-forest-100 capitalize shrink-0">
              {isChatRoute
                ? 'Academic Real-Time Chat'
                : user?.role === 'admin'
                ? 'System Administration'
                : user?.role === 'instructor'
                ? 'Instructor Portal'
                : 'Student Portal'}
            </span>
          </div>
        </div>

        {/* Right Section: Notifications, Theme Toggle, Profile & Logout */}
        <div className="flex items-center space-x-1.5 sm:space-x-3 shrink-0">
          {/* Notifications Dropdown - Always visible and accessible */}
          {user && <NotificationDropdown />}

          {/* Global Theme Toggle - Visible on sm and above */}
          <div className="hidden sm:flex items-center">
            <ThemeToggle size="sm" />
          </div>

          {user && (
            <>
              {/* Desktop Profile & Logout Container (sm:flex) */}
              <div className="hidden sm:flex items-center space-x-2 sm:space-x-3 pl-2 sm:pl-3 border-l border-forest-200 dark:border-forest-800">
                {/* Role badge (visible md+) */}
                <div className={`hidden md:flex items-center space-x-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${badge.style}`}>
                  <BadgeIcon className="w-3.5 h-3.5 shrink-0" />
                  <span className="capitalize">{badge.label}</span>
                </div>

                {/* Profile Link with Name & Email */}
                {user.role === 'student' || user.role === 'instructor' ? (
                  <Link
                    to={user.role === 'student' ? '/student/profile' : '/instructor/profile'}
                    className="flex items-center space-x-2 sm:space-x-3 group hover:opacity-85 transition-opacity"
                    title="View Academic Profile"
                  >
                    <div className="hidden md:block text-right max-w-[140px] lg:max-w-[200px]">
                      <p className="text-xs font-bold leading-tight truncate text-forest-950 dark:text-forest-100 group-hover:text-emerald-700 dark:group-hover:text-gold-400">
                        {user.full_name || user.username}
                      </p>
                      <p className="text-[11px] text-forest-500 dark:text-forest-400 truncate">
                        {user.email}
                      </p>
                    </div>

                    <div className="h-8 w-8 sm:h-9 sm:w-9 rounded-xl bg-forest-100 dark:bg-forest-900 border border-forest-300 dark:border-forest-700 group-hover:border-gold-500 flex items-center justify-center font-bold text-xs text-forest-800 dark:text-forest-200 shadow-xs shrink-0 transition-colors overflow-hidden">
                      {user.avatar_url ? (
                        <img src={user.avatar_url} alt={user.full_name} className="w-full h-full object-cover" />
                      ) : (
                        user.full_name ? user.full_name.charAt(0).toUpperCase() : 'U'
                      )}
                    </div>
                  </Link>
                ) : (
                  <div className="flex items-center space-x-2 sm:space-x-3">
                    <div className="hidden md:block text-right max-w-[140px] lg:max-w-[200px]">
                      <p className="text-xs font-bold leading-tight truncate text-forest-950 dark:text-forest-100">
                        {user.full_name || user.username}
                      </p>
                      <p className="text-[11px] text-forest-500 dark:text-forest-400 truncate">
                        {user.email}
                      </p>
                    </div>

                    <div
                      className="h-8 w-8 sm:h-9 sm:w-9 rounded-xl bg-forest-100 dark:bg-forest-900 border border-forest-300 dark:border-forest-700 flex items-center justify-center font-bold text-xs text-forest-800 dark:text-forest-200 shadow-xs shrink-0"
                      title={`${user.full_name} (${user.email})`}
                    >
                      {user.full_name ? user.full_name.charAt(0).toUpperCase() : 'U'}
                    </div>
                  </div>
                )}

                {/* Standalone Logout Button on sm+ */}
                <button
                  onClick={logout}
                  title="Log out"
                  className="p-1.5 sm:p-2 rounded-xl text-forest-600 dark:text-forest-400 hover:text-rose-600 hover:bg-rose-500/10 active:scale-90 transition-all duration-150 shrink-0 cursor-pointer"
                  aria-label="Log out"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </div>

              {/* Mobile Profile & Actions Menu Trigger (< sm) */}
              <div className="relative sm:hidden" ref={mobileMenuRef}>
                <button
                  onClick={() => setIsMobileMenuOpen((prev) => !prev)}
                  className={`h-8 w-8 rounded-xl border flex items-center justify-center font-bold text-xs shadow-xs active:scale-90 transition-all duration-150 focus:outline-none cursor-pointer ${
                    isMobileMenuOpen
                      ? 'bg-emerald-600 text-white border-emerald-600 ring-2 ring-emerald-500/40'
                      : 'bg-forest-100 dark:bg-forest-900 border-forest-300 dark:border-forest-700 text-forest-800 dark:text-forest-200 hover:border-gold-500'
                  }`}
                  aria-label="Open mobile profile menu"
                  aria-expanded={isMobileMenuOpen}
                  title="Profile and settings"
                >
                  {user.avatar_url ? (
                    <img src={user.avatar_url} alt={user.full_name} className="w-full h-full object-cover rounded-xl" />
                  ) : (
                    user.full_name ? user.full_name.charAt(0).toUpperCase() : 'U'
                  )}
                </button>

                {/* Mobile Popover Dropdown */}
                {isMobileMenuOpen && (
                  <div className="fixed right-3 top-16 w-[calc(100vw-1.5rem)] max-w-[280px] rounded-2xl bg-white dark:bg-forest-950 border border-forest-200/90 dark:border-forest-800/90 shadow-2xl p-3 z-50 animate-dropdown">
                    {/* User Info Header */}
                    <div className="flex items-center space-x-2.5 p-2 rounded-xl bg-ivory-100/70 dark:bg-forest-900/60 border border-forest-100 dark:border-forest-800/80 mb-2">
                      <div className="h-9 w-9 rounded-xl bg-forest-200 dark:bg-forest-800 border border-forest-300 dark:border-forest-700 flex items-center justify-center font-bold text-xs text-forest-900 dark:text-forest-100 shrink-0 overflow-hidden shadow-2xs">
                        {user.avatar_url ? (
                          <img src={user.avatar_url} alt={user.full_name} className="w-full h-full object-cover" />
                        ) : (
                          user.full_name ? user.full_name.charAt(0).toUpperCase() : 'U'
                        )}
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="text-xs font-bold truncate text-forest-950 dark:text-forest-100 leading-tight">
                          {user.full_name || user.username}
                        </p>
                        <p className="text-[10px] text-forest-500 dark:text-forest-400 truncate leading-normal">
                          {user.email}
                        </p>
                        <div className="mt-1">
                          <span className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-semibold border ${badge.style}`}>
                            <BadgeIcon className="w-3 h-3 shrink-0" />
                            <span className="capitalize">{badge.label}</span>
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Navigation Links */}
                    <div className="space-y-1 mb-2">
                      {(user.role === 'student' || user.role === 'instructor') && (
                        <Link
                          to={profileUrl}
                          onClick={() => setIsMobileMenuOpen(false)}
                          className="flex items-center space-x-2.5 px-3 py-2 rounded-xl text-xs font-semibold text-forest-800 dark:text-forest-200 hover:bg-forest-100 dark:hover:bg-forest-900 transition-colors"
                        >
                          <User className="w-4 h-4 text-emerald-600 dark:text-gold-400 shrink-0" />
                          <span>Academic Profile</span>
                        </Link>
                      )}

                      <Link
                        to={dashboardUrl}
                        onClick={() => setIsMobileMenuOpen(false)}
                        className="flex items-center space-x-2.5 px-3 py-2 rounded-xl text-xs font-semibold text-forest-800 dark:text-forest-200 hover:bg-forest-100 dark:hover:bg-forest-900 transition-colors"
                      >
                        <LayoutDashboard className="w-4 h-4 text-emerald-600 dark:text-gold-400 shrink-0" />
                        <span>My Dashboard</span>
                      </Link>
                    </div>

                    {/* Theme Switcher Row */}
                    <div className="pt-2 border-t border-forest-100 dark:border-forest-800/80 mb-2">
                      <div className="flex items-center justify-between px-3 py-2 rounded-xl bg-ivory-50 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/50">
                        <div className="flex items-center space-x-2 text-xs font-semibold text-forest-800 dark:text-forest-200">
                          {isDark ? (
                            <Moon className="w-4 h-4 text-gold-400 shrink-0" />
                          ) : (
                            <Sun className="w-4 h-4 text-amber-500 shrink-0" />
                          )}
                          <span>Theme</span>
                        </div>
                        <button
                          type="button"
                          onClick={toggleTheme}
                          className="px-2.5 py-1 rounded-lg text-xs font-bold bg-white dark:bg-forest-800 border border-forest-200 dark:border-forest-700 text-forest-900 dark:text-gold-400 shadow-2xs hover:border-gold-500/50 transition-all flex items-center space-x-1.5 cursor-pointer"
                          aria-label={`Switch to ${isDark ? 'morning' : 'night'} mode`}
                        >
                          <span>{isDark ? 'Night' : 'Morning'}</span>
                          {isDark ? (
                            <Sun className="w-3.5 h-3.5 text-gold-400" />
                          ) : (
                            <Moon className="w-3.5 h-3.5 text-forest-700" />
                          )}
                        </button>
                      </div>
                    </div>

                    {/* Sign Out Action */}
                    <div className="pt-2 border-t border-forest-100 dark:border-forest-800/80">
                      <button
                        onClick={() => {
                          setIsMobileMenuOpen(false);
                          logout();
                        }}
                        className="w-full flex items-center space-x-2.5 px-3 py-2 rounded-xl text-xs font-semibold text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors cursor-pointer"
                      >
                        <LogOut className="w-4 h-4 shrink-0" />
                        <span>Sign Out</span>
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </header>
  );
};

export default Navbar;
