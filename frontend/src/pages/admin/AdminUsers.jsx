import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import axiosClient from '../../api/axiosClient';
import Modal from '../../components/Modal';
import ConfirmDialog from '../../components/ConfirmDialog';
import SessionManagement from '../../components/SessionManagement';
import { useToast } from '../../context/ToastContext';
import {
  Users,
  Search,
  Shield,
  UserCheck,
  BookOpen,
  Plus,
  Ban,
  CheckCircle,
  Trash2,
  GraduationCap,
  Sparkles,
  Link as LinkIcon
} from 'lucide-react';

const AdminUsers = () => {
  const toast = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const currentTab = searchParams.get('tab') === 'assignments' ? 'assignments' : 'users';

  // Users Tab State
  const [users, setUsers] = useState([]);
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalUsers, setTotalUsers] = useState(0);

  // Status toggle confirmation
  const [userToToggle, setUserToToggle] = useState(null);

  // Edit role modal
  const [selectedUser, setSelectedUser] = useState(null);
  const [newRole, setNewRole] = useState('student');
  const [isRoleModalOpen, setIsRoleModalOpen] = useState(false);

  // Create user modal
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [createForm, setCreateForm] = useState({
    username: '',
    email: '',
    full_name: '',
    password: '',
    role: 'student',
  });

  // Assignments Tab State
  const [assignments, setAssignments] = useState([]);
  const [loadingAssignments, setLoadingAssignments] = useState(false);
  const [isAssignModalOpen, setIsAssignModalOpen] = useState(false);
  const [allStudents, setAllStudents] = useState([]);
  const [allInstructors, setAllInstructors] = useState([]);
  const [assignForm, setAssignForm] = useState({
    student_id: '',
    instructor_id: '',
    notes: ''
  });
  const [submittingAssign, setSubmittingAssign] = useState(false);
  const [assignmentToDelete, setAssignmentToDelete] = useState(null);

  useEffect(() => {
    fetchUsers(1);
    fetchAssignments();
    fetchAssignmentCandidates();
  }, [roleFilter]);

  useEffect(() => {
    if (currentTab === 'users') {
      fetchUsers(currentPage);
    } else {
      fetchAssignments();
      fetchAssignmentCandidates();
    }
  }, [currentTab]);

  const fetchUsers = async (page = 1) => {
    setLoading(true);
    try {
      let endpoint = `/users?page=${page}&per_page=15&search=${encodeURIComponent(search)}`;
      if (roleFilter) endpoint += `&role=${roleFilter}`;
      const res = await axiosClient.get(endpoint);
      setUsers(res.data.users || []);
      setTotalPages(res.data.pages || 1);
      setTotalUsers(res.data.total || (res.data.users || []).length);
      setCurrentPage(res.data.current_page || page);
    } catch (err) {
      console.error('Failed to fetch users:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchAssignments = async () => {
    setLoadingAssignments(true);
    try {
      const res = await axiosClient.get('/admin/assignments');
      setAssignments(res.data.assignments || []);
    } catch (err) {
      console.error('Failed to fetch assignments:', err);
      toast.error('Failed to load instructor assignments.');
    } finally {
      setLoadingAssignments(false);
    }
  };

  const fetchAssignmentCandidates = async () => {
    try {
      const [studRes, allUsersRes] = await Promise.all([
        axiosClient.get('/users/students'),
        axiosClient.get('/users?per_page=100'),
      ]);
      const endpointStudents = studRes.data.students || [];
      const userListStudents = (allUsersRes.data.users || []).filter(
        (u) => u.role?.toLowerCase() === 'student' && u.is_active !== false
      );
      // Merge unique students by id
      const studentMap = new Map();
      endpointStudents.forEach((s) => studentMap.set(s.id, s));
      userListStudents.forEach((s) => studentMap.set(s.id, s));
      setAllStudents(Array.from(studentMap.values()));

      // STRICT: Only authorized instructors can be selected as instructors
      const instList = (allUsersRes.data.users || []).filter(
        (u) => u.role?.toLowerCase() === 'instructor'
      );
      setAllInstructors(instList);
    } catch (err) {
      console.error('Failed to load candidate users:', err);
    }
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchUsers(1);
  };

  const handleUpdateRole = async (e) => {
    e.preventDefault();
    if (!selectedUser) return;
    try {
      await axiosClient.put(`/users/${selectedUser.id}/role`, { role: newRole });
      setIsRoleModalOpen(false);
      toast.success(`Role updated to ${newRole} successfully!`);
      fetchUsers();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to update role');
    }
  };

  const handleConfirmToggleStatus = async () => {
    if (!userToToggle) return;
    try {
      await axiosClient.put(`/users/${userToToggle.id}/status`, { is_active: !userToToggle.is_active });
      toast.success(`User ${userToToggle.is_active ? 'deactivated' : 'activated'} successfully!`);
      setUserToToggle(null);
      fetchUsers();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to change status');
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    try {
      await axiosClient.post('/auth/register', createForm);
      setIsCreateModalOpen(false);
      setCreateForm({
        username: '',
        email: '',
        full_name: '',
        password: '',
        role: 'student',
      });
      toast.success('User account created successfully!');
      fetchUsers();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to create user');
    }
  };

  const handleCreateAssignment = async (e) => {
    e.preventDefault();
    if (!assignForm.student_id || !assignForm.instructor_id) {
      toast.warning('Please select both a student and an instructor.');
      return;
    }
    setSubmittingAssign(true);
    try {
      await axiosClient.post('/admin/assignments', {
        student_id: parseInt(assignForm.student_id),
        instructor_id: parseInt(assignForm.instructor_id),
        notes: assignForm.notes
      });
      toast.success('Instructor successfully assigned to student!');
      setIsAssignModalOpen(false);
      setAssignForm({ student_id: '', instructor_id: '', notes: '' });
      fetchAssignments();
    } catch (err) {
      if (err.response?.status === 409) {
        toast.error(err.response?.data?.error || 'This student is already assigned to this instructor.');
      } else {
        toast.error(err.response?.data?.error || 'Failed to create assignment.');
      }
    } finally {
      setSubmittingAssign(false);
    }
  };

  const handleConfirmDeleteAssignment = async () => {
    if (!assignmentToDelete) return;
    try {
      await axiosClient.delete(`/admin/assignments/${assignmentToDelete.id}`);
      toast.success('Instructor assignment removed successfully.');
      setAssignmentToDelete(null);
      fetchAssignments();
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to remove assignment.');
    }
  };

  const getRoleBadge = (role) => {
    switch (role) {
      case 'admin':
        return 'bg-gold-100 text-gold-900 dark:bg-gold-950/40 dark:text-gold-300 border-gold-300 dark:border-gold-800';
      case 'instructor':
        return 'bg-forest-100 text-forest-800 dark:bg-forest-900/60 dark:text-forest-200 border-forest-300 dark:border-forest-700';
      case 'student':
      default:
        return 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800';
    }
  };

  return (
    <div className="p-4 sm:p-6 lg:p-8 space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold font-serif text-forest-950 dark:text-forest-100 tracking-tight">
            User Directory & Academic Assignments
          </h1>
          <p className="text-xs sm:text-sm text-forest-600 dark:text-forest-400 mt-1 max-w-2xl">
            Maintain directory accounts, configure Student–Instructor assignments, and govern access.
          </p>
        </div>

        <div className="flex items-center space-x-3 shrink-0">
          {currentTab === 'users' ? (
            <button
              onClick={() => setIsCreateModalOpen(true)}
              className="inline-flex items-center space-x-1.5 px-4 py-2.5 bg-emerald-700 hover:bg-emerald-600 dark:bg-emerald-600 dark:hover:bg-emerald-500 text-white rounded-xl text-xs font-semibold shadow-xs transition-colors shrink-0 cursor-pointer"
            >
              <Plus className="w-4 h-4" />
              <span>Create New User</span>
            </button>
          ) : (
            <button
              onClick={() => {
                fetchAssignmentCandidates();
                setIsAssignModalOpen(true);
              }}
              className="inline-flex items-center space-x-1.5 px-4 py-2.5 bg-gold-600 hover:bg-gold-500 text-forest-950 font-bold rounded-xl text-xs shadow-xs transition-colors shrink-0 cursor-pointer"
            >
              <Plus className="w-4 h-4" />
              <span>Assign Instructor to Student</span>
            </button>
          )}
        </div>
      </div>

      {/* Primary Tab Navigation */}
      <div className="flex items-center space-x-2 border-b border-forest-200 dark:border-forest-800 overflow-x-auto scrollbar-none flex-nowrap pb-0.5">
        <button
          onClick={() => setSearchParams({ tab: 'users' })}
          className={`px-3.5 sm:px-4 py-2 sm:py-2.5 text-xs sm:text-sm font-bold border-b-2 transition-colors flex items-center space-x-2 shrink-0 whitespace-nowrap cursor-pointer ${
            currentTab === 'users'
              ? 'border-emerald-600 text-emerald-800 dark:text-emerald-400'
              : 'border-transparent text-forest-600 dark:text-forest-400 hover:text-forest-900 dark:hover:text-forest-200'
          }`}
        >
          <Users className="w-4 h-4" />
          <span>User Directory ({totalUsers || users.length})</span>
        </button>

        <button
          onClick={() => setSearchParams({ tab: 'assignments' })}
          className={`px-3.5 sm:px-4 py-2 sm:py-2.5 text-xs sm:text-sm font-bold border-b-2 transition-colors flex items-center space-x-2 shrink-0 whitespace-nowrap cursor-pointer ${
            currentTab === 'assignments'
              ? 'border-emerald-600 text-emerald-800 dark:text-emerald-400'
              : 'border-transparent text-forest-600 dark:text-forest-400 hover:text-forest-900 dark:hover:text-forest-200'
          }`}
        >
          <UserCheck className="w-4 h-4" />
          <span>Student–Instructor Assignments ({assignments.length})</span>
        </button>

        <button
          onClick={() => setSearchParams({ tab: 'sessions' })}
          className={`px-3.5 sm:px-4 py-2 sm:py-2.5 text-xs sm:text-sm font-bold border-b-2 transition-colors flex items-center space-x-2 shrink-0 whitespace-nowrap cursor-pointer ${
            currentTab === 'sessions'
              ? 'border-emerald-600 text-emerald-800 dark:text-emerald-400'
              : 'border-transparent text-forest-600 dark:text-forest-400 hover:text-forest-900 dark:hover:text-forest-200'
          }`}
        >
          <Shield className="w-4 h-4" />
          <span>Active Sessions & Security</span>
        </button>
      </div>

      {currentTab === 'users' ? (
        <>
          {/* Search and Filters */}
          <div className="bg-white dark:bg-forest-950 p-3 sm:p-4 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 flex flex-col sm:flex-row items-center justify-between gap-3 sm:gap-4 shadow-xs">
            <form onSubmit={handleSearchSubmit} className="relative w-full sm:w-80">
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by name, username, or email..."
                className="w-full pl-9 pr-4 py-2 rounded-xl border border-forest-200 dark:border-forest-800 text-xs text-forest-900 dark:text-forest-100 bg-ivory-50/50 dark:bg-forest-900/40 focus:outline-none focus:ring-2 focus:ring-emerald-600"
              />
              <Search className="w-4 h-4 text-forest-400 absolute left-3 top-2.5" />
            </form>

            <div className="flex items-center space-x-2 w-full sm:w-auto">
              <label className="text-xs font-semibold text-forest-600 dark:text-forest-400 uppercase">Filter Role:</label>
              <select
                value={roleFilter}
                onChange={(e) => setRoleFilter(e.target.value)}
                className="px-3 py-1.5 rounded-lg border border-forest-200 dark:border-forest-800 text-xs font-semibold bg-ivory-50/70 dark:bg-forest-900/60 text-forest-800 dark:text-forest-200 focus:outline-none"
              >
                <option value="">All Roles</option>
                <option value="student">Students</option>
                <option value="instructor">Instructors</option>
                <option value="admin">Administrators</option>
              </select>
            </div>
          </div>

          {/* Users Table */}
          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm min-w-[650px]">
                <thead>
                  <tr className="border-b border-forest-200 dark:border-forest-800/80 bg-forest-50/50 dark:bg-forest-900/40 text-[11px] font-bold text-forest-500 dark:text-forest-400 uppercase tracking-wider">
                    <th className="px-5 py-3.5">User</th>
                    <th className="px-5 py-3.5">Role</th>
                    <th className="px-5 py-3.5">Status</th>
                    <th className="px-5 py-3.5">Created Date</th>
                    <th className="px-5 py-3.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-forest-100 dark:divide-forest-850 text-forest-800 dark:text-forest-200">
                  {users.map((u) => (
                    <tr key={u.id} className="hover:bg-forest-50/60 dark:hover:bg-forest-900/40 transition-colors">
                      <td className="px-5 py-4">
                        <p className="font-semibold text-forest-950 dark:text-forest-100">{u.full_name}</p>
                        <p className="text-xs text-forest-500 font-mono">@{u.username} • {u.email}</p>
                      </td>
                      <td className="px-5 py-4">
                        <span className={`capitalize text-xs font-semibold px-2.5 py-0.5 rounded-full border ${getRoleBadge(u.role)}`}>
                          {u.role}
                        </span>
                      </td>
                      <td className="px-5 py-4">
                        {u.is_active ? (
                          <span className="text-emerald-700 dark:text-emerald-400 text-xs font-semibold flex items-center space-x-1">
                            <CheckCircle className="w-3.5 h-3.5" />
                            <span>Active</span>
                          </span>
                        ) : (
                          <span className="text-rose-600 dark:text-rose-400 text-xs font-semibold flex items-center space-x-1">
                            <Ban className="w-3.5 h-3.5" />
                            <span>Deactivated</span>
                          </span>
                        )}
                      </td>
                      <td className="px-5 py-4 text-xs text-forest-500">
                        {u.created_at ? new Date(u.created_at).toLocaleDateString() : '-'}
                      </td>
                      <td className="px-5 py-4 text-right space-x-2">
                        <button
                          onClick={() => {
                            setSelectedUser(u);
                            setNewRole(u.role);
                            setIsRoleModalOpen(true);
                          }}
                          className="px-2.5 py-1.5 bg-forest-100 hover:bg-forest-200 dark:bg-forest-800 dark:hover:bg-forest-750 text-forest-800 dark:text-forest-200 text-xs font-semibold rounded-lg transition-colors cursor-pointer"
                        >
                          Change Role
                        </button>
                        <button
                          onClick={() => setUserToToggle(u)}
                          className={`px-2.5 py-1.5 text-xs font-semibold rounded-lg transition-colors cursor-pointer ${
                            u.is_active
                              ? 'bg-rose-50 text-rose-700 hover:bg-rose-100 dark:bg-rose-950/40 dark:text-rose-300 dark:hover:bg-rose-900/60'
                              : 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100 dark:bg-emerald-950/40 dark:text-emerald-300 dark:hover:bg-emerald-900/60'
                          }`}
                        >
                          {u.is_active ? 'Deactivate' : 'Activate'}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {/* Pagination Controls */}
              {totalPages > 1 && (
                <div className="flex flex-col sm:flex-row items-center justify-between px-5 py-3.5 bg-forest-50/50 dark:bg-forest-900/40 border-t border-forest-200 dark:border-forest-800 gap-3">
                  <div className="text-xs text-forest-600 dark:text-forest-400">
                    Showing page <span className="font-bold text-forest-900 dark:text-forest-200">{currentPage}</span> of <span className="font-bold text-forest-900 dark:text-forest-200">{totalPages}</span> ({totalUsers} total registered accounts)
                  </div>
                  <div className="flex items-center space-x-1.5">
                    <button
                      onClick={() => fetchUsers(currentPage - 1)}
                      disabled={currentPage <= 1}
                      className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-white dark:bg-forest-900 border border-forest-200 dark:border-forest-700 text-forest-700 dark:text-forest-300 hover:bg-forest-100 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
                    >
                      Previous
                    </button>
                    {Array.from({ length: totalPages }, (_, i) => i + 1).map((pg) => (
                      <button
                        key={pg}
                        onClick={() => fetchUsers(pg)}
                        className={`w-7 h-7 rounded-lg text-xs font-bold transition-colors cursor-pointer ${
                          currentPage === pg
                            ? 'bg-emerald-700 text-white'
                            : 'bg-white dark:bg-forest-900 border border-forest-200 dark:border-forest-700 text-forest-700 dark:text-forest-300 hover:bg-forest-100'
                        }`}
                      >
                        {pg}
                      </button>
                    ))}
                    <button
                      onClick={() => fetchUsers(currentPage + 1)}
                      disabled={currentPage >= totalPages}
                      className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-white dark:bg-forest-900 border border-forest-200 dark:border-forest-700 text-forest-700 dark:text-forest-300 hover:bg-forest-100 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
                    >
                      Next
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </>
      ) : (
        /* Assignments Tab */
        <div className="space-y-4">
          <div className="bg-forest-50/50 dark:bg-forest-900/30 p-4 rounded-2xl border border-forest-200 dark:border-forest-800 flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="p-2.5 rounded-xl bg-gold-500/20 text-gold-700 dark:text-gold-300">
                <Sparkles className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-forest-950 dark:text-forest-100">
                  Student–Instructor Assignments
                </h3>
                <p className="text-xs text-forest-600 dark:text-forest-400">
                  Assigning an instructor to a student authorizes that instructor to review course progress, conduct assessments, and monitor difficulty predictions.
                </p>
              </div>
            </div>

            <button
              onClick={() => {
                fetchAssignmentCandidates();
                setIsAssignModalOpen(true);
              }}
              className="px-3.5 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold transition-colors shrink-0 flex items-center space-x-1.5 cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>New Assignment</span>
            </button>
          </div>

          <div className="bg-white dark:bg-forest-950 rounded-2xl border border-forest-200/80 dark:border-forest-800/80 shadow-xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm min-w-[700px]">
                <thead>
                  <tr className="border-b border-forest-200 dark:border-forest-800/80 bg-forest-50/50 dark:bg-forest-900/40 text-[11px] font-bold text-forest-500 dark:text-forest-400 uppercase tracking-wider">
                    <th className="px-5 py-3.5">Student</th>
                    <th className="px-5 py-3.5">Assigned Instructor</th>
                    <th className="px-5 py-3.5">Notes</th>
                    <th className="px-5 py-3.5">Assigned Date</th>
                    <th className="px-5 py-3.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-forest-100 dark:divide-forest-850 text-forest-800 dark:text-forest-200">
                  {assignments.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-5 py-8 text-center text-xs text-forest-400 italic">
                        No instructor–student assignments configured yet. Click "+ Assign Instructor to Student" to link a student to an instructor.
                      </td>
                    </tr>
                  ) : (
                    assignments.map((a) => (
                      <tr key={a.id} className="hover:bg-forest-50/60 dark:hover:bg-forest-900/40 transition-colors">
                        <td className="px-5 py-4">
                          <p className="font-semibold text-forest-950 dark:text-forest-100">{a.student_name}</p>
                          <p className="text-xs text-forest-500 font-mono">@{a.student_username} • {a.student_email}</p>
                        </td>
                        <td className="px-5 py-4">
                          <p className="font-semibold text-emerald-800 dark:text-emerald-300">{a.instructor_name}</p>
                          <p className="text-xs text-forest-500 font-mono">{a.instructor_email}</p>
                        </td>
                        <td className="px-5 py-4 text-xs text-forest-600 dark:text-forest-400">
                          {a.notes || 'Academic Guidance'}
                        </td>
                        <td className="px-5 py-4 text-xs text-forest-500">
                          {a.created_at ? new Date(a.created_at).toLocaleDateString() : '-'}
                        </td>
                        <td className="px-5 py-4 text-right">
                          <button
                            onClick={() => setAssignmentToDelete(a)}
                            className="p-2 text-forest-500 hover:text-rose-600 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors cursor-pointer"
                            title="Unassign Instructor"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {currentTab === 'sessions' && (
        <div className="pt-2">
          <SessionManagement />
        </div>
      )}

      {/* Assign Instructor Modal */}
      <Modal
        isOpen={isAssignModalOpen}
        onClose={() => setIsAssignModalOpen(false)}
        title="Assign Instructor to Student"
        maxWidth="max-w-lg"
      >
        <form onSubmit={handleCreateAssignment} className="space-y-4">
          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Select Student *
            </label>
            <select
              value={assignForm.student_id}
              onChange={(e) => setAssignForm({ ...assignForm, student_id: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              required
            >
              <option value="">-- Choose Registered Student --</option>
              {allStudents.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.full_name} ({s.email})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Select Instructor *
            </label>
            <select
              value={assignForm.instructor_id}
              onChange={(e) => setAssignForm({ ...assignForm, instructor_id: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
              required
            >
              <option value="">-- Choose Authorized Instructor --</option>
              {allInstructors.map((i) => (
                <option key={i.id} value={i.id}>
                  {i.full_name} ({i.email})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Academic Guidance Notes (Optional)
            </label>
            <input
              type="text"
              value={assignForm.notes}
              onChange={(e) => setAssignForm({ ...assignForm, notes: e.target.value })}
              placeholder="e.g. Primary Academic Advisor, Computer Science Department"
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100 text-sm focus:ring-2 focus:ring-emerald-600 focus:outline-none"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={() => setIsAssignModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-600 hover:bg-forest-100 dark:hover:bg-forest-800 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submittingAssign}
              className="px-4 py-2 bg-emerald-700 hover:bg-emerald-600 text-white rounded-xl text-xs font-semibold shadow-xs transition-colors disabled:opacity-50"
            >
              {submittingAssign ? 'Assigning...' : 'Confirm Assignment'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Edit Role Modal */}
      <Modal
        isOpen={isRoleModalOpen}
        onClose={() => setIsRoleModalOpen(false)}
        title={`Change Role: ${selectedUser?.full_name}`}
      >
        <form onSubmit={handleUpdateRole} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Select Role
            </label>
            <select
              value={newRole}
              onChange={(e) => setNewRole(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            >
              <option value="student">Student</option>
              <option value="instructor">Instructor</option>
              <option value="admin">Administrator</option>
            </select>
          </div>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={() => setIsRoleModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-600 hover:bg-forest-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 bg-emerald-700 text-white rounded-xl text-xs font-semibold hover:bg-emerald-600 shadow-xs"
            >
              Save Changes
            </button>
          </div>
        </form>
      </Modal>

      {/* Create User Modal */}
      <Modal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        title="Add New Platform User"
      >
        <form onSubmit={handleCreateUser} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Full Name
            </label>
            <input
              type="text"
              value={createForm.full_name}
              onChange={(e) => setCreateForm({ ...createForm, full_name: e.target.value })}
              required
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Username
            </label>
            <input
              type="text"
              value={createForm.username}
              onChange={(e) => setCreateForm({ ...createForm, username: e.target.value })}
              required
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Email Address
            </label>
            <input
              type="email"
              value={createForm.email}
              onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })}
              required
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Role
            </label>
            <select
              value={createForm.role}
              onChange={(e) => setCreateForm({ ...createForm, role: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            >
              <option value="student">Student</option>
              <option value="instructor">Instructor</option>
              <option value="admin">Administrator</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-forest-700 dark:text-forest-300 mb-1">
              Password
            </label>
            <input
              type="password"
              value={createForm.password}
              onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })}
              required
              minLength={6}
              className="w-full px-3.5 py-2.5 rounded-xl border border-forest-200 dark:border-forest-750 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-600 bg-white dark:bg-forest-900 text-forest-950 dark:text-forest-100"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={() => setIsCreateModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-semibold text-forest-600 hover:bg-forest-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 bg-emerald-700 text-white rounded-xl text-xs font-semibold hover:bg-emerald-600 shadow-xs"
            >
              Create User
            </button>
          </div>
        </form>
      </Modal>

      {/* Account Deactivation / Activation Confirmation Dialog */}
      <ConfirmDialog
        isOpen={Boolean(userToToggle)}
        title={userToToggle?.is_active ? 'Deactivate Account' : 'Activate Account'}
        message={
          userToToggle?.is_active
            ? `Are you sure you want to deactivate ${userToToggle?.full_name} (${userToToggle?.username})? They will immediately lose access to the platform.`
            : `Reactivate access for ${userToToggle?.full_name} (${userToToggle?.username})?`
        }
        confirmText={userToToggle?.is_active ? 'Deactivate User' : 'Activate User'}
        cancelText="Cancel"
        variant={userToToggle?.is_active ? 'danger' : 'primary'}
        onConfirm={handleConfirmToggleStatus}
        onCancel={() => setUserToToggle(null)}
      />

      {/* Remove Assignment Confirmation Dialog */}
      <ConfirmDialog
        isOpen={Boolean(assignmentToDelete)}
        title="Remove Instructor Assignment"
        message={`Are you sure you want to remove the mentorship link between Student '${assignmentToDelete?.student_name}' and Instructor '${assignmentToDelete?.instructor_name}'?`}
        confirmText="Remove Assignment"
        cancelText="Cancel"
        variant="danger"
        onConfirm={handleConfirmDeleteAssignment}
        onCancel={() => setAssignmentToDelete(null)}
      />
    </div>
  );
};

export default AdminUsers;
