import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSocket } from '../context/SocketContext';
import {
  Bell,
  MessageSquare,
  AlertTriangle,
  Sparkles,
  BookOpen,
  CheckCheck,
  ExternalLink,
  X
} from 'lucide-react';

const NotificationDropdown = () => {
  const {
    notifications,
    unreadCount,
    loadingNotifications,
    fetchNotifications,
    markAllRead,
    markOneRead,
    requestDesktopPermission
  } = useSocket();

  const [isOpen, setIsOpen] = useState(false);
  const [expandedNotifId, setExpandedNotifId] = useState(null);
  const dropdownRef = useRef(null);
  const navigate = useNavigate();

  const toggleExpand = (e, id) => {
    e.stopPropagation();
    setExpandedNotifId((prev) => (prev === id ? null : id));
  };

  // Close when clicking outside
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [isOpen]);

  const handleToggle = () => {
    const next = !isOpen;
    setIsOpen(next);
    if (next) {
      fetchNotifications();
      requestDesktopPermission();
    }
  };

  const handleNotificationClick = async (notif) => {
    if (!notif.is_read) {
      await markOneRead(notif.id);
    }
    setIsOpen(false);
    if (notif.link_url) {
      navigate(notif.link_url);
    }
  };

  const getTypeIcon = (type) => {
    switch (type) {
      case 'message':
        return <MessageSquare className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />;
      case 'alert':
        return <AlertTriangle className="w-4 h-4 text-rose-600 dark:text-rose-400" />;
      case 'risk_prediction':
      case 'prediction':
        return <Sparkles className="w-4 h-4 text-gold-500" />;
      case 'course_material':
      case 'material':
        return <BookOpen className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />;
      default:
        return <Bell className="w-4 h-4 text-forest-500" />;
    }
  };

  return (
    <div className="relative" ref={dropdownRef}>
      {/* Bell Button */}
      <button
        onClick={handleToggle}
        className="relative p-2 rounded-xl text-forest-600 dark:text-forest-400 hover:bg-forest-100 dark:hover:bg-forest-900 active:scale-90 transition-all duration-150 focus:outline-none cursor-pointer"
        aria-label="View notifications"
        title="Notifications"
      >
        <Bell className="w-5 h-5" />
        {unreadCount > 0 && (
          <span className="absolute top-1 right-1 flex items-center justify-center min-w-[18px] h-[18px] px-1 text-[10px] font-bold text-white bg-rose-600 rounded-full ring-2 ring-white dark:ring-forest-950 animate-pulse">
            {unreadCount > 9 ? '9+' : unreadCount}
          </span>
        )}
      </button>

      {/* Popover Panel */}
      {isOpen && (
        <div className="fixed inset-x-3 top-16 max-w-sm mx-auto sm:static sm:max-w-none sm:mx-0 sm:absolute sm:inset-auto sm:right-0 sm:top-full sm:mt-2 sm:w-96 rounded-2xl bg-white dark:bg-forest-950 border border-forest-200/90 dark:border-forest-800/90 shadow-2xl z-50 overflow-hidden animate-dropdown">
          {/* Header */}
          <div className="px-4 py-3 border-b border-forest-100 dark:border-forest-800/80 bg-ivory-50/60 dark:bg-forest-900/40 flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <span className="font-serif font-bold text-sm text-forest-950 dark:text-forest-100">
                Notifications
              </span>
              {unreadCount > 0 && (
                <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-emerald-100 dark:bg-emerald-950/80 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800">
                  {unreadCount} unread
                </span>
              )}
            </div>

            {unreadCount > 0 && (
              <button
                onClick={markAllRead}
                className="text-[11px] font-semibold text-emerald-700 dark:text-gold-400 hover:underline flex items-center space-x-1 cursor-pointer"
              >
                <CheckCheck className="w-3.5 h-3.5" />
                <span>Mark all read</span>
              </button>
            )}
          </div>

          {/* List */}
          <div className="max-h-[360px] overflow-y-auto divide-y divide-forest-100 dark:divide-forest-900/60 scrollbar-thin">
            {loadingNotifications ? (
              <div className="p-6 text-center text-xs text-forest-400 dark:text-forest-500">
                Loading notifications...
              </div>
            ) : notifications.length === 0 ? (
              <div className="p-8 text-center">
                <Bell className="w-8 h-8 text-forest-300 dark:text-forest-700 mx-auto mb-2 opacity-60" />
                <p className="text-xs font-bold text-forest-800 dark:text-forest-200">All caught up!</p>
                <p className="text-[11px] text-forest-500 dark:text-forest-400 mt-0.5">
                  No new notifications right now.
                </p>
              </div>
            ) : (
              notifications.map((n) => (
                <div
                  key={n.id}
                  onClick={() => handleNotificationClick(n)}
                  className={`p-3.5 hover:bg-forest-50/60 dark:hover:bg-forest-900/40 transition-colors cursor-pointer flex items-start space-x-3 ${
                    !n.is_read ? 'bg-forest-50/30 dark:bg-forest-900/20' : ''
                  }`}
                >
                  <div className="p-2 rounded-xl bg-forest-100 dark:bg-forest-900 border border-forest-200 dark:border-forest-800 shrink-0 mt-0.5">
                    {getTypeIcon(n.notification_type)}
                  </div>

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-1 mb-0.5">
                      <p className={`text-xs truncate ${!n.is_read ? 'font-bold text-forest-950 dark:text-white' : 'font-medium text-forest-800 dark:text-forest-300'}`}>
                        {n.title}
                      </p>
                      {!n.is_read && (
                        <span className="w-2 h-2 rounded-full bg-gold-500 shrink-0" />
                      )}
                    </div>

                    <p className={`text-[11px] text-forest-600 dark:text-forest-400 leading-relaxed transition-all ${
                      expandedNotifId === n.id ? '' : 'line-clamp-2'
                    }`}>
                      {n.message}
                    </p>

                    {n.message && n.message.length > 70 && (
                      <button
                        type="button"
                        onClick={(e) => toggleExpand(e, n.id)}
                        className="text-[10px] text-emerald-700 dark:text-gold-400 font-semibold hover:underline mt-0.5 cursor-pointer block"
                      >
                        {expandedNotifId === n.id ? 'Show less' : 'Read more'}
                      </button>
                    )}

                    <p className="text-[10px] text-forest-400 dark:text-forest-500 mt-1 font-mono">
                      {n.created_at ? new Date(n.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''}
                    </p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default NotificationDropdown;

