import React, { useEffect, useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Bell,
  LogOut,
  Menu,
  X,
  LayoutDashboard,
  PlusCircle,
  FolderKanban,
  Activity,
  FlaskConical,
  Users,
  UserCircle,
  ClipboardCheck,
  Boxes,
  CalendarClock,
  FileBarChart,
  Compass,
  Star,
  Bookmark,
  Award,
  Handshake,
  MessageSquare,
  Building2,
  ShieldCheck,
  ScrollText,
  Settings,
  Mail,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../lib/api';
import { SeedsLogo } from './SeedsLogo';

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
}

export function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    apiRequest<{ unread_count: number }>('/notifications')
      .then((res) => setUnreadCount(res.unread_count || 0))
      .catch(() => {});
  }, [user]);

  if (!user) return null;

  const role = user.role_name;

  let navItems: NavItem[] = [];
  if (role === 'STUDENT') {
    navItems = [
      { to: '/student/overview', label: 'Overview', icon: LayoutDashboard },
      { to: '/student/submit', label: 'Submit New Idea', icon: PlusCircle },
      { to: '/student/projects', label: 'My Projects', icon: FolderKanban },
      { to: '/student/tracking', label: 'Project Tracking', icon: Activity },
      { to: '/student/lab-requests', label: 'Lab Requests', icon: FlaskConical },
      { to: '/student/mentor-connect', label: 'Mentor Connect', icon: Users },
      { to: '/notifications', label: 'Notifications', icon: Bell },
      { to: '/profile', label: 'Profile', icon: UserCircle },
    ];
  } else if (role === 'FACULTY' || role === 'LAB_ADMIN') {
    navItems = [
      { to: '/faculty/overview', label: 'Overview', icon: LayoutDashboard },
      { to: '/faculty/review-queue', label: 'Proposal Review Queue', icon: ClipboardCheck },
      { to: '/faculty/projects', label: 'Project Management', icon: FolderKanban },
      { to: '/faculty/lab-requests', label: 'Lab Requests', icon: FlaskConical },
      { to: '/faculty/equipment', label: 'Equipment Inventory', icon: Boxes },
      { to: '/faculty/scheduling', label: 'Lab Scheduling', icon: CalendarClock },
      { to: '/faculty/teams', label: 'Student Teams', icon: Users },
      { to: '/faculty/reports', label: 'Reports & Outbox', icon: FileBarChart },
      { to: '/notifications', label: 'Notifications', icon: Bell },
    ];
  } else if (role === 'MSME_PARTNER' || role === 'NGO_PARTNER') {
    navItems = [
      { to: '/partner/overview', label: 'Overview', icon: LayoutDashboard },
      { to: '/partner/explore', label: 'Explore Innovations', icon: Compass },
      { to: '/partner/featured', label: 'Featured Projects', icon: Star },
      { to: '/partner/saved', label: 'Saved Projects', icon: Bookmark },
      { to: '/partner/evaluations', label: 'Evaluations', icon: Award },
      { to: '/partner/collaborations', label: 'Collaboration Requests', icon: Handshake },
      { to: '/partner/mentorship', label: 'Mentorship', icon: Users },
      { to: '/partner/messages', label: 'Messages', icon: MessageSquare },
      { to: '/profile', label: 'Profile', icon: UserCircle },
    ];
  } else {
    navItems = [
      { to: '/admin/overview', label: 'Incubation Overview', icon: LayoutDashboard },
      { to: '/admin/projects', label: 'All Projects', icon: FolderKanban },
      { to: '/admin/partners', label: 'Partner Verification', icon: ShieldCheck },
      { to: '/admin/users', label: 'User & Faculty Mgmt', icon: Users },
      { to: '/admin/departments', label: 'Departments', icon: Building2 },
      { to: '/faculty/equipment', label: 'Equipment Inventory', icon: Boxes },
      { to: '/faculty/lab-requests', label: 'Lab Allocations', icon: FlaskConical },
      { to: '/admin/audit-logs', label: 'Audit Logs', icon: ScrollText },
      { to: '/admin/outbox', label: 'Email Outbox', icon: Mail },
      { to: '/admin/settings', label: 'System Settings', icon: Settings },
    ];
  }

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen flex bg-[#F7F9F6]">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-[#064E3B] text-white flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-emerald-800/70">
          <Link to="/" className="block">
            <SeedsLogo light />
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden text-emerald-200 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="px-4 py-3 border-b border-emerald-800/60 bg-[#124734]/70">
          <div className="text-[11px] font-bold uppercase tracking-wider text-emerald-300">
            {user.role_display}
          </div>
          <div className="text-sm font-semibold text-white truncate mt-0.5">{user.full_name}</div>
          <div className="text-[11px] text-emerald-200/80 truncate">{user.email}</div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center justify-between rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-[#16865B] text-white shadow-sm'
                      : 'text-emerald-100/85 hover:bg-emerald-900/60 hover:text-white'
                  }`
                }
              >
                <span className="flex items-center gap-2.5 truncate">
                  <Icon className="h-4 w-4 shrink-0" />
                  <span className="truncate">{item.label}</span>
                </span>
                {item.to === '/notifications' && unreadCount > 0 && (
                  <span className="rounded-full bg-[#F59E0B] px-1.5 py-0.5 text-[10px] font-bold text-slate-900">
                    {unreadCount}
                  </span>
                )}
              </NavLink>
            );
          })}
        </nav>

        <div className="p-3 border-t border-emerald-800/70">
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium text-emerald-100 hover:bg-emerald-900/70 hover:text-white transition-colors"
          >
            <LogOut className="h-4 w-4" />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-slate-200 px-4 sm:px-6 py-3 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <div className="text-xs font-bold uppercase tracking-wider text-[#16865B] truncate">
                V.R. Siddhartha Deemed to be University
              </div>
              <div className="text-sm font-bold text-slate-900 truncate">
                SEEDS &mdash; Student Entrepreneurship and Education Development System
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <Link
              to="/showcase"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Compass className="h-3.5 w-3.5 text-[#16865B]" />
              <span>Public Showcase</span>
            </Link>
            <Link
              to="/notifications"
              className="relative rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50"
              title="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 h-4 min-w-[16px] rounded-full bg-[#F59E0B] px-1 text-[10px] font-bold text-slate-900 flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
