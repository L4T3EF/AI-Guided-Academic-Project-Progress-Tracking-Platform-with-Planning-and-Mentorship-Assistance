import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  Calendar,
  Clock,
  User,
  Plus,
  Sparkles,
  AlertOctagon,
  ShieldCheck,
  AlertTriangle,
  MessageSquare,
  ListTodo,
  TrendingUp,
  Activity,
  Edit2,
  Trash2,
  X,
  Star,
  CheckCircle2,
  Sliders
} from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import RiskBadge from '../components/common/RiskBadge';
import ProgressBar from '../components/common/ProgressBar';

export default function ProjectDetailPage() {
  const { id } = useParams();
  const { user, isMentor, isStudent } = useAuth();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState('');
  const [activeTab, setActiveTab] = useState('milestones');

  const [showMilestoneModal, setShowMilestoneModal] = useState(false);
  const [editingMilestone, setEditingMilestone] = useState(null);
  const [milestoneForm, setMilestoneForm] = useState({
    title: '',
    description: '',
    deadline: '',
    priority: 'Medium',
    weight: 1.0,
    completion_percentage: 0
  });

  const [feedbackText, setFeedbackText] = useState('');
  const [feedbackRating, setFeedbackRating] = useState(5);
  const [selectedMilestoneForFeedback, setSelectedMilestoneForFeedback] = useState('');
  const [submittingFeedback, setSubmittingFeedback] = useState(false);

  const fetchProjectDetail = async () => {
    try {
      const res = await api.get(`/projects/${id}`);
      setProject(res.data.project);
      setPageError('');
    } catch (err) {
      console.error('Failed to load project details', err);
      setPageError(err.response?.data?.error || 'Could not load project details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProjectDetail();
  }, [id]);

  const handleProgressSliderChange = async (milestoneId, newPercentage) => {
    try {
      const res = await api.patch(`/milestones/${milestoneId}/progress`, {
        completion_percentage: newPercentage
      });
      setProject((prev) => ({
        ...prev,
        progress: res.data.project_progress,
        risk_level: res.data.project_risk,
        status: res.data.project_status,
        milestones: prev.milestones.map((m) =>
          m.id === milestoneId ? res.data.milestone : m
        )
      }));
    } catch (err) {
      console.error('Failed to update progress', err);
      setPageError(err.response?.data?.error || 'Could not update milestone progress.');
    }
  };

  const openAddMilestone = () => {
    setEditingMilestone(null);
    setMilestoneForm({
      title: '',
      description: '',
      deadline: project?.deadline || '',
      priority: 'Medium',
      weight: 1.0,
      completion_percentage: 0
    });
    setShowMilestoneModal(true);
  };

  const openEditMilestone = (m) => {
    setEditingMilestone(m);
    setMilestoneForm({
      title: m.title,
      description: m.description || '',
      deadline: m.deadline,
      priority: m.priority,
      weight: m.weight,
      completion_percentage: m.completion_percentage
    });
    setShowMilestoneModal(true);
  };

  const handleSaveMilestone = async (e) => {
    e.preventDefault();
    try {
      if (editingMilestone) {
        await api.put(`/milestones/${editingMilestone.id}`, milestoneForm);
      } else {
        await api.post('/milestones', {
          project_id: project.id,
          ...milestoneForm
        });
      }
      setShowMilestoneModal(false);
      fetchProjectDetail();
    } catch (err) {
      setPageError(err.response?.data?.error || 'Failed to save milestone. Check the inputs.');
    }
  };

  const handleDeleteMilestone = async (milestoneId) => {
    if (!window.confirm('Delete this milestone?')) return;
    try {
      await api.delete(`/milestones/${milestoneId}`);
      fetchProjectDetail();
    } catch (err) {
      setPageError(err.response?.data?.error || 'Failed to delete milestone.');
    }
  };

  const handlePostFeedback = async (e) => {
    e.preventDefault();
    if (!feedbackText.trim()) return;

    setSubmittingFeedback(true);
    try {
      await api.post('/mentor/feedback', {
        project_id: project.id,
        milestone_id: selectedMilestoneForFeedback ? parseInt(selectedMilestoneForFeedback) : null,
        comment: feedbackText,
        rating: feedbackRating
      });
      setFeedbackText('');
      setSelectedMilestoneForFeedback('');
      fetchProjectDetail();
    } catch (err) {
      setPageError(err.response?.data?.error || 'Failed to submit feedback.');
    } finally {
      setSubmittingFeedback(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (!project) {
    return (
      <div className="p-12 text-center text-slate-500">
        {pageError || 'Project not found or unauthorized.'}
      </div>
    );
  }

  let riskMeta = { reasons: [], recommendations: [], expected_progress: 0, progress_lag: 0, days_remaining: 0, overdue_count: 0 };
  if (project.risk_reasons) {
    try {
      riskMeta = JSON.parse(project.risk_reasons);
    } catch (e) {
      riskMeta.reasons = [project.risk_reasons];
    }
  }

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
          <div className="flex items-center gap-2 text-xs text-slate-500 mb-1">
            <Link to="/projects" className="hover:underline">Projects</Link>
            <span>/</span>
            <span className="text-slate-800 font-medium truncate max-w-xs">{project.title}</span>
          </div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">{project.title}</h1>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <Link
            to={`/ai-mentor?project_id=${project.id}`}
            className="px-3.5 py-2 text-xs font-bold bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-xl shadow-md shadow-blue-600/20 hover:from-blue-700 hover:to-indigo-700 transition-all flex items-center gap-1.5"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>AI Project Advisor</span>
          </Link>
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-sm space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-1 text-xs font-bold uppercase tracking-wider bg-blue-50 text-blue-700 rounded-lg">
              {project.domain || 'Academic Research'}
            </span>
            <span className="px-2.5 py-1 text-xs font-semibold rounded-lg bg-slate-100 text-slate-700">
              Status: {project.status}
            </span>
            <RiskBadge level={project.risk_level} size="md" />
          </div>

          <div className="flex items-center gap-4 text-xs text-slate-500">
            <div className="flex items-center gap-1.5">
              <Calendar className="w-4 h-4 text-slate-400" />
              <span>{project.start_date} &rarr; <strong>{project.deadline}</strong></span>
            </div>
            <div className="flex items-center gap-1.5">
              <User className="w-4 h-4 text-slate-400" />
              <span>Mentor: <strong>{project.mentor ? project.mentor.name : 'Unassigned'}</strong></span>
            </div>
          </div>
        </div>

        {project.description && (
          <p className="text-xs text-slate-600 leading-relaxed bg-slate-50/70 p-3.5 rounded-xl border border-slate-100">
            {project.description}
          </p>
        )}

        <div className="pt-1">
          <ProgressBar
            progress={project.progress}
            riskLevel={project.risk_level}
            status={project.status}
            size="lg"
          />
        </div>
      </div>

      {pageError && (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {pageError}
        </div>
      )}

      <div className="flex items-center gap-2 border-b border-slate-200 pb-2">
        <button
          onClick={() => setActiveTab('milestones')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all flex items-center gap-1.5 ${
            activeTab === 'milestones'
              ? 'bg-blue-600 text-white shadow-sm'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          <ListTodo className="w-4 h-4" />
          <span>Milestones ({project.milestones?.length || 0})</span>
        </button>

        <button
          onClick={() => setActiveTab('risk')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all flex items-center gap-1.5 ${
            activeTab === 'risk'
              ? 'bg-blue-600 text-white shadow-sm'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          <AlertOctagon className="w-4 h-4" />
          <span>Risk & Health Analysis</span>
        </button>

        <button
          onClick={() => setActiveTab('feedback')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all flex items-center gap-1.5 ${
            activeTab === 'feedback'
              ? 'bg-blue-600 text-white shadow-sm'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          <MessageSquare className="w-4 h-4" />
          <span>Mentor Feedback ({project.feedbacks?.length || 0})</span>
        </button>

        <button
          onClick={() => setActiveTab('activity')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all flex items-center gap-1.5 ${
            activeTab === 'activity'
              ? 'bg-blue-600 text-white shadow-sm'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          <Activity className="w-4 h-4" />
          <span>Activity Timeline</span>
        </button>
      </div>

      {activeTab === 'milestones' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-xs text-slate-500">
              Adjust milestone completion % below using the sliders. Project progress and risk calculate automatically.
            </p>
            <div className="flex items-center gap-2">
              <Link
                to={`/ai-mentor?project_id=${project.id}&mode=recommend`}
                className="px-3 py-1.5 text-xs font-semibold rounded-xl bg-indigo-50 text-indigo-700 hover:bg-indigo-100 transition-colors flex items-center gap-1"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>AI Milestone Generator</span>
              </Link>
              {isStudent && (
                <button
                  onClick={openAddMilestone}
                  className="px-3.5 py-1.5 text-xs font-bold rounded-xl bg-blue-600 hover:bg-blue-500 text-white shadow-sm transition-all flex items-center gap-1"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>Add Milestone</span>
                </button>
              )}
            </div>
          </div>

          <div className="space-y-3">
            {project.milestones && project.milestones.length > 0 ? (
              project.milestones.map((m, idx) => (
                <div
                  key={m.id}
                  className="bg-white rounded-2xl border border-slate-200/80 p-4 shadow-sm hover:border-slate-300 transition-all space-y-3"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-xs font-bold text-slate-400">#{idx + 1}</span>
                        <h3 className="text-sm font-bold text-slate-900">{m.title}</h3>
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${priorityColor(m.priority)}`}>
                          {m.priority}
                        </span>
                        <span className="text-[10px] font-medium text-slate-500 bg-slate-100 px-2 py-0.5 rounded-full">
                          Weight: {m.weight}x
                        </span>
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                          m.status === 'Completed' ? 'bg-emerald-100 text-emerald-800' :
                          m.status === 'Delayed' ? 'bg-rose-100 text-rose-800' :
                          m.status === 'In Progress' ? 'bg-blue-100 text-blue-800' : 'bg-slate-100 text-slate-600'
                        }`}>
                          {m.status}
                        </span>
                      </div>
                      {m.description && (
                        <p className="text-xs text-slate-500">{m.description}</p>
                      )}
                    </div>

                    {isStudent && (
                      <div className="flex items-center gap-2 shrink-0">
                        <button
                          onClick={() => openEditMilestone(m)}
                          title="Edit Milestone"
                          className="p-1.5 text-slate-400 hover:text-blue-600 hover:bg-slate-100 rounded-lg transition-colors"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleDeleteMilestone(m.id)}
                          title="Delete Milestone"
                          className="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    )}
                  </div>

                  <div className="pt-2 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div className="flex items-center gap-2 text-xs text-slate-500">
                      <Clock className="w-3.5 h-3.5 text-slate-400" />
                      <span>Target Deadline: <strong className="text-slate-800">{m.deadline}</strong></span>
                    </div>

                    <div className="flex items-center gap-3 w-full sm:w-72">
                      <span className="text-xs font-semibold text-slate-600 shrink-0">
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
                            onChange={(e) => handleProgressSliderChange(m.id, parseFloat(e.target.value))}
                            className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                          />
                          <button
                            onClick={() => handleProgressSliderChange(m.id, 100)}
                            title="Mark Complete (100%)"
                            className="text-[11px] font-bold text-emerald-600 hover:text-emerald-700 shrink-0 px-2 py-0.5 rounded bg-emerald-50 hover:bg-emerald-100 transition-colors"
                          >
                            Complete
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div className="p-8 text-center bg-white rounded-2xl border border-slate-200 text-xs text-slate-400">
                No milestones added yet. Click 'Add Milestone' or 'AI Milestone Generator' to create your roadmap.
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'risk' && (
        <div className="space-y-5">
          <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-sm space-y-6">
            <div className="flex items-center justify-between pb-4 border-b border-slate-100">
              <div>
                <h2 className="text-base font-bold text-slate-900">Automated Risk Diagnostic Engine</h2>
                <p className="text-xs text-slate-500">Real-time analysis factoring milestone velocity, overdue deliverables, and schedule lag</p>
              </div>
              <RiskBadge level={project.risk_level} size="lg" />
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-100">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Expected Pace</span>
                <p className="text-xl font-bold text-slate-800 mt-1">{riskMeta.expected_progress || 0}%</p>
                <span className="text-[10px] text-slate-500">Linear schedule target</span>
              </div>
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-100">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Actual Progress</span>
                <p className="text-xl font-bold text-blue-600 mt-1">{project.progress}%</p>
                <span className="text-[10px] text-slate-500">Weighted milestone total</span>
              </div>
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-100">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Velocity Lag</span>
                <p className={`text-xl font-bold mt-1 ${riskMeta.progress_lag > 15 ? 'text-rose-600' : 'text-slate-800'}`}>
                  {riskMeta.progress_lag || 0}%
                </p>
                <span className="text-[10px] text-slate-500">Behind target schedule</span>
              </div>
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-100">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Days Remaining</span>
                <p className="text-xl font-bold text-slate-800 mt-1">{riskMeta.days_remaining}d</p>
                <span className="text-[10px] text-slate-500">Until final submission</span>
              </div>
            </div>

            <div className="space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4 text-amber-500" />
                <span>Identified Risk Causes</span>
              </h3>
              <div className="space-y-2">
                {riskMeta.reasons && riskMeta.reasons.map((r, i) => (
                  <div key={i} className="p-3 rounded-xl bg-amber-50/60 border border-amber-200 text-amber-900 text-xs flex items-start gap-2">
                    <span className="font-bold text-amber-700 shrink-0">&bull;</span>
                    <span>{r}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-emerald-600" />
                <span>Recommended Remediation Actions</span>
              </h3>
              <div className="space-y-2">
                {riskMeta.recommendations && riskMeta.recommendations.map((rec, i) => (
                  <div key={i} className="p-3 rounded-xl bg-emerald-50/60 border border-emerald-200 text-emerald-900 text-xs flex items-start gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                    <span>{rec}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
      {activeTab === 'feedback' && (
        <div className="space-y-5">
          {isMentor && (
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-4">
              <h3 className="text-sm font-bold text-slate-900">Post Official Faculty Feedback</h3>
              <form onSubmit={handlePostFeedback} className="space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-bold text-slate-600 uppercase tracking-wider mb-1">
                      Tag Specific Milestone (Optional)
                    </label>
                    <select
                      value={selectedMilestoneForFeedback}
                      onChange={(e) => setSelectedMilestoneForFeedback(e.target.value)}
                      className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-slate-800 bg-white"
                    >
                      <option value="">General Project Feedback</option>
                      {project.milestones?.map((m) => (
                        <option key={m.id} value={m.id}>{m.title}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-600 uppercase tracking-wider mb-1">
                      Rating
                    </label>
                    <div className="flex items-center gap-2 pt-1">
                      {[1, 2, 3, 4, 5].map((s) => (
                        <button
                          type="button"
                          key={s}
                          onClick={() => setFeedbackRating(s)}
                          className="text-amber-400 hover:scale-110 transition-transform"
                        >
                          <Star className={`w-5 h-5 ${s <= feedbackRating ? 'fill-amber-400 text-amber-400' : 'text-slate-200'}`} />
                        </button>
                      ))}
                      <span className="text-xs font-bold text-slate-600 ml-1">{feedbackRating} / 5</span>
                    </div>
                  </div>
                </div>

                <div>
                  <textarea
                    required
                    rows="3"
                    placeholder="Write guidance, critiques, or approvals..."
                    value={feedbackText}
                    onChange={(e) => setFeedbackText(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-xs text-slate-800 placeholder-slate-400 focus:ring-2 focus:ring-blue-500 focus:outline-none"
                  />
                </div>

                <button
                  type="submit"
                  disabled={submittingFeedback}
                  className="px-4 py-2 text-xs font-bold bg-blue-600 hover:bg-blue-500 text-white rounded-xl shadow-md disabled:opacity-60"
                >
                  {submittingFeedback ? 'Submitting...' : 'Submit Review'}
                </button>
              </form>
            </div>
          )}

          <div className="space-y-3">
            {project.feedbacks && project.feedbacks.length > 0 ? (
              project.feedbacks.map((f) => (
                <div key={f.id} className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div className="w-7 h-7 rounded-full bg-indigo-100 text-indigo-700 font-bold text-xs flex items-center justify-center">
                        {f.mentor_name ? f.mentor_name.charAt(0) : 'M'}
                      </div>
                      <span className="text-xs font-bold text-slate-900">{f.mentor_name}</span>
                      <span className="text-[11px] text-slate-400">&bull; {f.created_at ? f.created_at.split('T')[0] : ''}</span>
                    </div>
                    {f.rating && (
                      <div className="flex items-center gap-1 text-amber-400">
                        {[...Array(f.rating)].map((_, idx) => (
                          <Star key={idx} className="w-3.5 h-3.5 fill-amber-400 text-amber-400" />
                        ))}
                      </div>
                    )}
                  </div>
                  <p className="text-xs text-slate-700 leading-relaxed pl-9">
                    {f.comment}
                  </p>
                </div>
              ))
            ) : (
              <div className="p-8 text-center bg-white rounded-2xl border border-slate-200 text-xs text-slate-400">
                No feedback submitted yet. Mentors can post reviews directly from this tab.
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'activity' && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-slate-900">Project Audit Trail</h2>
          <div className="relative border-l-2 border-slate-100 ml-4 space-y-4 pl-4">
            {project.activity_logs && project.activity_logs.length > 0 ? (
              project.activity_logs.map((log) => (
                <div key={log.id} className="relative group">
                  <div className="absolute -left-[21px] top-1.5 w-2.5 h-2.5 rounded-full bg-blue-600 ring-4 ring-white" />
                  <div className="text-xs space-y-0.5">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-slate-900">{log.action}</span>
                      <span className="text-[10px] text-slate-400">{log.created_at ? log.created_at.replace('T', ' ').slice(0, 16) : ''}</span>
                    </div>
                    <p className="text-slate-600">{log.details}</p>
                  </div>
                </div>
              ))
            ) : (
              <p className="text-xs text-slate-400">No activity logs recorded yet.</p>
            )}
          </div>
        </div>
      )}

      {showMilestoneModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 animate-in fade-in zoom-in-95">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h3 className="text-base font-bold text-slate-900">
                {editingMilestone ? 'Edit Milestone' : 'Add New Milestone'}
              </h3>
              <button
                onClick={() => setShowMilestoneModal(false)}
                className="p-1 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveMilestone} className="space-y-4 mt-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                  Milestone Title *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. ROS2 Autopilot Velocity Controller"
                  value={milestoneForm.title}
                  onChange={(e) => setMilestoneForm({ ...milestoneForm, title: e.target.value })}
                  className="w-full px-3.5 py-2 rounded-xl border border-slate-300 text-xs text-slate-800 focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                  Deliverable Description
                </label>
                <textarea
                  rows="2"
                  placeholder="Specific objectives and deliverables for this milestone..."
                  value={milestoneForm.description}
                  onChange={(e) => setMilestoneForm({ ...milestoneForm, description: e.target.value })}
                  className="w-full px-3.5 py-2 rounded-xl border border-slate-300 text-xs text-slate-800 focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                    Target Deadline *
                  </label>
                  <input
                    type="date"
                    required
                    value={milestoneForm.deadline}
                    onChange={(e) => setMilestoneForm({ ...milestoneForm, deadline: e.target.value })}
                    className="w-full px-3.5 py-2 rounded-xl border border-slate-300 text-xs text-slate-800 focus:ring-2 focus:ring-blue-500 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                    Priority
                  </label>
                  <select
                    value={milestoneForm.priority}
                    onChange={(e) => setMilestoneForm({ ...milestoneForm, priority: e.target.value })}
                    className="w-full px-3.5 py-2 rounded-xl border border-slate-300 text-xs text-slate-800 bg-white"
                  >
                    <option value="Low">Low</option>
                    <option value="Medium">Medium</option>
                    <option value="High">High</option>
                    <option value="Urgent">Urgent</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                    Weight Multiplier (0.5 to 5.0)
                  </label>
                  <input
                    type="number"
                    step="0.5"
                    min="0.1"
                    max="10.0"
                    value={milestoneForm.weight}
                    onChange={(e) => setMilestoneForm({ ...milestoneForm, weight: parseFloat(e.target.value) })}
                    className="w-full px-3.5 py-2 rounded-xl border border-slate-300 text-xs text-slate-800"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                    Initial Completion % (0 - 100)
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={milestoneForm.completion_percentage}
                    onChange={(e) => setMilestoneForm({ ...milestoneForm, completion_percentage: parseFloat(e.target.value) })}
                    className="w-full px-3.5 py-2 rounded-xl border border-slate-300 text-xs text-slate-800"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-3 pt-3">
                <button
                  type="button"
                  onClick={() => setShowMilestoneModal(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 text-xs font-bold bg-blue-600 hover:bg-blue-500 text-white rounded-xl shadow-md"
                >
                  {editingMilestone ? 'Update Milestone' : 'Save Milestone'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
