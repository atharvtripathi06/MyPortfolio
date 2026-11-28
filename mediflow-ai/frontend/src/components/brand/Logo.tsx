import { Link } from "react-router-dom";
import { Activity } from "lucide-react";
import { cn } from "@/lib/utils";

export function LogoMark({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-teal-500 via-teal-600 to-navy-800 text-white shadow-soft",
        className,
      )}
      aria-hidden
    >
      <Activity className="h-[18px] w-[18px]" strokeWidth={2.4} />
      <span className="absolute inset-0 rounded-xl ring-1 ring-inset ring-white/25" />
    </span>
  );
}

export function Logo({
  to = "/",
  tone = "light",
  showTagline = false,
  className,
}: {
  to?: string;
  tone?: "light" | "dark";
  showTagline?: boolean;
  className?: string;
}) {
  return (
    <Link
      to={to}
      className={cn("group inline-flex items-center gap-2.5 rounded-xl focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 focus-visible:ring-offset-2", className)}
      aria-label="MediFlow AI home"
    >
      <LogoMark className="transition-transform duration-200 group-hover:-rotate-3" />
      <span className="leading-none">
        <span className="flex items-baseline gap-1">
          <span
            className={cn(
              "font-display text-[17px] font-extrabold tracking-tight",
              tone === "dark" ? "text-white" : "text-navy-900",
            )}
          >
            MediFlow
          </span>
          <span className="rounded-md bg-teal-600/10 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-widest text-teal-700">
            AI
          </span>
        </span>
        {showTagline ? (
          <span
            className={cn(
              "mt-1 block text-[10px] font-medium tracking-wide",
              tone === "dark" ? "text-white/55" : "text-slate-500",
            )}
          >
            Autonomous hospital reception
          </span>
        ) : null}
      </span>
    </Link>
  );
}
