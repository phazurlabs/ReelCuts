"use client";

import { Handshake } from "lucide-react";
import { ScrollArea } from "@/components/ui/scroll-area";

export function DealsView() {
  return (
    <ScrollArea className="h-full">
      <div className="p-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-medium">
          <Handshake className="size-4" />
          Deals
        </div>

        <div className="flex flex-col items-center justify-center py-12 text-center">
          <Handshake className="size-10 text-muted-foreground/40 mb-3" />
          <p className="text-sm text-muted-foreground">No active deals</p>
          <p className="text-xs text-muted-foreground/60 mt-1">
            Brand deals and partnerships will appear here.
          </p>
        </div>
      </div>
    </ScrollArea>
  );
}
