"use client";

import { useRef, useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { MessageSquare, Sparkles, Brain, Info } from "lucide-react";
import { useChat } from "@/hooks/useChat";
import { MessageList } from "./MessageList";
import { MessageInput } from "./MessageInput";
import { ModelSelector } from "./ModelSelector";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export function ChatInterface() {
  const [selectedModel, setSelectedModel] = useState("meta-llama/llama-3-8b-instruct");
  const {
    messages,
    isLoading,
    isStreaming,
    streamingContent,
    streamingSources,
    error,
    sendMessage,
    createSession,
    currentSessionId,
  } = useChat();

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  // Handle message submission
  const handleSendMessage = async (content: string) => {
    if (!content.trim() || isLoading) return;
    await sendMessage(content, selectedModel);
  };

  // Welcome screen when no messages
  if (messages.length === 0 && !isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="text-center max-w-2xl"
        >
          <div className="flex items-center justify-center mb-6">
            <div className="p-4 rounded-full bg-primary/10">
              <Sparkles className="h-12 w-12 text-primary" />
            </div>
          </div>
          
          <h1 className="text-3xl font-bold mb-4">
            Welcome to RAG Portfolio Assistant
          </h1>
          
          <p className="text-muted-foreground mb-6">
            I&apos;m your AI assistant powered by RAG technology. Ask me anything about 
            the professional background, skills, experience, or projects documented 
            in the portfolio.
          </p>

          <div className="mb-6 max-w-xs mx-auto">
            <ModelSelector 
              selectedModel={selectedModel}
              onModelChange={setSelectedModel}
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8">
            {[
              "What are the main technical skills?",
              "Tell me about work experience",
              "What projects have been completed?",
              "What certifications are held?",
            ].map((suggestion, index) => (
              <Button
                key={index}
                variant="outline"
                className="h-auto p-4 text-left justify-start"
                onClick={() => handleSendMessage(suggestion)}
              >
                <MessageSquare className="h-4 w-4 mr-2 flex-shrink-0" />
                <span className="text-sm">{suggestion}</span>
              </Button>
            ))}
          </div>

          <MessageInput
            onSend={handleSendMessage}
            isLoading={isLoading}
            placeholder="Ask me anything about the portfolio..."
          />
        </motion.div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 chat-scrollbar">
        <div className="max-w-4xl mx-auto">
          <MessageList
            messages={messages}
            isLoading={isLoading}
            streamingContent={streamingContent}
            streamingSources={streamingSources}
          />
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Error Display */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 10 }}
            className="px-4"
          >
            <Card className="border-destructive bg-destructive/10 max-w-4xl mx-auto mb-4">
              <CardContent className="p-4">
                <p className="text-sm text-destructive">{error}</p>
              </CardContent>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Input Area */}
      <div className="border-t bg-background p-4">
        <div className="max-w-4xl mx-auto space-y-3">
          {/* Model Selector */}
          <div className="flex justify-end">
            <ModelSelector 
              selectedModel={selectedModel}
              onModelChange={setSelectedModel}
              showLabel={false}
            />
          </div>
          
          <MessageInput
            onSend={handleSendMessage}
            isLoading={isLoading || isStreaming}
            placeholder="Type your message..."
          />
          <p className="text-xs text-muted-foreground text-center mt-2">
            Responses are generated using RAG technology with document retrieval
          </p>
        </div>
      </div>
    </div>
  );
}
