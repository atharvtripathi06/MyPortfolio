import { useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { LayoutDashboard, Menu, MessageSquareHeart, X } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { DemoBadge } from "@/components/brand/DemoBadge";
import { LanguageSelector } from "@/components/language/LanguageSelector";
import { Button } from "@/components/ui/Button";
import { useLanguage } from "@/features/language/LanguageContext";
import { cn } from "@/lib/utils";

export function PatientLayout() {
  const { t } = useLanguage();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const isAssistant = location.pathname.startsWith("/assistant");

  const links = [
    { to: "/", label: t("nav.home"), end: true },
    { to: "/assistant", label: t("nav.assistant") },
  ];

  return (
    <div className="flex min-h-screen flex-col bg-mist">
      <header className="sticky top-0 z-40 border-b border-slate-200/70 bg-white/85 backdrop-blur-lg">
        <div className="mx-auto flex h-16 w-full max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex items-center gap-6">
            <Logo />
            <nav className="hidden items-center gap-1 md:flex" aria-label="Patient navigation">
              {links.map((link) => (
                <NavLink
                  key={link.to}
                  to={link.to}
                  end={link.end}
                  className={({ isActive }) =>
                    cn(
                      "rounded-lg px-3 py-2 text-sm font-semibold transition",
                      isActive
                        ? "bg-teal-50 text-teal-700"
                        : "text-slate-500 hover:bg-slate-100 hover:text-ink",
                    )
                  }
                >
                  {link.label}
                </NavLink>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-2">
            <DemoBadge className="hidden lg:inline-flex" />
            <LanguageSelector compact className="hidden sm:inline-flex" />
            <Link to="/staff" className="hidden sm:block">
              <Button variant="outline" size="sm" className="gap-1.5">
                <LayoutDashboard className="h-3.5 w-3.5" aria-hidden />
                {t("nav.staff")}
              </Button>
            </Link>
            <button
              type="button"
              onClick={() => setOpen((value) => !value)}
              className="rounded-lg p-2 text-slate-600 transition hover:bg-slate-100 md:hidden"
              aria-label={open ? "Close menu" : "Open menu"}
              aria-expanded={open}
            >
              {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {open ? (
          <div className="border-t border-slate-100 bg-white px-4 pb-4 pt-3 md:hidden">
            <nav className="flex flex-col gap-1" aria-label="Mobile navigation">
              {links.map((link) => (
                <NavLink
                  key={link.to}
                  to={link.to}
                  end={link.end}
                  onClick={() => setOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      "rounded-lg px-3 py-2.5 text-sm font-semibold",
                      isActive ? "bg-teal-50 text-teal-700" : "text-slate-600",
                    )
                  }
                >
                  {link.label}
                </NavLink>
              ))}
              <Link
                to="/staff"
                onClick={() => setOpen(false)}
                className="mt-1 flex items-center gap-2 rounded-lg px-3 py-2.5 text-sm font-semibold text-slate-600"
              >
                <LayoutDashboard className="h-4 w-4" aria-hidden />
                {t("nav.staff")}
              </Link>
            </nav>
            <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
              <LanguageSelector compact />
              <DemoBadge />
            </div>
          </div>
        ) : null}
      </header>

      <main className={cn("flex-1", isAssistant && "min-h-0")}>
        <Outlet />
      </main>

      {!isAssistant ? (
        <footer className="border-t border-slate-200/70 bg-white">
          <div className="mx-auto flex w-full max-w-6xl flex-col gap-4 px-4 py-8 sm:px-6 md:flex-row md:items-center md:justify-between">
            <div className="flex items-start gap-3">
              <Logo />
              <p className="max-w-sm text-xs leading-relaxed text-slate-500">
                {t("welcome.note")}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <MessageSquareHeart className="h-3.5 w-3.5 text-teal-600" aria-hidden />
                {t("chat.disclaimer")}
              </span>
              <Link to="/staff" className="font-semibold text-teal-700 hover:text-teal-800">
                {t("welcome.staff")}
              </Link>
            </div>
          </div>
        </footer>
      ) : null}
    </div>
  );
}
