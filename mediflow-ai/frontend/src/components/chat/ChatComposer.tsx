import { useEffect, useRef, useState } from "react";
import { AudioLines, Mic, Send, Square } from "lucide-react";
import { useLanguage } from "@/features/language/LanguageContext";
import { cn } from "@/lib/utils";

export function ChatComposer({
  onSend,
  disabled,
  sending,
  voice,
}: {
  onSend: (text: string) => void;
  disabled?: boolean;
  sending?: boolean;
  voice: {
    supported: boolean;
    listening: boolean;
    interim: string;
    start: () => void;
    stop: () => void;
  };
}) {
  const { t } = useLanguage();
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const element = textareaRef.current;
    if (!element) return;
    element.style.height = "auto";
    element.style.height = `${Math.min(element.scrollHeight, 140)}px`;
  }, [value]);

  const submit = () => {
    const text = value.trim();
    if (!text || disabled) return;
    onSend(text);
    setValue("");
  };

  return (
    <div className="border-t border-slate-200/80 bg-white/90 p-3 backdrop-blur sm:p-4">
      {voice.listening ? (
        <div className="mb-2 flex items-center gap-2 rounded-xl border border-teal-200 bg-teal-50/80 px-3 py-2 text-teal-800">
          <AudioLines className="h-4 w-4 shrink-0 animate-pulse" aria-hidden />
          <span className="text-xs font-semibold">{t("chat.listening")}</span>
          {voice.interim ? (
            <span className="min-w-0 flex-1 truncate text-xs italic text-teal-700/80">
              “{voice.interim}”
            </span>
          ) : (
            <span className="flex-1" />
          )}
          <button
            type="button"
            onClick={voice.stop}
            className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-1 text-[10px] font-bold text-teal-700 shadow-sm transition hover:bg-teal-100"
          >
            <Square className="h-3 w-3" aria-hidden />
            {t("chat.stopListening")}
          </button>
        </div>
      ) : null}

      <div className="flex items-end gap-2">
        <div className="relative flex min-w-0 flex-1 items-end gap-1 rounded-2xl border border-slate-200 bg-white p-1.5 shadow-sm transition focus-within:border-teal-400 focus-within:ring-2 focus-within:ring-teal-500/15">
          <button
            type="button"
            onClick={voice.listening ? voice.stop : voice.start}
            disabled={!voice.supported || disabled}
            title={
              voice.supported
                ? voice.listening
                  ? t("chat.stopListening")
                  : t("chat.mic")
                : t("chat.voiceUnsupported")
            }
            aria-label={voice.listening ? t("chat.stopListening") : t("chat.mic")}
            aria-pressed={voice.listening}
            className={cn(
              "relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl transition focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-400",
              voice.listening
                ? "bg-rose-600 text-white"
                : "bg-slate-100 text-slate-500 hover:bg-teal-50 hover:text-teal-700",
              (!voice.supported || disabled) && "cursor-not-allowed opacity-40",
            )}
          >
            {voice.listening ? <Square className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            {voice.listening ? (
              <span className="absolute inset-0 animate-pulseRing rounded-xl bg-rose-500/30" aria-hidden />
            ) : null}
          </button>

          <textarea
            ref={textareaRef}
            rows={1}
            value={value}
            onChange={(event) => setValue(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                submit();
              }
            }}
            placeholder={t("chat.placeholder")}
            aria-label={t("chat.placeholder")}
            maxLength={1200}
            className="max-h-[140px] min-h-[36px] flex-1 resize-none bg-transparent px-1 py-2 text-sm leading-relaxed text-ink outline-none placeholder:text-slate-400"
          />
        </div>

        <button
          type="button"
          onClick={submit}
          disabled={!value.trim() || disabled}
          className={cn(
            "flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-teal-600 text-white shadow-soft transition hover:bg-teal-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-400 focus-visible:ring-offset-2",
            (!value.trim() || disabled) && "cursor-not-allowed bg-slate-300 text-white/80 hover:bg-slate-300",
          )}
          aria-label={t("chat.send")}
        >
          {sending ? (
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" aria-hidden />
          ) : (
            <Send className="h-4 w-4" aria-hidden />
          )}
        </button>
      </div>

      <p className="mt-1.5 hidden px-1 text-[10px] text-slate-400 sm:block">
        {t("welcome.voiceNote")} · Enter ↵
      </p>
    </div>
  );
}
