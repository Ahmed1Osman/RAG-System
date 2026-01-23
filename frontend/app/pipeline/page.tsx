"use client";

import { usePipeline } from "@/hooks/usePipeline";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Play,
  RefreshCw,
  CheckCircle,
  XCircle,
  Clock,
  Loader2,
  FileText,
  Database,
  Activity,
} from "lucide-react";
import { formatRelativeTime, formatDuration } from "@/lib/utils";
import { cn } from "@/lib/utils";

export default function PipelinePage() {
  const {
    status,
    runs,
    isLoadingStatus,
    triggerIngestion,
    isTriggering,
    triggerReindex,
    isReindexing,
  } = usePipeline();

  const getStatusIcon = (pipelineStatus: string) => {
    switch (pipelineStatus) {
      case "completed":
        return <CheckCircle className="h-5 w-5 text-green-500" />;
      case "failed":
        return <XCircle className="h-5 w-5 text-red-500" />;
      case "running":
        return <Loader2 className="h-5 w-5 text-blue-500 animate-spin" />;
      case "pending":
        return <Clock className="h-5 w-5 text-yellow-500" />;
      default:
        return <Clock className="h-5 w-5 text-gray-400" />;
    }
  };

  const getStatusBadgeClass = (pipelineStatus: string) => {
    switch (pipelineStatus) {
      case "completed":
        return "bg-green-100 text-green-800";
      case "failed":
        return "bg-red-100 text-red-800";
      case "running":
        return "bg-blue-100 text-blue-800";
      case "pending":
        return "bg-yellow-100 text-yellow-800";
      default:
        return "bg-gray-100 text-gray-800";
    }
  };

  if (isLoadingStatus) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>
    );
  }

  return (
    <div className="container py-6 space-y-6 overflow-y-auto h-[calc(100vh-3.5rem)]">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Pipeline Management</h1>
          <p className="text-muted-foreground">
            Monitor and control data processing pipelines
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            onClick={triggerIngestion}
            disabled={isTriggering}
          >
            {isTriggering ? (
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
            ) : (
              <Play className="h-4 w-4 mr-2" />
            )}
            Run Ingestion
          </Button>
          <Button
            variant="outline"
            onClick={triggerReindex}
            disabled={isReindexing}
          >
            {isReindexing ? (
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
            ) : (
              <RefreshCw className="h-4 w-4 mr-2" />
            )}
            Reindex All
          </Button>
        </div>
      </div>

      {/* Pipeline Status Cards */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Ingestion Pipeline</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              {getStatusIcon(status?.ingestion?.last_run_status as string || "never_run")}
              <span className={cn(
                "text-xs px-2 py-1 rounded",
                getStatusBadgeClass(status?.ingestion?.last_run_status as string || "never_run")
              )}>
                {(status?.ingestion?.last_run_status as string) || "Never Run"}
              </span>
            </div>
            {status?.ingestion?.last_run_time ? (
              <p className="text-xs text-muted-foreground mt-2">
                Last run: {formatRelativeTime(status.ingestion.last_run_time as string)}
              </p>
            ) : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Embedding Pipeline</CardTitle>
            <Database className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              {getStatusIcon(status?.embedding?.last_run_status as string || "never_run")}
              <span className={cn(
                "text-xs px-2 py-1 rounded",
                getStatusBadgeClass(status?.embedding?.last_run_status as string || "never_run")
              )}>
                {(status?.embedding?.last_run_status as string) || "Never Run"}
              </span>
            </div>
            {status?.embedding?.last_run_time ? (
              <p className="text-xs text-muted-foreground mt-2">
                Last run: {formatRelativeTime(status.embedding.last_run_time as string)}
              </p>
            ) : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Evaluation Pipeline</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              {getStatusIcon(status?.evaluation?.last_run_status as string || "never_run")}
              <span className={cn(
                "text-xs px-2 py-1 rounded",
                getStatusBadgeClass(status?.evaluation?.last_run_status as string || "never_run")
              )}>
                {(status?.evaluation?.last_run_status as string) || "Never Run"}
              </span>
            </div>
            {status?.evaluation?.last_run_time ? (
              <p className="text-xs text-muted-foreground mt-2">
                Last run: {formatRelativeTime(status.evaluation.last_run_time as string)}
              </p>
            ) : null}
          </CardContent>
        </Card>
      </div>

      {/* Recent Pipeline Runs */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Pipeline Runs</CardTitle>
          <CardDescription>
            History of pipeline executions
          </CardDescription>
        </CardHeader>
        <CardContent>
          {runs.length > 0 ? (
            <div className="space-y-4">
              {runs.map((run) => (
                <div
                  key={run.id}
                  className="flex items-center justify-between p-4 border rounded-lg"
                >
                  <div className="flex items-center gap-4">
                    {getStatusIcon(run.status)}
                    <div>
                      <p className="font-medium capitalize">{run.pipeline_name}</p>
                      <p className="text-sm text-muted-foreground">
                        {formatRelativeTime(run.created_at)}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4 text-sm">
                    <div className="text-right">
                      <p>{run.documents_processed} docs</p>
                      <p className="text-muted-foreground">
                        {run.chunks_created} chunks
                      </p>
                    </div>
                    {run.duration_seconds && (
                      <span className="text-muted-foreground">
                        {formatDuration(run.duration_seconds * 1000)}
                      </span>
                    )}
                    <span className={cn(
                      "px-2 py-1 rounded text-xs",
                      getStatusBadgeClass(run.status)
                    )}>
                      {run.status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-muted-foreground text-center py-8">
              No pipeline runs yet. Click &quot;Run Ingestion&quot; to process documents.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
