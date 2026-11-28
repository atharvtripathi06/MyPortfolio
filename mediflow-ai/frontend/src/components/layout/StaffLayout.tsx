import { useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import {
  CalendarDays,
  ChevronLeft,
  LayoutDashboard,
  LogOut,
  Menu,
  MessagesSquare,
  ShieldAlert,
  Stethoscope,
  X,
} from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { DemoBadge } from "@/components/brand/DemoBadge";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/features/auth/AuthContext";
import { cn, initials } from "@/lib/utils";

const nav = [
  { to: "/staff", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/staff/appointments", label: "Appointments", icon: CalendarDays },
  { to: "/staff/doctors", label: "Doctors & availability", icon: Stethoscope },
  { to: "/staff/escalations", label: "Escalations", icon: ShieldAlert },
  { to: "/staff/conversations", label: "Conversations", icon: MessagesSquare },
];

function NavItems({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav className="flex flex-1 flex-col gap-1" aria-label="Staff navigation">
      {nav.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.end}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition",
              isActive
                ? "bg-white/10 text-white ring-1 ring-inset ring-white/10"
                : "text-white/60 hover:bg-white/5 hover:text-white",
            )
          }
        >
          {({ isActive }) => (
            <>
              <item.icon
                className={cn("h-4.5 w-4.5 shrink-0", isActive ? "text-teal-300" : "text-white/45")}
                aria-hidden
              />
              <span className="truncate">{item.label}</span>
            </>
          )}
        </NavLink>
      ))}
    </nav>
  );
}

function SidebarBody({ onNavigate }: { onNavigate?: () => void }) {
  const { staff, logout } = useAuth();
  return (
    <div className="flex h-full flex-col gap-6 p-4">
      <div className="flex items-center justify-between gap-2 px-1">
        <Logo tone="dark" />
      </div>
      <div className="rounded-2xl border border-white/10 bg-white/5 p-3">
        <p className="text-[10px] font-bold uppercase tracking-widest text-teal-300/80">
          Staff workspace
        </p>
        <p className="mt-1 text-xs leading-relaxed text-white/55">
          Front-desk operations for the MediFlow demo hospital.
        </p>
        <DemoBadge className="mt-2.5 border-white/10 bg-white/10 text-amber-200" />
      </div>
      <NavItems onNavigate={onNavigate} />
      <div className="space-y-3 border-t border-white/10 pt-4">
        <Link
          to="/"
          onClick={onNavigate}
          className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-xs font-semibold text-white/55 transition hover:text-white"
        >
          <ChevronLeft className="h-3.5 w-3.5" aria-hidden />
          Patient view
        </Link>
        <div className="flex items-center gap-2.5 rounded-xl bg-white/5 p-2.5">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-teal-500/20 text-xs font-bold text-teal-200">
            {staff ? initials(staff.name) : "?"}
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-semibold text-white">{staff?.name ?? "Staff"}</p>
            <p className="truncate text-[10px] text-white/45">{staff?.role ?? "Reception"}</p>
          </div>
          <button
            type="button"
            onClick={logout}
            className="rounded-lg p-1.5 text-white/45 transition hover:bg-white/10 hover:text-white"
            aria-label="Sign out"
            title="Sign out"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}

export function StaffLayout() {
  const [open, setOpen] = useState(false);
  const location = useLocation();

  return (
    <div className="min-h-screen bg-mist">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-64 bg-navy-900 lg:block">
        <SidebarBody />
      </aside>

      <div className="lg:pl-64">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-slate-200/70 bg-white/85 px-4 backdrop-blur-lg sm:px-6 lg:hidden">
          <Logo />
          <button
            type="button"
            onClick={() => setOpen(true)}
            className="rounded-lg p-2 text-slate-600 transition hover:bg-slate-100"
            aria-label="Open staff menu"
          >
            <Menu className="h-5 w-5" />
          </button>
        </header>

        {open ? (
          <div className="fixed inset-0 z-50 lg:hidden">
            <div
              className="absolute inset-0 bg-navy-950/60 backdrop-blur-sm"
              onClick={() => setOpen(false)}
              aria-hidden
            />
            <div className="absolute inset-y-0 left-0 w-72 max-w-[85vw] bg-navy-900 shadow-lift">
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="absolute right-3 top-3 z-10 rounded-lg p-1.5 text-white/60 hover:bg-white/10 hover:text-white"
                aria-label="Close staff menu"
              >
                <X className="h-5 w-5" />
              </button>
              <SidebarBody onNavigate={() => setOpen(false)} />
            </div>
          </div>
        ) : null}

        <div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <Outlet />
        </div>
      </div>

      <span className="sr-only" aria-live="polite">
        {location.pathname}
      </span>
    </div>
  );
}
