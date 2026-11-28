import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api, setToken } from "@/services/api";
import type { StaffUser } from "@/types";

interface AuthContextValue {
  staff: StaffUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [staff, setStaff] = useState<StaffUser | null>(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    setToken(null);
    setStaff(null);
  }, []);

  useEffect(() => {
    let cancelled = false;
    const token = localStorage.getItem("mediflow_staff_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .me()
      .then((user) => {
        if (!cancelled) setStaff(user);
      })
      .catch(() => {
        if (!cancelled) logout();
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [logout]);

  useEffect(() => {
    const handler = () => logout();
    window.addEventListener("mediflow:unauthorized", handler);
    return () => window.removeEventListener("mediflow:unauthorized", handler);
  }, [logout]);

  const login = useCallback(async (email: string, password: string) => {
    const result = await api.login(email, password);
    setToken(result.access_token);
    setStaff(result.staff);
  }, []);

  const value = useMemo(() => ({ staff, loading, login, logout }), [staff, loading, login, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
