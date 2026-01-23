"use client";

import { FileText, ExternalLink } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { truncateText } from "@/lib/utils";
import type { SourceDocument } from "@/types/api";

interface SourceCardProps {
  source: SourceDocument;
  index: number;
}

export function SourceCard({ source, index }: SourceCardProps) {
  const similarityPercent = Math.round(source.similarity_score * 100);
  
  return (
    <Card className="bg-background/50 border-muted">
      <CardContent className="p-3">
        <div className="flex items-start gap-3">
          {/* Icon */}
          <div className="flex-shrink-0 p-2 bg-primary/10 rounded">
            <FileText className="h-4 w-4 text-primary" />
          </div>

          {/* Content */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center justify-between gap-2 mb-1">
              <h4 className="font-medium text-sm truncate">
                {source.document_title || `Source ${index + 1}`}
              </h4>
              <span className="flex-shrink-0 text-xs bg-primary/10 text-primary px-2 py-0.5 rounded">
                {similarityPercent}% match
              </span>
            </div>

            {source.page_number && (
              <p className="text-xs text-muted-foreground mb-2">
                Page {source.page_number}
              </p>
            )}

            <p className="text-sm text-muted-foreground">
              {truncateText(source.content, 200)}
            </p>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
