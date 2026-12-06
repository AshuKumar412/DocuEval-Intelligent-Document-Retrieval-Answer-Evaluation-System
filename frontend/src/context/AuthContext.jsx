import { createContext, useContext, useEffect, useState } from 'react';
import { authService, setInMemoryToken } from '../services/api';

const AuthContext = createContext({
  user: null,
  loading: true,
  login: async () => {},
  register: async () => {},
  logout: async () => {},
  refreshUser: async () => {},
});

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = async () => {
    try {
      const me = await authService.me();
      setUser(me);
    } catch {
      setUser(null);
      setInMemoryToken(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email, password) => {
    const data = await authService.login({ email, password });
    if (data?.access_token) {
      setInMemoryToken(data.access_token);
    }
    setUser(data.user);
    return data.user;
  };

  const register = async (fullName, email, password, confirmPassword) => {
    return authService.register({
      full_name: fullName,
      email,
      password,
      confirm_password: confirmPassword,
    });
  };

  const logout = async () => {
    try {
      await authService.logout();
    } catch {
      // Clear client state even if backend is unreachable
    } finally {
      setInMemoryToken(null);
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
