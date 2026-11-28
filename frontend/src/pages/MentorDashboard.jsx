import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Users,
  FolderKanban,
  AlertOctagon,
  MessageSquare,
  Sparkles,
  ArrowRight,
  Star,
  CheckCircle2,
  Calendar,
  X
} from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import StatCard from '../components/common/StatCard';
import RiskBadge from '../components/common/RiskBadge';
import ProgressBar from '../components/common/ProgressBar';

export default function MentorDashboard() {
  const { user } = useAuth();
  const [projects, setProjects] = useState([]);
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState('');

  const [selectedProject, setSelectedProject] = useState(null);
  const [feedbackComment, setFeedbackComment] = useState('');
  const [feedbackRating, setFeedbackRating] = useState(5);
  const [submittingFeedback, setSubmittingFeedback] = useState(false);
  const [feedbackSuccess, setFeedbackSuccess] = useState('');
  const [feedbackError, setFeedbackError] = useState('');

  const fetchData = async () => {
    try {
      const [projRes, studRes] = await Promise.all([
        api.get('/mentor/projects'),
        api.get('/mentor/students')
      ]);
      setProjects(projRes.data.projects);
      setStudents(studRes.data.students);
      setPageError('');
    } catch (err) {
      console.error('Failed to load mentor dashboard data', err);
      setPageError(err.response?.data?.error || 'Could not load assigned projects and students.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleOpenFeedback = (project) => {
    setSelectedProject(project);
    setFeedbackComment('');
    setFeedbackRating(5);
    setFeedbackSuccess('');
    setFeedbackError('');
  };

  const handleSubmitFeedback = async (e) => {
    e.preventDefault();
    if (!selectedProject || !feedbackComment.trim()) return;

    setSubmittingFeedback(true);
    try {
      await api.post('/mentor/feedback', {
        project_id: selectedProject.id,
        comment: feedbackComment,
        rating: feedbackRating
      });
      setFeedbackSuccess('Feedback successfully sent to student!');
      setTimeout(() => {
        setSelectedProject(null);
        fetchData();
      }, 1200);
    } catch (err) {
      setFeedbackError(err.response?.data?.error || 'Failed to submit feedback.');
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

  const highRiskProjects = projects.filter(p => p.risk_level === 'HIGH');
  const avgProgress = projects.length > 0
    ? Math.round(projects.reduce((acc, p) => acc + p.progress, 0) / projects.length)
    : 0;

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-blue-950 text-white p-6 rounded-2xl shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 text-xs font-semibold mb-2">
            <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
            <span>Faculty Mentorship Portal</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight">Faculty Dashboard &bull; {user?.name}</h1>
          <p className="text-sm text-slate-300 mt-1">
            Review assigned student academic projects, diagnose velocity bottlenecks, and provide official feedback.
          </p>
        </div>
        <Link
          to="/ai-mentor"
          className="px-4 py-2.5 text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl transition-all shadow-md shadow-indigo-600/30 flex items-center gap-1.5 shrink-0 self-start sm:self-auto"
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>AI Academic Advisor</span>
        </Link>
      </div>

      {pageError && (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {pageError}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Assigned Students"
          value={students.length}
          subtitle="Supervised candidates"
          icon={Users}
          color="purple"
        />
        <StatCard
          title="Monitored Projects"
          value={projects.length}
          subtitle="Academic theses"
          icon={FolderKanban}
          color="blue"
        />
        <StatCard
          title="Average Progress"
          value={`${avgProgress}%`}
          subtitle="Cohort velocity"
          icon={CheckCircle2}
          color="green"
        />
        <StatCard
          title="High Risk Projects"
          value={highRiskProjects.length}
          subtitle={highRiskProjects.length > 0 ? "Intervention needed" : "All on track"}
          icon={AlertOctagon}
          color={highRiskProjects.length > 0 ? "red" : "green"}
        />
      </div>

      {/* High-Risk Projects Section */}
      {highRiskProjects.length > 0 && (
        <div className="bg-white rounded-2xl border border-rose-200 p-5 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-rose-700">
            <AlertOctagon className="w-5 h-5 text-rose-600" />
            <h2 className="text-sm font-bold uppercase tracking-wider">High-Risk Projects Requiring Urgent Review</h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {highRiskProjects.map((p) => (
              <div key={p.id} className="p-4 rounded-xl border border-rose-100 bg-rose-50/40 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">{p.title}</h3>
                    <p className="text-xs text-slate-600 mt-0.5">Student: <span className="font-semibold">{p.student_name}</span> ({p.student_email})</p>
                  </div>
                  <RiskBadge level={p.risk_level} size="sm" />
                </div>

                <ProgressBar progress={p.progress} riskLevel={p.risk_level} size="sm" />

                <div className="flex items-center justify-between pt-2 border-t border-rose-100 text-xs">
                  <span className="text-slate-500 font-medium">Deadline: {p.deadline}</span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleOpenFeedback(p)}
                      className="px-2.5 py-1 text-xs font-semibold rounded-lg bg-rose-600 hover:bg-rose-700 text-white transition-colors flex items-center gap-1"
                    >
                      <MessageSquare className="w-3 h-3" />
                      <span>Leave Feedback</span>
                    </button>
                    <Link
                      to={`/projects/${p.id}`}
                      className="px-2.5 py-1 text-xs font-semibold rounded-lg border border-slate-300 hover:bg-white text-slate-700 transition-colors"
                    >
                      Details &rarr;
                    </Link>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Table Section */}
      <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-800">Assigned Student Project Roster</h2>
            <p className="text-xs text-slate-500">Real-time status of all academic candidates under your supervision</p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 border-b border-slate-200 uppercase font-bold text-[10px] tracking-wider">
              <tr>
                <th className="py-3 px-4">Project & Student</th>
                <th className="py-3 px-4">Domain</th>
                <th className="py-3 px-4">Progress</th>
                <th className="py-3 px-4">Deadline</th>
                <th className="py-3 px-4">Risk Level</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-medium">
              {projects.map((p) => (
                <tr key={p.id} className="hover:bg-slate-50/80 transition-colors">
                  <td className="py-3 px-4">
                    <Link to={`/projects/${p.id}`} className="font-bold text-slate-900 hover:text-blue-600 block text-xs">
                      {p.title}
                    </Link>
                    <span className="text-[11px] text-slate-500">
                      Student: {p.student_name}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-slate-600">{p.domain || 'Engineering'}</td>
                  <td className="py-3 px-4 w-44">
                    <ProgressBar progress={p.progress} riskLevel={p.risk_level} size="sm" />
                  </td>
                  <td className="py-3 px-4 text-slate-600 font-mono text-[11px]">{p.deadline}</td>
                  <td className="py-3 px-4">
                    <RiskBadge level={p.risk_level} size="sm" />
                  </td>
                  <td className="py-3 px-4 text-right space-x-2">
                    <button
                      onClick={() => handleOpenFeedback(p)}
                      className="px-2.5 py-1 text-xs font-semibold rounded-lg bg-blue-50 text-blue-700 hover:bg-blue-100 transition-colors inline-flex items-center gap-1"
                    >
                      <MessageSquare className="w-3 h-3" />
                      <span>Feedback</span>
                    </button>
                    <Link
                      to={`/projects/${p.id}`}
                      className="px-2.5 py-1 text-xs font-semibold rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50 transition-colors inline-block"
                    >
                      View
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Feedback Modal */}
      {selectedProject && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 animate-in fade-in zoom-in-95">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div>
                <h3 className="text-base font-bold text-slate-900">Submit Faculty Feedback</h3>
                <p className="text-xs text-slate-500 truncate max-w-sm mt-0.5">{selectedProject.title}</p>
              </div>
              <button
                onClick={() => setSelectedProject(null)}
                className="p-1 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {feedbackSuccess && (
              <div className="my-3 p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                <span>{feedbackSuccess}</span>
              </div>
            )}
            {feedbackError && (
              <div role="alert" className="my-3 p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs">
                {feedbackError}
              </div>
            )}

            <form onSubmit={handleSubmitFeedback} className="space-y-4 mt-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                  Evaluation Rating
                </label>
                <div className="flex items-center gap-2">
                  {[1, 2, 3, 4, 5].map((star) => (
                    <button
                      type="button"
                      key={star}
                      onClick={() => setFeedbackRating(star)}
                      className="p-1 text-amber-400 hover:scale-110 transition-transform"
                    >
                      <Star className={`w-6 h-6 ${star <= feedbackRating ? 'fill-amber-400 text-amber-400' : 'text-slate-200'}`} />
                    </button>
                  ))}
                  <span className="text-xs font-bold text-slate-600 ml-2">{feedbackRating} / 5 Stars</span>
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1">
                  Official Faculty Feedback & Action Items
                </label>
                <textarea
                  required
                  rows="4"
                  value={feedbackComment}
                  onChange={(e) => setFeedbackComment(e.target.value)}
                  placeholder="Write specific feedback, identified technical blockers, or recommendations for the student..."
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-slate-800 placeholder-slate-400 text-xs focus:ring-2 focus:ring-blue-500 focus:outline-none"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setSelectedProject(null)}
                  className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submittingFeedback}
                  className="px-5 py-2 text-xs font-bold bg-blue-600 hover:bg-blue-500 text-white rounded-xl shadow-md disabled:opacity-60"
                >
                  {submittingFeedback ? 'Submitting...' : 'Post Feedback'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
