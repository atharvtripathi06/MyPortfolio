import { Navigate, Outlet, useLocation } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { LogoMark } from "@/components/brand/Logo";
import { useAuth } from "@/features/auth/AuthContext";

export function ProtectedRoute() {
  const { staff, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-mist">
        <LogoMark className="h-11 w-11" />
        <p className="inline-flex items-center gap-2 text-sm font-medium text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin text-teal-600" aria-hidden />
          Verifying staff session…
        </p>
      </div>
    );
  }

  if (!staff) {
    return <Navigate to="/staff/login" replace state={{ from: location.pathname }} />;
  }

  return <Outlet />;
}
