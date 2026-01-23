"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  MessageSquare,
  LayoutDashboard,
  GitBranch,
  Upload,
  Plus,
  Trash2,
  ChevronLeft,
  ChevronRight,
  History,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { useUIStore } from "@/lib/store";
import { useChat } from "@/hooks/useChat";
import { cn } from "@/lib/utils";
import { formatRelativeTime, truncateText } from "@/lib/utils";
import { NAV_ITEMS } from "@/lib/constants";

export function Sidebar() {
  const pathname = usePathname();
  const { sidebarOpen, toggleSidebar } = useUIStore();
  const { sessions, currentSessionId, selectSession, createSession, deleteSession } = useChat();
  const [hoveredSession, setHoveredSession] = useState<string | null>(null);

  const getIcon = (iconName: string) => {
    switch (iconName) {
      case "MessageSquare":
        return <MessageSquare className="h-4 w-4" />;
      case "LayoutDashboard":
        return <LayoutDashboard className="h-4 w-4" />;
      case "Upload":
        return <Upload className="h-4 w-4" />;
      case "GitBranch":
        return <GitBranch className="h-4 w-4" />;
      default:
        return null;
    }
  };

  return (
    <>
      {/* Sidebar */}
      <motion.aside
        initial={false}
        animate={{ width: sidebarOpen ? 280 : 60 }}
        className={cn(
          "hidden md:flex flex-col border-r bg-muted/30 h-[calc(100vh-3.5rem)]",
          "transition-all duration-300"
        )}
      >
        {/* Toggle button */}
        <div className="flex justify-end p-2">
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleSidebar}
            className="h-8 w-8"
          >
            {sidebarOpen ? (
              <ChevronLeft className="h-4 w-4" />
            ) : (
              <ChevronRight className="h-4 w-4" />
            )}
          </Button>
        </div>

        {/* Navigation */}
        <nav className="flex flex-col gap-1 px-2">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 px-3 py-2 rounded-lg transition-colors",
                pathname === item.href
                  ? "bg-primary text-primary-foreground"
                  : "hover:bg-muted"
              )}
            >
              {getIcon(item.icon)}
              {sidebarOpen && <span className="text-sm">{item.title}</span>}
            </Link>
          ))}
        </nav>

        {/* Chat history section */}
        {sidebarOpen && pathname === "/" && (
          <div className="flex-1 flex flex-col mt-4 border-t">
            <div className="flex items-center justify-between px-4 py-3">
              <div className="flex items-center gap-2 text-sm font-medium">
                <History className="h-4 w-4" />
                <span>Chat History</span>
              </div>
              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7"
                onClick={() => createSession()}
              >
                <Plus className="h-4 w-4" />
              </Button>
            </div>

            {/* Session list */}
            <div className="flex-1 overflow-y-auto px-2 pb-4">
              <div className="space-y-1">
                {sessions.map((session) => (
                  <div
                    key={session.id}
                    className={cn(
                      "group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer transition-colors",
                      currentSessionId === session.id
                        ? "bg-primary/10 text-primary"
                        : "hover:bg-muted"
                    )}
                    onClick={() => selectSession(session.id)}
                    onMouseEnter={() => setHoveredSession(session.id)}
                    onMouseLeave={() => setHoveredSession(null)}
                  >
                    <MessageSquare className="h-4 w-4 flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm truncate">
                        {session.title || "New Chat"}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {formatRelativeTime(session.updated_at)}
                      </p>
                    </div>
                    
                    <AnimatePresence>
                      {hoveredSession === session.id && (
                        <motion.div
                          initial={{ opacity: 0 }}
                          animate={{ opacity: 1 }}
                          exit={{ opacity: 0 }}
                        >
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-6 w-6 text-muted-foreground hover:text-destructive"
                            onClick={(e) => {
                              e.stopPropagation();
                              deleteSession(session.id);
                            }}
                          >
                            <Trash2 className="h-3 w-3" />
                          </Button>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                ))}

                {sessions.length === 0 && (
                  <p className="text-sm text-muted-foreground text-center py-4">
                    No chat history yet
                  </p>
                )}
              </div>
            </div>
          </div>
        )}
      </motion.aside>
    </>
  );
}
