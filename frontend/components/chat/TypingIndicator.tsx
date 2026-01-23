"use client";

import { motion } from "framer-motion";
import { Bot } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

export function TypingIndicator() {
  return (
    <div className="flex gap-3">
      {/* Avatar */}
      <div className="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center bg-muted">
        <Bot className="h-4 w-4" />
      </div>

      {/* Typing animation */}
      <Card className="bg-muted shadow-sm">
        <CardContent className="p-3">
          <div className="flex items-center gap-1">
            {[0, 1, 2].map((i) => (
              <motion.div
                key={i}
                className="w-2 h-2 bg-muted-foreground rounded-full"
                animate={{
                  y: [0, -4, 0],
                }}
                transition={{
                  duration: 0.6,
                  repeat: Infinity,
                  delay: i * 0.15,
                }}
              />
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
