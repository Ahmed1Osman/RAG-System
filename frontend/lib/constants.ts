/**
 * Application constants
 */

export const APP_NAME = "RAG Portfolio";
export const APP_DESCRIPTION = "Personal AI Assistant powered by RAG technology";

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const API_V1_URL = `${API_BASE_URL}/api/v1`;

export const ROUTES = {
  HOME: "/",
  DASHBOARD: "/dashboard",
  PIPELINE: "/pipeline",
  DOCUMENTS: "/documents",
  UPLOAD: "/upload",
} as const;

export const NAV_ITEMS = [
  {
    title: "Chat",
    href: ROUTES.HOME,
    icon: "MessageSquare",
    description: "Chat with your AI assistant",
  },
  {
    title: "Dashboard",
    href: ROUTES.DASHBOARD,
    icon: "LayoutDashboard",
    description: "View metrics and analytics",
  },
  {
    title: "Upload",
    href: ROUTES.UPLOAD,
    icon: "Upload",
    description: "Upload documents for processing",
  },
  {
    title: "Pipeline",
    href: ROUTES.PIPELINE,
    icon: "GitBranch",
    description: "Monitor data pipelines",
  },
] as const;

export const CHAT_CONFIG = {
  MAX_MESSAGE_LENGTH: 4096,
  DEFAULT_TOP_K: 5,
  DEFAULT_TEMPERATURE: 0.7,
  STREAM_ENABLED: true,
} as const;

export const METRIC_LABELS = {
  faithfulness: "Faithfulness",
  answer_relevancy: "Answer Relevancy",
  context_precision: "Context Precision",
  context_recall: "Context Recall",
} as const;

export const STATUS_COLORS = {
  healthy: "text-green-500",
  running: "text-blue-500",
  pending: "text-yellow-500",
  completed: "text-green-500",
  failed: "text-red-500",
  never_run: "text-gray-500",
} as const;

export const QUERY_KEYS = {
  SESSIONS: "sessions",
  SESSION: "session",
  DOCUMENTS: "documents",
  DOCUMENT: "document",
  METRICS: "metrics",
  SYSTEM_METRICS: "systemMetrics",
  PIPELINE_STATUS: "pipelineStatus",
  PIPELINE_RUNS: "pipelineRuns",
  EVALUATIONS: "evaluations",
} as const;
