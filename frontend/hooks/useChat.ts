"use client";

import { useCallback, useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { chatApi } from "@/lib/api";
import { useChatStore } from "@/lib/store";
import { QUERY_KEYS, CHAT_CONFIG } from "@/lib/constants";
import type { ChatRequest, Message, Session } from "@/types/api";
import { generateId } from "@/lib/utils";

/**
 * Custom hook for chat functionality
 */
export function useChat() {
  const queryClient = useQueryClient();
  const {
    sessions,
    currentSessionId,
    messages,
    isLoading,
    isStreaming,
    streamingContent,
    streamingSources,
    error,
    setSessions,
    addSession,
    setCurrentSession,
    setMessages,
    addMessage,
    setLoading,
    setStreaming,
    appendStreamingContent,
    setStreamingSources,
    clearStreaming,
    setError,
  } = useChatStore();

  // Fetch sessions
  const sessionsQuery = useQuery({
    queryKey: [QUERY_KEYS.SESSIONS],
    queryFn: () => chatApi.listSessions(),
  });

  // Update sessions in store when fetched
  useEffect(() => {
    if (sessionsQuery.data?.sessions) {
      setSessions(sessionsQuery.data.sessions);
    }
  }, [sessionsQuery.data, setSessions]);

  // Fetch current session messages
  const sessionQuery = useQuery({
    queryKey: [QUERY_KEYS.SESSION, currentSessionId],
    queryFn: () => chatApi.getSession(currentSessionId!),
    enabled: !!currentSessionId,
  });

  // Update messages when session is fetched
  useEffect(() => {
    if (sessionQuery.data?.messages) {
      setMessages(sessionQuery.data.messages);
    }
  }, [sessionQuery.data, setMessages]);

  // Create session mutation
  const createSessionMutation = useMutation({
    mutationFn: (title?: string) => chatApi.createSession(title),
    onSuccess: (newSession) => {
      addSession(newSession);
      setCurrentSession(newSession.id);
      setMessages([]);
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.SESSIONS] });
    },
    onError: (err: Error) => {
      setError(err.message);
    },
  });

  // Send message mutation
  const sendMessageMutation = useMutation({
    mutationFn: (request: ChatRequest) => chatApi.query(request),
    onMutate: async (request) => {
      // Optimistically add user message
      const userMessage: Message = {
        id: generateId(),
        session_id: currentSessionId || "",
        role: "user",
        content: request.message,
        created_at: new Date().toISOString(),
      };
      addMessage(userMessage);
      setLoading(true);
    },
    onSuccess: (response) => {
      // Add assistant message
      const assistantMessage: Message = {
        id: response.message_id,
        session_id: response.session_id,
        role: "assistant",
        content: response.message,
        sources: response.sources,
        metrics: response.metrics,
        created_at: response.created_at,
      };
      addMessage(assistantMessage);

      // Update session ID if new
      if (!currentSessionId) {
        setCurrentSession(response.session_id);
        queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.SESSIONS] });
      }
    },
    onError: (err: Error) => {
      setError(err.message);
    },
    onSettled: () => {
      setLoading(false);
    },
  });

  // Send message function
  const sendMessage = useCallback(
    async (content: string, model?: string) => {
      if (!content.trim()) return;

      const request: ChatRequest = {
        message: content,
        session_id: currentSessionId || undefined,
        include_sources: true,
        top_k: CHAT_CONFIG.DEFAULT_TOP_K,
        temperature: CHAT_CONFIG.DEFAULT_TEMPERATURE,
        model: model,
      };

      await sendMessageMutation.mutateAsync(request);
    },
    [currentSessionId, sendMessageMutation]
  );

  // Create new session
  const createSession = useCallback(
    (title?: string) => {
      createSessionMutation.mutate(title);
    },
    [createSessionMutation]
  );

  // Select session
  const selectSession = useCallback(
    (sessionId: string) => {
      setCurrentSession(sessionId);
    },
    [setCurrentSession]
  );

  // Delete session
  const deleteSession = useCallback(
    async (sessionId: string) => {
      try {
        await chatApi.deleteSession(sessionId);
        queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.SESSIONS] });
        
        if (currentSessionId === sessionId) {
          setCurrentSession(null);
          setMessages([]);
        }
      } catch (err) {
        setError((err as Error).message);
      }
    },
    [currentSessionId, queryClient, setCurrentSession, setMessages, setError]
  );

  // Clear error
  const clearError = useCallback(() => {
    setError(null);
  }, [setError]);

  return {
    // State
    sessions,
    currentSessionId,
    messages,
    isLoading: isLoading || sendMessageMutation.isPending,
    isStreaming,
    streamingContent,
    streamingSources,
    error,
    isLoadingSessions: sessionsQuery.isLoading,

    // Actions
    sendMessage,
    createSession,
    selectSession,
    deleteSession,
    clearError,

    // Queries
    refetchSessions: sessionsQuery.refetch,
  };
}
