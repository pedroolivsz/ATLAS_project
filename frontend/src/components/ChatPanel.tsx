import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import type { ChatMessage } from "../hooks/useChat";
import styles from "./ChatPanel.module.css";

interface Props {
  messages: ChatMessage[];
  busy: boolean;
  error: string | null;
  onSend: (text: string) => Promise<boolean>;
}

export function ChatPanel({ messages, busy, error, onSend }: Props) {
  const [text, setText] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [messages, busy]);

  async function submit() {
    const value = text.trim();
    if (!value || busy) return;
    setText("");
    if (!(await onSend(value))) setText(value);
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      void submit();
    }
  }

  return (
    <section className={styles.panel}>
      <header className={styles.header}>
        <h1 className={styles.title}>ATLAS</h1>
      </header>
      <div className={styles.messages}>
        {messages.length === 0 && !busy && (
          <p className={styles.hint}>Aguardando instruções, senhor.</p>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`${styles.msg} ${styles[m.role]}`}>
            <span className={styles.label}>{m.role === "user" ? "Você" : "ATLAS"}</span>
            {m.content}
          </div>
        ))}
        {busy && <div className={styles.status}>Processando…</div>}
        <div ref={endRef} />
      </div>
      {error && <p className={styles.error}>{error}</p>}
      <div className={styles.composer}>
        <textarea
          className={styles.input}
          rows={2}
          maxLength={4000}
          placeholder="Digite uma mensagem"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKeyDown}
        />
        <button className={styles.send} onClick={submit} disabled={busy || !text.trim()}>
          Enviar
        </button>
      </div>
    </section>
  );
}