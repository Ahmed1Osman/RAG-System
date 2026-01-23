"use client";

import { motion } from "framer-motion";
import { Message } from "./Message";
import { TypingIndicator } from "./TypingIndicator";
import type { Message as MessageType, SourceDocument } from "@/types/api";

interface MessageListProps {
  messages: MessageType[];
  isLoading: boolean;
  streamingContent?: string;
  streamingSources?: SourceDocument[];
}

export function MessageList({
  messages,
  isLoading,
  streamingContent,
  streamingSources,
}: MessageListProps) {
  return (
    <div className="space-y-4">
      {messages.map((message, index) => (
        <motion.div
          key={message.id}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: index * 0.05 }}
        >
          <Message
            message={message}
            showSources={message.role === "assistant"}
          />
        </motion.div>
      ))}

      {/* Streaming message */}
      {streamingContent && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Message
            message={{
              id: "streaming",
              session_id: "",
              role: "assistant",
              content: streamingContent,
              sources: streamingSources,
              created_at: new Date().toISOString(),
            }}
            isStreaming
            showSources={false}
          />
        </motion.div>
      )}

      {/* Loading indicator */}
      {isLoading && !streamingContent && <TypingIndicator />}
    </div>
  );
}
