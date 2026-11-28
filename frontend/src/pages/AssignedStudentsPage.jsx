import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Users, Mail, GraduationCap, FolderKanban, AlertOctagon, CheckCircle2, ChevronRight } from 'lucide-react';
import api from '../services/api';
import RiskBadge from '../components/common/RiskBadge';
import ProgressBar from '../components/common/ProgressBar';

export default function AssignedStudentsPage() {
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchStudents = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get('/mentor/students');
      setStudents(res.data.students);
    } catch (err) {
      console.error('Failed to load assigned students', err);
      setError(err.response?.data?.error || 'Could not load assigned students.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStudents();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[50vh]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-4 rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
        <p role="alert" className="text-sm">{error}</p>
        <button onClick={fetchStudents} className="rounded-lg bg-rose-700 px-4 py-2 text-xs font-bold text-white">
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Supervised Students Roster</h1>
        <p className="text-xs text-slate-500 mt-1">
          Candidate profiles, academic departments, active theses, and risk escalations
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {students.length > 0 ? (
          students.map((student) => (
            <div
              key={student.id}
              className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-4 hover:shadow-md transition-shadow"
            >
              {/* Student Header */}
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-11 h-11 rounded-2xl bg-indigo-100 text-indigo-700 font-extrabold text-sm flex items-center justify-center shadow-inner">
                    {student.name.charAt(0)}
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">{student.name}</h3>
                    <p className="text-xs text-slate-500 flex items-center gap-1.5 mt-0.5">
                      <Mail className="w-3 h-3 text-slate-400" />
                      <span>{student.email}</span>
                    </p>
                  </div>
                </div>

                {student.high_risk_count > 0 ? (
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-100 text-rose-800 border border-rose-200 flex items-center gap-1">
                    <AlertOctagon className="w-3 h-3 text-rose-600" />
                    <span>{student.high_risk_count} High Risk</span>
                  </span>
                ) : (
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                    On Schedule
                  </span>
                )}
              </div>

              <div className="text-xs text-slate-600 bg-slate-50 p-2.5 rounded-xl border border-slate-100 flex items-center gap-2">
                <GraduationCap className="w-4 h-4 text-slate-400" />
                <span>Department: <strong>{student.department}</strong></span>
              </div>

              {/* Projects List for this student */}
              <div className="space-y-2 pt-2 border-t border-slate-100">
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">
                  Assigned Theses ({student.projects.length})
                </span>

                {student.projects.map((p) => (
                  <div
                    key={p.id}
                    className="p-3 rounded-xl border border-slate-200/80 bg-slate-50/50 space-y-2"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <Link
                        to={`/projects/${p.id}`}
                        className="text-xs font-bold text-slate-900 hover:text-blue-600 transition-colors line-clamp-1"
                      >
                        {p.title}
                      </Link>
                      <RiskBadge level={p.risk_level} size="sm" />
                    </div>

                    <ProgressBar progress={p.progress} riskLevel={p.risk_level} size="sm" />

                    <div className="flex items-center justify-between text-[11px] text-slate-500 pt-1">
                      <span>Target: {p.deadline}</span>
                      <Link
                        to={`/projects/${p.id}`}
                        className="font-bold text-blue-600 hover:underline flex items-center gap-0.5 text-xs"
                      >
                        <span>Review</span>
                        <ChevronRight className="w-3 h-3" />
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))
        ) : (
          <div className="col-span-2 bg-white rounded-2xl border border-slate-200/80 p-12 text-center text-xs text-slate-400">
            <Users className="w-10 h-10 mx-auto text-slate-300 mb-2" />
            No students currently assigned to your faculty mentorship roster.
          </div>
        )}
      </div>
    </div>
  );
}
