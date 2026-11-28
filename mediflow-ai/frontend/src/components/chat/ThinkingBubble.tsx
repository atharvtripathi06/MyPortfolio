import { motion } from "framer-motion";
import { LogoMark } from "@/components/brand/Logo";
import { useLanguage } from "@/features/language/LanguageContext";

export function ThinkingBubble() {
  const { t } = useLanguage();
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex w-full gap-2.5"
      aria-live="polite"
    >
      <LogoMark className="mt-0.5 h-8 w-8 rounded-lg" />
      <div className="rounded-2xl rounded-tl-md border border-slate-200 bg-white px-3.5 py-3 shadow-soft">
        <div className="flex items-center gap-2">
          <span className="flex items-center gap-1 text-teal-600" aria-hidden>
            <span className="typing-dot" />
            <span className="typing-dot" />
            <span className="typing-dot" />
          </span>
          <span className="text-xs font-medium text-slate-500">{t("chat.thinking")}</span>
        </div>
      </div>
    </motion.div>
  );
}
