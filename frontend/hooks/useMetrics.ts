"use client";

import { useQuery } from "@tanstack/react-query";
import { metricsApi } from "@/lib/api";
import { QUERY_KEYS } from "@/lib/constants";

/**
 * Custom hook for metrics data
 */
export function useMetrics() {
  // Fetch system metrics
  const systemMetricsQuery = useQuery({
    queryKey: [QUERY_KEYS.SYSTEM_METRICS],
    queryFn: () => metricsApi.getSystemMetrics(),
    refetchInterval: 30000, // Refetch every 30 seconds
  });

  // Fetch complete dashboard data
  const dashboardQuery = useQuery({
    queryKey: [QUERY_KEYS.METRICS],
    queryFn: () => metricsApi.getDashboard(),
    refetchInterval: 60000, // Refetch every minute
  });

  // Fetch evaluations
  const evaluationsQuery = useQuery({
    queryKey: [QUERY_KEYS.EVALUATIONS],
    queryFn: () => metricsApi.listEvaluations(),
  });

  // Fetch RAG stats
  const ragStatsQuery = useQuery({
    queryKey: ["ragStats"],
    queryFn: () => metricsApi.getRagStats(),
  });

  return {
    // System Metrics
    systemMetrics: systemMetricsQuery.data,
    isLoadingSystemMetrics: systemMetricsQuery.isLoading,
    systemMetricsError: systemMetricsQuery.error,

    // Dashboard
    dashboard: dashboardQuery.data,
    isLoadingDashboard: dashboardQuery.isLoading,
    dashboardError: dashboardQuery.error,

    // Evaluations
    evaluations: evaluationsQuery.data,
    isLoadingEvaluations: evaluationsQuery.isLoading,
    evaluationsError: evaluationsQuery.error,

    // RAG Stats
    ragStats: ragStatsQuery.data,
    isLoadingRagStats: ragStatsQuery.isLoading,

    // Refetch functions
    refetchSystemMetrics: systemMetricsQuery.refetch,
    refetchDashboard: dashboardQuery.refetch,
    refetchEvaluations: evaluationsQuery.refetch,
  };
}
