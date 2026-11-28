import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Sparkles,
  Bot,
  Compass,
  FileText,
  Send,
  CheckCircle2,
  AlertTriangle,
  Lightbulb,
  ArrowRight,
  ListTodo,
  Copy,
  Check,
  AlertCircle,
  HelpCircle,
  Calendar,
  Layers
} from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import RiskBadge from '../components/common/RiskBadge';
import ProgressBar from '../components/common/ProgressBar';

export default function AIMentorPage() {
  const { isStudent } = useAuth();
  const [searchParams] = useSearchParams();
  const initialProjectId = searchParams.get('project_id');
  const initialMode = searchParams.get('mode') || 'chat';

  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState(initialProjectId || '');
  const [selectedProject, setSelectedProject] = useState(null);
  const [activeTab, setActiveTab] = useState(initialMode);
  const [aiStatus, setAiStatus] = useState({ configured: false, message: '' });
  const [aiError, setAiError] = useState('');

  // Mode 1: Diagnosis State
  const [diagnosis, setDiagnosis] = useState(null);
  const [loadingDiagnosis, setLoadingDiagnosis] = useState(false);

  // Mode 2: Milestone Roadmap State
  const [milestoneRecommendations, setMilestoneRecommendations] = useState([]);
  const [loadingRecommendations, setLoadingRecommendations] = useState(false);
  const [importingBatch, setImportingBatch] = useState(false);
  const [importSuccess, setImportSuccess] = useState('');

  // Mode 3: Contextual Chat State
  const [chatMessages, setChatMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [sendingChat, setSendingChat] = useState(false);

  // Mode 4: Weekly Report State
  const [weeklyReport, setWeeklyReport] = useState('');
  const [loadingReport, setLoadingReport] = useState(false);
  const [copiedReport, setCopiedReport] = useState(false);

  useEffect(() => {
    const fetchInitialData = async () => {
      try {
        const [projRes, statusRes] = await Promise.all([
          api.get('/projects'),
          api.get('/ai/status')
        ]);
        setProjects(projRes.data.projects);
        setAiStatus(statusRes.data);

        if (projRes.data.projects.length > 0) {
          const match = (initialProjectId
            ? projRes.data.projects.find((p) => p.id === parseInt(initialProjectId))
            : null) || projRes.data.projects[0];

          if (match) {
            setSelectedProjectId(match.id.toString());
            setSelectedProject(match);
          }
        }
      } catch (err) {
        console.error('Failed to initialize AI mentor page', err);
        setAiError(err.response?.data?.error || 'Could not load projects or AI configuration.');
      }
    };

    fetchInitialData();
  }, [initialProjectId]);

  const handleProjectSelect = (projectId) => {
    setSelectedProjectId(projectId);
    const p = projects.find((proj) => proj.id === parseInt(projectId));
    setSelectedProject(p || null);
    setDiagnosis(null);
    setMilestoneRecommendations([]);
    setChatMessages([]);
    setWeeklyReport('');
  };

  const handleRunDiagnosis = async () => {
    if (!selectedProjectId) return;
    setLoadingDiagnosis(true);
    try {
      const res = await api.post('/ai/analyze-progress', { project_id: parseInt(selectedProjectId) });
      setDiagnosis(res.data);
      setAiError('');
    } catch (err) {
      setAiError(err.response?.data?.error || 'AI analysis failed. Verify Gemini API configuration.');
    } finally {
      setLoadingDiagnosis(false);
    }
  };

  const handleGenerateRecommendations = async () => {
    if (!selectedProject) return;
    setLoadingRecommendations(true);
    setImportSuccess('');
    try {
      const res = await api.post('/ai/recommend-milestones', {
        title: selectedProject.title,
        description: selectedProject.description || '',
        domain: selectedProject.domain || 'Computer Science',
        start_date: selectedProject.start_date || '',
        deadline: selectedProject.deadline || ''
      });
      setMilestoneRecommendations(res.data.recommendations || []);
      setAiError('');
    } catch (err) {
      setAiError(err.response?.data?.error || 'Failed to generate recommendations. Verify Gemini API configuration.');
    } finally {
      setLoadingRecommendations(false);
    }
  };

  const handleImportRecommendedMilestones = async () => {
    if (!selectedProjectId || milestoneRecommendations.length === 0) return;
    setImportingBatch(true);
    try {
      const formattedMilestones = milestoneRecommendations.map((m, idx) => {
        const offset = m.suggested_day_offset ?? (idx + 1) * 14;
        const targetDate = new Date(`${selectedProject.start_date}T00:00:00Z`);
        targetDate.setUTCDate(targetDate.getUTCDate() + offset);
        const projectDeadline = new Date(`${selectedProject.deadline}T00:00:00Z`);
        const deadline = targetDate > projectDeadline ? projectDeadline : targetDate;
        return {
          title: m.title,
          description: m.description,
          deadline: deadline.toISOString().split('T')[0],
          priority: m.priority || 'Medium',
          weight: m.weight || 1.5,
          completion_percentage: 0
        };
      });

      await api.post('/milestones/batch', {
        project_id: parseInt(selectedProjectId),
        milestones: formattedMilestones
      });

      setImportSuccess(`Successfully imported ${formattedMilestones.length} milestones directly into your SQLite project!`);
      setAiError('');
      setTimeout(() => setImportSuccess(''), 5000);
    } catch (err) {
      setAiError(err.response?.data?.error || 'Failed to import recommended milestones.');
    } finally {
      setImportingBatch(false);
    }
  };

  const handleSendMessage = async (e, message = inputMessage) => {
    e?.preventDefault();
    const userText = message.trim();
    if (!userText || sendingChat) return;

    setInputMessage('');
    const newHistory = [...chatMessages, { role: 'user', text: userText }];
    setChatMessages(newHistory);
    setSendingChat(true);
    setAiError('');

    try {
      const res = await api.post('/ai/chat', {
        project_id: selectedProjectId ? parseInt(selectedProjectId) : null,
        message: userText,
        history: chatMessages
      });
      setChatMessages((prev) => [...prev, { role: 'ai', text: res.data.reply }]);
      setAiError('');
    } catch (err) {
      setAiError(err.response?.data?.error || 'Could not get a response from Gemini.');
    } finally {
      setSendingChat(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!selectedProjectId) return;
    setLoadingReport(true);
    try {
      const res = await api.post('/ai/weekly-report', { project_id: parseInt(selectedProjectId) });
      setWeeklyReport(res.data.report_markdown);
      setAiError('');
    } catch (err) {
      setAiError(err.response?.data?.error || 'Failed to generate weekly report.');
    } finally {
      setLoadingReport(false);
    }
  };

  const handleCopyReport = () => {
    navigator.clipboard.writeText(weeklyReport)
      .then(() => {
        setCopiedReport(true);
        setTimeout(() => setCopiedReport(false), 2000);
      })
      .catch(() => setAiError('Could not copy the report. Check browser clipboard permissions.'));
  };
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-900 via-indigo-900 to-slate-900 text-white p-6 rounded-2xl shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-blue-500/20 text-blue-300 text-xs font-semibold mb-2">
              <Sparkles className="w-3.5 h-3.5 text-blue-400" />
              <span>Google Gemini AI Engine</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight">AI Academic Project Mentor</h1>
            <p className="text-sm text-slate-300 mt-1 max-w-2xl">
              Grounded in your real SQLite project data. Analyzes velocity, suggests immediate next tasks, generates milestone roadmaps, answers technical questions, and drafts weekly reports.
            </p>
          </div>

          {aiError && (
            <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
              {aiError}
            </div>
          )}

          {/* Project Selector Dropdown */}
          <div className="bg-slate-800/80 p-3 rounded-xl border border-slate-700/80 shrink-0 w-full sm:w-72">
            <label className="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">
              Active Project Context
            </label>
            <select
              value={selectedProjectId}
              onChange={(e) => handleProjectSelect(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-white text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Selected Project Quick Chip */}
        {selectedProject && (
          <div className="flex flex-wrap items-center gap-3 pt-3 border-t border-slate-800/80 text-xs">
            <span className="font-semibold text-slate-200">Domain: {selectedProject.domain}</span>
            <span className="text-slate-600">&bull;</span>
            <span className="text-slate-300">Progress: <strong>{selectedProject.progress}%</strong></span>
            <span className="text-slate-600">&bull;</span>
            <RiskBadge level={selectedProject.risk_level} size="sm" />
            <span className="text-slate-600">&bull;</span>
            <span className="text-slate-300">Target: <strong>{selectedProject.deadline}</strong></span>
          </div>
        )}
      </div>

      {/* API Key Status Notice */}
      {!aiStatus.configured && (
        <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
          <div className="space-y-1">
            <span className="font-bold text-sm block">Google Gemini API Key Notice</span>
            <p>
              To enable live Gemini responses, create a key in <a href="https://aistudio.google.com/apikey" target="_blank" rel="noreferrer" className="underline font-bold text-amber-800">Google AI Studio</a>, add it to <code>backend/.env</code> as <code>GEMINI_API_KEY=your_key</code>, then restart Flask. Keep the key on the backend; do not add it to frontend code.
            </p>
          </div>
        </div>
      )}

      {/* AI Navigation Tabs */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 pb-2">
        <button
          onClick={() => setActiveTab('diagnosis')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all flex items-center gap-1.5 ${
            activeTab === 'diagnosis'
              ? 'bg-blue-600 text-white shadow-sm'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          <Lightbulb className="w-4 h-4" />
          <span>Progress Diagnosis & Next Task</span>
        </button>

        <button
          onClick={() => setActiveTab('recommend')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all flex items-center gap-1.5 ${
            activeTab === 'recommend'
              ? 'bg-blue-600 text-white shadow-sm'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          <Compass className="w-4 h-4" />
          <span>Milestone Roadmap Generator</span>
        </button>

        <button
          onClick={() => setActiveTab('chat')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all flex items-center gap-1.5 ${
            activeTab === 'chat'
              ? 'bg-blue-600 text-white shadow-sm'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          <Bot className="w-4 h-4" />
          <span>Contextual Project Q&A</span>
        </button>

        <button
          onClick={() => setActiveTab('report')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all flex items-center gap-1.5 ${
            activeTab === 'report'
              ? 'bg-blue-600 text-white shadow-sm'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          <FileText className="w-4 h-4" />
          <span>Weekly Report Generator</span>
        </button>
      </div>

      {/* MODE 1: PROGRESS DIAGNOSIS & NEXT TASK */}
      {activeTab === 'diagnosis' && (
        <div className="space-y-4">
          <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-sm space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-bold text-slate-900">AI Velocity & Bottleneck Diagnosis</h2>
                <p className="text-xs text-slate-500">
                  Gemini analyzes real progress, overdue deliverables, and prescribes your exact next task.
                </p>
              </div>
              <button
                onClick={handleRunDiagnosis}
                disabled={loadingDiagnosis || !selectedProjectId}
                className="px-5 py-2.5 rounded-xl font-bold text-xs bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white shadow-md shadow-blue-600/30 flex items-center gap-2 disabled:opacity-60 transition-all shrink-0"
              >
                <Sparkles className="w-4 h-4" />
                <span>{loadingDiagnosis ? 'Analyzing with Gemini...' : 'Run AI Analysis'}</span>
              </button>
            </div>

            {diagnosis ? (
              <div className="space-y-5 pt-4 border-t border-slate-100">
                {/* 1. Next Task Highlight Box */}
                <div className="p-5 rounded-2xl bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 space-y-2">
                  <div className="flex items-center gap-2 text-blue-800 font-bold text-xs uppercase tracking-wider">
                    <ArrowRight className="w-4 h-4 text-blue-600" />
                    <span>Immediate Next Task To Execute Today</span>
                  </div>
                  <p className="text-base font-bold text-slate-900 leading-snug">
                    {diagnosis.suggested_next_task}
                  </p>
                </div>

                {/* 2. Overall Assessment */}
                <div className="space-y-1">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">Overall Progress Assessment</h3>
                  <p className="text-xs text-slate-600 leading-relaxed bg-slate-50 p-3.5 rounded-xl border border-slate-100">
                    {diagnosis.overall_assessment}
                  </p>
                </div>

                {/* 3. Identified Delays */}
                <div className="space-y-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-rose-700 flex items-center gap-1.5">
                    <AlertTriangle className="w-4 h-4 text-rose-600" />
                    <span>Identified Delays & Bottlenecks</span>
                  </h3>
                  <div className="space-y-1.5">
                    {diagnosis.identified_delays_and_bottlenecks?.map((item, i) => (
                      <div key={i} className="p-3 rounded-xl bg-rose-50/60 border border-rose-200 text-rose-900 text-xs flex items-start gap-2">
                        <span className="font-bold text-rose-600 shrink-0">&bull;</span>
                        <span>{item}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* 4. Strategic Planning Advice */}
                <div className="space-y-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 flex items-center gap-1.5">
                    <Lightbulb className="w-4 h-4 text-amber-500" />
                    <span>Strategic Planning Suggestions</span>
                  </h3>
                  <div className="space-y-1.5">
                    {diagnosis.planning_advice?.map((item, i) => (
                      <div key={i} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-slate-800 text-xs flex items-start gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                        <span>{item}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* 5. Mentor Talking Points */}
                <div className="space-y-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-indigo-700 flex items-center gap-1.5">
                    <Bot className="w-4 h-4 text-indigo-600" />
                    <span>Recommended Discussion Points For Next Mentor Check-in</span>
                  </h3>
                  <div className="space-y-1.5">
                    {diagnosis.mentor_talking_points?.map((item, i) => (
                      <div key={i} className="p-3 rounded-xl bg-indigo-50/60 border border-indigo-200 text-indigo-900 text-xs flex items-start gap-2">
                        <span className="font-bold text-indigo-600 shrink-0">Q{i+1}:</span>
                        <span>{item}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="py-12 text-center text-xs text-slate-400">
                <Lightbulb className="w-10 h-10 mx-auto text-slate-300 mb-2" />
                Click 'Run AI Analysis' above to let Gemini diagnose your project velocity.
              </div>
            )}
          </div>
        </div>
      )}

      {/* MODE 2: MILESTONE ROADMAP GENERATOR */}
      {activeTab === 'recommend' && (
        <div className="space-y-4">
          <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-sm space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-bold text-slate-900">AI Milestone Roadmap Generator</h2>
                <p className="text-xs text-slate-500">
                  Automatically generate academic-grade sequential milestones with weights, deadlines, and deliverables.
                </p>
              </div>
              <button
                onClick={handleGenerateRecommendations}
                disabled={loadingRecommendations || !selectedProject}
                className="px-5 py-2.5 rounded-xl font-bold text-xs bg-indigo-600 hover:bg-indigo-500 text-white shadow-md shadow-indigo-600/30 flex items-center gap-2 disabled:opacity-60 transition-all shrink-0"
              >
                <Sparkles className="w-4 h-4" />
                <span>{loadingRecommendations ? 'Generating with Gemini...' : 'Generate Roadmap'}</span>
              </button>
            </div>

            {importSuccess && (
              <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                <span>{importSuccess}</span>
              </div>
            )}

            {milestoneRecommendations.length > 0 ? (
              <div className="space-y-4 pt-4 border-t border-slate-100">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-700">
                    Recommended {milestoneRecommendations.length} Sequential Milestones
                  </span>
                  {isStudent && (
                    <button
                      onClick={handleImportRecommendedMilestones}
                      disabled={importingBatch}
                      className="px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow-md shadow-emerald-600/20 transition-all flex items-center gap-1.5 disabled:opacity-60"
                    >
                      <CheckCircle2 className="w-4 h-4" />
                      <span>{importingBatch ? 'Importing into Database...' : 'Import All to Project'}</span>
                    </button>
                  )}
                </div>

                <div className="space-y-3">
                  {milestoneRecommendations.map((m, idx) => (
                    <div key={idx} className="p-4 rounded-xl border border-slate-200 bg-slate-50/60 hover:bg-slate-50 space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="w-6 h-6 rounded-full bg-indigo-100 text-indigo-700 font-bold text-xs flex items-center justify-center">
                            {idx + 1}
                          </span>
                          <h4 className="text-xs font-bold text-slate-900">{m.title}</h4>
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-indigo-100 text-indigo-800">
                            {m.priority}
                          </span>
                        </div>
                        <span className="text-[11px] font-medium text-slate-500">
                          Weight: <strong>{m.weight}x</strong>
                        </span>
                      </div>
                      <p className="text-xs text-slate-600 pl-8">{m.description}</p>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="py-12 text-center text-xs text-slate-400">
                <Compass className="w-10 h-10 mx-auto text-slate-300 mb-2" />
                Click 'Generate Roadmap' to have Gemini structure your project deliverables.
              </div>
            )}
          </div>
        </div>
      )}

      {/* MODE 3: CONTEXTUAL PROJECT Q&A CHAT */}
      {activeTab === 'chat' && (
        <div className="grid gap-4 xl:grid-cols-[minmax(0,1.55fr)_minmax(260px,0.8fr)]">
          <section className="min-w-0 bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-4">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-600 text-white flex items-center justify-center">
                  <Bot className="w-5 h-5" />
                </div>
                <div>
                  <h2 className="text-base font-bold text-slate-900">Project Mentor Chat</h2>
                  <p className="text-xs text-slate-500">Answers use the selected project's saved data.</p>
                </div>
              </div>
              <span className={`shrink-0 rounded-full px-2.5 py-1 text-[11px] font-semibold ${
                aiStatus.configured
                  ? 'bg-emerald-50 text-emerald-700'
                  : 'bg-amber-50 text-amber-800'
              }`}>
                {aiStatus.configured ? 'Gemini connected' : 'Setup required'}
              </span>
            </div>

            <div className="h-[min(58vh,520px)] min-h-[320px] overflow-y-auto space-y-3 p-4 rounded-xl bg-slate-50/70 border border-slate-200">
              {chatMessages.length === 0 && (
                <div className="h-full min-h-[280px] flex flex-col items-center justify-center text-center px-4">
                  <Sparkles className="w-8 h-8 text-blue-500 mb-3" />
                  <p className="text-sm font-semibold text-slate-700">Ask about your project</p>
                  <p className="text-xs text-slate-500 mt-1 max-w-sm">
                    Gemini can review your saved milestones, deadlines, progress, and risks to suggest practical next steps.
                  </p>
                </div>
              )}
              {chatMessages.map((msg, index) => (
                <div
                  key={index}
                  className={`flex gap-3 text-sm leading-relaxed ${
                    msg.role === 'user' ? 'justify-end' : 'justify-start'
                  }`}
                >
                  {msg.role === 'ai' && (
                    <div className="w-7 h-7 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-600 text-white flex items-center justify-center shrink-0">
                      <Sparkles className="w-3.5 h-3.5" />
                    </div>
                  )}
                  <div
                    className={`p-3.5 rounded-2xl max-w-xl whitespace-pre-wrap ${
                      msg.role === 'user'
                        ? 'bg-blue-600 text-white rounded-br-none'
                        : 'bg-white border border-slate-200/90 text-slate-800 rounded-bl-none shadow-sm'
                    }`}
                  >
                    {msg.text}
                  </div>
                </div>
              ))}
              {sendingChat && (
                <div className="flex gap-2 items-center text-xs text-slate-400 italic">
                  <div className="animate-spin rounded-full h-3.5 w-3.5 border-b-2 border-blue-600"></div>
                  <span>Gemini is thinking...</span>
                </div>
              )}
            </div>

            <form onSubmit={handleSendMessage} className="flex items-end gap-2">
              <textarea
                rows={2}
                maxLength={4000}
                placeholder="Ask about your project, deadlines, or what to work on next..."
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                className="flex-1 resize-y px-4 py-3 rounded-xl border border-slate-200 text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <button
                type="submit"
                disabled={sendingChat || !inputMessage.trim()}
                className="px-4 py-3 rounded-xl font-bold text-sm bg-blue-600 hover:bg-blue-500 text-white shadow-md disabled:opacity-60 flex items-center gap-2"
              >
                <Send className="w-4 h-4" />
                <span className="hidden sm:inline">Send</span>
              </button>
            </form>
          </section>

          <aside className="space-y-4">
            <section className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-4">
              <div className="flex items-center gap-2">
                <Layers className="w-4 h-4 text-indigo-600" />
                <h3 className="text-sm font-bold text-slate-900">Project context</h3>
              </div>
              {selectedProject ? (
                <>
                  <div>
                    <p className="font-semibold text-slate-800">{selectedProject.title}</p>
                    <p className="text-xs text-slate-500 mt-1">{selectedProject.domain || 'Academic project'}</p>
                  </div>
                  <ProgressBar
                    progress={selectedProject.progress}
                    riskLevel={selectedProject.risk_level}
                  />
                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
                    <RiskBadge level={selectedProject.risk_level} size="sm" />
                    <span className="text-xs text-slate-600 flex items-center gap-1">
                      <Calendar className="w-3.5 h-3.5" />
                      Due {selectedProject.deadline || 'not set'}
                    </span>
                  </div>
                </>
              ) : (
                <p className="text-xs text-slate-500">Create a project to give the mentor real milestones and schedule context.</p>
              )}
            </section>

            <section className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-3">
              <h3 className="text-sm font-bold text-slate-900">Quick questions</h3>
              {[
                'What should I work on next based on my milestones?',
                'Which deadlines or milestones need my attention?',
                'Help me plan this week so I stay on schedule.'
              ].map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  disabled={sendingChat}
                  onClick={() => handleSendMessage(null, prompt)}
                  className="w-full text-left text-xs leading-relaxed p-3 rounded-xl border border-slate-200 text-slate-700 hover:border-blue-300 hover:bg-blue-50 transition-colors disabled:opacity-60"
                >
                  {prompt}
                </button>
              ))}
            </section>
          </aside>
        </div>
      )}

      {/* MODE 4: WEEKLY REPORT GENERATOR */}
      {activeTab === 'report' && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-bold text-slate-900">Academic Weekly Progress Report</h2>
              <p className="text-xs text-slate-500">
                Synthesizes completed tasks, schedule lag, risk levels, and mentor notes into an official submission report.
              </p>
            </div>
            <div className="flex items-center gap-2">
              {weeklyReport && (
                <button
                  onClick={handleCopyReport}
                  className="px-3.5 py-2 rounded-xl text-xs font-semibold border border-slate-300 hover:bg-slate-50 text-slate-700 flex items-center gap-1.5 transition-colors"
                >
                  {copiedReport ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copiedReport ? 'Copied!' : 'Copy Markdown'}</span>
                </button>
              )}
              <button
                onClick={handleGenerateReport}
                disabled={loadingReport || !selectedProjectId}
                className="px-5 py-2 rounded-xl font-bold text-xs bg-blue-600 hover:bg-blue-500 text-white shadow-md disabled:opacity-60 flex items-center gap-2"
              >
                <FileText className="w-3.5 h-3.5" />
                <span>{loadingReport ? 'Drafting Report...' : 'Generate Report'}</span>
              </button>
            </div>
          </div>

          {weeklyReport ? (
            <div className="p-5 rounded-2xl bg-slate-900 text-slate-100 font-mono text-xs whitespace-pre-wrap leading-relaxed max-h-[500px] overflow-y-auto border border-slate-800">
              {weeklyReport}
            </div>
          ) : (
            <div className="py-12 text-center text-xs text-slate-400">
              <FileText className="w-10 h-10 mx-auto text-slate-300 mb-2" />
              Click 'Generate Report' to synthesize your weekly academic progress summary.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
