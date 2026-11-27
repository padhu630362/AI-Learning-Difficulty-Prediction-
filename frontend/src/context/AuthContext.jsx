import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import axiosClient from '../api/axiosClient';

const AuthContext = createContext(null);

const INACTIVITY_TIMEOUT_MS = 30 * 60 * 1000; // 30 minutes configurable inactivity

export const AuthProvider = ({ children }) => {
  // Purge legacy shared localStorage auth tokens once to prevent cross-tab contamination
  useEffect(() => {
    try {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
    } catch {}
  }, []);

  const [user, setUser] = useState(() => {
    try {
      const savedUser = sessionStorage.getItem('user');
      return savedUser ? JSON.parse(savedUser) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => sessionStorage.getItem('token'));
  const [loading, setLoading] = useState(true);
  const inactivityTimerRef = useRef(null);

  // Inactivity tracking
  const resetInactivityTimer = useCallback(() => {
    if (inactivityTimerRef.current) clearTimeout(inactivityTimerRef.current);
    if (!token) return;

    inactivityTimerRef.current = setTimeout(() => {
      console.warn('Session expired due to 30 minutes of client inactivity.');
      sessionStorage.removeItem('token');
      sessionStorage.removeItem('refresh_token');
      sessionStorage.removeItem('user');
      sessionStorage.removeItem('session_id');
      setToken(null);
      setUser(null);
      const currentPath = window.location.pathname;
      if (currentPath !== '/' && currentPath !== '/login' && currentPath !== '/register') {
        window.location.href = '/login?expired=true';
      }
    }, INACTIVITY_TIMEOUT_MS);
  }, [token]);

  useEffect(() => {
    if (!token) return;

    const events = ['mousedown', 'mousemove', 'keydown', 'scroll', 'touchstart'];
    const handleActivity = () => resetInactivityTimer();

    events.forEach((evt) => window.addEventListener(evt, handleActivity, { passive: true }));
    resetInactivityTimer();

    return () => {
      if (inactivityTimerRef.current) clearTimeout(inactivityTimerRef.current);
      events.forEach((evt) => window.removeEventListener(evt, handleActivity));
    };
  }, [token, resetInactivityTimer]);

  useEffect(() => {
    const verifyToken = async () => {
      const storedToken = sessionStorage.getItem('token');
      if (storedToken) {
        // Fast client-side expiry check to prevent unnecessary requests or expired alerts
        try {
          const parts = storedToken.split('.');
          if (parts.length === 3) {
            const payload = JSON.parse(atob(parts[1]));
            if (payload.exp && payload.exp * 1000 < Date.now()) {
              // Try refreshing token instead of immediately destroying session
              const storedRefreshToken = sessionStorage.getItem('refresh_token');
              if (storedRefreshToken) {
                try {
                  const res = await axiosClient.post('/auth/refresh', { refresh_token: storedRefreshToken });
                  const { token: newTok, refresh_token: newRef, user: updatedUser } = res.data;
                  sessionStorage.setItem('token', newTok);
                  if (newRef) sessionStorage.setItem('refresh_token', newRef);
                  if (updatedUser) sessionStorage.setItem('user', JSON.stringify(updatedUser));
                  setToken(newTok);
                  setUser(updatedUser);
                  setLoading(false);
                  return;
                } catch {
                  // Refresh failed, clean up
                }
              }

              sessionStorage.removeItem('token');
              sessionStorage.removeItem('refresh_token');
              sessionStorage.removeItem('user');
              sessionStorage.removeItem('session_id');
              setToken(null);
              setUser(null);
              setLoading(false);
              return;
            }
          }
        } catch {
          sessionStorage.removeItem('token');
          sessionStorage.removeItem('refresh_token');
          sessionStorage.removeItem('user');
          sessionStorage.removeItem('session_id');
          setToken(null);
          setUser(null);
          setLoading(false);
          return;
        }

        try {
          const res = await axiosClient.get('/auth/me');
          setUser(res.data.user);
          sessionStorage.setItem('user', JSON.stringify(res.data.user));
        } catch (err) {
          if (err.response && err.response.status === 401) {
            setUser(null);
            setToken(null);
            sessionStorage.removeItem('token');
            sessionStorage.removeItem('refresh_token');
            sessionStorage.removeItem('user');
            sessionStorage.removeItem('session_id');
          } else {
            console.warn('Session verification notice (server/network error):', err);
          }
        }
      } else {
        setUser(null);
        setToken(null);
      }
      setLoading(false);
    };

    verifyToken();
  }, [token]);

  const login = async (identifier, password) => {
    const res = await axiosClient.post('/auth/login', { identifier, password });
    const { token: newToken, refresh_token: newRefreshToken, session_id: newSessionId, user: newUser } = res.data;
    setToken(newToken);
    setUser(newUser);
    sessionStorage.setItem('token', newToken);
    if (newRefreshToken) sessionStorage.setItem('refresh_token', newRefreshToken);
    if (newSessionId) sessionStorage.setItem('session_id', newSessionId);
    sessionStorage.setItem('user', JSON.stringify(newUser));
    return newUser;
  };

  const register = async (userData) => {
    const res = await axiosClient.post('/auth/register', userData);
    return res.data;
  };

  const loginWithGoogle = async (credential, role = 'student') => {
    const res = await axiosClient.post('/auth/google', { credential, role });
    const { token: newToken, refresh_token: newRefreshToken, session_id: newSessionId, user: newUser } = res.data;
    setToken(newToken);
    setUser(newUser);
    sessionStorage.setItem('token', newToken);
    if (newRefreshToken) sessionStorage.setItem('refresh_token', newRefreshToken);
    if (newSessionId) sessionStorage.setItem('session_id', newSessionId);
    sessionStorage.setItem('user', JSON.stringify(newUser));
    return newUser;
  };

  const requestPasswordReset = async (identifier) => {
    const res = await axiosClient.post('/auth/forgot-password', { identifier });
    return res.data;
  };

  const verifyResetOtp = async (email, otp) => {
    const res = await axiosClient.post('/auth/verify-otp', { email, otp });
    return res.data;
  };

  const resetPassword = async (email, otp, newPassword) => {
    const res = await axiosClient.post('/auth/reset-password', {
      email,
      otp,
      new_password: newPassword,
    });
    return res.data;
  };

  const updateUser = (updatedUserData) => {
    setUser((prev) => {
      const merged = { ...prev, ...updatedUserData };
      try {
        sessionStorage.setItem('user', JSON.stringify(merged));
      } catch {}
      return merged;
    });
  };

  const logout = async () => {
    try {
      await axiosClient.post('/auth/logout');
    } catch {
      // Continue client cleanup even if network fails
    }
    setToken(null);
    setUser(null);
    sessionStorage.removeItem('token');
    sessionStorage.removeItem('refresh_token');
    sessionStorage.removeItem('user');
    sessionStorage.removeItem('session_id');
  };

  // Session Management APIs
  const fetchSessions = async () => {
    const res = await axiosClient.get('/auth/sessions');
    return res.data.sessions || [];
  };

  const revokeSession = async (sessionId) => {
    const res = await axiosClient.post(`/auth/sessions/${sessionId}/revoke`);
    return res.data;
  };

  const revokeOtherSessions = async () => {
    const res = await axiosClient.post('/auth/sessions/revoke-others');
    return res.data;
  };

  const revokeAllSessions = async () => {
    const res = await axiosClient.post('/auth/sessions/revoke-all');
    logout();
    return res.data;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        login,
        register,
        loginWithGoogle,
        requestPasswordReset,
        verifyResetOtp,
        resetPassword,
        logout,
        updateUser,
        fetchSessions,
        revokeSession,
        revokeOtherSessions,
        revokeAllSessions,
        isAuthenticated: !!user && !!token,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
