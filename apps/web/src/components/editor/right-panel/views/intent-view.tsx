"use client";

import { Target } from "lucide-react";
import { ScrollArea } from "@/components/ui/scroll-area";

export function IntentView() {
  return (
    <ScrollArea className="h-full">
      <div className="p-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-medium">
          <Target className="size-4" />
          Intent Signals
        </div>

        <div className="flex flex-col items-center justify-center py-12 text-center">
          <Target className="size-10 text-muted-foreground/40 mb-3" />
          <p className="text-sm text-muted-foreground">No surge alerts</p>
          <p className="text-xs text-muted-foreground/60 mt-1">
            Audience intent and trending signals will appear here.
          </p>
        </div>
      </div>
    </ScrollArea>
  );
}
