"use client";

import { useCallback } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { pipelineApi } from "@/lib/api";
import { QUERY_KEYS } from "@/lib/constants";

/**
 * Custom hook for pipeline management
 */
export function usePipeline() {
  const queryClient = useQueryClient();

  // Fetch pipeline status
  const statusQuery = useQuery({
    queryKey: [QUERY_KEYS.PIPELINE_STATUS],
    queryFn: () => pipelineApi.getStatus(),
    refetchInterval: 10000, // Refetch every 10 seconds
  });

  // Fetch pipeline runs
  const runsQuery = useQuery({
    queryKey: [QUERY_KEYS.PIPELINE_RUNS],
    queryFn: () => pipelineApi.listRuns(),
  });

  // Trigger ingestion mutation
  const triggerIngestionMutation = useMutation({
    mutationFn: () => pipelineApi.triggerIngestion(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.PIPELINE_STATUS] });
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.PIPELINE_RUNS] });
    },
  });

  // Trigger reindex mutation
  const triggerReindexMutation = useMutation({
    mutationFn: () => pipelineApi.triggerReindex(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.PIPELINE_STATUS] });
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.PIPELINE_RUNS] });
      queryClient.invalidateQueries({ queryKey: [QUERY_KEYS.SYSTEM_METRICS] });
    },
  });

  // Actions
  const triggerIngestion = useCallback(() => {
    triggerIngestionMutation.mutate();
  }, [triggerIngestionMutation]);

  const triggerReindex = useCallback(() => {
    triggerReindexMutation.mutate();
  }, [triggerReindexMutation]);

  return {
    // Status
    status: statusQuery.data,
    isLoadingStatus: statusQuery.isLoading,
    statusError: statusQuery.error,

    // Runs
    runs: runsQuery.data?.runs || [],
    totalRuns: runsQuery.data?.total_count || 0,
    isLoadingRuns: runsQuery.isLoading,
    runsError: runsQuery.error,

    // Mutations
    triggerIngestion,
    isTriggering: triggerIngestionMutation.isPending,
    triggerError: triggerIngestionMutation.error,

    triggerReindex,
    isReindexing: triggerReindexMutation.isPending,
    reindexError: triggerReindexMutation.error,

    // Refetch
    refetchStatus: statusQuery.refetch,
    refetchRuns: runsQuery.refetch,
  };
}
