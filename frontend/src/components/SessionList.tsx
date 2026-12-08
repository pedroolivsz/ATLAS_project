import type { Session } from "../api/types";
import styles from "./SessionList.module.css";

interface Props {
  sessions: Session[];
  activeId: string | null;
  disabled: boolean;
  onOpen: (id: string) => void;
  onNew: () => void;
}

const fmt = (iso: string) =>
  new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });

export function SessionList({ sessions, activeId, disabled, onOpen, onNew }: Props) {
  return (
    <aside className={styles.panel}>
      <header className={styles.header}>
        <h2 className={styles.title}>Sessões</h2>
        <button className={styles.new} onClick={onNew} disabled={disabled}>
          Nova
        </button>
      </header>
      {sessions.length === 0 ? (
        <p className={styles.empty}>Nenhuma sessão registrada.</p>
      ) : (
        <ul className={styles.list}>
          {sessions.map((s) => (
            <li key={s.id}>
              <button
                className={`${styles.item} ${s.id === activeId ? styles.active : ""}`}
                onClick={() => onOpen(s.id)}
                disabled={disabled}
              >
                {fmt(s.updated_at)} · {s.id.slice(0, 6)}
              </button>
            </li>
          ))}
        </ul>
      )}
    </aside>
  );
}