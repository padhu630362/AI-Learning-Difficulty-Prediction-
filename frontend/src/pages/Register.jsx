import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import ThemeToggle from '../components/ThemeToggle';
import GoogleSignInButton from '../components/GoogleSignInButton';

import {
  Sparkles,
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Lock,
  Mail,
  User,
  Eye,
  EyeOff,
  ArrowLeft,
  GraduationCap,
  BookOpen,
  Check,
  TreePine
} from 'lucide-react';

const Register = () => {
  const [formData, setFormData] = useState({
    full_name: '',
    username: '',
    email: '',
    password: '',
    confirm_password: '',
    role: 'student',
  });
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [termsAccepted, setTermsAccepted] = useState(false);

  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);

  const { register, loginWithGoogle } = useAuth();
  const { isDark } = useTheme();
  const navigate = useNavigate();

  // Evaluate password strength
  const calculatePasswordStrength = (pass) => {
    if (!pass) return { score: 0, label: '', color: 'bg-forest-200 dark:bg-forest-800' };
    let score = 0;
    if (pass.length >= 6) score += 1;
    if (pass.length >= 10) score += 1;
    if (/[0-9]/.test(pass)) score += 1;
    if (/[^A-Za-z0-9]/.test(pass)) score += 1;

    if (score <= 1) return { score: 1, label: 'Weak', color: 'bg-rose-500' };
    if (score === 2) return { score: 2, label: 'Fair', color: 'bg-amber-500' };
    if (score === 3) return { score: 3, label: 'Good', color: 'bg-emerald-500' };
    return { score: 4, label: 'Strong', color: 'bg-gold-500' };
  };

  const strength = calculatePasswordStrength(formData.password);
  const passwordsMatch = formData.password && formData.confirm_password && formData.password === formData.confirm_password;

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    if (!formData.full_name.trim() || !formData.username.trim() || !formData.email.trim() || !formData.password) {
      setError('Please fill in all required fields.');
      return;
    }

    if (formData.password.length < 6) {
      setError('Password must contain at least 6 characters.');
      return;
    }

    if (formData.password !== formData.confirm_password) {
      setError('Passwords do not match. Please verify both fields.');
      return;
    }

    if (!termsAccepted) {
      setError('Please accept the Terms of Service & Privacy Policy.');
      return;
    }

    if (formData.role !== 'student' && formData.role !== 'instructor') {
      setError("Only 'Student' or 'Instructor' accounts can be self-registered.");
      return;
    }

    setLoading(true);

    try {
      const payload = {
        full_name: formData.full_name.trim(),
        username: formData.username.trim(),
        email: formData.email.trim().toLowerCase(),
        password: formData.password,
        role: formData.role
      };

      await register(payload);
      setSuccess('Account created successfully! Redirecting to sign in...');
      setTimeout(() => {
        navigate('/login');
      }, 1500);
    } catch (err) {
      const errMsg = err.response?.data?.error || 'Registration failed. Please review your information.';
      setError(errMsg);
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSuccess = async (credential) => {
    setError('');
    setGoogleLoading(true);
    try {
      const user = await loginWithGoogle(credential, formData.role);
      setSuccess('Google authentication successful! Redirecting...');
      setTimeout(() => {
        if (user.role === 'instructor') {
          navigate('/instructor/dashboard');
        } else {
          navigate('/student/dashboard');
        }
      }, 1000);
    } catch (err) {
      const errMsg = err.response?.data?.error || 'Google sign-up failed. Please use standard registration.';
      setError(errMsg);
    } finally {
      setGoogleLoading(false);
    }
  };

  const handleGoogleError = (msg) => {
    setError(msg);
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

      {/* Main Registration Form Centerpiece (Strictly sized for 1366x768 100vh) */}
      <main className="relative z-10 w-full max-w-xl mx-auto px-4 py-1 flex flex-col justify-center grow">
        <div className={`p-4 sm:p-5 rounded-2xl border transition-all duration-200 shadow-xl animate-fade-in-up ${
          isDark
            ? 'bg-forest-950/90 border-forest-800 shadow-forest-950/80 text-forest-100'
            : 'bg-white border-forest-200/80 shadow-card-morning text-forest-950'
        }`}>
          {/* Card Title */}
          <div className="text-center mb-2.5">
            <h1 className="text-xl sm:text-2xl font-bold font-serif tracking-tight text-forest-950 dark:text-forest-50">
              Create an Account
            </h1>
            <p className="text-[11px] sm:text-xs text-forest-600 dark:text-forest-400 mt-0.5">
              Educational curriculum management and difficulty assessment platform
            </p>
          </div>

          {/* Success / Error Alerts */}
          {success && (
            <div className="mb-2 p-2 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-800 dark:text-emerald-300 text-[11px] flex items-center space-x-2">
              <CheckCircle2 className="w-3.5 h-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
              <span>{success}</span>
            </div>
          )}

          {error && (
            <div className="mb-2 p-2 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-800 dark:text-rose-300 text-[11px] flex items-center space-x-2">
              <AlertCircle className="w-3.5 h-3.5 shrink-0 text-rose-600 dark:text-rose-400" />
              <span className="leading-tight">{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-2">
            {/* Row 1: Full Name & Username */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <div>
                <label className="block text-[10px] font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200 mb-0.5">
                  Full Name
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-2.5 flex items-center pointer-events-none text-forest-400">
                    <User className="w-3.5 h-3.5" />
                  </div>
                  <input
                    type="text"
                    name="full_name"
                    value={formData.full_name}
                    onChange={handleChange}
                    placeholder="Full name"
                    required
                    className={`w-full pl-8 pr-2.5 py-1.5 rounded-xl border text-xs transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                      isDark
                        ? 'bg-forest-900/60 border-forest-800 text-forest-100 placeholder-forest-500'
                        : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400'
                    }`}
                  />
                </div>
              </div>

              <div>
                <label className="block text-[10px] font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200 mb-0.5">
                  Username
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-2.5 flex items-center pointer-events-none text-forest-400">
                    <User className="w-3.5 h-3.5" />
                  </div>
                  <input
                    type="text"
                    name="username"
                    value={formData.username}
                    onChange={handleChange}
                    placeholder="Username"
                    required
                    className={`w-full pl-8 pr-2.5 py-1.5 rounded-xl border text-xs transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                      isDark
                        ? 'bg-forest-900/60 border-forest-800 text-forest-100 placeholder-forest-500'
                        : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400'
                    }`}
                  />
                </div>
              </div>
            </div>

            {/* Row 2: Institutional Email & Role */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <div>
                <label className="block text-[10px] font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200 mb-0.5">
                  Institutional Email
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-2.5 flex items-center pointer-events-none text-forest-400">
                    <Mail className="w-3.5 h-3.5" />
                  </div>
                  <input
                    type="email"
                    name="email"
                    value={formData.email}
                    onChange={handleChange}
                    placeholder="email@institution.edu"
                    required
                    className={`w-full pl-8 pr-2.5 py-1.5 rounded-xl border text-xs transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                      isDark
                        ? 'bg-forest-900/60 border-forest-800 text-forest-100 placeholder-forest-500'
                        : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400'
                    }`}
                  />
                </div>
              </div>

              <div>
                <label className="block text-[10px] font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200 mb-0.5">
                  Academic Role
                </label>
                <div className="grid grid-cols-2 gap-1">
                  <button
                    type="button"
                    onClick={() => setFormData({ ...formData, role: 'student' })}
                    className={`flex items-center justify-center space-x-1 py-1 px-2 rounded-xl border text-xs font-semibold cursor-pointer transition-all ${
                      formData.role === 'student'
                        ? 'bg-emerald-600 text-white border-emerald-600 shadow-xs'
                        : 'border-forest-200 dark:border-forest-800 text-forest-700 dark:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900'
                    }`}
                  >
                    <GraduationCap className="w-3 h-3" />
                    <span>Student</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => setFormData({ ...formData, role: 'instructor' })}
                    className={`flex items-center justify-center space-x-1 py-1 px-2 rounded-xl border text-xs font-semibold cursor-pointer transition-all ${
                      formData.role === 'instructor'
                        ? 'bg-gold-500 text-forest-950 border-gold-500 shadow-xs font-bold'
                        : 'border-forest-200 dark:border-forest-800 text-forest-700 dark:text-forest-300 hover:bg-forest-50 dark:hover:bg-forest-900'
                    }`}
                  >
                    <BookOpen className="w-3 h-3" />
                    <span>Instructor</span>
                  </button>
                </div>
              </div>
            </div>

            {/* Row 3: Password & Confirm Password */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <div>
                <label className="block text-[10px] font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200 mb-0.5">
                  Password
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-2.5 flex items-center pointer-events-none text-forest-400">
                    <Lock className="w-3.5 h-3.5" />
                  </div>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    name="password"
                    value={formData.password}
                    onChange={handleChange}
                    placeholder="Min. 6 chars"
                    required
                    className={`w-full pl-8 pr-7 py-1.5 rounded-xl border text-xs transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                      isDark
                        ? 'bg-forest-900/60 border-forest-800 text-forest-100 placeholder-forest-500'
                        : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400'
                    }`}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute inset-y-0 right-0 pr-2 flex items-center text-forest-400 hover:text-forest-600 dark:hover:text-forest-200"
                  >
                    {showPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                  </button>
                </div>
              </div>

              <div>
                <label className="block text-[10px] font-bold uppercase tracking-wider text-forest-800 dark:text-forest-200 mb-0.5">
                  Confirm Password
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-2.5 flex items-center pointer-events-none text-forest-400">
                    <Lock className="w-3.5 h-3.5" />
                  </div>
                  <input
                    type={showConfirmPassword ? 'text' : 'password'}
                    name="confirm_password"
                    value={formData.confirm_password}
                    onChange={handleChange}
                    placeholder="Re-enter password"
                    required
                    className={`w-full pl-8 pr-7 py-1.5 rounded-xl border text-xs transition-all focus:outline-none focus:ring-2 focus:ring-gold-500/40 ${
                      isDark
                        ? 'bg-forest-900/60 border-forest-800 text-forest-100 placeholder-forest-500'
                        : 'bg-forest-50/50 border-forest-200 text-forest-900 placeholder-forest-400'
                    }`}
                  />
                  <button
                    type="button"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    className="absolute inset-y-0 right-0 pr-2 flex items-center text-forest-400 hover:text-forest-600 dark:hover:text-forest-200"
                  >
                    {showConfirmPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                  </button>
                </div>
              </div>
            </div>

            {/* Password Strength & Match Bar */}
            {formData.password && (
              <div className="flex items-center justify-between text-[10px] pt-0.5">
                <div className="flex items-center space-x-1.5">
                  <div className="flex space-x-1">
                    {[1, 2, 3, 4].map((level) => (
                      <div
                        key={level}
                        className={`h-1 w-6 rounded-full ${
                          level <= strength.score ? strength.color : 'bg-forest-200 dark:bg-forest-800'
                        }`}
                      />
                    ))}
                  </div>
                  <span className="font-semibold text-forest-600 dark:text-forest-400">
                    {strength.label}
                  </span>
                </div>

                {formData.confirm_password && (
                  <span className={`flex items-center space-x-1 font-semibold ${
                    passwordsMatch ? 'text-emerald-600 dark:text-emerald-400' : 'text-rose-600 dark:text-rose-400'
                  }`}>
                    {passwordsMatch ? <Check className="w-3 h-3" /> : <AlertCircle className="w-3 h-3" />}
                    <span>{passwordsMatch ? 'Passwords match' : 'No match'}</span>
                  </span>
                )}
              </div>
            )}

            {/* Terms and Privacy Checkbox */}
            <div className="pt-0.5">
              <label className="flex items-start space-x-2 text-[11px] text-forest-600 dark:text-forest-400 cursor-pointer">
                <input
                  type="checkbox"
                  checked={termsAccepted}
                  onChange={(e) => setTermsAccepted(e.target.checked)}
                  className="mt-0.5 rounded border-forest-300 dark:border-forest-700 text-emerald-600 focus:ring-gold-500/40 w-3.5 h-3.5 shrink-0"
                />
                <span className="leading-tight">
                  I agree to the institutional{' '}
                  <span className="font-semibold text-forest-800 dark:text-forest-200">Terms of Service</span> and{' '}
                  <span className="font-semibold text-forest-800 dark:text-forest-200">Privacy Policy</span>.
                </span>
              </label>
            </div>

            {/* Primary Action Button */}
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
                  Creating Account...
                </span>
              ) : (
                <>
                  <span>Create Account</span>
                  <ArrowRight className="w-3.5 h-3.5 ml-1.5" />
                </>
              )}
            </button>
          </form>

          {/* Divider */}
          <div className="relative flex items-center justify-center my-2">
            <div className="grow border-t border-forest-200 dark:border-forest-800"></div>
            <span className="shrink-0 px-2 text-[10px] uppercase font-bold tracking-wider text-forest-400 dark:text-forest-500">
              or
            </span>
            <div className="grow border-t border-forest-200 dark:border-forest-800"></div>
          </div>

          {/* Google Sign-Up Button */}
          <div>
            <GoogleSignInButton
              text="Sign up with Google"
              onSuccess={handleGoogleSuccess}
              onError={handleGoogleError}
              disabled={loading || googleLoading}
              role={formData.role}
            />
          </div>

          {/* Sign In Link */}
          <div className="mt-2 text-center text-[11px] text-forest-600 dark:text-forest-400">
            Already have an account?{' '}
            <Link to="/login" className="font-bold text-gold-600 dark:text-gold-400 hover:underline">
              Sign in
            </Link>
          </div>
        </div>
      </main>

      
    </div>
  );
};

export default Register;
