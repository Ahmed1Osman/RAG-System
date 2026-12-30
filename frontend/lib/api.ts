import axios, { AxiosError, AxiosInstance, AxiosRequestConfig } from "axios";
import { API_V1_URL } from "./constants";
import type {
  ChatRequest,
  ChatResponse,
  Session,
  SessionWithMessages,
  Document,
  DocumentListResponse,
  SearchRequest,
  SearchResponse,
  SystemMetrics,
  MetricsDashboard,
  PipelineStatus,
  PipelineRun,
  EvaluationResponse,
} from "@/types/api";

/**
 * Create axios instance with default configuration
 */
const apiClient: AxiosInstance = axios.create({
  baseURL: API_V1_URL,
  timeout: 60000,
  headers: {
    "Content-Type": "application/json",
  },
});

/**
 * Request interceptor for logging and auth
 */
apiClient.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;
    if (token) {
      config.headers["Authorization"] = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

/**
 * Response interceptor for error handling
 */
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    const message = (error.response?.data as { detail?: string })?.detail || error.message;
    console.error("API Error:", message);
    return Promise.reject(new Error(message));
  }
);

/**
 * Chat API
 */
export const chatApi = {
  /**
   * Send a chat query
   */
  query: async (request: ChatRequest): Promise<ChatResponse> => {
    const response = await apiClient.post<ChatResponse>("/chat/query", request);
    return response.data;
  },

  /**
   * Send a streaming chat query
   */
  queryStream: (request: ChatRequest): EventSource => {
    const url = `${API_V1_URL}/chat/query/stream`;
    const eventSource = new EventSource(url);
    return eventSource;
  },

  /**
   * Create a new chat session
   */
  createSession: async (title?: string): Promise<Session> => {
    const response = await apiClient.post<Session>("/chat/sessions", { title });
    return response.data;
  },

  /**
   * List all chat sessions
   */
  listSessions: async (skip = 0, limit = 20): Promise<{ sessions: Session[]; total_count: number }> => {
    const response = await apiClient.get("/chat/sessions", { params: { skip, limit } });
    return response.data;
  },

  /**
   * Get a specific session with messages
   */
  getSession: async (sessionId: string): Promise<SessionWithMessages> => {
    const response = await apiClient.get<SessionWithMessages>(`/chat/sessions/${sessionId}`);
    return response.data;
  },

  /**
   * Delete a chat session
   */
  deleteSession: async (sessionId: string): Promise<void> => {
    await apiClient.delete(`/chat/sessions/${sessionId}`);
  },
};

/**
 * Documents API
 */
export const documentsApi = {
  /**
   * Upload a document
   */
  upload: async (file: File): Promise<{ id: string; filename: string; message: string }> => {
    const formData = new FormData();
    formData.append("file", file);

    const response = await apiClient.post("/documents/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return response.data;
  },

  /**
   * List all documents
   */
  list: async (skip = 0, limit = 50, processedOnly = false): Promise<DocumentListResponse> => {
    const response = await apiClient.get<DocumentListResponse>("/documents", {
      params: { skip, limit, processed_only: processedOnly },
    });
    return response.data;
  },

  /**
   * Get a specific document
   */
  get: async (documentId: string): Promise<Document> => {
    const response = await apiClient.get<Document>(`/documents/${documentId}`);
    return response.data;
  },

  /**
   * Delete a document
   */
  delete: async (documentId: string): Promise<void> => {
    await apiClient.delete(`/documents/${documentId}`);
  },

  /**
   * Search documents
   */
  search: async (request: SearchRequest): Promise<SearchResponse> => {
    const response = await apiClient.post<SearchResponse>("/documents/search", request);
    return response.data;
  },
};

/**
 * Metrics API
 */
export const metricsApi = {
  /**
   * Get system metrics
   */
  getSystemMetrics: async (): Promise<SystemMetrics> => {
    const response = await apiClient.get<SystemMetrics>("/metrics/system");
    return response.data;
  },

  /**
   * Get complete dashboard data
   */
  getDashboard: async (): Promise<MetricsDashboard> => {
    const response = await apiClient.get<MetricsDashboard>("/metrics/dashboard");
    return response.data;
  },

  /**
   * List evaluations
   */
  listEvaluations: async (skip = 0, limit = 50): Promise<EvaluationResponse[]> => {
    const response = await apiClient.get<EvaluationResponse[]>("/metrics/evaluations", {
      params: { skip, limit },
    });
    return response.data;
  },

  /**
   * Get RAG stats
   */
  getRagStats: async (): Promise<Record<string, unknown>> => {
    const response = await apiClient.get("/metrics/rag-stats");
    return response.data;
  },
};

/**
 * Pipeline API
 */
export const pipelineApi = {
  /**
   * Get pipeline status
   */
  getStatus: async (): Promise<PipelineStatus> => {
    const response = await apiClient.get<PipelineStatus>("/pipeline/status");
    return response.data;
  },

  /**
   * List pipeline runs
   */
  listRuns: async (
    pipelineName?: string,
    status?: string,
    skip = 0,
    limit = 50
  ): Promise<{ runs: PipelineRun[]; total_count: number }> => {
    const response = await apiClient.get("/pipeline/runs", {
      params: { pipeline_name: pipelineName, status, skip, limit },
    });
    return response.data;
  },

  /**
   * Trigger ingestion pipeline
   */
  triggerIngestion: async (): Promise<PipelineRun> => {
    const response = await apiClient.post<PipelineRun>("/pipeline/trigger/ingestion");
    return response.data;
  },

  /**
   * Trigger reindex
   */
  triggerReindex: async (): Promise<{ message: string; documents_processed: number }> => {
    const response = await apiClient.post("/pipeline/trigger/reindex");
    return response.data;
  },
};

/**
 * Health API
 */
export const healthApi = {
  /**
   * Check API health
   */
  check: async (): Promise<{ status: string; version: string }> => {
    const response = await apiClient.get("/../../health");
    return response.data;
  },

  /**
   * Check readiness
   */
  ready: async (): Promise<{ ready: boolean; services: Record<string, boolean> }> => {
    const response = await apiClient.get("/../../health/ready");
    return response.data;
  },
};

export default apiClient;
