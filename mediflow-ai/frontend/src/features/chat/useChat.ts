import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, api } from "@/services/api";
import type { ChatMessage, Language } from "@/types";

const STORAGE_KEY = "mediflow_conversation_id";

export type ChatStatus = "starting" | "restoring" | "ready" | "sending";

function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error && error.message) return error.message;
  return "error.generic";
}

export function useChat(language: Language) {
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [status, setStatus] = useState<ChatStatus>("starting");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [provider, setProvider] = useState<string>("demo-rules");
  const [failedText, setFailedText] = useState<string | null>(null);

  const initRef = useRef(false);
  const sendingRef = useRef(false);
  const languageRef = useRef(language);
  languageRef.current = language;

  const startNew = useCallback(async () => {
    setStatus("starting");
    setError(null);
    setFailedText(null);
    setMessages([]);
    try {
      const detail = await api.startChat(languageRef.current);
      localStorage.setItem(STORAGE_KEY, detail.id);
      setConversationId(detail.id);
      setMessages(detail.messages ?? []);
      setProvider(detail.ai_provider || "demo-rules");
      setStatus("ready");
    } catch (caught) {
      setError(errorMessage(caught));
      setStatus("ready");
    }
  }, []);

  useEffect(() => {
    if (initRef.current) return;
    initRef.current = true;

    const stored = localStorage.getItem(STORAGE_KEY);
    if (!stored) {
      void startNew();
      return;
    }

    setStatus("restoring");
    api
      .getChat(stored)
      .then((detail) => {
        setConversationId(detail.id);
        setMessages(detail.messages ?? []);
        setProvider(detail.ai_provider || "demo-rules");
        setStatus("ready");
      })
      .catch(() => {
        localStorage.removeItem(STORAGE_KEY);
        setNotice("chat.restoreFailed");
        void startNew();
      });
  }, [startNew]);

  const send = useCallback(
    async (raw: string) => {
      const text = raw.trim();
      if (!text || !conversationId || sendingRef.current) return;

      sendingRef.current = true;
      setError(null);
      setFailedText(null);

      const optimisticId = `local-${Date.now()}`;
      const optimistic: ChatMessage = {
        id: optimisticId,
        role: "patient",
        message: text,
        timestamp: new Date().toISOString(),
        optimistic: true,
      };

      setMessages((current) => [
        ...current.filter((message) => !message.failed),
        optimistic,
      ]);
      setStatus("sending");

      try {
        const response = await api.sendChat(conversationId, text, languageRef.current);
        setMessages((current) =>
          current
            .map((message) =>
              message.id === optimisticId
                ? { ...message, id: `sent-${response.message.id}`, optimistic: false }
                : message,
            )
            .concat(response.message),
        );
        setProvider(response.provider || "demo-rules");
      } catch (caught) {
        setMessages((current) =>
          current.map((message) =>
            message.id === optimisticId
              ? { ...message, optimistic: false, failed: true }
              : message,
          ),
        );
        setError(errorMessage(caught));
        setFailedText(text);
      } finally {
        sendingRef.current = false;
        setStatus("ready");
      }
    },
    [conversationId],
  );

  const retry = useCallback(async () => {
    if (!failedText || sendingRef.current) return;
    const text = failedText;
    setFailedText(null);
    setMessages((current) =>
      current.filter((message) => !(message.failed && message.message === text)),
    );
    await send(text);
  }, [failedText, send]);

  const newConversation = useCallback(async () => {
    localStorage.removeItem(STORAGE_KEY);
    setNotice(null);
    await startNew();
  }, [startNew]);

  useEffect(() => {
    if (!conversationId) return;
    api.setChatLanguage(conversationId, language).catch(() => {
      /* the next message still carries the language */
    });
  }, [conversationId, language]);

  return {
    conversationId,
    messages,
    status,
    error,
    notice,
    provider,
    failedText,
    send,
    retry,
    newConversation,
    clearNotice: () => setNotice(null),
    clearError: () => setError(null),
  };
}
