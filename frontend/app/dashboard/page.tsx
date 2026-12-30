"use client";

import { useMetrics } from "@/hooks/useMetrics";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  FileText,
  MessageSquare,
  Database,
  Clock,
  TrendingUp,
  Activity,
  CheckCircle,
  AlertCircle,
  Brain,
} from "lucide-react";
import { formatNumber, formatDuration } from "@/lib/utils";
import { EvaluationPanel } from "@/components/evaluation/EvaluationPanel";

export default function DashboardPage() {
  const {
    systemMetrics,
    dashboard,
    isLoadingDashboard,
    evaluations,
  } = useMetrics();

  if (isLoadingDashboard) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>
    );
  }

  const metrics = systemMetrics || dashboard?.system_metrics;
  const evalSummary = dashboard?.evaluation_summary;

  return (
    <div className="container py-6 space-y-6 overflow-y-auto h-[calc(100vh-3.5rem)]">
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">
          Monitor your RAG system performance and metrics
        </p>
      </div>

      {/* System Metrics Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Documents</CardTitle>
            <FileText className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {formatNumber(metrics?.total_documents || 0)}
            </div>
            <p className="text-xs text-muted-foreground">
              {formatNumber(metrics?.total_chunks || 0)} chunks indexed
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Chat Sessions</CardTitle>
            <MessageSquare className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {formatNumber(metrics?.total_chat_sessions || 0)}
            </div>
            <p className="text-xs text-muted-foreground">
              {formatNumber(metrics?.total_messages || 0)} messages total
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Vector Store</CardTitle>
            <Database className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {formatNumber(metrics?.total_embeddings || 0)}
            </div>
            <p className="text-xs text-muted-foreground">embeddings stored</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg Response</CardTitle>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {metrics?.average_response_time_ms
                ? formatDuration(metrics.average_response_time_ms)
                : "N/A"}
            </div>
            <p className="text-xs text-muted-foreground">average latency</p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs for detailed views */}
      <Tabs defaultValue="evaluation" className="space-y-4">
        <TabsList>
          <TabsTrigger value="evaluation">RAGAS Evaluation</TabsTrigger>
          <TabsTrigger value="test">Test Evaluation</TabsTrigger>
          <TabsTrigger value="performance">Performance</TabsTrigger>
        </TabsList>

        <TabsContent value="evaluation" className="space-y-4">
          {/* RAGAS Metrics */}
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Faithfulness</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {evalSummary?.average_faithfulness != null
                    ? `${(evalSummary.average_faithfulness * 100).toFixed(1)}%`
                    : "N/A"}
                </div>
                <p className="text-xs text-muted-foreground">
                  Response factual accuracy
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Answer Relevancy</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {evalSummary?.average_answer_relevancy != null
                    ? `${(evalSummary.average_answer_relevancy * 100).toFixed(1)}%`
                    : "N/A"}
                </div>
                <p className="text-xs text-muted-foreground">
                  Answer relevance to query
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Context Precision</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {evalSummary?.average_context_precision != null
                    ? `${(evalSummary.average_context_precision * 100).toFixed(1)}%`
                    : "N/A"}
                </div>
                <p className="text-xs text-muted-foreground">
                  Retrieved context precision
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium">Context Recall</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {evalSummary?.average_context_recall != null
                    ? `${(evalSummary.average_context_recall * 100).toFixed(1)}%`
                    : "N/A"}
                </div>
                <p className="text-xs text-muted-foreground">
                  Retrieved context recall
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Recent Evaluations */}
          <Card>
            <CardHeader>
              <CardTitle>Recent Evaluations</CardTitle>
              <CardDescription>
                Latest RAGAS evaluation results
              </CardDescription>
            </CardHeader>
            <CardContent>
              {evaluations && evaluations.length > 0 ? (
                <div className="space-y-4">
                  {evaluations.slice(0, 5).map((evaluation) => (
                    <div
                      key={evaluation.id}
                      className="flex items-start gap-4 p-4 border rounded-lg"
                    >
                      <div className="flex-1">
                        <p className="font-medium truncate">{evaluation.query}</p>
                        <p className="text-sm text-muted-foreground line-clamp-2">
                          {evaluation.response}
                        </p>
                      </div>
                      <div className="flex gap-2">
                        {evaluation.metrics.faithfulness != null && (
                          <span className="text-xs bg-green-100 text-green-800 px-2 py-1 rounded">
                            F: {(evaluation.metrics.faithfulness * 100).toFixed(0)}%
                          </span>
                        )}
                        {evaluation.metrics.answer_relevancy != null && (
                          <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">
                            R: {(evaluation.metrics.answer_relevancy * 100).toFixed(0)}%
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-muted-foreground text-center py-8">
                  No evaluations yet. Run some queries to generate evaluation data.
                </p>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="performance" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Performance Overview</CardTitle>
              <CardDescription>
                System performance metrics over time
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-[300px] flex items-center justify-center text-muted-foreground">
                Performance charts will be displayed here when data is available.
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="test" className="space-y-4">
          <EvaluationPanel />
        </TabsContent>
      </Tabs>
    </div>
  );
}
