import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import {
  AlertCircle,
  CalendarPlus,
  Clock3,
  FlaskConical,
  Info,
  Languages,
  Mic,
  Phone,
  Plus,
  ShieldCheck,
  Sparkles,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { LogoMark } from "@/components/brand/Logo";
import { LanguageSelector } from "@/components/language/LanguageSelector";
import { ChatBubble } from "@/components/chat/ChatBubble";
import { ChatComposer } from "@/components/chat/ChatComposer";
import { ThinkingBubble } from "@/components/chat/ThinkingBubble";
import { useToast } from "@/components/ui/Toast";
import { useLanguage } from "@/features/language/LanguageContext";
import { useChat } from "@/features/chat/useChat";
import { useSpeechRecognition, useSpeechSynthesis } from "@/features/chat/useSpeech";
import { languageNames } from "@/i18n/translations";
import { api } from "@/services/api";
import type { AppConfig } from "@/types";

export function AssistantPage() {
  const { language, t } = useLanguage();
  const location = useLocation();
  const { toast } = useToast();
  const chat = useChat(language);
  const speech = useSpeechRecognition(language);
  const synth = useSpeechSynthesis();

  const [autoSpeak, setAutoSpeak] = useState(
    () => localStorage.getItem("mediflow_autospeak") === "1",
  );
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [voiceHint, setVoiceHint] = useState(
    () => new URLSearchParams(location.search).get("voice") === "1",
  );

  const bottomRef = useRef<HTMLDivElement>(null);
  const spokenRef = useRef<string | number | null>(null);
  const ttsInitRef = useRef(false);

  useEffect(() => {
    api.getConfig().then(setConfig).catch(() => undefined);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: chat.status === "sending" ? "smooth" : "auto",
      block: "end",
    });
  }, [chat.messages.length, chat.status]);

  useEffect(() => {
    const text = speech.finalTranscript.trim();
    if (!text) return;
    speech.reset();
    setVoiceHint(false);
    void chat.send(text);
  }, [speech.finalTranscript, speech.reset, chat.send]);

  useEffect(() => {
    if (!speech.error) return;
    const code = speech.error;
    speech.reset();
    if (code === "denied") {
      toast(t("chat.micDenied"), { variant: "error" });
    } else if (code === "unsupported") {
      toast(t("chat.voiceUnsupported"), { variant: "error" });
    } else if (code === "no-speech") {
      toast(t("chat.noSpeech"), { variant: "info" });
    } else if (code === "network") {
      toast(t("chat.voiceNetwork"), { variant: "error" });
    } else {
      toast(t("chat.voiceError"), { variant: "error" });
    }
  }, [speech.error, speech.reset, t, toast]);

  useEffect(() => {
    synth.cancel();
  }, [language, synth.cancel]);

  const assistantMessages = chat.messages.filter((message) => message.role === "assistant");
  const lastAssistant = assistantMessages[assistantMessages.length - 1];
  const lastAssistantIndex = chat.messages.reduce(
    (last, message, index) => (message.role === "assistant" ? index : last),
    -1,
  );

  useEffect(() => {
    if (!lastAssistant) return;
    if (!ttsInitRef.current) {
      ttsInitRef.current = true;
      spokenRef.current = lastAssistant.id;
      return;
    }
    if (spokenRef.current === lastAssistant.id) return;
    spokenRef.current = lastAssistant.id;
    if (!autoSpeak) return;
    const result = synth.speak(lastAssistant.message, language);
    if (result === "unsupported") {
      toast(t("chat.voiceUnavailable"), { variant: "error" });
    } else if (result === "no-voice") {
      toast(t("chat.voiceNoVoice", { language: languageNames[language] }), { variant: "error" });
    }
  }, [lastAssistant?.id, autoSpeak, language, synth.speak, t, toast]);

  const toggleAutoSpeak = () => {
    const next = !autoSpeak;
    if (next && !synth.supported) {
      toast(t("chat.voiceUnavailable"), { variant: "error" });
      return;
    }
    setAutoSpeak(next);
    localStorage.setItem("mediflow_autospeak", next ? "1" : "0");
    if (!next) synth.cancel();
    toast(next ? t("chat.voiceOn") : t("chat.voiceOff"), { variant: "info" });
  };

  const send = (text: string) => {
    setVoiceHint(false);
    void chat.send(text);
  };

  const startNew = () => {
    synth.cancel();
    speech.reset();
    spokenRef.current = null;
    ttsInitRef.current = false;
    void chat.newConversation();
  };

  const providerLabel = chat.provider.startsWith("gemini")
    ? t("chat.geminiProvider")
    : t("chat.demoProvider");

  const showStartup = (chat.status === "starting" || chat.status === "restoring") && chat.messages.length === 0;
  const showEmptyError = chat.status === "ready" && chat.messages.length === 0 && chat.error;

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col lg:h-[calc(100dvh-4rem)] lg:flex-row lg:gap-6 lg:px-6 lg:py-6">
      <section className="flex min-h-0 flex-1 flex-col overflow-hidden bg-white lg:rounded-2xl lg:border lg:border-slate-200/80 lg:shadow-soft">
        <header className="flex items-center justify-between gap-2 border-b border-slate-200/80 bg-white px-3 py-2.5 sm:px-4">
          <div className="flex min-w-0 items-center gap-2.5">
            <LogoMark />
            <div className="min-w-0">
              <h1 className="truncate font-display text-sm font-bold text-ink sm:text-base">
                {t("chat.title")}
              </h1>
              <p className="hidden truncate text-[11px] text-slate-500 sm:block">{t("chat.subtitle")}</p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-1.5">
            <Badge
              tone={chat.provider.startsWith("gemini") ? "violet" : "slate"}
              className="hidden gap-1 md:inline-flex"
            >
              {chat.provider.startsWith("gemini") ? (
                <Sparkles className="h-3 w-3" aria-hidden />
              ) : (
                <FlaskConical className="h-3 w-3" aria-hidden />
              )}
              {providerLabel}
            </Badge>

            {synth.speaking ? (
              <button
                type="button"
                onClick={synth.cancel}
                className="flex h-9 items-center gap-1.5 rounded-lg bg-teal-50 px-2 text-[11px] font-bold text-teal-700 transition hover:bg-teal-100"
                aria-label={t("chat.stopSpeaking")}
              >
                <Volume2 className="h-4 w-4 animate-pulse" aria-hidden />
                <span className="hidden sm:inline">{t("chat.stopSpeaking")}</span>
              </button>
            ) : (
              <button
                type="button"
                onClick={toggleAutoSpeak}
                className={`flex h-9 w-9 items-center justify-center rounded-lg transition ${
                  autoSpeak
                    ? "bg-teal-50 text-teal-700 hover:bg-teal-100"
                    : "text-slate-500 hover:bg-slate-100"
                }`}
                aria-pressed={autoSpeak}
                aria-label={t("chat.autoSpeak")}
                title={synth.supported ? t("chat.autoSpeak") : t("chat.voiceUnavailable")}
              >
                {autoSpeak ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
              </button>
            )}

            <button
              type="button"
              onClick={startNew}
              className="flex h-9 w-9 items-center justify-center rounded-lg text-slate-500 transition hover:bg-slate-100"
              aria-label={t("chat.newChat")}
              title={t("chat.newChat")}
            >
              <Plus className="h-4 w-4" />
            </button>
          </div>
        </header>

        <div className="flex items-center justify-between gap-2 border-b border-slate-100 bg-slate-50/70 px-3 py-1.5 sm:hidden">
          <LanguageSelector compact />
          <Badge tone={chat.provider.startsWith("gemini") ? "violet" : "slate"} className="gap-1">
            {chat.provider.startsWith("gemini") ? (
              <Sparkles className="h-3 w-3" aria-hidden />
            ) : (
              <FlaskConical className="h-3 w-3" aria-hidden />
            )}
            {providerLabel}
          </Badge>
        </div>

        <div className="scrollbar-slim min-h-0 flex-1 space-y-4 overflow-y-auto bg-gradient-to-b from-slate-50/50 to-white px-3 py-4 sm:px-5">
          {showStartup ? (
            <div className="flex h-full flex-col items-center justify-center gap-3 py-16 text-center">
              <span className="relative flex h-12 w-12 items-center justify-center">
                <span className="absolute inset-0 animate-ping rounded-2xl bg-teal-200/60" aria-hidden />
                <LogoMark className="relative h-11 w-11" />
              </span>
              <p className="text-sm font-semibold text-slate-600">{t("chat.starting")}</p>
              <p className="max-w-xs text-xs text-slate-400">{t("chat.subtitle")}</p>
            </div>
          ) : null}

          {showEmptyError ? (
            <div className="mx-auto mt-10 max-w-sm rounded-2xl border border-rose-200 bg-rose-50 p-5 text-center">
              <AlertCircle className="mx-auto h-6 w-6 text-rose-500" aria-hidden />
              <p className="mt-2 text-sm font-semibold text-rose-800">{t("chat.error")}</p>
              <p className="mt-1 text-xs text-rose-700/80">{chat.error}</p>
              <Button variant="danger" size="sm" className="mt-4" onClick={startNew}>
                {t("common.retry")}
              </Button>
            </div>
          ) : null}

          {chat.notice ? (
            <div className="mx-auto flex max-w-lg items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-amber-800">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
              <p className="flex-1 text-[11px] leading-relaxed">{t("chat.restoreFailed")}</p>
              <button
                type="button"
                onClick={chat.clearNotice}
                className="rounded p-0.5 hover:bg-amber-100"
                aria-label={t("common.dismiss")}
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : null}

          {voiceHint ? (
            <div className="mx-auto flex max-w-lg items-start gap-2 rounded-xl border border-teal-200 bg-teal-50 px-3 py-2.5 text-teal-800">
              <Mic className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
              <div className="flex-1">
                <p className="text-[11px] font-bold">{t("chat.voiceHintTitle")}</p>
                <p className="text-[11px] leading-relaxed text-teal-700/85">{t("chat.voiceHint")}</p>
              </div>
              <button
                type="button"
                onClick={() => setVoiceHint(false)}
                className="rounded p-0.5 hover:bg-teal-100"
                aria-label={t("common.dismiss")}
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : null}

          {chat.messages.map((message, index) => (
            <ChatBubble
              key={message.id}
              message={message}
              onAction={send}
              onRetry={() => void chat.retry()}
              disabled={chat.status === "sending"}
              showQuickReplies={index === lastAssistantIndex && chat.status !== "sending"}
            />
          ))}

          {chat.status === "sending" ? <ThinkingBubble /> : null}
          <div ref={bottomRef} className="h-1" />
        </div>

        {chat.error && !showEmptyError ? (
          <div className="flex items-start gap-2 border-t border-rose-200 bg-rose-50 px-3 py-2.5 text-rose-800 sm:px-4">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold">{t("chat.error")}</p>
              <p className="text-[11px] text-rose-700/80">{chat.error}</p>
            </div>
            {chat.failedText ? (
              <Button
                size="sm"
                variant="danger"
                onClick={() => void chat.retry()}
                className="shrink-0"
              >
                {t("chat.retry")}
              </Button>
            ) : (
              <button
                type="button"
                onClick={chat.clearError}
                className="rounded p-1 hover:bg-rose-100"
                aria-label={t("common.dismiss")}
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>
        ) : null}

        <ChatComposer
          onSend={send}
          disabled={chat.status === "starting" || chat.status === "restoring"}
          sending={chat.status === "sending"}
          voice={{
            supported: speech.supported,
            listening: speech.listening,
            interim: speech.interim,
            start: speech.start,
            stop: speech.stop,
          }}
        />
      </section>

      <aside className="hidden w-72 shrink-0 flex-col gap-4 overflow-y-auto lg:flex">
        <Card className="p-4">
          <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">
            {t("chat.visitStatus")}
          </p>
          <dl className="mt-3 space-y-2.5 text-xs">
            <div className="flex items-center justify-between gap-2">
              <dt className="text-slate-500">{t("nav.language")}</dt>
              <dd className="inline-flex items-center gap-1.5 font-semibold text-ink">
                <Languages className="h-3.5 w-3.5 text-teal-600" aria-hidden />
                {languageNames[language]}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-slate-500">AI</dt>
              <dd className="inline-flex items-center gap-1.5 font-semibold text-ink">
                {chat.provider.startsWith("gemini") ? (
                  <Sparkles className="h-3.5 w-3.5 text-violet-500" aria-hidden />
                ) : (
                  <FlaskConical className="h-3.5 w-3.5 text-slate-400" aria-hidden />
                )}
                {providerLabel}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-slate-500">{t("chat.messages")}</dt>
              <dd className="font-semibold text-ink">{chat.messages.length}</dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-slate-500">{t("chat.conversation")}</dt>
              <dd className="font-mono text-[10px] font-semibold text-slate-500">
                {chat.conversationId ? chat.conversationId.slice(0, 10) : "—"}
              </dd>
            </div>
          </dl>
        </Card>

        <Card className="p-4">
          <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">
            {t("chat.quickActions")}
          </p>
          <div className="mt-3 space-y-1.5">
            {[
              { icon: CalendarPlus, label: t("chat.bookPrompt") },
              { icon: Clock3, label: t("chat.availabilityPrompt") },
              { icon: Info, label: t("chat.hoursPrompt") },
              { icon: Phone, label: t("chat.humanPrompt") },
            ].map((action) => (
              <button
                key={action.label}
                type="button"
                onClick={() => send(action.label)}
                disabled={chat.status === "sending"}
                className="flex w-full items-center gap-2.5 rounded-xl border border-transparent px-2.5 py-2 text-left text-xs font-semibold text-slate-600 transition hover:border-slate-200 hover:bg-slate-50 disabled:opacity-50"
              >
                <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-teal-50 text-teal-700">
                  <action.icon className="h-3.5 w-3.5" aria-hidden />
                </span>
                {action.label}
              </button>
            ))}
          </div>
        </Card>

        <Card className="border-rose-200 bg-rose-50/60 p-4">
          <p className="flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-[0.16em] text-rose-700">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden />
            {t("chat.safetyTitle")}
          </p>
          <p className="mt-2 text-[11px] leading-relaxed text-rose-800/85">{t("chat.disclaimer")}</p>
          <a
            href="tel:108"
            className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-1.5 text-[11px] font-bold text-white transition hover:bg-rose-700"
          >
            <Phone className="h-3.5 w-3.5" aria-hidden />
            108
          </a>
        </Card>

        <Card className="p-4">
          <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-slate-400">
            {t("chat.demoNoteTitle")}
          </p>
          <p className="mt-2 text-[11px] leading-relaxed text-slate-500">
            {config?.ai.gemini_configured
              ? `Gemini is configured (${config.ai.model}). The safety layer and slot validation remain deterministic.`
              : t("chat.offlineNote")}
          </p>
          <p className="mt-2 text-[10px] leading-relaxed text-slate-400">
            {config?.voice.note ?? t("welcome.voiceNote")}
          </p>
        </Card>
      </aside>
    </div>
  );
}
