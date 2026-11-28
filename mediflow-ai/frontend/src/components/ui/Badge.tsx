import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

type Tone = "teal" | "amber" | "rose" | "slate" | "navy" | "violet";

const tones: Record<Tone, string> = {
  teal: "bg-teal-50 text-teal-700 ring-teal-600/15",
  amber: "bg-amber-50 text-amber-700 ring-amber-600/15",
  rose: "bg-rose-50 text-rose-700 ring-rose-600/15",
  slate: "bg-slate-100 text-slate-600 ring-slate-500/15",
  navy: "bg-navy-900/5 text-navy-800 ring-navy-700/15",
  violet: "bg-violet-50 text-violet-700 ring-violet-600/15",
};

export function Badge({
  children,
  tone = "slate",
  className,
  dot,
}: {
  children: ReactNode;
  tone?: Tone;
  className?: string;
  dot?: boolean;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ring-1 ring-inset",
        tones[tone],
        className,
      )}
    >
      {dot ? <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden /> : null}
      {children}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const tone: Tone =
    status === "confirmed" || status === "resolved"
      ? "teal"
      : status === "pending" || status === "acknowledged"
        ? "amber"
        : status === "cancelled" || status === "urgent"
          ? "rose"
          : status === "completed"
            ? "navy"
            : "slate";
  return (
    <Badge tone={tone} dot>
      {status.replace(/_/g, " ")}
    </Badge>
  );
}
