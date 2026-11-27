import React, { useState, useEffect, useRef } from 'react';
import axiosClient from '../../api/axiosClient';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import Modal from '../../components/Modal';
import SessionManagement from '../../components/SessionManagement';
import {
  GraduationCap,
  Mail,
  Shield,
  User as UserIcon,
  Phone,
  Building,
  Award,
  Layers,
  Users,
  Camera,
  Trash2,
  Edit3,
  Lock,
  CheckCircle,
  Briefcase,
  BookOpen,
  Calendar,
  Sparkles,
  ExternalLink
} from 'lucide-react';
import { Link } from 'react-router-dom';

const InstructorProfile = () => {
  const { user: authUser, updateUser } = useAuth();
  const toast = useToast();

  const [loading, setLoading] = useState(true);
  const [profileData, setProfileData] = useState(null);

  // Avatar upload / preview
  const fileInputRef = useRef(null);
  const [avatarPreview, setAvatarPreview] = useState(null);
  const [selectedAvatarFile, setSelectedAvatarFile] = useState(null);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);

  // Edit profile modal state
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [editForm, setEditForm] = useState({
    full_name: '',
    institution: '',
    department: '',
    designation: '',
    specialization: '',
    qualifications: '',
    experience_years: '',
    phone: '',
    bio: ''
  });
  const [savingProfile, setSavingProfile] = useState(false);

  // Password change state
  const [passwordForm, setPasswordForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: ''
  });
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
      setEditForm({
        full_name: u.full_name || '',
        institution: u.institution || '',
        department: u.department || '',
        designation: u.designation || '',
        specialization: u.specialization || '',
        qualifications: u.qualifications || '',
        experience_years: u.experience_years || '',
        phone: u.phone || '',
        bio: u.bio || ''
      });
      if (updateUser) {
        updateUser(u);
      }
    } catch (err) {
      console.error('Failed to load instructor profile:', err);
      toast.error('Failed to load instructor profile details.');
    } finally {
      setLoading(false);
    }
  };

  const handleAvatarFileSelect = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const allowed = ['image/png', 'image/jpeg', 'image/jpg', 'image/webp'];
    if (!allowed.includes(file.type)) {
      toast.error('Only PNG, JPG, JPEG, and WEBP image files are supported.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      toast.error('Image size must be less than 5 MB.');
      return;
    }

    setSelectedAvatarFile(file);
    const reader = new FileReader();
    reader.onload = () => {
      setAvatarPreview(reader.result);
    };
    reader.readAsDataURL(file);
  };

  const handleSaveAvatar = async () => {
    if (!selectedAvatarFile) return;
    setUploadingAvatar(true);
    const formData = new FormData();
    formData.append('avatar', selectedAvatarFile);

    try {
      const res = await axiosClient.post('/users/profile/avatar', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success('Profile picture updated successfully!');
      setSelectedAvatarFile(null);
      setAvatarPreview(null);
      if (res.data.user) {
        setProfileData((prev) => ({ ...prev, user: res.data.user }));
        if (updateUser) updateUser(res.data.user);
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to upload profile picture.');
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleCancelAvatarPreview = () => {
    setSelectedAvatarFile(null);
    setAvatarPreview(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleRemoveAvatar = async () => {
    if (!window.confirm('Are you sure you want to remove your profile photo and reset to default initials?')) {
      return;
    }
    try {
      const res = await axiosClient.delete('/users/profile/avatar');
      toast.success('Profile photo removed.');
      setSelectedAvatarFile(null);
      setAvatarPreview(null);
      if (res.data.user) {
        setProfileData((prev) => ({ ...prev, user: res.data.user }));
        if (updateUser) updateUser(res.data.user);
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to remove profile photo.');
    }
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      const res = await axiosClient.put('/users/profile', editForm);
      toast.success('Academic profile details updated successfully!');
      setIsEditModalOpen(false);
      if (res.data.user) {
        setProfileData((prev) => ({ ...prev, user: res.data.user }));
        if (updateUser) updateUser(res.data.user);
      }
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to save profile changes.');
    } finally {
      setSavingProfile(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      toast.error('New password and confirmation do not match.');
      return;
    }
    if (passwordForm.new_password.length < 6) {
      toast.error('New password must contain at least 6 characters.');
      return;
    }

    setUpdatingPassword(true);
    try {
      await axiosClient.put('/auth/change-password', {
        current_password: passwordForm.current_password,
        new_password: passwordForm.new_password
      });
      toast.success('Password updated successfully!');
      setPasswordForm({
        current_password: '',
        new_password: '',
        confirm_password: ''
      });
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to update password.');
    } finally {
      setUpdatingPassword(false);
    }
  };

  if (loading || !profileData) {
    return (
      <div className="p-6 sm:p-8 max-w-7xl mx-auto">
        <div className="animate-pulse space-y-6">
          <div className="h-44 bg-forest-200/50 dark:bg-forest-900/40 rounded-3xl" />
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-24 bg-forest-100/50 dark:bg-forest-900/30 rounded-2xl" />
            ))}
          </div>
          <div className="h-96 bg-forest-100/50 dark:bg-forest-900/30 rounded-2xl" />
        </div>
      </div>
    );
  }

  const { user, instructor_stats, taught_subjects, assigned_students } = profileData;
  const stats = instructor_stats || {};

  // Initials generator
  const getInitials = (name) => {
    if (!name) return 'IN';
    const parts = name.trim().split(' ');
    if (parts.length >= 2) {
      return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
    }
    return name.slice(0, 2).toUpperCase();
  };

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto space-y-6 sm:space-y-8">
      {/* 1. Emerald & Subtle-Gold Profile Header */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-forest-950 via-forest-900 to-emerald-950 text-white border border-forest-800 shadow-lg">
        {/* Subtle decorative glow */}
        <div className="absolute top-0 right-0 w-96 h-96 bg-gold-500/10 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 left-1/3 w-64 h-64 bg-emerald-500/10 rounded-full blur-2xl pointer-events-none" />

        <div className="relative p-6 sm:p-8 lg:p-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex flex-col sm:flex-row items-center sm:items-start md:items-center gap-5 sm:gap-6 text-center sm:text-left">
            {/* Avatar with Camera Overlay & Preview */}
            <div className="relative group shrink-0">
              <div className="w-24 h-24 sm:w-28 sm:h-28 rounded-2xl overflow-hidden ring-4 ring-gold-400/40 shadow-md bg-forest-900 flex items-center justify-center">
                {avatarPreview ? (
                  <img
                    src={avatarPreview}
                    alt="Preview"
                    className="w-full h-full object-cover"
                  />
                ) : user.avatar_url ? (
                  <img
                    src={user.avatar_url}
                    alt={user.full_name}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <span className="text-2xl sm:text-3xl font-bold font-serif text-gold-300">
                    {getInitials(user.full_name)}
                  </span>
                )}
              </div>

              {/* Upload trigger button */}
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="absolute -bottom-2 -right-2 p-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl shadow-md transition-colors cursor-pointer border border-emerald-400/40"
                title="Upload Photo"
              >
                <Camera className="w-4 h-4" />
              </button>

              <input
                ref={fileInputRef}
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={handleAvatarFileSelect}
                className="hidden"
              />
            </div>

            {/* Profile Identity Details */}
            <div className="space-y-1">
              <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
                <h1 className="text-2xl sm:text-3xl font-bold font-serif text-ivory-50 tracking-tight">
                  {user.full_name}
                </h1>
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-gold-400/20 text-gold-300 border border-gold-400/30">
                  <Briefcase className="w-3 h-3 mr-1" />
                  {user.designation || 'Faculty Instructor'}
                </span>
              </div>

              <p className="text-xs sm:text-sm text-forest-200">
                @{user.username} &bull; Instructor ID: <span className="font-mono text-gold-300">INS-{user.id}</span>
              </p>

              <p className="text-xs text-forest-300 flex flex-wrap items-center justify-center sm:justify-start gap-3 pt-1">
                <span className="flex items-center">
                  <Building className="w-3.5 h-3.5 mr-1 text-gold-400" />
                  {user.department || 'Computer Science & Engineering'}
                </span>
                <span className="flex items-center">
                  <GraduationCap className="w-3.5 h-3.5 mr-1 text-gold-400" />
                  {user.institution || 'University Institute of Technology'}
                </span>
              </p>

              {/* Avatar Preview Controls */}
              {selectedAvatarFile && (
                <div className="pt-2 flex items-center space-x-2">
                  <button
                    onClick={handleSaveAvatar}
                    disabled={uploadingAvatar}
                    className="px-3 py-1 bg-gold-500 hover:bg-gold-400 text-forest-950 text-xs font-bold rounded-lg transition-colors shadow-xs flex items-center space-x-1 cursor-pointer"
                  >
                    <CheckCircle className="w-3.5 h-3.5" />
                    <span>{uploadingAvatar ? 'Saving...' : 'Save Photo'}</span>
                  </button>
                  <button
                    onClick={handleCancelAvatarPreview}
                    className="px-3 py-1 bg-white/10 hover:bg-white/20 text-xs font-semibold rounded-lg transition-colors cursor-pointer"
                  >
                    Cancel
                  </button>
                </div>
              )}

              {user.avatar_url && !selectedAvatarFile && (
                <div className="pt-1">
                  <button
                    onClick={handleRemoveAvatar}
                    className="text-[11px] text-rose-300 hover:text-rose-200 flex items-center space-x-1 transition-colors cursor-pointer"
                  >
                    <Trash2 className="w-3 h-3" />
                    <span>Remove custom photo</span>
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* Edit Profile Action Button */}
          <div className="shrink-0 flex justify-center md:justify-end">
            <button
              onClick={() => setIsEditModalOpen(true)}
              className="inline-flex items-center space-x-2 px-5 py-2.5 rounded-xl bg-gold-500 hover:bg-gold-400 text-forest-950 font-bold text-xs sm:text-sm shadow-md transition-all cursor-pointer"
            >
              <Edit3 className="w-4 h-4" />
              <span>Edit Academic Profile</span>
            </button>
          </div>
        </div>
      </div>

      {/* 2. Primary Teaching & Mentorship Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white dark:bg-forest-950 p-5 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs space-y-1">
          <div className="flex items-center justify-between text-forest-500 dark:text-forest-400">
            <span className="text-xs font-bold uppercase tracking-wider">Assigned Students</span>
            <Users className="w-4 h-4 text-emerald-600 dark:text-gold-400" />
          </div>
          <p className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-50">
            {stats.total_assigned_students || assigned_students?.length || 0}
          </p>
          <p className="text-[11px] text-forest-500">Active student mentorship cohort</p>
        </div>

        <div className="bg-white dark:bg-forest-950 p-5 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs space-y-1">
          <div className="flex items-center justify-between text-forest-500 dark:text-forest-400">
            <span className="text-xs font-bold uppercase tracking-wider">Taught Courses</span>
            <BookOpen className="w-4 h-4 text-emerald-600 dark:text-gold-400" />
          </div>
          <p className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-50">
            {stats.total_taught_subjects || taught_subjects?.length || 0}
          </p>
          <p className="text-[11px] text-forest-500">Active courses & curriculum subjects</p>
        </div>

        <div className="bg-white dark:bg-forest-950 p-5 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs space-y-1">
          <div className="flex items-center justify-between text-forest-500 dark:text-forest-400">
            <span className="text-xs font-bold uppercase tracking-wider">Published Assessments</span>
            <Layers className="w-4 h-4 text-emerald-600 dark:text-gold-400" />
          </div>
          <p className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-50">
            {stats.total_published_assessments || 0}
          </p>
          <p className="text-[11px] text-forest-500">Quizzes, exams, and assignments</p>
        </div>

        <div className="bg-white dark:bg-forest-950 p-5 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs space-y-1">
          <div className="flex items-center justify-between text-forest-500 dark:text-forest-400">
            <span className="text-xs font-bold uppercase tracking-wider">Student Evaluations</span>
            <CheckCircle className="w-4 h-4 text-emerald-600 dark:text-gold-400" />
          </div>
          <p className="text-2xl font-bold font-serif text-forest-950 dark:text-forest-50">
            {stats.total_student_evaluations || 0}
          </p>
          <p className="text-[11px] text-forest-500">Graded submissions recorded</p>
        </div>
      </div>

      {/* 3. Main Grid: Academic Credentials & Course/Student Lists */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 sm:gap-8">
        {/* Left Column: Academic Credentials & Bio (2 cols) */}
        <div className="lg:col-span-2 space-y-6">
          {/* Faculty Credentials Card */}
          <div className="bg-white dark:bg-forest-950 p-6 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs space-y-5">
            <div className="flex items-center space-x-2.5 pb-4 border-b border-forest-100 dark:border-forest-800">
              <Award className="w-5 h-5 text-emerald-600 dark:text-gold-400" />
              <h2 className="text-base sm:text-lg font-bold font-serif text-forest-950 dark:text-forest-100">
                Academic & Professional Profile
              </h2>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div className="p-3.5 rounded-xl bg-ivory-50/60 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/60 space-y-1">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500">Institution</span>
                <p className="font-semibold text-forest-950 dark:text-forest-100">{user.institution || 'Not specified'}</p>
              </div>

              <div className="p-3.5 rounded-xl bg-ivory-50/60 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/60 space-y-1">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500">Department</span>
                <p className="font-semibold text-forest-950 dark:text-forest-100">{user.department || 'Not specified'}</p>
              </div>

              <div className="p-3.5 rounded-xl bg-ivory-50/60 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/60 space-y-1">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500">Academic Designation</span>
                <p className="font-semibold text-forest-950 dark:text-forest-100">{user.designation || 'Instructor'}</p>
              </div>

              <div className="p-3.5 rounded-xl bg-ivory-50/60 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/60 space-y-1">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500">Specialization</span>
                <p className="font-semibold text-forest-950 dark:text-forest-100">{user.specialization || 'General Computer Science'}</p>
              </div>

              <div className="p-3.5 rounded-xl bg-ivory-50/60 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/60 space-y-1">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500">Qualifications</span>
                <p className="font-semibold text-forest-950 dark:text-forest-100">{user.qualifications || 'Master / Doctoral Degree'}</p>
              </div>

              <div className="p-3.5 rounded-xl bg-ivory-50/60 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/60 space-y-1">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500">Teaching Experience</span>
                <p className="font-semibold text-forest-950 dark:text-forest-100">{user.experience_years || '5+ Years'}</p>
              </div>

              <div className="p-3.5 rounded-xl bg-ivory-50/60 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/60 space-y-1">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500">Institutional Email</span>
                <p className="font-mono text-emerald-800 dark:text-emerald-400">{user.email}</p>
              </div>

              <div className="p-3.5 rounded-xl bg-ivory-50/60 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/60 space-y-1">
                <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500">Phone Contact</span>
                <p className="font-semibold text-forest-950 dark:text-forest-100">{user.phone || 'Not provided'}</p>
              </div>
            </div>

            {/* Professional Biography */}
            <div className="p-4 rounded-xl bg-forest-50/50 dark:bg-forest-900/20 border border-forest-100 dark:border-forest-800 space-y-1.5">
              <span className="text-[10px] font-bold uppercase tracking-wider text-forest-500">Faculty Biography</span>
              <p className="text-xs text-forest-700 dark:text-forest-300 leading-relaxed">
                {user.bio || 'Faculty instructor teaching core computational theory, algorithms, and applied machine learning systems.'}
              </p>
            </div>
          </div>

          {/* Account Security & Password */}
          <div className="bg-white dark:bg-forest-950 p-6 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs space-y-5">
            <div className="flex items-center space-x-2.5 pb-4 border-b border-forest-100 dark:border-forest-800">
              <Shield className="w-5 h-5 text-emerald-600 dark:text-gold-400" />
              <div>
                <h2 className="text-base font-bold font-serif text-forest-950 dark:text-forest-100">
                  Account Credentials & Encryption Security
                </h2>
                <p className="text-xs text-forest-500 dark:text-forest-400 mt-0.5">
                  Update password securely with Argon2/bcrypt hash validation.
                </p>
              </div>
            </div>

            <form onSubmit={handleChangePassword} className="space-y-4 max-w-xl">
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                  Current Password
                </label>
                <input
                  type="password"
                  value={passwordForm.current_password}
                  onChange={(e) => setPasswordForm({ ...passwordForm, current_password: e.target.value })}
                  placeholder="Enter current password"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
                  required
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                    New Password
                  </label>
                  <input
                    type="password"
                    value={passwordForm.new_password}
                    onChange={(e) => setPasswordForm({ ...passwordForm, new_password: e.target.value })}
                    placeholder="At least 6 characters"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
                    required
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                    Confirm New Password
                  </label>
                  <input
                    type="password"
                    value={passwordForm.confirm_password}
                    onChange={(e) => setPasswordForm({ ...passwordForm, confirm_password: e.target.value })}
                    placeholder="Repeat new password"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
                    required
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={updatingPassword}
                className="px-5 py-2.5 rounded-xl bg-forest-800 hover:bg-forest-700 dark:bg-forest-700 dark:hover:bg-forest-600 text-gold-300 font-bold text-xs transition-colors cursor-pointer disabled:opacity-50"
              >
                {updatingPassword ? 'Updating Password...' : 'Change Password'}
              </button>
            </form>
          </div>

          {/* Active Sessions & Device Security */}
          <SessionManagement />
        </div>

        {/* Right Column: Taught Subjects & Assigned Students (1 col) */}
        <div className="space-y-6">
          {/* Taught Subjects Card */}
          <div className="bg-white dark:bg-forest-950 p-5 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-forest-100 dark:border-forest-800">
              <div className="flex items-center space-x-2">
                <BookOpen className="w-4 h-4 text-emerald-600 dark:text-gold-400" />
                <h3 className="text-sm font-bold font-serif text-forest-950 dark:text-forest-100">
                  Taught Courses ({taught_subjects?.length || 0})
                </h3>
              </div>
              <Link
                to="/instructor/subjects"
                className="text-[11px] font-bold text-emerald-700 dark:text-gold-400 hover:underline flex items-center space-x-1"
              >
                <span>Manage</span>
                <ExternalLink className="w-3 h-3" />
              </Link>
            </div>

            {(!taught_subjects || taught_subjects.length === 0) ? (
              <p className="text-xs text-forest-500 italic py-2">No courses assigned yet.</p>
            ) : (
              <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
                {taught_subjects.map((s) => (
                  <div
                    key={s.id}
                    className="p-3 rounded-xl bg-forest-50/50 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/60"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-forest-950 dark:text-forest-100 truncate">
                        {s.name}
                      </span>
                      <span className="text-[10px] font-mono font-bold px-1.5 py-0.5 rounded bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300">
                        {s.code}
                      </span>
                    </div>
                    <p className="text-[11px] text-forest-500 mt-1">
                      {s.topic_count} syllabus module{s.topic_count !== 1 ? 's' : ''}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Assigned Students Card */}
          <div className="bg-white dark:bg-forest-950 p-5 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-forest-100 dark:border-forest-800">
              <div className="flex items-center space-x-2">
                <Users className="w-4 h-4 text-emerald-600 dark:text-gold-400" />
                <h3 className="text-sm font-bold font-serif text-forest-950 dark:text-forest-100">
                  Assigned Students ({assigned_students?.length || 0})
                </h3>
              </div>
              <Link
                to="/instructor/dashboard"
                className="text-[11px] font-bold text-emerald-700 dark:text-gold-400 hover:underline flex items-center space-x-1"
              >
                <span>View All</span>
                <ExternalLink className="w-3 h-3" />
              </Link>
            </div>

            {(!assigned_students || assigned_students.length === 0) ? (
              <p className="text-xs text-forest-500 italic py-2">No students assigned to your cohort yet.</p>
            ) : (
              <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
                {assigned_students.map((st) => (
                  <Link
                    key={st.id}
                    to={`/instructor/students/${st.id}`}
                    className="p-3 rounded-xl bg-forest-50/50 dark:bg-forest-900/30 border border-forest-100 dark:border-forest-800/60 flex items-center justify-between hover:border-emerald-500/50 transition-colors"
                  >
                    <div className="flex items-center space-x-3">
                      <div className="w-8 h-8 rounded-lg bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300 font-bold text-xs flex items-center justify-center overflow-hidden">
                        {st.avatar_url ? (
                          <img src={st.avatar_url} alt={st.full_name} className="w-full h-full object-cover" />
                        ) : (
                          getInitials(st.full_name)
                        )}
                      </div>
                      <div>
                        <p className="text-xs font-bold text-forest-950 dark:text-forest-100">{st.full_name}</p>
                        <p className="text-[10px] text-forest-500 font-mono">{st.email}</p>
                      </div>
                    </div>
                    <span className="text-[10px] text-emerald-600 dark:text-gold-400 font-semibold">View</span>
                  </Link>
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
        title="Edit Faculty Academic Profile"
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleSaveProfile} className="space-y-4 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Full Name *
              </label>
              <input
                type="text"
                value={editForm.full_name}
                onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
                required
              />
            </div>

            <div>
              <label className="block font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Designation / Title
              </label>
              <input
                type="text"
                value={editForm.designation}
                onChange={(e) => setEditForm({ ...editForm, designation: e.target.value })}
                placeholder="e.g. Associate Professor, Senior Lecturer"
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Institution / University
              </label>
              <input
                type="text"
                value={editForm.institution}
                onChange={(e) => setEditForm({ ...editForm, institution: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Department
              </label>
              <input
                type="text"
                value={editForm.department}
                onChange={(e) => setEditForm({ ...editForm, department: e.target.value })}
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Academic Specialization
              </label>
              <input
                type="text"
                value={editForm.specialization}
                onChange={(e) => setEditForm({ ...editForm, specialization: e.target.value })}
                placeholder="e.g. Applied Machine Learning, Cryptography"
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Qualifications
              </label>
              <input
                type="text"
                value={editForm.qualifications}
                onChange={(e) => setEditForm({ ...editForm, qualifications: e.target.value })}
                placeholder="e.g. Ph.D. in Computer Science, M.Tech"
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Teaching Experience
              </label>
              <input
                type="text"
                value={editForm.experience_years}
                onChange={(e) => setEditForm({ ...editForm, experience_years: e.target.value })}
                placeholder="e.g. 7+ Years"
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
                Phone Contact
              </label>
              <input
                type="text"
                value={editForm.phone}
                onChange={(e) => setEditForm({ ...editForm, phone: e.target.value })}
                placeholder="+1 (555) 000-0000"
                className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Faculty Biography & Research Focus
            </label>
            <textarea
              rows={3}
              value={editForm.bio}
              onChange={(e) => setEditForm({ ...editForm, bio: e.target.value })}
              placeholder="Provide a summary of your academic background, research interests, and teaching philosophy..."
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-xs focus:ring-2 focus:ring-emerald-600 focus:outline-none"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2 border-t border-forest-100 dark:border-forest-800">
            <button
              type="button"
              onClick={() => setIsEditModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-700 dark:text-forest-300 hover:bg-forest-100 dark:hover:bg-forest-800 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={savingProfile}
              className="px-5 py-2 rounded-xl text-xs font-bold text-forest-950 bg-gold-500 hover:bg-gold-400 transition-colors cursor-pointer"
            >
              {savingProfile ? 'Saving...' : 'Save Changes'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default InstructorProfile;

