import { useCallback, useEffect, useRef, useState } from "react";
import { speechLocales } from "@/i18n/translations";
import type { Language } from "@/types";

export type SpeechErrorCode =
  | "denied"
  | "unsupported"
  | "no-speech"
  | "network"
  | "unknown"
  | null;

export function useSpeechRecognition(language: Language) {
  const Recognition =
    typeof window !== "undefined"
      ? window.SpeechRecognition ?? window.webkitSpeechRecognition
      : undefined;
  const supported = Boolean(Recognition);

  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState("");
  const [finalTranscript, setFinalTranscript] = useState("");
  const [error, setError] = useState<SpeechErrorCode>(null);

  const recognitionRef = useRef<SpeechRecognition | null>(null);
  const languageRef = useRef(language);
  const finalRef = useRef("");
  languageRef.current = language;

  const stop = useCallback(() => {
    try {
      recognitionRef.current?.stop();
    } catch {
      /* already stopped */
    }
  }, []);

  const reset = useCallback(() => {
    finalRef.current = "";
    setFinalTranscript("");
    setInterim("");
    setError(null);
  }, []);

  const start = useCallback(() => {
    if (!Recognition) {
      setError("unsupported");
      return;
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.abort();
      } catch {
        /* noop */
      }
    }
    const recognition = new Recognition();
    recognition.lang = speechLocales[languageRef.current];
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    finalRef.current = "";
    setFinalTranscript("");
    setInterim("");
    setError(null);

    recognition.onstart = () => setListening(true);
    recognition.onresult = (event) => {
      let interimText = "";
      let finalText = "";
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const result = event.results[index];
        const text = result[0]?.transcript ?? "";
        if (result.isFinal) finalText += text;
        else interimText += text;
      }
      if (interimText.trim()) setInterim(interimText.trim());
      if (finalText.trim()) {
        finalRef.current = `${finalRef.current} ${finalText}`.trim();
        setFinalTranscript(finalRef.current);
      }
    };
    recognition.onerror = (event) => {
      const code = event.error;
      if (code === "not-allowed" || code === "service-not-allowed") setError("denied");
      else if (code === "no-speech") setError("no-speech");
      else if (code === "network") setError("network");
      else setError("unknown");
      setListening(false);
      setInterim("");
    };
    recognition.onend = () => {
      setListening(false);
      setInterim("");
    };

    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch {
      setError("unknown");
      setListening(false);
    }
  }, [Recognition]);

  useEffect(() => {
    return () => {
      try {
        recognitionRef.current?.abort();
      } catch {
        /* noop */
      }
    };
  }, []);

  return {
    supported,
    listening,
    interim,
    finalTranscript,
    error,
    start,
    stop,
    reset,
  };
}

export type SpeakResult = "spoken" | "unsupported" | "no-voice";

export function useSpeechSynthesis() {
  const supported = typeof window !== "undefined" && "speechSynthesis" in window;
  const [speaking, setSpeaking] = useState(false);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);

  useEffect(() => {
    if (!supported) return;
    const load = () => setVoices(window.speechSynthesis.getVoices());
    load();
    window.speechSynthesis.addEventListener("voiceschanged", load);
    return () => {
      window.speechSynthesis.removeEventListener("voiceschanged", load);
      window.speechSynthesis.cancel();
    };
  }, [supported]);

  const cancel = useCallback(() => {
    if (!supported) return;
    window.speechSynthesis.cancel();
    setSpeaking(false);
  }, [supported]);

  const speak = useCallback(
    (text: string, language: Language): SpeakResult => {
      if (!supported) return "unsupported";
      const cleaned = text
        .replace(/https?:\/\/\S+/g, "")
        .replace(/[*_#>`]/g, "")
        .replace(/\s+/g, " ")
        .trim();
      if (!cleaned) return "unsupported";

      const locale = speechLocales[language];
      const prefix = language.toLowerCase();
      const matching =
        voices.find((voice) => voice.lang.replace("_", "-").toLowerCase() === locale.toLowerCase()) ??
        voices.find((voice) => voice.lang.toLowerCase().startsWith(prefix));

      if (voices.length > 0 && !matching) return "no-voice";

      const synth = window.speechSynthesis;
      synth.cancel();
      const utterance = new SpeechSynthesisUtterance(cleaned.slice(0, 700));
      utterance.lang = locale;
      if (matching) utterance.voice = matching;
      utterance.rate = 1;
      utterance.pitch = 1;
      utterance.onstart = () => setSpeaking(true);
      utterance.onend = () => setSpeaking(false);
      utterance.onerror = () => setSpeaking(false);
      synth.speak(utterance);
      return "spoken";
    },
    [supported, voices],
  );

  return { supported, speaking, speak, cancel, voices };
}
