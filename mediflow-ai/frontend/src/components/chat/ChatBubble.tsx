import { motion } from "framer-motion";
import { AlertTriangle, RotateCcw } from "lucide-react";
import type { ChatMessage } from "@/types";
import { LogoMark } from "@/components/brand/Logo";
import { ChatCards } from "@/components/chat/ChatCards";
import { QuickReplies } from "@/components/chat/QuickReplies";
import { useLanguage } from "@/features/language/LanguageContext";
import { cn, formatTime } from "@/lib/utils";

export function ChatBubble({
  message,
  onAction,
  onRetry,
  disabled,
  showQuickReplies,
}: {
  message: ChatMessage;
  onAction: (text: string) => void;
  onRetry?: () => void;
  disabled?: boolean;
  showQuickReplies?: boolean;
}) {
  const { language, t } = useLanguage();
  const isPatient = message.role === "patient";
  const meta = message.meta;
  const safety = meta?.safety;
  const quickReplies = meta?.quick_replies ?? [];
  const cards = meta?.cards ?? [];

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22, ease: "easeOut" }}
      className={cn("flex w-full gap-2.5", isPatient ? "flex-row-reverse" : "flex-row")}
    >
      {!isPatient ? (
        <LogoMark className="mt-0.5 h-8 w-8 rounded-lg" />
      ) : (
        <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-[10px] font-bold text-slate-600">
          {t("chat.you").slice(0, 1)}
        </span>
      )}

      <div className={cn("flex min-w-0 max-w-[88%] flex-col sm:max-w-[78%]", isPatient && "items-end")}>
        <div
          className={cn(
            "w-full rounded-2xl border px-3.5 py-2.5",
            isPatient
              ? "rounded-tr-md border-navy-900 bg-navy-900 text-white"
              : "rounded-tl-md border-slate-200 bg-white text-ink shadow-soft",
            message.failed && "border-rose-300 ring-2 ring-rose-100",
          )}
        >
          {!isPatient && safety?.emergency ? (
            <div className="mb-2 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-2.5 py-2 text-rose-800">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
              <div className="min-w-0">
                <p className="text-[10px] font-bold uppercase tracking-wider">Urgent concern flagged</p>
                <p className="mt-0.5 text-[11px] leading-relaxed">{safety.reason}</p>
              </div>
            </div>
          ) : null}

          <p
            className={cn(
              "whitespace-pre-wrap break-words text-sm leading-relaxed",
              isPatient && "text-white",
            )}
          >
            {message.message}
          </p>

          {!isPatient && cards.length > 0 ? (
            <ChatCards cards={cards} onAction={onAction} disabled={disabled} />
          ) : null}
        </div>

        <div
          className={cn(
            "mt-1 flex items-center gap-1.5 px-1 text-[10px] text-slate-400",
            isPatient && "flex-row-reverse",
          )}
        >
          <span className="font-medium">{isPatient ? t("chat.you") : t("chat.assistant")}</span>
          <span aria-hidden>·</span>
          <time dateTime={message.timestamp}>{formatTime(message.timestamp, language)}</time>
          {message.failed ? (
            <button
              type="button"
              onClick={onRetry}
              className="ml-1 inline-flex items-center gap-1 rounded-md bg-rose-50 px-1.5 py-0.5 text-[10px] font-bold text-rose-600 transition hover:bg-rose-100"
            >
              <RotateCcw className="h-3 w-3" aria-hidden />
              {t("chat.retry")}
            </button>
          ) : null}
        </div>

        {showQuickReplies && quickReplies.length > 0 ? (
          <QuickReplies
            options={quickReplies}
            onSelect={onAction}
            disabled={disabled}
            className="mt-2 justify-end"
          />
        ) : null}

        {!isPatient && meta?.ai_note ? (
          <p className="mt-1.5 max-w-full px-1 text-[10px] italic leading-relaxed text-amber-700">
            {meta.ai_note}
          </p>
        ) : null}
      </div>
    </motion.div>
  );
}
