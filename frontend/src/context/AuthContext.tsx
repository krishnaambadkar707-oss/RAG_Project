import React, { createContext, useContext, useState, useEffect } from 'react';
import { User, UserRole } from '../types';
import { api } from '../api/client';

interface AuthContextType {
  user: User | null;
  workspaceName: string;
  role: UserRole;
  loading: boolean;
  showLoginModal: boolean;
  setShowLoginModal: (open: boolean) => void;
  login: (u: string, p: string) => Promise<void>;
  logout: () => void;
  refreshIdentity: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  workspaceName: 'Atlas Enterprise',
  role: 'member',
  loading: true,
  showLoginModal: false,
  setShowLoginModal: () => {},
  login: async () => {},
  logout: () => {},
  refreshIdentity: async () => {},
});

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [workspaceName, setWorkspaceName] = useState<string>('Atlas Enterprise Workspace');
  const [role, setRole] = useState<UserRole>('member');
  const [loading, setLoading] = useState<boolean>(true);
  const [showLoginModal, setShowLoginModal] = useState<boolean>(false);

  const refreshIdentity = async () => {
    try {
      const me = await api.getMe();
      setUser(me.user);
      setWorkspaceName(me.workspace_name);
      setRole(me.role);
    } catch (err) {
      console.warn('Could not load user identity automatically:', err);
      setShowLoginModal(true);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshIdentity();
  }, []);

  const login = async (u: string, p: string) => {
    setLoading(true);
    try {
      const resp = await api.login(u, p);
      setUser(resp.user);
      setRole(resp.user.role);
      await refreshIdentity();
      setShowLoginModal(false);
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    api.setToken(null);
    setUser(null);
    setRole('member');
    setShowLoginModal(true);
  };

  return (
    <AuthContext.Provider value={{
      user, workspaceName, role, loading,
      showLoginModal, setShowLoginModal,
      login, logout, refreshIdentity
    }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
