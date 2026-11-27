import React, { useState, useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import axiosClient from '../../api/axiosClient';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import Modal from '../../components/Modal';
import SessionManagement from '../../components/SessionManagement';
import { CardSkeleton } from '../../components/LoadingSkeleton';
import {
  User,
  Mail,
  GraduationCap,
  BookOpen,
  Calendar,
  Lock,
  CheckCircle2,
  AlertCircle,
  Sparkles,
  ClipboardList,
  Flame,
  Award,
  ShieldCheck,
  UserCheck,
  Building,
  School,
  Camera,
  Trash2,
  Edit3,
  Phone,
  ArrowRight,
  TrendingUp,
  Brain,
  Layers,
  HelpCircle,
  AlertTriangle
} from 'lucide-react';

const StudentProfile = () => {
  const { user, updateUser } = useAuth();
  const toast = useToast();
  const fileInputRef = useRef(null);

  const [profileData, setProfileData] = useState(null);
  const [loading, setLoading] = useState(true);

  // Profile Edit Modal State
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [editFormData, setEditFormData] = useState({
    full_name: '',
    institution: '',
    department: '',
    program: '',
    academic_year: '',
    phone: '',
    bio: ''
  });
  const [savingProfile, setSavingProfile] = useState(false);

  // Avatar Upload State
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [removingAvatar, setRemovingAvatar] = useState(false);
  const [avatarPreview, setAvatarPreview] = useState(null);
  const [selectedAvatarFile, setSelectedAvatarFile] = useState(null);

  // Change Password State
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [updatingPassword, setUpdatingPassword] = useState(false);

  useEffect(() => {
    fetchProfile();
  }, []);

  const fetchProfile = async () => {
    setLoading(true);
    try {
      const res = await axiosClient.get('/users/profile');
      setProfileData(res.data);
      const u = res.data.user || {};
      setEditFormData({
        full_name: u.full_name || '',
        institution: u.institution || '',
        department: u.department || '',
        program: u.program || '',
        academic_year: u.academic_year || '',
        phone: u.phone || '',
        bio: u.bio || ''
      });
      if (updateUser) {
        updateUser(u);
      }
    } catch (err) {
      console.error('Failed to load profile:', err);
      toast.error('Failed to load profile details.');
    } finally {
      setLoading(false);
    }
  };

  // Avatar Handlers
  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate type
    const validTypes = ['image/png', 'image/jpeg', 'image/jpg', 'image/webp'];
    if (!validTypes.includes(file.type)) {
      toast.error('Please upload a PNG, JPG, or WEBP image.');
      return;
    }

    // Validate size (max 5MB)
    if (file.size > 5 * 1024 * 1024) {
      toast.error('Image size must be less than 5 MB.');
      return;
    }

    setSelectedAvatarFile(file);
    const reader = new FileReader();
    reader.onloadend = () => {
      setAvatarPreview(reader.result);
    };
    reader.readAsDataURL(file);
  };

  const handleUploadAvatar = async () => {
    if (!selectedAvatarFile) return;
    setUploadingAvatar(true);
    const formData = new FormData();
    formData.append('avatar', selectedAvatarFile);

    try {
      const res = await axiosClient.post('/users/profile/avatar', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success(res.data.message || 'Profile photo updated!');
      setSelectedAvatarFile(null);
      setAvatarPreview(null);
      if (res.data.user) {
        setProfileData((prev) => ({ ...prev, user: res.data.user }));
        if (updateUser) updateUser(res.data.user);
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to upload photo.');
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleCancelAvatarPreview = () => {
    setSelectedAvatarFile(null);
    setAvatarPreview(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleRemoveAvatar = async () => {
    setRemovingAvatar(true);
    try {
      const res = await axiosClient.delete('/users/profile/avatar');
      toast.success(res.data.message || 'Profile photo removed.');
      if (res.data.user) {
        setProfileData((prev) => ({ ...prev, user: res.data.user }));
        if (updateUser) updateUser(res.data.user);
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to remove photo.');
    } finally {
      setRemovingAvatar(false);
    }
  };

  // Profile Edit Form Handlers
  const handleOpenEditModal = () => {
    const u = profileData?.user || user || {};
    setEditFormData({
      full_name: u.full_name || '',
      institution: u.institution || '',
      department: u.department || '',
      program: u.program || '',
      academic_year: u.academic_year || '',
      phone: u.phone || '',
      bio: u.bio || ''
    });
    setIsEditModalOpen(true);
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    if (!editFormData.full_name.trim()) {
      toast.error('Legal full name cannot be blank.');
      return;
    }

    setSavingProfile(true);
    try {
      const res = await axiosClient.put('/users/profile', editFormData);
      toast.success(res.data.message || 'Academic profile updated successfully!');
      setIsEditModalOpen(false);
      if (res.data.user) {
        setProfileData((prev) => ({ ...prev, user: res.data.user }));
        if (updateUser) updateUser(res.data.user);
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to update academic profile.');
    } finally {
      setSavingProfile(false);
    }
  };

  // Password Change Handler
  const handleChangePassword = async (e) => {
    e.preventDefault();
    if (!currentPassword || !newPassword || !confirmPassword) {
      toast.error('Please complete all password fields.');
      return;
    }
    if (newPassword.length < 8) {
      toast.error('New password must be at least 8 characters long.');
      return;
    }
    if (newPassword !== confirmPassword) {
      toast.error('New password and confirm password do not match.');
      return;
    }

    setUpdatingPassword(true);
    try {
      const res = await axiosClient.put('/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword
      });
      toast.success(res.data.message || 'Password changed successfully!');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to update password.');
    } finally {
      setUpdatingPassword(false);
    }
  };

  if (loading) {
    return (
      <div className="p-6 space-y-6 max-w-6xl mx-auto">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <CardSkeleton /><CardSkeleton /><CardSkeleton /><CardSkeleton />
        </div>
      </div>
    );
  }

  const userData = profileData?.user || user;
  const enrolledSubjects = profileData?.enrolled_subjects || [];
  const assignedInstructors = profileData?.assigned_instructors || [];
  const academicSummary = profileData?.academic_summary || {};
  const learningInsights = profileData?.learning_insights || {};
  const latestPred = learningInsights?.latest_prediction;
  const weakTopics = learningInsights?.weak_topics || [];
  const topRecs = learningInsights?.top_recommendations || [];

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-8 max-w-6xl mx-auto">
      {/* 1. Profile Header */}
      <div className="bg-gradient-to-r from-forest-950 via-forest-900 to-forest-800 rounded-3xl p-6 sm:p-8 text-white shadow-card-morning dark:shadow-card-night border border-gold-500/30 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
        <div className="flex flex-col sm:flex-row items-start sm:items-center space-y-4 sm:space-y-0 sm:space-x-6">
          {/* Profile Photo Avatar */}
          <div className="relative group shrink-0">
            <div className="w-20 h-20 sm:w-24 sm:h-24 rounded-2xl bg-gradient-to-br from-emerald-600 to-forest-800 flex items-center justify-center font-serif font-bold text-3xl text-white border-2 border-gold-400/50 shadow-md overflow-hidden">
              {avatarPreview ? (
                <img src={avatarPreview} alt="Preview" className="w-full h-full object-cover" />
              ) : userData?.avatar_url ? (
                <img src={userData.avatar_url} alt={userData.full_name} className="w-full h-full object-cover" />
              ) : (
                <span>{userData?.full_name ? userData.full_name.charAt(0).toUpperCase() : 'S'}</span>
              )}
            </div>

            {/* Photo Action Overlay */}
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileChange}
              accept="image/png,image/jpeg,image/jpg,image/webp"
              className="hidden"
            />

            {!avatarPreview && (
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="absolute -bottom-2 -right-2 p-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl shadow-md border border-gold-400/40 transition-transform group-hover:scale-105 cursor-pointer"
                title="Upload Profile Photo"
              >
                <Camera className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          <div>
            <div className="flex items-center space-x-2 flex-wrap gap-y-1">
              <span className="text-xs font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-400/30 flex items-center space-x-1">
                <GraduationCap className="w-3.5 h-3.5" />
                <span>Student Scholar</span>
              </span>
              <span className="text-xs font-mono font-semibold px-2 py-0.5 rounded-full bg-white/10 text-gold-300 border border-white/15">
                Student ID #{userData?.id}
              </span>
              <span className="text-xs text-forest-300 font-mono">@{userData?.username}</span>
            </div>

            <h1 className="text-2xl sm:text-3xl font-bold font-serif tracking-tight text-white mt-1.5">
              {userData?.full_name}
            </h1>

            <div className="flex items-center space-x-3 text-forest-200 text-xs sm:text-sm mt-1 flex-wrap gap-y-1">
              <span className="flex items-center space-x-1.5">
                <Building className="w-3.5 h-3.5 text-gold-400" />
                <span>{userData?.department || 'Computer Science & Engineering'}</span>
              </span>
              <span className="text-forest-400">&bull;</span>
              <span className="flex items-center space-x-1.5">
                <School className="w-3.5 h-3.5 text-emerald-400" />
                <span>{userData?.program || 'B.Tech Computer Science'}</span>
              </span>
            </div>
          </div>
        </div>

        {/* Header Right Actions */}
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 self-stretch md:self-auto shrink-0">
          {avatarPreview ? (
            <div className="flex items-center space-x-2">
              <button
                type="button"
                onClick={handleUploadAvatar}
                disabled={uploadingAvatar}
                className="px-3.5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl text-xs font-bold shadow-xs transition-colors disabled:opacity-50 cursor-pointer"
              >
                {uploadingAvatar ? 'Saving Photo...' : 'Confirm Photo'}
              </button>
              <button
                type="button"
                onClick={handleCancelAvatarPreview}
                className="px-3.5 py-2 bg-white/10 hover:bg-white/20 text-white rounded-xl text-xs font-semibold transition-colors cursor-pointer"
              >
                Cancel
              </button>
            </div>
          ) : (
            <>
              {userData?.avatar_url && (
                <button
                  type="button"
                  onClick={handleRemoveAvatar}
                  disabled={removingAvatar}
                  className="px-3 py-2 bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 border border-rose-400/30 rounded-xl text-xs font-semibold flex items-center justify-center space-x-1.5 transition-colors cursor-pointer"
                  title="Remove Profile Photo"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>{removingAvatar ? 'Removing...' : 'Remove Photo'}</span>
                </button>
              )}
              <button
                type="button"
                onClick={handleOpenEditModal}
                className="px-4 py-2 bg-gold-500 hover:bg-gold-400 text-forest-950 rounded-xl text-xs font-bold shadow-xs flex items-center justify-center space-x-1.5 transition-colors cursor-pointer"
              >
                <Edit3 className="w-3.5 h-3.5" />
                <span>Edit Profile</span>
              </button>
            </>
          )}
        </div>
      </div>

      {/* 2. Learning Statistics (Live MongoDB Atlas Data) */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">
        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-4 shadow-xs">
          <span className="text-[10px] font-semibold text-forest-500 uppercase tracking-wider block">Enrolled Subjects</span>
          <span className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-1 block">
            {academicSummary.total_enrolled_subjects ?? enrolledSubjects.length}
          </span>
          <span className="text-[11px] text-forest-500 mt-0.5 block">Active syllabus courses</span>
        </div>

        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-4 shadow-xs">
          <span className="text-[10px] font-semibold text-forest-500 uppercase tracking-wider block">Formal Coursework</span>
          <span className="text-2xl font-bold font-serif text-emerald-600 dark:text-emerald-400 mt-1 block">
            {academicSummary.formal_assessments_count ?? 0}
          </span>
          <span className="text-[11px] text-forest-500 mt-0.5 block">Evaluated by faculty</span>
        </div>

        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-4 shadow-xs">
          <span className="text-[10px] font-semibold text-forest-500 uppercase tracking-wider block">Practice Quizzes</span>
          <span className="text-2xl font-bold font-serif text-gold-600 dark:text-gold-400 mt-1 block">
            {academicSummary.practice_quizzes_count ?? 0}
          </span>
          <span className="text-[11px] text-forest-500 mt-0.5 block">Formative sessions</span>
        </div>

        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-4 shadow-xs">
          <span className="text-[10px] font-semibold text-forest-500 uppercase tracking-wider block">Formal Average</span>
          <span className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-1 block">
            {academicSummary.formal_average_score ?? 0}%
          </span>
          <span className="text-[11px] text-forest-500 mt-0.5 block">Official course marks</span>
        </div>

        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-4 shadow-xs">
          <span className="text-[10px] font-semibold text-forest-500 uppercase tracking-wider block">AI Practice Avg</span>
          <span className="text-2xl font-bold font-serif text-gold-600 dark:text-gold-400 mt-1 block">
            {academicSummary.practice_average_score ?? 0}%
          </span>
          <span className="text-[11px] text-forest-500 mt-0.5 block">Self-directed score</span>
        </div>

        <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-4 shadow-xs">
          <span className="text-[10px] font-semibold text-forest-500 uppercase tracking-wider block">Remedial Tasks</span>
          <span className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-100 mt-1 block">
            {academicSummary.recommendations_completed ?? 0}/{academicSummary.total_recommendations ?? 0}
          </span>
          <span className="text-[11px] text-forest-500 mt-0.5 block">Guidance completed</span>
        </div>
      </div>

      {/* Main Grid: Academic Information & AI Insights */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Academic Information (2 cols) */}
        <div className="lg:col-span-2 space-y-8">
          {/* Academic Profile Details Card */}
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs">
            <div className="flex items-center justify-between mb-5 border-b border-forest-100 dark:border-forest-800/80 pb-4">
              <div className="flex items-center space-x-2.5">
                <School className="w-5 h-5 text-emerald-700 dark:text-emerald-400" />
                <div>
                  <h2 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">
                    Academic Identity & Enrollment
                  </h2>
                  <p className="text-xs text-forest-500 dark:text-forest-400">
                    Official academic standing, institution, and curriculum specifications.
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={handleOpenEditModal}
                className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline flex items-center space-x-1"
              >
                <Edit3 className="w-3.5 h-3.5" />
                <span>Edit Details</span>
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div className="p-3.5 rounded-xl bg-forest-50/50 dark:bg-forest-900/30 border border-forest-200/70 dark:border-forest-800">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500 block">
                  Institution / College
                </span>
                <p className="text-sm font-semibold text-forest-950 dark:text-forest-100 mt-1">
                  {userData?.institution || 'University Institute of Technology'}
                </p>
              </div>

              <div className="p-3.5 rounded-xl bg-forest-50/50 dark:bg-forest-900/30 border border-forest-200/70 dark:border-forest-800">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500 block">
                  Department / School
                </span>
                <p className="text-sm font-semibold text-forest-950 dark:text-forest-100 mt-1">
                  {userData?.department || 'Computer Science & Engineering'}
                </p>
              </div>

              <div className="p-3.5 rounded-xl bg-forest-50/50 dark:bg-forest-900/30 border border-forest-200/70 dark:border-forest-800">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500 block">
                  Course / Program
                </span>
                <p className="text-sm font-semibold text-forest-950 dark:text-forest-100 mt-1">
                  {userData?.program || 'B.Tech Computer Science and Engineering'}
                </p>
              </div>

              <div className="p-3.5 rounded-xl bg-forest-50/50 dark:bg-forest-900/30 border border-forest-200/70 dark:border-forest-800">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500 block">
                  Academic Year & Standing
                </span>
                <p className="text-sm font-semibold text-forest-950 dark:text-forest-100 mt-1">
                  {userData?.academic_year || 'Year 3 (Junior)'}
                </p>
              </div>

              <div className="p-3.5 rounded-xl bg-forest-50/50 dark:bg-forest-900/30 border border-forest-200/70 dark:border-forest-800">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500 block">
                  Student Registration ID (Protected)
                </span>
                <p className="text-sm font-mono font-semibold text-forest-950 dark:text-forest-100 mt-1 flex items-center justify-between">
                  <span>ID #{userData?.id}</span>
                  <Lock className="w-3.5 h-3.5 text-forest-400" title="System Protected Identifier" />
                </p>
              </div>

              <div className="p-3.5 rounded-xl bg-forest-50/50 dark:bg-forest-900/30 border border-forest-200/70 dark:border-forest-800">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500 block">
                  Contact Email (Auth Verified)
                </span>
                <p className="text-sm font-semibold text-forest-950 dark:text-forest-100 mt-1 truncate flex items-center justify-between">
                  <span className="truncate">{userData?.email}</span>
                  <ShieldCheck className="w-3.5 h-3.5 text-emerald-600 shrink-0 ml-1" title="Auth Managed" />
                </p>
              </div>
            </div>

            {userData?.bio && (
              <div className="mt-4 p-3.5 rounded-xl bg-forest-50/40 dark:bg-forest-900/20 border border-forest-200/60 dark:border-forest-800 text-xs">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500 block mb-1">
                  Academic Goals & Bio
                </span>
                <p className="text-forest-800 dark:text-forest-200">{userData.bio}</p>
              </div>
            )}
          </div>

          {/* AI Learning Insights Card */}
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs space-y-5">
            <div className="flex items-center justify-between border-b border-forest-100 dark:border-forest-800/80 pb-4">
              <div className="flex items-center space-x-2.5">
                <div className="w-8 h-8 rounded-xl bg-gold-400/20 text-gold-600 dark:text-gold-400 flex items-center justify-center border border-gold-400/30">
                  <Sparkles className="w-4 h-4" />
                </div>
                <div>
                  <h2 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">
                    AI Learning Insights & Predictive Diagnostics
                  </h2>
                  <p className="text-xs text-forest-500 dark:text-forest-400">
                    Personalized evaluation based on assessment submissions and interactive practice performance.
                  </p>
                </div>
              </div>
              <Link
                to="/student/analysis"
                className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline flex items-center space-x-1 shrink-0"
              >
                <span>Full Analysis</span>
                <ArrowRight className="w-3.5 h-3.5 ml-0.5" />
              </Link>
            </div>

            {/* Latest Prediction Card */}
            {latestPred ? (
              <div className="p-4 rounded-xl border border-forest-200 dark:border-forest-800 bg-ivory-50/60 dark:bg-forest-900/40 space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500">
                      Latest Evaluated Topic
                    </span>
                    <h4 className="text-sm font-bold text-forest-950 dark:text-forest-100">
                      {latestPred.topic_name}
                    </h4>
                    <p className="text-[11px] text-forest-500">{latestPred.subject_name}</p>
                  </div>
                  <span className={`px-2.5 py-1 rounded-full text-xs font-bold border ${
                    latestPred.predicted_difficulty === 'High'
                      ? 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300 border-rose-200'
                      : latestPred.predicted_difficulty === 'Moderate'
                      ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300 border-amber-200'
                      : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-200'
                  }`}>
                    {latestPred.predicted_difficulty} Difficulty Level
                  </span>
                </div>

                <div className="grid grid-cols-3 gap-2 pt-2 border-t border-forest-100 dark:border-forest-800 text-center">
                  <div className="p-2 rounded-lg bg-emerald-50 dark:bg-forest-950/60 text-xs">
                    <span className="text-[10px] text-forest-500 block">Low</span>
                    <span className="font-bold text-emerald-700 dark:text-emerald-400">{latestPred.probability_low}%</span>
                  </div>
                  <div className="p-2 rounded-lg bg-amber-50 dark:bg-forest-950/60 text-xs">
                    <span className="text-[10px] text-forest-500 block">Moderate</span>
                    <span className="font-bold text-amber-700 dark:text-amber-400">{latestPred.probability_moderate}%</span>
                  </div>
                  <div className="p-2 rounded-lg bg-rose-50 dark:bg-forest-950/60 text-xs">
                    <span className="text-[10px] text-forest-500 block">High</span>
                    <span className="font-bold text-rose-700 dark:text-rose-400">{latestPred.probability_high}%</span>
                  </div>
                </div>
                <div className="text-[11px] text-forest-400 flex items-center justify-between">
                  <span>Severity Index: {latestPred.difficulty_score}%</span>
                  <span>Assessment: {latestPred.predicted_difficulty} Risk</span>
                </div>
              </div>
            ) : (
              <div className="p-6 text-center bg-forest-50/40 dark:bg-forest-900/20 rounded-xl border border-dashed border-forest-200 dark:border-forest-800">
                <Brain className="w-8 h-8 text-forest-400 mx-auto mb-2" />
                <p className="text-xs font-semibold text-forest-800 dark:text-forest-200">
                  No difficulty predictions logged yet
                </p>
                <p className="text-[11px] text-forest-500 mt-1 max-w-sm mx-auto">
                  Take an assigned quiz or practice self-testing to calculate your personalized learning trajectory.
                </p>
              </div>
            )}

            {/* Weak Topics or Clean Mastery State */}
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-2.5">
                Focus Areas & Topics Requiring Improvement
              </h4>
              {weakTopics.length === 0 ? (
                <div className="p-3.5 rounded-xl bg-emerald-50/60 dark:bg-emerald-950/30 border border-emerald-200/80 dark:border-emerald-900 text-xs flex items-center space-x-2.5">
                  <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  <div>
                    <span className="font-bold text-emerald-900 dark:text-emerald-200">Optimal Academic Trajectory</span>
                    <p className="text-[11px] text-emerald-700 dark:text-emerald-400 mt-0.5">
                      No significant learning difficulties detected. All assessed topics meet or exceed mastery benchmarks!
                    </p>
                  </div>
                </div>
              ) : (
                <div className="space-y-2">
                  {weakTopics.map((item, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-xl border border-rose-200 dark:border-rose-900/60 bg-rose-50/40 dark:bg-rose-950/20 flex items-center justify-between text-xs"
                    >
                      <div>
                        <span className="font-bold text-forest-950 dark:text-forest-100">{item.topic_name}</span>
                        <span className="block text-[10px] text-forest-500">{item.subject_name}</span>
                      </div>
                      <span className="text-[11px] text-rose-700 dark:text-rose-400 font-medium">
                        {item.reason}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Top Recommended Actions */}
            {topRecs.length > 0 && (
              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-2.5">
                  Prioritized Remedial Study Actions
                </h4>
                <div className="space-y-2">
                  {topRecs.map((rec) => (
                    <div
                      key={rec.id}
                      className="p-3 rounded-xl border border-forest-200/70 dark:border-forest-800 bg-forest-50/30 dark:bg-forest-900/30 flex items-center justify-between text-xs"
                    >
                      <div>
                        <span className="font-bold text-forest-900 dark:text-forest-100">{rec.suggested_action}</span>
                        <p className="text-[11px] text-forest-500">{rec.reason}</p>
                      </div>
                      <span className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded ${
                        rec.priority === 'high' ? 'bg-rose-100 text-rose-700' : 'bg-amber-100 text-amber-700'
                      }`}>
                        {rec.priority}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Account Security & Password Management Card */}
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs">
            <div className="flex items-center space-x-2.5 mb-5 border-b border-forest-100 dark:border-forest-800/80 pb-4">
              <Lock className="w-5 h-5 text-emerald-700 dark:text-emerald-400" />
              <div>
                <h2 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">
                  Account Credentials & Encryption Security
                </h2>
                <p className="text-xs text-forest-500 dark:text-forest-400">
                  Update your encrypted password hash stored securely in MongoDB Atlas.
                </p>
              </div>
            </div>

            <form onSubmit={handleChangePassword} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-forest-700 dark:text-forest-300 uppercase tracking-wider mb-1.5">
                  Current Password
                </label>
                <input
                  type="password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  className="w-full px-3.5 py-2.5 text-sm rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                  placeholder="Enter your existing active password"
                  required
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-forest-700 dark:text-forest-300 uppercase tracking-wider mb-1.5">
                    New Password
                  </label>
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className="w-full px-3.5 py-2.5 text-sm rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                    placeholder="Min. 8 characters"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-forest-700 dark:text-forest-300 uppercase tracking-wider mb-1.5">
                    Confirm New Password
                  </label>
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="w-full px-3.5 py-2.5 text-sm rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
                    placeholder="Confirm new password"
                    required
                  />
                </div>
              </div>

              <div className="pt-2 flex justify-end">
                <button
                  type="submit"
                  disabled={updatingPassword}
                  className="px-5 py-2.5 bg-forest-900 hover:bg-forest-800 text-white rounded-xl text-xs font-bold transition-all shadow-xs cursor-pointer disabled:opacity-50"
                >
                  {updatingPassword ? 'Encrypting & Updating...' : 'Update Password'}
                </button>
              </div>
            </form>
          </div>

          {/* Active Sessions & Device Security */}
          <SessionManagement />
        </div>

        {/* Right Column: Faculty Mentors & Enrolled Subjects (1 col) */}
        <div className="space-y-6">
          {/* Assigned Faculty Mentors */}
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs">
            <div className="flex items-center space-x-2 mb-4">
              <UserCheck className="w-5 h-5 text-emerald-600 dark:text-gold-400" />
              <h2 className="text-base font-bold text-forest-950 dark:text-forest-100 font-serif">
                Assigned Instructors
              </h2>
            </div>

            {assignedInstructors.length === 0 ? (
              <div className="p-4 rounded-xl bg-forest-50/50 dark:bg-forest-900/30 border border-forest-200 dark:border-forest-800 text-center">
                <p className="text-xs font-medium text-forest-600 dark:text-forest-400">
                  No direct faculty mentor linked yet.
                </p>
                <p className="text-[11px] text-forest-400 mt-1">
                  Administrators can assign course faculty in the Admin Portal.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {assignedInstructors.map((inst) => (
                  <div
                    key={inst.id}
                    className="p-3.5 rounded-xl border border-forest-200/80 dark:border-forest-800 bg-forest-50/40 dark:bg-forest-900/40 flex items-center space-x-3"
                  >
                    <div className="w-10 h-10 rounded-xl bg-forest-200 dark:bg-forest-800 flex items-center justify-center font-bold text-xs text-forest-800 dark:text-forest-200 shrink-0">
                      {inst.full_name?.charAt(0) || 'I'}
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-bold text-forest-950 dark:text-forest-100 truncate">
                        {inst.full_name}
                      </p>
                      <p className="text-[11px] text-forest-500 dark:text-forest-400 truncate">
                        {inst.email}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Enrolled Subjects Directory */}
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 p-6 shadow-xs">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center space-x-2">
                <BookOpen className="w-5 h-5 text-emerald-600 dark:text-gold-400" />
                <h2 className="text-base font-bold text-forest-950 dark:text-forest-100 font-serif">
                  Enrolled Subjects ({enrolledSubjects.length})
                </h2>
              </div>
              <Link to="/student/subjects" className="text-xs font-semibold text-emerald-700 dark:text-gold-400 hover:underline">
                View All
              </Link>
            </div>

            {enrolledSubjects.length === 0 ? (
              <p className="text-xs text-forest-500 italic">No enrolled subjects registered.</p>
            ) : (
              <div className="space-y-2.5 max-h-96 overflow-y-auto pr-1">
                {enrolledSubjects.map((sub) => (
                  <div
                    key={sub.id}
                    className="p-3 rounded-xl border border-forest-100 dark:border-forest-850 bg-ivory-50/40 dark:bg-forest-900/30 flex items-center justify-between"
                  >
                    <div>
                      <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-forest-100 dark:bg-forest-800 text-emerald-800 dark:text-gold-400">
                        {sub.code}
                      </span>
                      <p className="text-xs font-semibold text-forest-950 dark:text-forest-100 mt-1">
                        {sub.name}
                      </p>
                      <p className="text-[10px] text-forest-500">Instructor: {sub.instructor_name}</p>
                    </div>
                    <span className="text-[11px] text-forest-500 font-mono">
                      {sub.topic_count} topics
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Edit Academic Profile Modal */}
      <Modal
        isOpen={isEditModalOpen}
        onClose={() => setIsEditModalOpen(false)}
        title="Edit Academic Profile & Identity"
        maxWidth="max-w-xl"
      >
        <form onSubmit={handleSaveProfile} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Full Legal Name *
            </label>
            <input
              type="text"
              value={editFormData.full_name}
              onChange={(e) => setEditFormData({ ...editFormData, full_name: e.target.value })}
              className="w-full px-3.5 py-2.5 text-xs rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
              required
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Institution / College
              </label>
              <input
                type="text"
                value={editFormData.institution}
                onChange={(e) => setEditFormData({ ...editFormData, institution: e.target.value })}
                placeholder="e.g. National Institute of Technology"
                className="w-full px-3.5 py-2.5 text-xs rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Department
              </label>
              <input
                type="text"
                value={editFormData.department}
                onChange={(e) => setEditFormData({ ...editFormData, department: e.target.value })}
                placeholder="e.g. Computer Science & AI"
                className="w-full px-3.5 py-2.5 text-xs rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Course / Program
              </label>
              <input
                type="text"
                value={editFormData.program}
                onChange={(e) => setEditFormData({ ...editFormData, program: e.target.value })}
                placeholder="e.g. B.Tech Computer Science"
                className="w-full px-3.5 py-2.5 text-xs rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Academic Year / Term
              </label>
              <input
                type="text"
                value={editFormData.academic_year}
                onChange={(e) => setEditFormData({ ...editFormData, academic_year: e.target.value })}
                placeholder="e.g. Year 3 (Junior)"
                className="w-full px-3.5 py-2.5 text-xs rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Contact Phone (Optional)
            </label>
            <input
              type="text"
              value={editFormData.phone}
              onChange={(e) => setEditFormData({ ...editFormData, phone: e.target.value })}
              placeholder="e.g. +1 (555) 019-2834"
              className="w-full px-3.5 py-2.5 text-xs rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Academic Goals & Bio
            </label>
            <textarea
              rows={3}
              value={editFormData.bio}
              onChange={(e) => setEditFormData({ ...editFormData, bio: e.target.value })}
              placeholder="Brief summary of your learning objectives and research interests..."
              className="w-full px-3.5 py-2.5 text-xs rounded-xl border border-forest-200 dark:border-forest-800 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-3 border-t border-forest-100 dark:border-forest-800">
            <button
              type="button"
              onClick={() => setIsEditModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-700 hover:bg-forest-100 dark:text-forest-300 dark:hover:bg-forest-900 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={savingProfile}
              className="px-5 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-bold shadow-xs transition-all disabled:opacity-50 cursor-pointer"
            >
              {savingProfile ? 'Saving...' : 'Save Profile Changes'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default StudentProfile;
