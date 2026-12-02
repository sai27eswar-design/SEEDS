import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth, getHomeRouteForRole } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import { DemoRoleSwitcher } from './components/DemoRoleSwitcher';
import { DashboardLayout } from './components/DashboardLayout';
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage';
import { ShowcasePage } from './pages/ShowcasePage';
import { StudentDashboard } from './pages/student/StudentDashboard';
import { SubmitProjectPage } from './pages/student/SubmitProjectPage';
import { ProjectDetailPage } from './pages/student/ProjectDetailPage';
import { StudentLabRequestsPage } from './pages/student/StudentLabRequestsPage';
import { MentorConnectPage } from './pages/student/MentorConnectPage';
import { FacultyDashboard } from './pages/faculty/FacultyDashboard';
import { LabInventoryPage } from './pages/faculty/LabInventoryPage';
import { PartnerDashboard } from './pages/partner/PartnerDashboard';
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { NotificationsPage } from './pages/shared/NotificationsPage';
import { ProfilePage } from './pages/shared/ProfilePage';
import { RoleName } from './types';

function ProtectedRoute({
  allowedRoles,
  children,
}: {
  allowedRoles?: RoleName[];
  children: React.ReactNode;
}) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F7F9F6] text-sm font-semibold text-[#124734]">
        Loading SEEDS Portal...
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role_name)) {
    return <Navigate to={getHomeRouteForRole(user.role_name)} replace />;
  }

  return <DashboardLayout>{children}</DashboardLayout>;
}

const STUDENT_ROLES: RoleName[] = ['STUDENT', 'SUPER_ADMIN'];
const STAFF_ROLES: RoleName[] = ['FACULTY', 'LAB_ADMIN', 'INCUBATION_ADMIN', 'SUPER_ADMIN'];
const PARTNER_ROLES: RoleName[] = ['MSME_PARTNER', 'NGO_PARTNER', 'SUPER_ADMIN'];
const ADMIN_ROLES: RoleName[] = ['INCUBATION_ADMIN', 'SUPER_ADMIN'];

