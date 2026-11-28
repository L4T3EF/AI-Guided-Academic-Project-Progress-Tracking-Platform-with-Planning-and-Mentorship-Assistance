import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckSquare,
  Clock,
  AlertTriangle,
  FolderKanban,
  CheckCircle2,
  Filter,
  Search,
  ExternalLink
} from 'lucide-react';
import api from '../services/api';
import StatCard from '../components/common/StatCard';
import ProgressBar from '../components/common/ProgressBar';
import { useAuth } from '../context/AuthContext';

export default function MilestonesPage() {
  const { isStudent } = useAuth();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [search, setSearch] = useState('');

  const fetchAllData = async () => {
    try {
      const res = await api.get('/projects');
      const allProjects = res.data.projects;
      const fullProjects = await Promise.all(
        allProjects.map(async (p) => {
          const detailRes = await api.get(`/projects/${p.id}`);
          return detailRes.data.project;
        })
      );
      setProjects(fullProjects);
    } catch (err) {
      console.error('Failed to load milestones', err);
      setPageError(err.response?.data?.error || 'Could not load milestones.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAllData();
  }, []);

  const handleSliderChange = async (milestoneId, newPercentage, projectId) => {
    try {
      const res = await api.patch(`/milestones/${milestoneId}/progress`, {
        completion_percentage: newPercentage
      });
      setPageError('');
      setProjects((prev) =>
        prev.map((proj) => {
          if (proj.id !== projectId) return proj;
          return {
            ...proj,
            progress: res.data.project_progress,
            risk_level: res.data.project_risk,
            status: res.data.project_status,
            milestones: proj.milestones.map((m) =>
              m.id === milestoneId
                ? res.data.milestone
                : m
            )
          };
        })
      );
    } catch (err) {
      console.error('Error updating milestone progress', err);
      setPageError(err.response?.data?.error || 'Could not update milestone progress.');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  // Flatten all milestones with project metadata
  let allMilestones = [];
  projects.forEach((p) => {
    if (p.milestones) {
      p.milestones.forEach((m) => {
        allMilestones.push({
          ...m,
          project_title: p.title,
          project_id: p.id,
          project_risk: p.risk_level
        });
      });
    }
  });

  // Apply filters
  if (statusFilter) {
    allMilestones = allMilestones.filter((m) => m.status === statusFilter);
  }
  if (priorityFilter) {
    allMilestones = allMilestones.filter((m) => m.priority === priorityFilter);
  }
  if (search) {
    const s = search.toLowerCase();
    allMilestones = allMilestones.filter(
      (m) => m.title.toLowerCase().includes(s) || m.project_title.toLowerCase().includes(s)
    );
  }

  const completedCount = allMilestones.filter((m) => m.completion_percentage >= 100).length;
  const delayedCount = allMilestones.filter((m) => m.status === 'Delayed').length;

  const priorityColor = (p) => {
    switch (p) {
      case 'Urgent': return 'bg-rose-100 text-rose-800 border-rose-200';
      case 'High': return 'bg-amber-100 text-amber-800 border-amber-200';
      case 'Medium': return 'bg-blue-100 text-blue-800 border-blue-200';
      default: return 'bg-slate-100 text-slate-700 border-slate-200';
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Milestone Management</h1>
          <p className="text-xs text-slate-500 mt-1">
            Global view and progress tracker across all academic deliverables
          </p>
        </div>
      </div>

      {pageError && (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {pageError}
        </div>
      )}

      {/* KPI Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard
          title="Total Milestones"
          value={allMilestones.length}
          subtitle="Tracked deliverables"
          icon={CheckSquare}
          color="blue"
        />
        <StatCard
          title="Completed"
          value={completedCount}
          subtitle="100% verified"
          icon={CheckCircle2}
          color="green"
        />
        <StatCard
          title="In Progress"
          value={allMilestones.length - completedCount - delayedCount}
          subtitle="Active sprints"
          icon={Clock}
          color="purple"
        />
        <StatCard
          title="Delayed / Overdue"
          value={delayedCount}
          subtitle={delayedCount > 0 ? "Requires attention" : "Zero delays"}
          icon={AlertTriangle}
          color={delayedCount > 0 ? "red" : "green"}
        />
      </div>

      {/* Search and Filters */}
      <div className="bg-white rounded-2xl border border-slate-200/80 p-4 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search milestone title or project name..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-4 py-2 rounded-xl border border-slate-200 text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 text-xs font-medium text-slate-700 bg-slate-50"
          >
            <option value="">All Statuses</option>
            <option value="In Progress">In Progress</option>
            <option value="Completed">Completed</option>
            <option value="Delayed">Delayed</option>
            <option value="Not Started">Not Started</option>
          </select>

          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 text-xs font-medium text-slate-700 bg-slate-50"
          >
            <option value="">All Priorities</option>
            <option value="Urgent">Urgent</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>
        </div>
      </div>

      {/* Milestones List */}
      <div className="space-y-3">
        {allMilestones.length > 0 ? (
          allMilestones.map((m) => (
            <div
              key={m.id}
              className="bg-white rounded-2xl border border-slate-200/80 p-4 shadow-sm hover:border-slate-300 transition-all space-y-3"
            >
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className="text-sm font-bold text-slate-900">{m.title}</h3>
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${priorityColor(m.priority)}`}>
                      {m.priority}
                    </span>
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                      m.status === 'Completed' ? 'bg-emerald-100 text-emerald-800' :
                      m.status === 'Delayed' ? 'bg-rose-100 text-rose-800' :
                      m.status === 'In Progress' ? 'bg-blue-100 text-blue-800' : 'bg-slate-100 text-slate-600'
                    }`}>
                      {m.status}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-500">
                    <FolderKanban className="w-3.5 h-3.5 text-blue-600" />
                    <span>Project: </span>
                    <Link to={`/projects/${m.project_id}`} className="font-semibold text-blue-600 hover:underline">
                      {m.project_title}
                    </Link>
                  </div>
                  {m.description && <p className="text-xs text-slate-500">{m.description}</p>}
                </div>

                <div className="text-right shrink-0">
                  <span className="text-xs text-slate-500 block">Deadline: <strong>{m.deadline}</strong></span>
                  <span className="text-[11px] text-slate-400">Weight: {m.weight}x</span>
                </div>
              </div>

              {/* Progress Slider */}
              <div className="pt-2 border-t border-slate-100 flex items-center justify-between gap-4">
                <div className="flex items-center gap-3 w-full sm:w-80">
                  <span className="text-xs font-semibold text-slate-600 shrink-0 w-8">
                    {Math.round(m.completion_percentage)}%
                  </span>
                  {isStudent && (
                    <>
                      <input
                        type="range"
                        min="0"
                        max="100"
                        step="5"
                        value={m.completion_percentage}
                        onChange={(e) => handleSliderChange(m.id, parseFloat(e.target.value), m.project_id)}
                        className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                      />
                      <button
                        onClick={() => handleSliderChange(m.id, 100, m.project_id)}
                        className="text-[10px] font-bold text-emerald-600 bg-emerald-50 hover:bg-emerald-100 px-2 py-0.5 rounded transition-colors"
                      >
                        100%
                      </button>
                    </>
                  )}
                </div>

                <Link
                  to={`/projects/${m.project_id}`}
                  className="text-xs font-bold text-slate-600 hover:text-blue-600 flex items-center gap-1 shrink-0"
                >
                  <span>Project Details</span>
                  <ExternalLink className="w-3 h-3" />
                </Link>
              </div>
            </div>
          ))
        ) : (
          <div className="bg-white rounded-2xl border border-slate-200/80 p-12 text-center text-xs text-slate-400">
            No milestones found matching the filters.
          </div>
        )}
      </div>
    </div>
  );
}
