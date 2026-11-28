import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  FolderKanban,
  CheckCircle2,
  Clock,
  AlertTriangle,
  TrendingUp,
  Sparkles,
  ArrowRight,
  Calendar,
  AlertOctagon,
  ChevronRight,
  ListTodo
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend
} from 'recharts';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import StatCard from '../components/common/StatCard';
import ProgressBar from '../components/common/ProgressBar';
import RiskBadge from '../components/common/RiskBadge';

export default function StudentDashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchDashboardData = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get('/projects/dashboard-stats');
      setStats(res.data);
    } catch (err) {
      console.error('Error fetching dashboard stats', err);
      setError(err.response?.data?.error || 'Could not load dashboard statistics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (error && !stats) {
    return (
      <div className="space-y-4 rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
        <p role="alert" className="text-sm">{error}</p>
        <button onClick={fetchDashboardData} className="rounded-lg bg-rose-700 px-4 py-2 text-xs font-bold text-white">
          Retry
        </button>
      </div>
    );
  }

  const riskData = stats?.risk_distribution ? [
    { name: 'Low Risk', value: stats.risk_distribution.LOW, color: '#10b981' },
    { name: 'Medium Risk', value: stats.risk_distribution.MEDIUM, color: '#f59e0b' },
    { name: 'High Risk', value: stats.risk_distribution.HIGH, color: '#f43f5e' },
  ].filter(d => d.value > 0) : [];

  const highRiskCount = stats?.risk_distribution?.HIGH || 0;

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-gradient-to-r from-blue-900 via-indigo-900 to-slate-900 text-white p-6 rounded-2xl shadow-sm">
        <div>
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-blue-500/20 text-blue-300 text-xs font-semibold mb-2">
            <Sparkles className="w-3 h-3 text-blue-400" />
            <span>AI Academic Tracker</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight">Welcome back, {user?.name}!</h1>
          <p className="text-sm text-slate-300 mt-1">
            Here is your real-time academic project progress, milestone velocity, and risk diagnosis.
          </p>
        </div>
        <div className="flex items-center gap-3 shrink-0">
          <Link
            to="/projects"
            className="px-4 py-2 text-xs font-bold bg-white text-slate-900 rounded-xl hover:bg-slate-100 transition-colors shadow-sm"
          >
            Manage Projects
          </Link>
          <Link
            to="/ai-mentor"
            className="px-4 py-2 text-xs font-bold bg-blue-600 hover:bg-blue-500 text-white rounded-xl transition-all shadow-md shadow-blue-600/30 flex items-center gap-1.5"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>AI Mentor</span>
          </Link>
        </div>
      </div>

      {/* High-Risk Project Alert Banner */}
      {highRiskCount > 0 && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 flex items-start gap-3 shadow-sm">
          <AlertOctagon className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
          <div className="flex-1 text-xs">
            <span className="font-bold text-sm block">Critical Attention Required: {highRiskCount} High-Risk Project(s)</span>
            One or more projects has overdue milestones or significant schedule lag. Consult your mentor or ask the AI Mentor for an emergency recovery plan.
          </div>
          <Link
            to="/projects?risk_level=HIGH"
            className="text-xs font-bold text-rose-700 hover:text-rose-900 underline shrink-0 mt-0.5"
          >
            View High Risk Projects &rarr;
          </Link>
        </div>
      )}

      {/* KPI Metric Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total Projects"
          value={stats?.total_projects || 0}
          subtitle={`${stats?.active_projects || 0} In Progress`}
          icon={FolderKanban}
          color="blue"
        />
        <StatCard
          title="Overall Progress"
          value={`${stats?.overall_progress || 0}%`}
          subtitle="Weighted completion"
          icon={TrendingUp}
          color="green"
        />
        <StatCard
          title="Pending Milestones"
          value={stats?.pending_milestones || 0}
          subtitle={`${stats?.completed_milestones || 0} Completed`}
          icon={ListTodo}
          color="purple"
        />
        <StatCard
          title="High Risk Projects"
          value={highRiskCount}
          subtitle={highRiskCount > 0 ? "Immediate review needed" : "All schedules healthy"}
          icon={AlertTriangle}
          color={highRiskCount > 0 ? "red" : "green"}
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-slate-800">Project Progress Overview</h2>
              <p className="text-xs text-slate-500">Completion percentage per active academic project</p>
            </div>
            <Link to="/projects" className="text-xs font-semibold text-blue-600 hover:text-blue-700">
              All Projects &rarr;
            </Link>
          </div>

          {stats?.project_progress_chart && stats.project_progress_chart.length > 0 ? (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.project_progress_chart} margin={{ top: 10, right: 10, left: -20, bottom: 25 }}>
                  <XAxis dataKey="title" tick={{ fontSize: 11 }} angle={-15} textAnchor="end" interval={0} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip
                    formatter={(val) => [`${val}%`, 'Progress']}
                    contentStyle={{ backgroundColor: '#1e293b', color: '#fff', borderRadius: '8px', fontSize: '12px' }}
                  />
                  <Bar dataKey="progress" fill="#2563eb" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-64 flex items-center justify-center text-xs text-slate-400">
              No projects created yet.
            </div>
          )}
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm flex flex-col">
          <h2 className="text-sm font-bold text-slate-800 mb-1">Project Risk Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">Health status breakdown</p>

          {riskData.length > 0 ? (
            <div className="h-56 w-full relative flex items-center justify-center flex-1">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={riskData}
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={80}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {riskData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend verticalAlign="bottom" height={36} iconSize={8} wrapperStyle={{ fontSize: '11px' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-56 flex items-center justify-center text-xs text-slate-400 flex-1">
              No project risk data available.
            </div>
          )}
        </div>
      </div>

      {/* Deadlines & Overdue */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-blue-600" />
              <h2 className="text-sm font-bold text-slate-800">Upcoming Deadlines (Next 7 Days)</h2>
            </div>
            <Link to="/milestones" className="text-xs font-semibold text-blue-600 hover:text-blue-700">
              Milestones &rarr;
            </Link>
          </div>

          {stats?.upcoming_deadlines && stats.upcoming_deadlines.length > 0 ? (
            <div className="space-y-3">
              {stats.upcoming_deadlines.map((m) => (
                <div key={m.id} className="p-3 rounded-xl border border-slate-100 bg-slate-50/60 hover:bg-slate-50 transition-colors flex items-center justify-between">
                  <div className="min-w-0 pr-3">
                    <p className="text-xs font-bold text-slate-800 truncate">{m.title}</p>
                    <p className="text-[11px] text-slate-500 truncate">{m.project_title}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <span className="inline-flex px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-100 text-amber-800">
                      {m.days_left === 0 ? 'Due Today' : `${m.days_left}d left`}
                    </span>
                    <p className="text-[10px] text-slate-400 mt-0.5">{m.deadline}</p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-8 text-center text-xs text-slate-400">
              <CheckCircle2 className="w-8 h-8 mx-auto text-emerald-400 mb-2" />
              No urgent deadlines due in the next 7 days!
            </div>
          )}
        </div>

        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-600" />
              <h2 className="text-sm font-bold text-slate-800">Overdue Milestones</h2>
            </div>
            <Link to="/milestones" className="text-xs font-semibold text-blue-600 hover:text-blue-700">
              Manage &rarr;
            </Link>
          </div>

          {stats?.overdue_milestones && stats.overdue_milestones.length > 0 ? (
            <div className="space-y-3">
              {stats.overdue_milestones.map((m) => (
                <div key={m.id} className="p-3 rounded-xl border border-rose-100 bg-rose-50/40 hover:bg-rose-50 transition-colors flex items-center justify-between">
                  <div className="min-w-0 pr-3">
                    <p className="text-xs font-bold text-slate-800 truncate">{m.title}</p>
                    <p className="text-[11px] text-slate-500 truncate">{m.project_title}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <span className="inline-flex px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-100 text-rose-800">
                      {m.days_overdue}d overdue
                    </span>
                    <p className="text-[10px] text-slate-400 mt-0.5">Due: {m.deadline}</p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-8 text-center text-xs text-slate-400">
              <CheckCircle2 className="w-8 h-8 mx-auto text-emerald-400 mb-2" />
              Great job! You have zero overdue milestones.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
