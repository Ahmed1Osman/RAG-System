/**
 * Metrics-specific type definitions
 */

export interface MetricCard {
  title: string;
  value: string | number;
  change?: number;
  changeLabel?: string;
  icon?: string;
  trend?: "up" | "down" | "neutral";
}

export interface ChartDataPoint {
  name: string;
  value: number;
  [key: string]: string | number;
}

export interface RAGASScores {
  faithfulness: number;
  answerRelevancy: number;
  contextPrecision: number;
  contextRecall: number;
}

export interface PerformanceData {
  timestamp: string;
  latency: number;
  throughput: number;
  errorRate: number;
}

export interface EvaluationTableRow {
  id: string;
  query: string;
  faithfulness: number;
  relevancy: number;
  precision: number;
  recall: number;
  latency: number;
  timestamp: string;
}
