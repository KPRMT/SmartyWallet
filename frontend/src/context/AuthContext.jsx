import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { AuthApi, setToken, getToken } from '../api/client';

const USER_KEY = 'sw_user';

const AuthContext = createContext(null);

function loadStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(loadStoredUser);
  const [loading, setLoading] = useState(true);

  // On mount, if a token exists, validate it against /auth/me.
  useEffect(() => {
    let active = true;
    async function bootstrap() {
      if (!getToken()) {
        setLoading(false);
        return;
      }
      try {
        const me = await AuthApi.me();
        if (active) persistUser(me);
      } catch {
        if (active) clearSession();
      } finally {
        if (active) setLoading(false);
      }
    }
    bootstrap();
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function persistUser(u) {
    setUser(u);
    localStorage.setItem(USER_KEY, JSON.stringify(u));
  }

  function clearSession() {
    setUser(null);
    setToken(null);
    localStorage.removeItem(USER_KEY);
  }

  async function login(credentials) {
    const res = await AuthApi.login(credentials);
    setToken(res.access_token);
    persistUser(res.user);
    return res.user;
  }

  async function register(payload) {
    const res = await AuthApi.register(payload);
    setToken(res.access_token);
    persistUser(res.user);
    return res.user;
  }

  function logout() {
    clearSession();
  }

  const value = useMemo(
    () => ({
      user,
      loading,
      isAuthenticated: !!user,
      isAdmin: user?.role === 'admin',
      login,
      register,
      logout,
    }),
    [user, loading]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within an AuthProvider');
  return ctx;
}
