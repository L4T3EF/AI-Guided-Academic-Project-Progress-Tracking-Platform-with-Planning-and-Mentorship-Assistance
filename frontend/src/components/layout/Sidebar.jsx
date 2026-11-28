import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  FolderKanban,
  CheckSquare,
  Sparkles,
  Bell,
  UserCheck,
  User,
  GraduationCap
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useNotifications } from '../../context/NotificationContext';

export default function Sidebar({ isOpen = false, onNavigate = () => {} }) {
  const { isMentor, isStudent } = useAuth();
  const { unreadCount } = useNotifications();

  const studentLinks = [
    { name: 'Dashboard', to: '/dashboard', icon: LayoutDashboard },
    { name: 'My Projects', to: '/projects', icon: FolderKanban },
    { name: 'Milestones', to: '/milestones', icon: CheckSquare },
    { name: 'AI Mentor', to: '/ai-mentor', icon: Sparkles, badge: 'Gemini' },
    { name: 'Notifications', to: '/notifications', icon: Bell, count: unreadCount },
    { name: 'Profile & Settings', to: '/profile', icon: User },
  ];

  const mentorLinks = [
    { name: 'Mentor Dashboard', to: '/mentor-dashboard', icon: LayoutDashboard },
    { name: 'Assigned Students', to: '/assigned-students', icon: UserCheck },
    { name: 'Review Projects', to: '/projects', icon: FolderKanban },
    { name: 'AI Mentor Hub', to: '/ai-mentor', icon: Sparkles, badge: 'Gemini' },
    { name: 'Notifications', to: '/notifications', icon: Bell, count: unreadCount },
    { name: 'Profile & Settings', to: '/profile', icon: User },
  ];

  const links = isMentor ? mentorLinks : studentLinks;

  return (
    <aside className={`fixed inset-y-0 left-0 z-50 w-64 bg-slate-900 text-slate-300 flex flex-col shrink-0 min-h-screen border-r border-slate-800 transition-transform duration-200 md:static md:z-auto md:translate-x-0 ${
      isOpen ? 'translate-x-0' : '-translate-x-full'
    }`}>
      <div className="h-16 flex items-center gap-3 px-6 border-b border-slate-800/80 bg-slate-950/40">
        <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-500 flex items-center justify-center text-white shadow-md shadow-blue-500/20">
          <GraduationCap className="w-5 h-5" />
        </div>
        <div>
          <span className="font-bold text-white text-base tracking-tight">AI-Track</span>
          <span className="block text-[10px] text-blue-400 font-medium tracking-wide uppercase">
            Academic Mentor
          </span>
        </div>
      </div>

      <nav className="flex-1 px-3 py-6 space-y-1.5 overflow-y-auto">
        <div className="px-3 pb-2 text-[11px] font-bold text-slate-500 uppercase tracking-wider">
          Navigation
        </div>
        {links.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onNavigate}
              className={({ isActive }) =>
                `flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-sm shadow-blue-600/30'
                    : 'text-slate-400 hover:text-white hover:bg-slate-800/60'
                }`
              }
            >
              <div className="flex items-center gap-3">
                <Icon className="w-4 h-4" />
                <span>{item.name}</span>
              </div>
              {item.badge && (
                <span className="px-1.5 py-0.5 text-[10px] font-bold bg-indigo-500/20 text-indigo-300 rounded border border-indigo-500/30">
                  {item.badge}
                </span>
              )}
              {item.count > 0 && (
                <span className="px-1.5 py-0.5 text-[10px] font-bold bg-rose-500 text-white rounded-full">
                  {item.count}
                </span>
              )}
            </NavLink>
          );
        })}
      </nav>

      <div className="p-4 border-t border-slate-800/80 bg-slate-950/30 m-3 rounded-xl border">
        <div className="flex items-center gap-2 text-xs font-semibold text-white mb-1">
          <Sparkles className="w-3.5 h-3.5 text-blue-400" />
          <span>AI Project Mentor</span>
        </div>
        <p className="text-[11px] text-slate-400 leading-relaxed">
          Project-aware chat, progress reviews, and milestone planning. Configure the backend API key for live Gemini responses.
        </p>
      </div>
    </aside>
  );
}
