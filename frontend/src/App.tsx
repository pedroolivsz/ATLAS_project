import styles from "./App.module.css";
import { ChatPanel } from "./components/ChatPanel";
import { SessionList } from "./components/SessionList";
import { useChat } from "./hooks/useChat";

export default function App() {
  const chat = useChat();
  return (
    <div className={styles.shell}>
      <SessionList
        sessions={chat.sessions}
        activeId={chat.activeId}
        disabled={chat.busy}
        onOpen={chat.openSession}
        onNew={chat.newSession}
      />
      <ChatPanel
        messages={chat.messages}
        busy={chat.busy}
        error={chat.error}
        onSend={chat.send}
      />
    </div>
  );
}