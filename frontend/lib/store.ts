import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { Session, Message, SourceDocument } from "@/types/api";

/**
 * Chat Store
 */
interface ChatStore {
  // State
  sessions: Session[];
  currentSessionId: string | null;
  messages: Message[];
  isLoading: boolean;
  isStreaming: boolean;
  streamingContent: string;
  streamingSources: SourceDocument[];
  error: string | null;

  // Actions
  setSessions: (sessions: Session[]) => void;
  addSession: (session: Session) => void;
  setCurrentSession: (sessionId: string | null) => void;
  setMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;
  setLoading: (loading: boolean) => void;
  setStreaming: (streaming: boolean) => void;
  appendStreamingContent: (content: string) => void;
  setStreamingSources: (sources: SourceDocument[]) => void;
  clearStreaming: () => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

export const useChatStore = create<ChatStore>()((set) => ({
  // Initial state
  sessions: [],
  currentSessionId: null,
  messages: [],
  isLoading: false,
  isStreaming: false,
  streamingContent: "",
  streamingSources: [],
  error: null,

  // Actions
  setSessions: (sessions) => set({ sessions }),
  
  addSession: (session) =>
    set((state) => ({ sessions: [session, ...state.sessions] })),
  
  setCurrentSession: (sessionId) => set({ currentSessionId: sessionId }),
  
  setMessages: (messages) => set({ messages }),
  
  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),
  
  setLoading: (loading) => set({ isLoading: loading }),
  
  setStreaming: (streaming) => set({ isStreaming: streaming }),
  
  appendStreamingContent: (content) =>
    set((state) => ({ streamingContent: state.streamingContent + content })),
  
  setStreamingSources: (sources) => set({ streamingSources: sources }),
  
  clearStreaming: () =>
    set({ streamingContent: "", streamingSources: [], isStreaming: false }),
  
  setError: (error) => set({ error }),
  
  reset: () =>
    set({
      sessions: [],
      currentSessionId: null,
      messages: [],
      isLoading: false,
      isStreaming: false,
      streamingContent: "",
      streamingSources: [],
      error: null,
    }),
}));

/**
 * UI Store
 */
interface UIStore {
  // State
  theme: "light" | "dark" | "system";
  sidebarOpen: boolean;
  mobileMenuOpen: boolean;

  // Actions
  setTheme: (theme: "light" | "dark" | "system") => void;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  toggleMobileMenu: () => void;
  setMobileMenuOpen: (open: boolean) => void;
}

export const useUIStore = create<UIStore>()(
  persist(
    (set) => ({
      // Initial state
      theme: "system",
      sidebarOpen: true,
      mobileMenuOpen: false,

      // Actions
      setTheme: (theme) => set({ theme }),
      toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      toggleMobileMenu: () =>
        set((state) => ({ mobileMenuOpen: !state.mobileMenuOpen })),
      setMobileMenuOpen: (open) => set({ mobileMenuOpen: open }),
    }),
    {
      name: "ui-storage",
      partialize: (state) => ({ theme: state.theme, sidebarOpen: state.sidebarOpen }),
    }
  )
);

/**
 * Document Store
 */
interface DocumentStore {
  // State
  documents: Record<string, unknown>[];
  selectedDocumentId: string | null;
  isUploading: boolean;
  uploadProgress: number;

  // Actions
  setDocuments: (documents: Record<string, unknown>[]) => void;
  addDocument: (document: Record<string, unknown>) => void;
  removeDocument: (id: string) => void;
  setSelectedDocument: (id: string | null) => void;
  setUploading: (uploading: boolean) => void;
  setUploadProgress: (progress: number) => void;
}

export const useDocumentStore = create<DocumentStore>()((set) => ({
  // Initial state
  documents: [],
  selectedDocumentId: null,
  isUploading: false,
  uploadProgress: 0,

  // Actions
  setDocuments: (documents) => set({ documents }),
  
  addDocument: (document) =>
    set((state) => ({ documents: [...state.documents, document] })),
  
  removeDocument: (id) =>
    set((state) => ({
      documents: state.documents.filter((d) => d.id !== id),
    })),
  
  setSelectedDocument: (id) => set({ selectedDocumentId: id }),
  
  setUploading: (uploading) => set({ isUploading: uploading }),
  
  setUploadProgress: (progress) => set({ uploadProgress: progress }),
}));
