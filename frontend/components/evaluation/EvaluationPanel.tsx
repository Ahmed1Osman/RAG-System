"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { API_V1_URL } from "@/lib/constants";
import { Brain, CheckCircle, AlertCircle, TrendingUp } from "lucide-react";

interface EvaluationMetrics {
  faithfulness: number | null;
  answer_relevancy: number | null;
  context_precision: number | null;
  context_recall: number | null;
}

interface EvaluationResult {
  id: string;
  query: string;
  response: string;
  metrics: EvaluationMetrics;
  status: "completed" | "unavailable";
  error: string | null;
  created_at: string;
}

export function EvaluationPanel() {
  const [query, setQuery] = useState("");
  const [response, setResponse] = useState("");
  const [contexts, setContexts] = useState("");
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [result, setResult] = useState<EvaluationResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleEvaluate = async () => {
    if (!query || !response) {
      setError("Please provide both query and response");
      return;
    }

    setIsEvaluating(true);
    setError(null);
    setResult(null);

    try {
      const contextList = contexts
        .split("\n")
        .filter(c => c.trim())
        .map(c => c.trim());

      const apiResponse = await fetch(`${API_V1_URL}/metrics/evaluate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query,
          response,
          contexts: contextList,
        }),
      });

      if (!apiResponse.ok) {
        throw new Error("Evaluation failed");
      }

      const data: EvaluationResult = await apiResponse.json();
      if (data.status === "unavailable") {
        throw new Error(data.error ?? "Evaluation is not available");
      }
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "An error occurred");
    } finally {
      setIsEvaluating(false);
    }
  };

  const MetricCard = ({ 
    label, 
    value, 
    icon: Icon, 
    color 
  }: { 
    label: string; 
    value: number | null; 
    icon: any; 
    color: string;
  }) => (
    <div className="flex items-center space-x-3 p-3 rounded-lg bg-muted/50">
      <Icon className={`h-5 w-5 ${color}`} />
      <div className="flex-1">
        <div className="flex justify-between items-center mb-1">
          <span className="text-sm font-medium">{label}</span>
          <span className="text-sm font-bold">{value === null ? "N/A" : `${(value * 100).toFixed(1)}%`}</span>
        </div>
        <Progress value={(value ?? 0) * 100} className="h-2" />
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Brain className="h-5 w-5" />
            RAG System Evaluation
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label htmlFor="query">Query</Label>
              <Textarea
                id="query"
                placeholder="Enter the user query..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                className="min-h-[80px]"
              />
            </div>
            <div>
              <Label htmlFor="response">Response</Label>
              <Textarea
                id="response"
                placeholder="Enter the AI response..."
                value={response}
                onChange={(e) => setResponse(e.target.value)}
                className="min-h-[80px]"
              />
            </div>
          </div>

          <div>
            <Label htmlFor="contexts">Contexts (one per line)</Label>
            <Textarea
              id="contexts"
              placeholder="Enter retrieved context documents, one per line..."
              value={contexts}
              onChange={(e) => setContexts(e.target.value)}
              className="min-h-[100px]"
            />
          </div>

          {error && (
            <div className="flex items-center gap-2 p-3 rounded-lg bg-destructive/10 text-destructive">
              <AlertCircle className="h-4 w-4" />
              <span className="text-sm">{error}</span>
            </div>
          )}

          <Button 
            onClick={handleEvaluate} 
            disabled={isEvaluating || !query || !response}
            className="w-full"
          >
            {isEvaluating ? "Evaluating..." : "Evaluate Response"}
          </Button>
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CheckCircle className="h-5 w-5 text-green-600" />
              Evaluation Results
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <MetricCard
                label="Faithfulness"
                value={result.metrics.faithfulness}
                icon={CheckCircle}
                color="text-green-600"
              />
              <MetricCard
                label="Answer Relevancy"
                value={result.metrics.answer_relevancy}
                icon={TrendingUp}
                color="text-blue-600"
              />
              <MetricCard
                label="Context Precision"
                value={result.metrics.context_precision}
                icon={Brain}
                color="text-purple-600"
              />
              <MetricCard
                label="Context Recall"
                value={result.metrics.context_recall}
                icon={AlertCircle}
                color="text-orange-600"
              />
            </div>

            <div className="pt-4 border-t">
              <div className="text-sm text-muted-foreground">
                <p><strong>Query:</strong> {result.query}</p>
                <p className="mt-2"><strong>Response:</strong> {result.response}</p>
                <p className="mt-2">
                  <strong>Evaluated at:</strong> {new Date(result.created_at).toLocaleString()}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
