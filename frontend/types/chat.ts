/**
 * Chat-specific type definitions for the frontend
 */

import type { Message, Session, SourceDocument } from "./api";

export interface ChatState {
  sessions: Session[];
  currentSession: Session | null;
  messages: Message[];
  isLoading: boolean;
  isStreaming: boolean;
  error: string | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  sources?: SourceDocument[];
  isStreaming?: boolean;
  timestamp: Date;
  metrics?: {
    model?: string;
    latency_ms?: number;
    documents_retrieved?: number;
    context_length?: number;
  };
}

export interface ChatInputProps {
  onSend: (message: string) => void;
  isLoading: boolean;
  disabled?: boolean;
  placeholder?: string;
}

export interface MessageListProps {
  messages: ChatMessage[];
  isLoading: boolean;
}

export interface MessageProps {
  message: ChatMessage;
  showSources?: boolean;
}

export interface SourceCardProps {
  source: SourceDocument;
  index: number;
}

export interface StreamingState {
  isStreaming: boolean;
  currentMessage: string;
  sources: SourceDocument[];
}
