import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Bell,
  Clock,
  AlertTriangle,
  AlertOctagon,
  MessageSquare,
  CheckCircle2,
  RefreshCw,
  Check
} from 'lucide-react';
import { useNotifications } from '../context/NotificationContext';

export default function NotificationsPage() {
  const {
    notifications,
    unreadCount,
    loading,
    error,
    fetchNotifications,
    markAsRead,
    markAllRead,
    checkAlerts
  } = useNotifications();

  const [unreadOnly, setUnreadOnly] = useState(false);
  const [checkingAlerts, setCheckingAlerts] = useState(false);

  useEffect(() => {
    fetchNotifications(unreadOnly);
  }, [unreadOnly, fetchNotifications]);

  const handleRefreshAlerts = async () => {
    setCheckingAlerts(true);
    try {
      if (await checkAlerts()) await fetchNotifications(unreadOnly);
    } finally {
      setCheckingAlerts(false);
    }
  };

  const getIcon = (type) => {
    switch (type) {
      case 'risk':
        return <AlertOctagon className="w-5 h-5 text-rose-600" />;
      case 'overdue':
        return <AlertTriangle className="w-5 h-5 text-amber-600" />;
      case 'deadline':
        return <Clock className="w-5 h-5 text-blue-600" />;
      case 'feedback':
        return <MessageSquare className="w-5 h-5 text-indigo-600" />;
      default:
        return <Bell className="w-5 h-5 text-slate-500" />;
    }
  };

  const getBorderColor = (type, isRead) => {
    if (isRead) return 'border-slate-200/80 bg-white';
    switch (type) {
      case 'risk': return 'border-rose-200 bg-rose-50/30';
      case 'overdue': return 'border-amber-200 bg-amber-50/30';
      case 'feedback': return 'border-indigo-200 bg-indigo-50/30';
      default: return 'border-blue-200 bg-blue-50/30';
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Notifications & Alerts</h1>
          <p className="text-xs text-slate-500 mt-1">
            Real-time deadline warnings, risk escalations, and mentor evaluations
          </p>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            {error}
          </div>
        )}

        <div className="flex items-center gap-2">
          <button
            onClick={handleRefreshAlerts}
            disabled={checkingAlerts}
            className="px-3.5 py-2 text-xs font-semibold rounded-xl border border-slate-300 hover:bg-slate-50 text-slate-700 flex items-center gap-1.5 transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${checkingAlerts ? 'animate-spin' : ''}`} />
            <span>Scan Schedule</span>
          </button>

          {unreadCount > 0 && (
            <button
              onClick={markAllRead}
              className="px-4 py-2 text-xs font-bold rounded-xl bg-blue-600 hover:bg-blue-500 text-white shadow-sm flex items-center gap-1.5 transition-all"
            >
              <Check className="w-3.5 h-3.5" />
              <span>Mark All as Read</span>
            </button>
          )}
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-200 pb-2">
        <button
          onClick={() => setUnreadOnly(false)}
          className={`px-3.5 py-1.5 text-xs font-bold rounded-xl transition-all ${
            !unreadOnly
              ? 'bg-slate-900 text-white'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          All Notifications ({notifications.length})
        </button>
        <button
          onClick={() => setUnreadOnly(true)}
          className={`px-3.5 py-1.5 text-xs font-bold rounded-xl transition-all flex items-center gap-1.5 ${
            unreadOnly
              ? 'bg-slate-900 text-white'
              : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
          }`}
        >
          <span>Unread Only</span>
          {unreadCount > 0 && (
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-rose-500 text-white font-bold">
              {unreadCount}
            </span>
          )}
        </button>
      </div>

      {/* Notification List */}
      <div className="space-y-3">
        {loading ? (
          <div className="flex items-center justify-center min-h-[30vh]">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
          </div>
        ) : notifications.length > 0 ? (
          notifications.map((n) => (
            <div
              key={n.id}
              className={`rounded-2xl border p-4 shadow-sm transition-all flex items-start justify-between gap-4 ${getBorderColor(n.type, n.is_read)}`}
            >
              <div className="flex items-start gap-3.5">
                <div className="p-2.5 rounded-xl bg-white border border-slate-200/80 shadow-sm shrink-0">
                  {getIcon(n.type)}
                </div>
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <h3 className="text-xs font-bold text-slate-900">{n.title}</h3>
                    {!n.is_read && (
                      <span className="w-2 h-2 rounded-full bg-blue-600 shrink-0" />
                    )}
                  </div>
                  <p className="text-xs text-slate-600 leading-relaxed">{n.message}</p>
                  <span className="text-[10px] text-slate-400 block pt-0.5">
                    {n.created_at ? n.created_at.replace('T', ' ').slice(0, 16) : ''}
                  </span>
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {n.project_id && (
                  <Link
                    to={`/projects/${n.project_id}`}
                    className="text-xs font-semibold text-blue-600 hover:underline px-2 py-1"
                  >
                    View Project &rarr;
                  </Link>
                )}
                {!n.is_read && (
                  <button
                    onClick={() => markAsRead(n.id)}
                    title="Mark Read"
                    className="p-1.5 text-slate-400 hover:text-emerald-600 hover:bg-emerald-50 rounded-lg transition-colors"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                  </button>
                )}
              </div>
            </div>
          ))
        ) : (
          <div className="bg-white rounded-2xl border border-slate-200/80 p-12 text-center text-xs text-slate-400">
            <CheckCircle2 className="w-10 h-10 mx-auto text-emerald-400 mb-2" />
            No notifications to display.
          </div>
        )}
      </div>
    </div>
  );
}
