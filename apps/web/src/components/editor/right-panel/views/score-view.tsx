"use client";

import { Gauge } from "lucide-react";
import { ScrollArea } from "@/components/ui/scroll-area";

export function ScoreView() {
  return (
    <ScrollArea className="h-full">
      <div className="p-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-medium">
          <Gauge className="size-4" />
          Composite Score
        </div>

        <div className="flex flex-col items-center gap-3 py-8">
          <div className="text-5xl font-bold tabular-nums">—</div>
          <p className="text-xs text-muted-foreground">
            Overall performance score
          </p>
        </div>

        <div className="space-y-3">
          {["Engagement", "Reach", "Quality", "Consistency"].map(
            (category) => (
              <div
                key={category}
                className="flex items-center justify-between rounded-md bg-white/[0.04] px-3 py-2.5"
              >
                <span className="text-sm text-muted-foreground">
                  {category}
                </span>
                <span className="text-sm font-medium tabular-nums">—</span>
              </div>
            )
          )}
        </div>

        <p className="text-xs text-muted-foreground text-center pt-4">
          Score data will populate once analytics are connected.
        </p>
      </div>
    </ScrollArea>
  );
}
