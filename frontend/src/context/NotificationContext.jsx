import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import api from '../services/api';
import { useAuth } from './AuthContext';

const NotificationContext = createContext(null);

export const NotificationProvider = ({ children }) => {
  const { isAuthenticated } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const fetchUnreadCount = useCallback(async () => {
    if (!isAuthenticated) return;
    try {
      const res = await api.get('/notifications/unread-count');
      setUnreadCount(res.data.unread_count);
    } catch (err) {
      console.error('Failed to fetch unread count', err);
      setError(err.response?.data?.error || 'Could not load unread notification count.');
    }
  }, [isAuthenticated]);

  const fetchNotifications = useCallback(async (unreadOnly = false) => {
    if (!isAuthenticated) return;
    setLoading(true);
    setError('');
    try {
      const res = await api.get(`/notifications?unread_only=${unreadOnly}`);
      setNotifications(res.data.notifications);
      setUnreadCount(res.data.unread_count);
    } catch (err) {
      console.error('Failed to fetch notifications', err);
      setError(err.response?.data?.error || 'Could not load notifications.');
    } finally {
      setLoading(false);
    }
  }, [isAuthenticated]);

  const checkAlerts = useCallback(async () => {
    if (!isAuthenticated) return;
    try {
      await api.post('/notifications/check-alerts');
      await fetchUnreadCount();
      return true;
    } catch (err) {
      console.error('Failed to check alerts', err);
      setError(err.response?.data?.error || 'Could not scan project deadlines.');
      return false;
    }
  }, [isAuthenticated, fetchUnreadCount]);

  const markAsRead = async (id) => {
    try {
      await api.put(`/notifications/${id}/read`);
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n))
      );
      setUnreadCount((prev) => Math.max(0, prev - 1));
    } catch (err) {
      console.error('Failed to mark notification as read', err);
      setError(err.response?.data?.error || 'Could not mark notification as read.');
    }
  };

  const markAllRead = async () => {
    try {
      await api.put('/notifications/read-all');
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch (err) {
      console.error('Failed to mark all notifications as read', err);
      setError(err.response?.data?.error || 'Could not mark notifications as read.');
    }
  };

  useEffect(() => {
    if (isAuthenticated) {
      fetchUnreadCount();
      checkAlerts();
    }
  }, [isAuthenticated, fetchUnreadCount, checkAlerts]);

  return (
    <NotificationContext.Provider
      value={{
        notifications,
        unreadCount,
        loading,
        error,
        fetchNotifications,
        fetchUnreadCount,
        markAsRead,
        markAllRead,
        checkAlerts,
      }}
    >
      {children}
    </NotificationContext.Provider>
  );
};

export const useNotifications = () => useContext(NotificationContext);
