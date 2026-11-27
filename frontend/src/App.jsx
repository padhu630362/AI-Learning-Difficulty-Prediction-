import React, { useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, Outlet, useLocation } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import { ThemeProvider } from './context/ThemeContext';
import { SocketProvider } from './context/SocketContext';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import ProtectedRoute from './components/ProtectedRoute';
import Footer from './components/Footer';

// Public Pages
import LandingPage from './pages/LandingPage';
import Login from './pages/Login';
import Register from './pages/Register';
import Chat from './pages/Chat';

// Student Pages
import StudentDashboard from './pages/student/StudentDashboard';
import StudentSubjects from './pages/student/StudentSubjects';
import StudentTopicAnalysis from './pages/student/StudentTopicAnalysis';
import StudentRecommendations from './pages/student/StudentRecommendations';
import StudentProgress from './pages/student/StudentProgress';
import StudentProfile from './pages/student/StudentProfile';

// Instructor Pages
import InstructorDashboard from './pages/instructor/InstructorDashboard';
import InstructorSubjects from './pages/instructor/InstructorSubjects';
import InstructorAssessments from './pages/instructor/InstructorAssessments';
import InstructorStudentDetail from './pages/instructor/InstructorStudentDetail';
import InstructorAlerts from './pages/instructor/InstructorAlerts';
import InstructorProfile from './pages/instructor/InstructorProfile';

// Admin Pages
import AdminDashboard from './pages/admin/AdminDashboard';
import AdminUsers from './pages/admin/AdminUsers';
import AdminDatasets from './pages/admin/AdminDatasets';
import AdminModelEvaluation from './pages/admin/AdminModelEvaluation';

// Authenticated layout wrapper with Sidebar and Navbar
const AppLayout = () => {
  const location = useLocation();
  const isChatRoute = location.pathname === '/chat';
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => {
    try {
      return localStorage.getItem('edupredict_sidebar_collapsed') === 'true';
    } catch {
      return false;
    }
  });

  const toggleCollapse = () => {
    setSidebarCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem('edupredict_sidebar_collapsed', String(next));
      } catch {}
      return next;
    });
  };

  return (
    <div className="min-h-screen bg-ivory-50 text-forest-950 dark:bg-forest-980 dark:text-forest-100 flex flex-col transition-colors duration-200 overflow-x-hidden">
      <Navbar
        onToggleSidebar={() => setSidebarOpen((prev) => !prev)}
        onToggleCollapse={toggleCollapse}
        isCollapsed={sidebarCollapsed}
      />
      <div className={`flex flex-1 relative ${isChatRoute ? 'overflow-hidden' : ''}`}>
        <Sidebar
          isOpen={sidebarOpen}
          onClose={() => setSidebarOpen(false)}
          isCollapsed={sidebarCollapsed}
          onToggleCollapse={toggleCollapse}
        />
        <main
          className={`flex-1 flex flex-col min-w-0 transition-all duration-300 pl-0 md:pl-20 ${
            sidebarCollapsed ? 'lg:pl-20' : 'lg:pl-64'
          } ${isChatRoute ? 'p-0 w-full h-[calc(100vh-4rem)] overflow-hidden' : ''}`}
        >
          <div key={location.pathname} className={`flex-1 animate-fade-in-up ${isChatRoute ? 'h-full flex flex-col overflow-hidden' : 'w-full'}`}>
            <Outlet />
          </div>
          {!isChatRoute && <Footer />}
        </main>
      </div>
    </div>
  );
};

function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <SocketProvider>
          <ToastProvider>
            <Router>
              <Routes>
                {/* Public Routes */}
                <Route path="/" element={<LandingPage />} />
                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />
                <Route path="/forgot-password" element={<Login initialForgot={true} />} />

                {/* Common Protected Routes (Student, Instructor, Admin) */}
                <Route element={<ProtectedRoute allowedRoles={['student', 'instructor', 'admin']} />}>
                  <Route element={<AppLayout />}>
                    <Route path="/chat" element={<Chat />} />
                  </Route>
                </Route>

                {/* Student Protected Routes */}
                <Route element={<ProtectedRoute allowedRoles={['student']} />}>
                  <Route element={<AppLayout />}>
                    <Route path="/student/dashboard" element={<StudentDashboard />} />
                    <Route path="/student/subjects" element={<StudentSubjects />} />
                    <Route path="/student/analysis" element={<StudentTopicAnalysis />} />
                    <Route path="/student/recommendations" element={<StudentRecommendations />} />
                    <Route path="/student/progress" element={<StudentProgress />} />
                    <Route path="/student/profile" element={<StudentProfile />} />
                  </Route>
                </Route>

                {/* Instructor Protected Routes */}
                <Route element={<ProtectedRoute allowedRoles={['instructor']} />}>
                  <Route element={<AppLayout />}>
                    <Route path="/instructor/dashboard" element={<InstructorDashboard />} />
                    <Route path="/instructor/subjects" element={<InstructorSubjects />} />
                    <Route path="/instructor/assessments" element={<InstructorAssessments />} />
                    <Route path="/instructor/students/:studentId" element={<InstructorStudentDetail />} />
                    <Route path="/instructor/alerts" element={<InstructorAlerts />} />
                    <Route path="/instructor/profile" element={<InstructorProfile />} />
                  </Route>
                </Route>

                {/* Admin Protected Routes */}
                <Route element={<ProtectedRoute allowedRoles={['admin']} />}>
                  <Route element={<AppLayout />}>
                    <Route path="/admin/dashboard" element={<AdminDashboard />} />
                    <Route path="/admin/users" element={<AdminUsers />} />
                    <Route path="/admin/subjects" element={<InstructorSubjects />} />
                    <Route path="/admin/datasets" element={<AdminDatasets />} />
                    <Route path="/admin/models" element={<AdminModelEvaluation />} />
                  </Route>
                </Route>

                {/* Fallback */}
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Router>
          </ToastProvider>
        </SocketProvider>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
