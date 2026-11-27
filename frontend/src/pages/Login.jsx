import React, { useState, useEffect } from 'react';
import { useNavigate, Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import ThemeToggle from '../components/ThemeToggle';
import GoogleSignInButton from '../components/GoogleSignInButton';

import {
  Sparkles,
  AlertCircle,
  ArrowRight,
  Eye,
  EyeOff,
  CheckCircle2,
  Lock,
  Mail,
  ArrowLeft,
  X,
  KeyRound,
  RotateCcw,
  Check,
  TreePine,
  Shield
} from 'lucide-react';

const Login = ({ initialForgot = false }) => {
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);

  // Forgot Password Multi-Step Modal State
  const [forgotModalOpen, setForgotModalOpen] = useState(false);
  const [forgotStep, setForgotStep] = useState(1); // 1: Email, 2: OTP, 3: New Password
  const [forgotEmail, setForgotEmail] = useState('');
  const [forgotOtp, setForgotOtp] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [forgotLoading, setForgotLoading] = useState(false);
  const [forgotSuccess, setForgotSuccess] = useState('');
  const [forgotError, setForgotError] = useState('');
  const [resendCooldown, setResendCooldown] = useState(0);

  const { login, loginWithGoogle, requestPasswordReset, verifyResetOtp, resetPassword } = useAuth();
  const { isDark } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();

  const isExpired = new URLSearchParams(location.search).get('expired') === 'true';

  // Automatically open forgot modal if initialForgot prop is true, or ?forgot=true, or on /forgot-password
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    if (initialForgot || params.get('forgot') === 'true' || location.pathname === '/forgot-password') {
      setForgotModalOpen(true);
    }
  }, [initialForgot, location]);

  const handleCloseForgotModal = () => {
    setForgotModalOpen(false);
    if (location.pathname === '/forgot-password') {
      navigate('/login', { replace: true });
    }
  };

  // Load remembered identifier if previously stored
  useEffect(() => {
    try {
      const savedId = localStorage.getItem('remembered_identifier');
      if (savedId) {
        setIdentifier(savedId);
        setRememberMe(true);
      }
    } catch {
      // Storage unavailable
    }
  }, []);

  // Resend OTP Cooldown Timer
  useEffect(() => {
    let timer;
    if (resendCooldown > 0) {
      timer = setInterval(() => {
        setResendCooldown((prev) => prev - 1);
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [resendCooldown]);

  const handleRoleRedirect = (role) => {
    if (role === 'admin') {
      navigate('/admin/dashboard');
    } else if (role === 'instructor') {
      navigate('/instructor/dashboard');
    } else {
      navigate('/student/dashboard');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!identifier.trim() || !password) {
      setError('Please enter your username or registered email and password.');
      return;
    }
    setError('');
    setLoading(true);

    try {
      const user = await login(identifier.trim(), password);

      if (rememberMe) {
        localStorage.setItem('remembered_identifier', identifier.trim());
      } else {
        localStorage.removeItem('remembered_identifier');
      }

      handleRoleRedirect(user.role);
    } catch (err) {
      let errMsg = '';
      if (!err.response) {
        errMsg = 'Unable to reach the server. Check your connection and try again.';
      } else {
        const status = err.response.status;
        const serverError =
          typeof err.response.data === 'object' && err.response.data?.error
            ? err.response.data.error
            : null;

        if (status === 401) {
          errMsg = serverError || 'Invalid username or password.';
        } else if (status === 503) {
          errMsg = serverError || 'Database connection is temporarily unavailable. Please try again later.';
        } else if (status === 500) {
          errMsg = 'Something went wrong on the server. Please try again later.';
        } else if (status === 400) {
          errMsg = serverError || 'Please enter valid login credentials.';
        } else if (status === 403) {
          errMsg = serverError || 'Access denied. Your account may be deactivated.';
        } else {
          errMsg = serverError || 'Something went wrong on the server. Please try again later.';
        }
      }
      setError(errMsg);
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSuccess = async (credential) => {
    setError('');
    setGoogleLoading(true);
    try {
      const user = await loginWithGoogle(credential, 'student');
      handleRoleRedirect(user.role);
    } catch (err) {
      let errMsg = '';
      if (!err.response) {
        errMsg = 'Unable to reach the server. Check your connection and try again.';
      } else {
        const status = err.response.status;
        const serverError =
          typeof err.response.data === 'object' && err.response.data?.error
            ? err.response.data.error
            : null;

        if (status === 503) {
          errMsg = serverError || 'Database connection is temporarily unavailable. Please try again later.';
        } else if (status === 500) {
          errMsg = 'Something went wrong on the server. Please try again later.';
        } else {
          errMsg = serverError || 'Google authentication failed. Please try again or use password sign-in.';
        }
      }
      setError(errMsg);
    } finally {
      setGoogleLoading(false);
    }
  };

  const handleGoogleError = (msg) => {
    setError(msg);
  };

  // --- Password Recovery Handlers ---
  const handleRequestOtp = async (e) => {
    e.preventDefault();
    if (!forgotEmail.trim()) {
      setForgotError('Please enter your registered institutional email address.');
      return;
    }
    setForgotLoading(true);
    setForgotError('');
    setForgotSuccess('');

    try {
      const res = await requestPasswordReset(forgotEmail.trim());
      setResendCooldown(60);
      if (res?.delivered && res?.email) {
        setForgotEmail(res.email);
        setForgotSuccess(res.message || 'Verification code sent to your email.');
        setForgotStep(2);
      } else {
        setForgotSuccess(
          res?.message ||
          `If an active account is associated with '${forgotEmail.trim()}', a verification code has been dispatched. Please check your inbox.`
        );
      }
    } catch (err) {
      setForgotError(err.response?.data?.error || 'Unable to deliver verification code. Please check the email.');
    } finally {
      setForgotLoading(false);
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    if (!forgotOtp.trim() || forgotOtp.trim().length !== 6) {
      setForgotError('Please enter the 6-digit verification code.');
      return;
    }
    setForgotLoading(true);
    setForgotError('');

    try {
      const res = await verifyResetOtp(forgotEmail.trim(), forgotOtp.trim());
      setForgotSuccess('Code verified! Please create your new password.');
      if (res?.email) {
        setForgotEmail(res.email);
      }
      setForgotStep(3);
    } catch (err) {
      setForgotError(err.response?.data?.error || 'Invalid or expired verification code.');
    } finally {
      setForgotLoading(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    if (!newPassword || newPassword.length < 6) {
      setForgotError('New password must contain at least 6 characters.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setForgotError('Passwords do not match. Please verify.');
      return;
    }

    setForgotLoading(true);
    setForgotError('');

    try {
      await resetPassword(forgotEmail.trim(), forgotOtp.trim(), newPassword);
      setForgotSuccess('Password updated successfully! You can now log in.');
      setTimeout(() => {
        setForgotModalOpen(false);
        setForgotStep(1);
        setForgotEmail('');
        setForgotOtp('');
        setNewPassword('');
        setConfirmPassword('');
        setForgotSuccess('');
      }, 1800);
    } catch (err) {
      setForgotError(err.response?.data?.error || 'Unable to update password. Please try again.');
    } finally {
      setForgotLoading(false);
    }
  };

  return (
    <div className={`min-h-screen relative flex flex-col justify-between transition-colors duration-300 overflow-y-auto ${
      isDark ? 'bg-forest-980 text-forest-100' : 'bg-ivory-50 text-forest-950'
    }`}>
      {/* Top Header Navigation */}
      <header className="relative z-10 w-full max-w-6xl mx-auto px-4 py-1.5 sm:py-2 flex items-center justify-between shrink-0">
        <Link
          to="/"
          className="inline-flex items-center text-xs font-semibold text-forest-700 dark:text-forest-300 hover:text-gold-600 dark:hover:text-gold-400 transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5 mr-1" />
          <span>Home</span>
        </Link>

        <div className="flex items-center space-x-2">
          <div className="flex items-center space-x-1.5 px-3 py-1 rounded-full bg-forest-100 dark:bg-forest-900 border border-forest-300 dark:border-forest-700 text-forest-800 dark:text-forest-200 text-xs font-semibold">
            <Sparkles className="w-3.5 h-3.5 text-gold-500" />
            <span className="font-serif tracking-wide text-forest-900 dark:text-forest-100">EduPredict</span>
          </div>
          <ThemeToggle />
        </div>
      </header>

      {/* Main Login Card Centerpiece (Optimized for 1366x768 and responsive viewports) */}
      <main className="relative z-10 w-full max-w-sm sm:max-w-md mx-auto px-4 py-1 sm:py-1.5 flex flex-col justify-center my-auto">
        <div className={`p-4 sm:p-5 rounded-2xl border transition-all duration-200 shadow-xl animate-fade-in-up ${
          isDark
            ? 'bg-forest-950/90 border-forest-800 shadow-forest-950/80 text-forest-100'
            : 'bg-white border-forest-200/80 shadow-card-morning text-forest-950'
        }`}>
          {/* Brand Header */}
          <div className="text-center mb-2.5 sm:mb-3">
            <div className="inline-flex items-center justify-center w-8 h-8 sm:w-9 sm:h-9 rounded-xl bg-gradient-to-br from-emerald-600 to-forest-900 text-gold-300 mb-1.5 border border-gold-500/30 shadow-md">
              <Sparkles className="w-4 h-4 text-gold-400" />
            </div>
            <h1 className="text-lg sm:text-xl font-bold font-serif tracking-tight text-forest-950 dark:text-forest-50">
              Sign In
            </h1>
            <p className="text-[11px] text-forest-600 dark:text-forest-400 mt-0.5">
              Access your learning difficulty analytics and curriculum modules
            </p>
          </div>

          {/* Expired Session Alert */}
          {isExpired && (
            <div className="mb-2 p-2 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-800 dark:text-amber-300 text-[11px] flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <AlertCircle className="w-3.5 h-3.5 shrink-0 text-amber-600 dark:text-amber-400" />
                <span>Your session has expired. Please sign in to continue.</span>
              </div>
              <button
                type="button"
                onClick={() => navigate('/login', { replace: true })}
                className="text-amber-700 dark:text-amber-300 hover:opacity-75 cursor-pointer ml-1 p-0.5 rounded"
                aria-label="Dismiss alert"
              >
                <X className="w-3 h-3" />
              </button>
            </div>
          )}

          {/* Error Alert */}
          {error && (
            <div className="mb-2 p-2 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-800 dark:text-rose-300 text-[11px] flex items-center space-x-2">
              <AlertCircle className="w-3.5 h-3.5 shrink-0 text-rose-600 dark:text-rose-400" />
              <span className="leading-tight">{error}</span>
            </div>
          )}

          {/* Google Sign-In Component */}
          <div className="mb-2.5">
            <GoogleSignInButton
              text="Sign in with Google"
              onSuccess={handleGoogleSuccess}
              onError={handleGoogleError}
              disabled={loading || googleLoading}
            />
          </div>

          {/* Divider */}
          <div className="relative flex items-center justify-center my-2">
            <div className="grow border-t border-forest-200 dark:border-forest-800"></div>
            <span className="shrink-0 px-2.5 text-[10px] uppercase font-bold tracking-wider text-forest-500 dark:text-forest-400">
              or credentials
            </span>
            <div className="grow border-t border-forest-200 dark:border-forest-800"></div>
          </div>

          {/* Credentials Form */}
          <form onSubmit={handleSubmit} className="space-y-2">
            <div>
              <label className="block text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200 mb-0.5">
                Username or Email
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-forest-400">
                  <Mail className="w-3.5 h-3.5" />
                </div>
                <input
                  type="text"
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="Enter your username or institutional email"
                  required
                  autoComplete="username"
                  className={`w-full pl-9 pr-3 py-1.5 rounded-xl border text-xs sm:text-sm transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                    isDark
                      ? 'bg-forest-900/60 border-forest-800 text-forest-100 placeholder-forest-500 focus:border-gold-500/60'
                      : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400 focus:border-emerald-600'
                  }`}
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-0.5">
                <label className="block text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200">
                  Password
                </label>
                <button
                  type="button"
                  onClick={() => {
                    setForgotError('');
                    setForgotSuccess('');
                    setForgotStep(1);
                    if (identifier && identifier.trim()) {
                      setForgotEmail(identifier.trim());
                    }
                    setForgotModalOpen(true);
                  }}
                  className="text-[10px] sm:text-[11px] font-semibold text-gold-600 dark:text-gold-400 hover:underline focus:outline-none"
                >
                  Forgot password?
                </button>
              </div>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-forest-400">
                  <Lock className="w-3.5 h-3.5" />
                </div>
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  required
                  autoComplete="current-password"
                  className={`w-full pl-9 pr-9 py-1.5 rounded-xl border text-xs sm:text-sm transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                    isDark
                      ? 'bg-forest-900/60 border-forest-800 text-forest-100 placeholder-forest-500 focus:border-gold-500/60'
                      : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400 focus:border-emerald-600'
                  }`}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute inset-y-0 right-0 pr-3 flex items-center text-forest-400 hover:text-forest-600 dark:hover:text-forest-200 transition-colors"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between pt-0.5">
              <label className="inline-flex items-center space-x-1.5 text-[11px] text-forest-600 dark:text-forest-400 cursor-pointer">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="rounded border-forest-300 dark:border-forest-700 text-emerald-600 focus:ring-gold-500/40 w-3.5 h-3.5"
                />
                <span>Remember my identifier</span>
              </label>
            </div>

            <button
              type="submit"
              disabled={loading || googleLoading}
              className="w-full mt-1 flex justify-center items-center py-2 px-4 rounded-xl text-xs sm:text-sm font-bold text-forest-950 bg-gradient-to-r from-gold-400 via-gold-300 to-gold-400 hover:from-gold-300 hover:to-gold-200 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-gold-500 shadow-md shadow-gold-500/20 active:scale-[0.98] disabled:opacity-60 transition-all duration-200 cursor-pointer"
            >
              {loading ? (
                <span className="inline-flex items-center">
                  <svg className="animate-spin -ml-1 mr-2 h-3.5 w-3.5 text-forest-950" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  Signing In...
                </span>
              ) : (
                <>
                  <span>Sign In</span>
                  <ArrowRight className="w-3.5 h-3.5 ml-1.5" />
                </>
              )}
            </button>
          </form>

          {/* Registration Navigation */}
          <div className="mt-3 pt-2.5 border-t border-forest-200/80 dark:border-forest-800/80 text-center text-xs text-forest-600 dark:text-forest-400">
            Don't have an account yet?{' '}
            <Link to="/register" className="font-bold text-gold-600 dark:text-gold-400 hover:underline">
              Create an account
            </Link>
          </div>
        </div>
      </main>

      
      {/* ------------------------------------------------------------------- */}
      {/* MULTI-STEP FORGOT PASSWORD MODAL                                    */}
      {/* ------------------------------------------------------------------- */}
      {forgotModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-forest-980/80 backdrop-blur-xs animate-modal-backdrop">
          <div className={`w-full max-w-sm p-5 rounded-2xl border shadow-2xl transition-all animate-modal-content ${
            isDark ? 'bg-forest-950 border-emerald-800 text-forest-100' : 'bg-white border-forest-200 text-forest-900'
          }`}>
            <div className="flex items-center justify-between pb-2.5 border-b border-forest-200/60 dark:border-forest-800">
              <div className="flex items-center space-x-2">
                <KeyRound className="w-4 h-4 text-gold-500" />
                <h2 className="text-sm font-bold font-serif">
                  {forgotStep === 1 && 'Account Recovery'}
                  {forgotStep === 2 && 'Verification Code'}
                  {forgotStep === 3 && 'Set New Password'}
                </h2>
              </div>
              <button
                type="button"
                onClick={handleCloseForgotModal}
                className="p-1 rounded-lg text-forest-400 hover:text-forest-700 dark:hover:text-forest-200 hover:rotate-90 active:scale-90 transition-all duration-200 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Stepper Dots */}
            <div className="flex items-center justify-center space-x-2 my-2.5">
              {[1, 2, 3].map((step) => (
                <div
                  key={step}
                  className={`h-1.5 rounded-full transition-all duration-300 ${
                    forgotStep === step
                      ? 'w-6 bg-gold-500'
                      : forgotStep > step
                      ? 'w-3 bg-emerald-500'
                      : 'w-3 bg-forest-200 dark:bg-forest-800'
                  }`}
                />
              ))}
            </div>

            {forgotSuccess && (
              <div className="mb-2.5 p-2 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-800 dark:text-emerald-300 text-[11px] flex items-center space-x-2">
                <CheckCircle2 className="w-3.5 h-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                <span>{forgotSuccess}</span>
              </div>
            )}

            {forgotError && (
              <div className="mb-2.5 p-2 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-800 dark:text-rose-300 text-[11px] flex items-center space-x-2">
                <AlertCircle className="w-3.5 h-3.5 shrink-0 text-rose-600 dark:text-rose-400" />
                <span>{forgotError}</span>
              </div>
            )}

            {/* Step 1: Request OTP */}
            {forgotStep === 1 && (
              <form onSubmit={handleRequestOtp} className="space-y-3">
                <p className="text-[11px] text-forest-600 dark:text-forest-400">
                  Enter your registered email address. We will deliver a single-use 6-digit verification code to your inbox.
                </p>
                <div>
                  <label className="block text-[10px] font-bold uppercase tracking-wider mb-1">
                    Registered Email Address
                  </label>
                  <input
                    type="email"
                    value={forgotEmail}
                    onChange={(e) => setForgotEmail(e.target.value)}
                    placeholder="user@university.edu"
                    required
                    className={`w-full px-3 py-2 rounded-xl border text-xs transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                      isDark
                        ? 'bg-forest-900/60 border-forest-800 text-forest-100 placeholder-forest-500'
                        : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400'
                    }`}
                  />
                </div>
                <div className="flex items-center justify-end space-x-2 pt-1">
                  <button
                    type="button"
                    onClick={handleCloseForgotModal}
                    className="px-3 py-1.5 rounded-xl text-xs font-semibold border border-forest-300 dark:border-forest-700 hover:bg-forest-100 dark:hover:bg-forest-900 cursor-pointer"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={forgotLoading}
                    className="px-4 py-1.5 rounded-xl text-xs font-bold text-forest-950 bg-gold-400 hover:bg-gold-300 disabled:opacity-50 cursor-pointer shadow-xs"
                  >
                    {forgotLoading ? 'Sending...' : 'Send Verification Code'}
                  </button>
                </div>
              </form>
            )}

            {/* Step 2: Verify OTP */}
            {forgotStep === 2 && (
              <form onSubmit={handleVerifyOtp} className="space-y-3">
                <p className="text-[11px] text-forest-600 dark:text-forest-400">
                  Verification code delivered to <strong className="text-forest-900 dark:text-forest-100">{forgotEmail}</strong>. Valid for 15 minutes.
                </p>
                <div>
                  <label className="block text-[10px] font-bold uppercase tracking-wider mb-1">
                    6-Digit Verification Code
                  </label>
                  <input
                    type="text"
                    maxLength={6}
                    value={forgotOtp}
                    onChange={(e) => setForgotOtp(e.target.value.replace(/\D/g, ''))}
                    placeholder="123456"
                    required
                    className={`w-full px-3 py-2 text-center tracking-[0.3em] font-mono font-bold text-base rounded-xl border transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                      isDark
                        ? 'bg-forest-900/60 border-forest-800 text-gold-300 placeholder-forest-500'
                        : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400'
                    }`}
                  />
                </div>

                <div className="flex items-center justify-between text-[11px] pt-1">
                  <button
                    type="button"
                    disabled={resendCooldown > 0 || forgotLoading}
                    onClick={handleRequestOtp}
                    className="text-gold-600 dark:text-gold-400 hover:underline disabled:opacity-50 disabled:no-underline cursor-pointer flex items-center space-x-1"
                  >
                    <RotateCcw className="w-3 h-3" />
                    <span>{resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend code'}</span>
                  </button>
                  <button
                    type="submit"
                    disabled={forgotLoading || forgotOtp.length !== 6}
                    className="px-4 py-1.5 rounded-xl text-xs font-bold text-forest-950 bg-gold-400 hover:bg-gold-300 disabled:opacity-50 cursor-pointer shadow-xs"
                  >
                    {forgotLoading ? 'Verifying...' : 'Verify Code'}
                  </button>
                </div>
              </form>
            )}

            {/* Step 3: New Password */}
            {forgotStep === 3 && (
              <form onSubmit={handleResetPassword} className="space-y-3">
                <p className="text-[11px] text-forest-600 dark:text-forest-400">
                  Identity verified. Enter your new password of at least 6 characters.
                </p>
                <div>
                  <label className="block text-[10px] font-bold uppercase tracking-wider mb-1">
                    New Password
                  </label>
                  <div className="relative">
                    <input
                      type={showNewPassword ? 'text' : 'password'}
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      placeholder="••••••••"
                      required
                      className={`w-full px-3 pr-8 py-1.5 rounded-xl border text-xs transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                        isDark
                          ? 'bg-forest-900/60 border-forest-800 text-forest-100 placeholder-forest-500'
                          : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400'
                      }`}
                    />
                    <button
                      type="button"
                      onClick={() => setShowNewPassword(!showNewPassword)}
                      className="absolute inset-y-0 right-0 pr-2.5 flex items-center text-forest-400"
                    >
                      {showNewPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                    </button>
                  </div>
                </div>

                <div>
                  <label className="block text-[10px] font-bold uppercase tracking-wider mb-1">
                    Confirm New Password
                  </label>
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="••••••••"
                    required
                    className={`w-full px-3 py-1.5 rounded-xl border text-xs transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                      isDark
                        ? 'bg-forest-900/60 border-forest-800 text-forest-100 placeholder-forest-500'
                        : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400'
                    }`}
                  />
                </div>

                <div className="flex items-center justify-end space-x-2 pt-2">
                  <button
                    type="submit"
                    disabled={forgotLoading}
                    className="w-full py-2 rounded-xl text-xs font-bold text-forest-950 bg-gradient-to-r from-gold-400 to-gold-300 hover:from-gold-300 hover:to-gold-200 disabled:opacity-50 cursor-pointer shadow-xs flex items-center justify-center space-x-1.5"
                  >
                    {forgotLoading ? (
                      <span>Updating...</span>
                    ) : (
                      <>
                        <Check className="w-3.5 h-3.5" />
                        <span>Update Password & Return to Login</span>
                      </>
                    )}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default Login;
