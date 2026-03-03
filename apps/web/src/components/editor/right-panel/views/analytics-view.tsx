"use client";

import { BarChart3 } from "lucide-react";
import { ScrollArea } from "@/components/ui/scroll-area";

export function AnalyticsView() {
  return (
    <ScrollArea className="h-full">
      <div className="p-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-medium">
          <BarChart3 className="size-4" />
          Analytics
        </div>

        <div className="flex flex-col items-center justify-center py-12 text-center">
          <BarChart3 className="size-10 text-muted-foreground/40 mb-3" />
          <p className="text-sm text-muted-foreground">No analytics data yet</p>
          <p className="text-xs text-muted-foreground/60 mt-1">
            Publish content to start tracking performance metrics.
          </p>
        </div>
      </div>
    </ScrollArea>
  );
}