export function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            {/* Public Pages */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/showcase" element={<ShowcasePage />} />

            {/* Student Innovator Portal */}
            <Route path="/student/overview" element={<ProtectedRoute allowedRoles={STUDENT_ROLES}><StudentDashboard mode="overview" /></ProtectedRoute>} />
            <Route path="/student/submit" element={<ProtectedRoute allowedRoles={STUDENT_ROLES}><SubmitProjectPage /></ProtectedRoute>} />
            <Route path="/student/projects" element={<ProtectedRoute allowedRoles={STUDENT_ROLES}><StudentDashboard mode="projects" /></ProtectedRoute>} />
            <Route path="/student/tracking" element={<ProtectedRoute allowedRoles={STUDENT_ROLES}><StudentDashboard mode="tracking" /></ProtectedRoute>} />
            <Route path="/student/projects/:id" element={<ProtectedRoute allowedRoles={[...STUDENT_ROLES, ...STAFF_ROLES]}><ProjectDetailPage /></ProtectedRoute>} />
            <Route path="/student/lab-requests" element={<ProtectedRoute allowedRoles={STUDENT_ROLES}><StudentLabRequestsPage /></ProtectedRoute>} />
            <Route path="/student/mentor-connect" element={<ProtectedRoute allowedRoles={STUDENT_ROLES}><MentorConnectPage /></ProtectedRoute>} />

            {/* Faculty & Lab Administrator Portal */}
            <Route path="/faculty/overview" element={<ProtectedRoute allowedRoles={STAFF_ROLES}><FacultyDashboard mode="overview" /></ProtectedRoute>} />
            <Route path="/faculty/review-queue" element={<ProtectedRoute allowedRoles={STAFF_ROLES}><FacultyDashboard mode="review-queue" /></ProtectedRoute>} />
            <Route path="/faculty/projects" element={<ProtectedRoute allowedRoles={STAFF_ROLES}><FacultyDashboard mode="projects" /></ProtectedRoute>} />
            <Route path="/faculty/lab-requests" element={<ProtectedRoute allowedRoles={STAFF_ROLES}><LabInventoryPage mode="requests" /></ProtectedRoute>} />
            <Route path="/faculty/equipment" element={<ProtectedRoute allowedRoles={STAFF_ROLES}><LabInventoryPage mode="equipment" /></ProtectedRoute>} />
            <Route path="/faculty/scheduling" element={<ProtectedRoute allowedRoles={STAFF_ROLES}><LabInventoryPage mode="scheduling" /></ProtectedRoute>} />
            <Route path="/faculty/teams" element={<ProtectedRoute allowedRoles={STAFF_ROLES}><FacultyDashboard mode="teams" /></ProtectedRoute>} />
            <Route path="/faculty/reports" element={<ProtectedRoute allowedRoles={STAFF_ROLES}><AdminDashboard mode="overview" /></ProtectedRoute>} />

            {/* MSME & NGO Partner Portal */}
            <Route path="/partner/overview" element={<ProtectedRoute allowedRoles={PARTNER_ROLES}><PartnerDashboard mode="overview" /></ProtectedRoute>} />
            <Route path="/partner/explore" element={<ProtectedRoute allowedRoles={PARTNER_ROLES}><PartnerDashboard mode="explore" /></ProtectedRoute>} />
            <Route path="/partner/featured" element={<ProtectedRoute allowedRoles={PARTNER_ROLES}><PartnerDashboard mode="featured" /></ProtectedRoute>} />
            <Route path="/partner/saved" element={<ProtectedRoute allowedRoles={PARTNER_ROLES}><PartnerDashboard mode="saved" /></ProtectedRoute>} />
            <Route path="/partner/evaluations" element={<ProtectedRoute allowedRoles={PARTNER_ROLES}><PartnerDashboard mode="evaluations" /></ProtectedRoute>} />
            <Route path="/partner/collaborations" element={<ProtectedRoute allowedRoles={PARTNER_ROLES}><PartnerDashboard mode="collaborations" /></ProtectedRoute>} />
            <Route path="/partner/mentorship" element={<ProtectedRoute allowedRoles={PARTNER_ROLES}><PartnerDashboard mode="mentorship" /></ProtectedRoute>} />
            <Route path="/partner/messages" element={<ProtectedRoute allowedRoles={PARTNER_ROLES}><PartnerDashboard mode="messages" /></ProtectedRoute>} />

            {/* Incubation Admin & Super Admin Portal */}
            <Route path="/admin/overview" element={<ProtectedRoute allowedRoles={ADMIN_ROLES}><AdminDashboard mode="overview" /></ProtectedRoute>} />
            <Route path="/admin/projects" element={<ProtectedRoute allowedRoles={ADMIN_ROLES}><AdminDashboard mode="projects" /></ProtectedRoute>} />
            <Route path="/admin/partners" element={<ProtectedRoute allowedRoles={ADMIN_ROLES}><AdminDashboard mode="partners" /></ProtectedRoute>} />
            <Route path="/admin/users" element={<ProtectedRoute allowedRoles={ADMIN_ROLES}><AdminDashboard mode="users" /></ProtectedRoute>} />
            <Route path="/admin/departments" element={<ProtectedRoute allowedRoles={ADMIN_ROLES}><AdminDashboard mode="departments" /></ProtectedRoute>} />
            <Route path="/admin/audit-logs" element={<ProtectedRoute allowedRoles={ADMIN_ROLES}><AdminDashboard mode="audit-logs" /></ProtectedRoute>} />
            <Route path="/admin/outbox" element={<ProtectedRoute allowedRoles={STAFF_ROLES}><NotificationsPage showOutboxOnly /></ProtectedRoute>} />
            <Route path="/admin/settings" element={<ProtectedRoute allowedRoles={ADMIN_ROLES}><AdminDashboard mode="settings" /></ProtectedRoute>} />

            {/* Shared Authenticated Routes */}
            <Route path="/notifications" element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>} />
            <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
          <DemoRoleSwitcher />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}

export default App;
