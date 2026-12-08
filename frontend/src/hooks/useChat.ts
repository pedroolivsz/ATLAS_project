import { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "../api/client";
import type { Role, Session } from "../api/types";

export interface ChatMessage {
  role: Role;
  content: string;
}

function errorText(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.status === 0) return "Servidor inacessível.";
    if (e.status === 404) return "Sessão não encontrada.";
    if (e.status === 502) return "Falha no provedor de IA. Tente novamente.";
    return e.message;
  }
  return "Erro inesperado.";
}

export function useChat() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshSessions = useCallback(async () => {
    try {
      setSessions(await api.listSessions());
    } catch (e) {
      setError(errorText(e));
    }
  }, []);

  useEffect(() => {
    let active = true;
    api
      .listSessions()
      .then((list) => {
        if (active) setSessions(list);
      })
      .catch((e) => {
        if (active) setError(errorText(e));
      });
    return () => {
      active = false;
    };
  }, []);

  const openSession = useCallback(async (id: string) => {
    setBusy(true);
    setError(null);
    try {
      const detail = await api.getSession(id);
      setMessages(detail.messages.map((m) => ({ role: m.role, content: m.content })));
      setActiveId(id);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }, []);

  const newSession = useCallback(() => {
    setActiveId(null);
    setMessages([]);
    setError(null);
  }, []);

  const send = useCallback(
    async (text: string): Promise<boolean> => {
      setBusy(true);
      setError(null);
      setMessages((prev) => [...prev, { role: "user", content: text }]);
      try {
        const r = await api.chat(text, activeId ?? undefined);
        setMessages((prev) => [...prev, { role: "assistant", content: r.reply }]);
        setActiveId(r.session_id);
        void refreshSessions();
        return true;
      } catch (e) {
        setMessages((prev) => prev.slice(0, -1));
        setError(errorText(e));
        return false;
      } finally {
        setBusy(false);
      }
    },
    [activeId, refreshSessions],
  );

  return { sessions, activeId, messages, busy, error, openSession, newSession, send };
}