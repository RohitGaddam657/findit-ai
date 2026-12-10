import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiFetch, createNotificationSocket, getStoredToken, setStoredToken } from '../api';
import { NotificationItem, User } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  aiMode: string;
  unreadCount: number;
  toast: { title: string; message: string } | null;
  clearToast: () => void;
  loginSuccess: (token: string, user: User) => void;
  logout: () => void;
  refreshNotifications: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [aiMode, setAiMode] = useState<string>('simulated');
  const [unreadCount, setUnreadCount] = useState(0);
  const [toast, setToast] = useState<{ title: string; message: string } | null>(null);

  const refreshNotifications = useCallback(async () => {
    if (!getStoredToken()) {
      setUnreadCount(0);
      return;
    }
    try {
      const list = await apiFetch<NotificationItem[]>('/api/notifications');
      setUnreadCount(list.filter((n) => !n.read_status).length);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    apiFetch<{ ai_mode: string }>('/api/health')
      .then((h) => setAiMode(h.ai_mode || 'simulated'))
      .catch(() => {});

    const tok = getStoredToken();
    if (!tok) {
      setLoading(false);
      return;
    }
    apiFetch<User>('/api/auth/me')
      .then((u) => {
        setUser(u);
        refreshNotifications();
      })
      .catch(() => {
        setStoredToken(null);
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, [refreshNotifications]);

  useEffect(() => {
    const tok = getStoredToken();
    if (!user || !tok) return;

    let stopped = false;
    let primed = false;
    const seen = new Set<number>();

    const announce = (notif: { title: string; message: string }) => {
      setUnreadCount((c) => c + 1);
      setToast({ title: notif.title, message: notif.message });
    };

    // Polling is the reliable path: serverless instances do not share socket state.
    const poll = async () => {
      if (stopped) return;
      try {
        const list = await apiFetch<NotificationItem[]>('/api/notifications');
        if (stopped) return;
        setUnreadCount(list.filter((n) => !n.read_status).length);
        const unread = list
          .filter((n) => !n.read_status)
          .sort((a, b) => a.notification_id - b.notification_id);
        for (const n of unread) {
          if (seen.has(n.notification_id)) continue;
          seen.add(n.notification_id);
          if (primed) announce(n);
        }
        primed = true;
      } catch {
        // ignore transient polling errors
      }
    };

    void poll();

    const ws = createNotificationSocket(tok, (notif) => {
      const id = notif?.notification_id;
      if (typeof id === 'number') {
        if (seen.has(id)) return;
        seen.add(id);
      }
      if (primed) announce(notif);
    });

    const ping = window.setInterval(() => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send('ping');
      }
    }, 25000);
    const pollTimer = window.setInterval(() => void poll(), 15000);

    return () => {
      stopped = true;
      window.clearInterval(ping);
      window.clearInterval(pollTimer);
      ws?.close();
    };
  }, [user]);

  useEffect(() => {
    if (!toast) return;
    const t = window.setTimeout(() => setToast(null), 6000);
    return () => window.clearTimeout(t);
  }, [toast]);

  const loginSuccess = (token: string, nextUser: User) => {
    setStoredToken(token);
    setUser(nextUser);
    refreshNotifications();
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
    setUnreadCount(0);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        aiMode,
        unreadCount,
        toast,
        clearToast: () => setToast(null),
        loginSuccess,
        logout,
        refreshNotifications,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
