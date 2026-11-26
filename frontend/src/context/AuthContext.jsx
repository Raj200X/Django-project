import React, { createContext, useContext, useState, useEffect } from 'react';
import { api } from '../api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [unreadNotifications, setUnreadNotifications] = useState(0);

  const refreshUser = async () => {
    try {
      const res = await api.getMe();
      setUser(res.user);
      setUnreadNotifications(res.unread_notifications || 0);
    } catch (err) {
      setUser(null);
      setUnreadNotifications(0);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email, password) => {
    const res = await api.login(email, password);
    setUser(res.user);
    await refreshUser();
    return res.user;
  };

  const register = async (email, password, displayName) => {
    const res = await api.register(email, password, displayName);
    setUser(res.user);
    await refreshUser();
    return res.user;
  };

  const logout = async () => {
    await api.logout();
    setUser(null);
    setUnreadNotifications(0);
  };

  const verifySelf = async () => {
    const res = await api.verifySelf();
    setUser(res.user);
    return res.user;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        unreadNotifications,
        setUnreadNotifications,
        refreshUser,
        login,
        register,
        logout,
        verifySelf,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
