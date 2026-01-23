/**
 * API type definitions
 */

// Chat Types
export interface SourceDocument {
  content: string;
  document_id?: string;
  document_title?: string;
  page_number?: number;
  similarity_score: number;
  metadata?: Record<string, unknown>;
}

export interface ChatRequest {
  message: string;
  session_id?: string;
  include_sources?: boolean;
  top_k?: number;
  temperature?: number;
  model?: string;
}

export interface ChatResponse {
  message: string;
  session_id: string;
  message_id: string;
  sources: SourceDocument[];
  metrics: Record<string, unknown>;
  created_at: string;
}

export interface Message {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  sources?: SourceDocument[];
  metrics?: Record<string, unknown>;
  created_at: string;
}

export interface Session {
  id: string;
  title?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface SessionWithMessages extends Session {
  messages: Message[];
}

// Document Types
export interface Document {
  id: string;
  filename: string;
  file_path: string;
  file_size?: number;
  content_type: string;
  title?: string;
  author?: string;
  num_pages?: number;
  is_processed: boolean;
  processing_error?: string;
  chunk_count: number;
  metadata?: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface DocumentListResponse {
  documents: Document[];
  total_count: number;
  processed_count: number;
}

export interface DocumentChunk {
  id: string;
  document_id: string;
  chunk_index: number;
  content: string;
  start_page?: number;
  end_page?: number;
  metadata?: Record<string, unknown>;
  created_at: string;
}

export interface SearchRequest {
  query: string;
  top_k?: number;
  score_threshold?: number;
  document_ids?: string[];
}

export interface SearchResult {
  content: string;
  document_id: string;
  document_title?: string;
  chunk_index: number;
  similarity_score: number;
  metadata?: Record<string, unknown>;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
  total_results: number;
  search_time_ms: number;
}

// Metrics Types
export interface RAGASMetrics {
  faithfulness?: number;
  answer_relevancy?: number;
  context_precision?: number;
  context_recall?: number;
}

export interface SystemMetrics {
  total_documents: number;
  total_chunks: number;
  total_embeddings: number;
  total_chat_sessions: number;
  total_messages: number;
  average_response_time_ms?: number;
  vector_store_size_mb?: number;
}

export interface EvaluationSummary {
  total_evaluations: number;
  average_faithfulness?: number;
  average_answer_relevancy?: number;
  average_context_precision?: number;
  average_context_recall?: number;
  average_latency_ms?: number;
  period_start?: string;
  period_end?: string;
}

export interface PerformanceMetrics {
  timestamp: string;
  requests_per_minute: number;
  average_latency_ms: number;
  p95_latency_ms: number;
  p99_latency_ms: number;
  error_rate: number;
  cache_hit_rate: number;
}

export interface EvaluationResponse {
  id: string;
  query: string;
  response: string;
  metrics: RAGASMetrics;
  latency_ms?: number;
  num_tokens?: number;
  created_at: string;
}

export interface MetricsDashboard {
  system_metrics: SystemMetrics;
  evaluation_summary: EvaluationSummary;
  performance_history: PerformanceMetrics[];
  recent_evaluations: EvaluationResponse[];
}

// Pipeline Types
export interface PipelineRun {
  id: string;
  pipeline_name: string;
  status: "pending" | "running" | "completed" | "failed";
  started_at?: string;
  completed_at?: string;
  duration_seconds?: number;
  documents_processed: number;
  chunks_created: number;
  embeddings_generated: number;
  error?: string;
  metadata?: Record<string, unknown>;
  created_at: string;
}

export interface PipelineStatus {
  ingestion: Record<string, unknown>;
  embedding: Record<string, unknown>;
  evaluation: Record<string, unknown>;
  last_run?: PipelineRun;
}
