import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

type Tone = "teal" | "navy" | "amber" | "rose" | "violet" | "slate";

const toneStyles: Record<Tone, { icon: string; bar: string }> = {
  teal: { icon: "bg-teal-50 text-teal-700", bar: "bg-teal-500" },
  navy: { icon: "bg-navy-900/5 text-navy-800", bar: "bg-navy-800" },
  amber: { icon: "bg-amber-50 text-amber-700", bar: "bg-amber-500" },
  rose: { icon: "bg-rose-50 text-rose-600", bar: "bg-rose-500" },
  violet: { icon: "bg-violet-50 text-violet-700", bar: "bg-violet-500" },
  slate: { icon: "bg-slate-100 text-slate-600", bar: "bg-slate-400" },
};

export function StatCard({
  label,
  value,
  hint,
  icon,
  tone = "teal",
  className,
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  icon: ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-2xl border border-slate-200/80 bg-white p-4 shadow-soft sm:p-5",
        className,
      )}
    >
      <span className={cn("absolute inset-x-0 top-0 h-0.5", toneStyles[tone].bar)} aria-hidden />
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{label}</p>
          <p className="mt-1.5 font-display text-2xl font-extrabold tracking-tight text-ink">{value}</p>
          {hint ? <p className="mt-1 text-[11px] leading-relaxed text-slate-500">{hint}</p> : null}
        </div>
        <span
          className={cn(
            "flex h-10 w-10 shrink-0 items-center justify-center rounded-xl",
            toneStyles[tone].icon,
          )}
          aria-hidden
        >
          {icon}
        </span>
      </div>
    </div>
  );
}
