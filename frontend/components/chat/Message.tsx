"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { User, Bot, ChevronDown, ChevronUp, FileText, Brain } from "lucide-react";
import ReactMarkdown from "react-markdown";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { SourceCard } from "./SourceCard";
import type { Message as MessageType } from "@/types/api";

interface MessageProps {
  message: MessageType;
  showSources?: boolean;
  isStreaming?: boolean;
}

export function Message({ message, showSources = true, isStreaming }: MessageProps) {
  const [showSourcesExpanded, setShowSourcesExpanded] = useState(false);
  const isUser = message.role === "user";
  const hasSources = message.sources && message.sources.length > 0;

  return (
    <div
      className={cn(
        "flex gap-3",
        isUser ? "flex-row-reverse" : "flex-row"
      )}
    >
      {/* Avatar */}
      <div
        className={cn(
          "flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center",
          isUser ? "bg-primary text-primary-foreground" : "bg-muted"
        )}
      >
        {isUser ? (
          <User className="h-4 w-4" />
        ) : (
          <Bot className="h-4 w-4" />
        )}
      </div>

      {/* Message Content */}
      <div
        className={cn(
          "flex flex-col max-w-[80%]",
          isUser ? "items-end" : "items-start"
        )}
      >
        <Card
          className={cn(
            "shadow-sm",
            isUser
              ? "bg-primary text-primary-foreground"
              : "bg-muted"
          )}
        >
          <CardContent className="p-3">
            <>
              {message.content && (
                <div
                  className={cn(
                    "prose prose-sm max-w-none",
                    isUser && "prose-invert"
                  )}
                >
                  <ReactMarkdown
                    components={{
                      h1: ({ children }: { children?: React.ReactNode }) => <h1 className="text-lg font-bold mb-2">{children}</h1>,
                      h2: ({ children }: { children?: React.ReactNode }) => <h2 className="text-base font-semibold mb-2">{children}</h2>,
                      h3: ({ children }: { children?: React.ReactNode }) => <h3 className="text-sm font-medium mb-1">{children}</h3>,
                      p: ({ children }: { children?: React.ReactNode }) => <p className="mb-2">{children}</p>,
                      ul: ({ children }: { children?: React.ReactNode }) => <ul className="list-disc ml-4 mb-2">{children}</ul>,
                      ol: ({ children }: { children?: React.ReactNode }) => <ol className="list-decimal ml-4 mb-2">{children}</ol>,
                      li: ({ children }: { children?: React.ReactNode }) => <li className="mb-1">{children}</li>,
                      code: ({ className, children }: { className?: string; children?: React.ReactNode }) => {
                        const isInline = !className;
                        return isInline ? (
                          <code className="bg-background/20 px-1 py-0.5 rounded text-sm">
                            {children}
                          </code>
                        ) : (
                          <code className={className}>{children}</code>
                        );
                      },
                    }}
                  >
                    {message.content}
                  </ReactMarkdown>
                  {isStreaming ? <span className="inline-block w-2 h-4 bg-current animate-pulse ml-1" /> : null}
                </div>
              )}
              
              {!isUser && message.metrics?.model ? (
                <div className="mt-3 pt-3 border-t border-border/50">
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <Brain className="h-3 w-3" />
                    <span>Powered by:</span>
                    <Badge variant="secondary" className="text-xs">
                      {typeof message.metrics.model === 'string' 
                        ? (message.metrics.model.split('/').pop()?.replace('-', ' ') || message.metrics.model)
                        : 'Unknown Model'}
                    </Badge>
                    {message.metrics.latency_ms && typeof message.metrics.latency_ms === 'number' ? (
                      <span className="ml-auto">
                        {message.metrics.latency_ms}ms
                      </span>
                    ) : null}
                  </div>
                </div>
              ) : null}
            </>
          </CardContent>
        </Card>

        {/* Sources Toggle */}
        {showSources && hasSources && !isUser && (
          <div className="mt-2 w-full">
            <Button
              variant="ghost"
              size="sm"
              className="text-muted-foreground hover:text-foreground"
              onClick={() => setShowSourcesExpanded(!showSourcesExpanded)}
            >
              <FileText className="h-4 w-4 mr-2" />
              <span>{message.sources!.length} source(s)</span>
              {showSourcesExpanded ? (
                <ChevronUp className="h-4 w-4 ml-2" />
              ) : (
                <ChevronDown className="h-4 w-4 ml-2" />
              )}
            </Button>

            <AnimatePresence>
              {showSourcesExpanded && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={{ duration: 0.2 }}
                  className="mt-2 space-y-2 overflow-hidden"
                >
                  {message.sources!.map((source, index) => (
                    <SourceCard key={index} source={source} index={index} />
                  ))}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )}

        {/* Timestamp */}
        <span className="text-xs text-muted-foreground mt-1">
          {new Date(message.created_at).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </span>
      </div>
    </div>
  );
}
