export type Role = "user" | "assistant";

export interface Session {
  id: string;
  created_at: string;
  updated_at: string;
}

export interface StoredMessage {
  id: number;
  role: Role;
  content: string;
  created_at: string;
}

export interface SessionDetail extends Session {
  messages: StoredMessage[];
}

export interface ChatReply {
  reply: string;
  provider: string;
  model: string;
  session_id: string;
}