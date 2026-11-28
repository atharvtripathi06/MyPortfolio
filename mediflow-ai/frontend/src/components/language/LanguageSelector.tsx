import { Globe2 } from "lucide-react";
import { useLanguage } from "@/features/language/LanguageContext";
import { languageNames } from "@/i18n/translations";
import type { Language } from "@/types";
import { cn } from "@/lib/utils";

const options: Language[] = ["en", "hi", "kn"];

export function LanguageSelector({
  className,
  tone = "light",
  compact = false,
}: {
  className?: string;
  tone?: "light" | "dark";
  compact?: boolean;
}) {
  const { language, setLanguage, t } = useLanguage();

  return (
    <div
      className={cn(
        "inline-flex items-center gap-1 rounded-xl border p-1",
        tone === "dark"
          ? "border-white/15 bg-white/10 backdrop-blur"
          : "border-slate-200 bg-white",
        className,
      )}
      role="group"
      aria-label={t("nav.language")}
    >
      <span
        className={cn(
          "ml-1 hidden items-center gap-1 pr-1 text-[10px] font-semibold uppercase tracking-wider sm:flex",
          tone === "dark" ? "text-white/60" : "text-slate-400",
        )}
      >
        <Globe2 className="h-3.5 w-3.5" aria-hidden />
        {!compact ? t("nav.language") : null}
      </span>
      {options.map((code) => {
        const active = language === code;
        return (
          <button
            key={code}
            type="button"
            onClick={() => setLanguage(code)}
            aria-pressed={active}
            className={cn(
              "rounded-lg px-2.5 py-1 text-xs font-semibold transition focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-400",
              active
                ? tone === "dark"
                  ? "bg-white text-navy-900 shadow-sm"
                  : "bg-navy-900 text-white shadow-sm"
                : tone === "dark"
                  ? "text-white/75 hover:bg-white/10 hover:text-white"
                  : "text-slate-500 hover:bg-slate-100 hover:text-ink",
            )}
          >
            {languageNames[code]}
          </button>
        );
      })}
    </div>
  );
}
