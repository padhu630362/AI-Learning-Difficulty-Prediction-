import React, { createContext, useContext, useEffect, useState, useCallback, useRef } from 'react';
import { io } from 'socket.io-client';
import { useAuth } from './AuthContext';
import axiosClient from '../api/axiosClient';

const SocketContext = createContext(null);

export const SocketProvider = ({ children }) => {
  const { user } = useAuth();
  const [socket, setSocket] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState([]);
  const [loadingNotifications, setLoadingNotifications] = useState(false);
  const socketRef = useRef(null);

  const userId = user?.id;

  // Fetch notifications and unread count from REST
  const fetchNotifications = useCallback(async () => {
    if (!userId) return;
    setLoadingNotifications(true);
    try {
      const res = await axiosClient.get('/notifications?limit=25');
      setNotifications(res.data.notifications || []);
      setUnreadCount(res.data.unread_count || 0);
    } catch (err) {
      console.error('Failed to load notifications:', err);
    } finally {
      setLoadingNotifications(false);
    }
  }, [userId]);

  const markAllRead = useCallback(async () => {
    try {
      await axiosClient.put('/notifications/mark-all-read');
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch (err) {
      console.error('Failed to mark all notifications read:', err);
    }
  }, []);

  const markOneRead = useCallback(async (id) => {
    try {
      await axiosClient.put(`/notifications/${id}/read`);
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
      setUnreadCount((prev) => Math.max(0, prev - 1));
    } catch (err) {
      console.error('Failed to mark notification as read:', err);
    }
  }, []);

  // Request desktop notification permission safely
  const requestDesktopPermission = useCallback(async () => {
    if ('Notification' in window && Notification.permission === 'default') {
      try {
        await Notification.requestPermission();
      } catch (err) {
        console.debug('Notification permission request error:', err);
      }
    }
  }, []);

  // Show desktop notification if permitted
  const showDesktopNotification = useCallback((title, body, url) => {
    if ('Notification' in window && Notification.permission === 'granted') {
      try {
        const notif = new Notification(title, {
          body,
          icon: '/favicon.ico'
        });
        notif.onclick = () => {
          window.focus();
          if (url) window.location.href = url;
        };
      } catch (e) {
        console.debug('Desktop notification error:', e);
      }
    }
  }, []);

  useEffect(() => {
    if (!userId) {
      if (socketRef.current) {
        socketRef.current.disconnect();
        socketRef.current = null;
        setSocket(null);
        setIsConnected(false);
      }
      setNotifications([]);
      setUnreadCount(0);
      return;
    }

    const token = sessionStorage.getItem('token');
    if (!token) return;

    // Load initial notification data
    fetchNotifications();

    // Prevent duplicate connections if an active socket already exists for this session
    if (socketRef.current && (socketRef.current.connected || socketRef.current.connecting)) {
      return;
    }

    // Determine backend host from environment or current window
    // In browser dev mode with Vite proxy, use window.location.origin so requests go through the Vite /socket.io proxy (same-origin ws upgrade)
    const backendUrl = import.meta.env.VITE_SOCKET_URL || (
      typeof window !== 'undefined' ? window.location.origin : 'http://127.0.0.1:5000'
    );

    const newSocket = io(backendUrl, {
      path: '/socket.io',
      auth: (cb) => {
        cb({
          token: sessionStorage.getItem('token') || token,
          session_id: sessionStorage.getItem('session_id')
        });
      },
      transports: ['websocket', 'polling'],
      upgrade: true,
      rememberUpgrade: true,
      reconnection: true,
      reconnectionAttempts: 10,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 5000,
      timeout: 20000,
    });

    socketRef.current = newSocket;
    setSocket(newSocket);

    newSocket.on('connect', () => {
      setIsConnected(true);
    });

    newSocket.on('connect_error', (err) => {
      console.warn('Socket connection notice:', err?.message || err);
      setIsConnected(false);
    });

    newSocket.on('disconnect', () => {
      setIsConnected(false);
    });

    newSocket.on('notification', (data) => {
      if (data?.notification) {
        setNotifications((prev) => [data.notification, ...prev]);
        setUnreadCount(data.unread_count ?? ((prev) => prev + 1));

        // Show browser desktop notification if permitted
        showDesktopNotification(
          data.notification.title,
          data.notification.message,
          data.notification.link_url
        );
      }
    });

    return () => {
      if (socketRef.current === newSocket) {
        newSocket.disconnect();
        socketRef.current = null;
        setSocket(null);
        setIsConnected(false);
      }
    };
  }, [userId, fetchNotifications, showDesktopNotification]);

  return (
    <SocketContext.Provider
      value={{
        socket,
        isConnected,
        notifications,
        unreadCount,
        loadingNotifications,
        fetchNotifications,
        markAllRead,
        markOneRead,
        requestDesktopPermission
      }}
    >
      {children}
    </SocketContext.Provider>
  );
};

export const useSocket = () => {
  const context = useContext(SocketContext);
  if (!context) {
    throw new Error('useSocket must be used within a SocketProvider');
  }
  return context;
};

