"use client";

import { Share2 } from "lucide-react";
import { ScrollArea } from "@/components/ui/scroll-area";

export function SocialView() {
  return (
    <ScrollArea className="h-full">
      <div className="p-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-medium">
          <Share2 className="size-4" />
          Social
        </div>

        <div className="flex flex-col items-center justify-center py-12 text-center">
          <Share2 className="size-10 text-muted-foreground/40 mb-3" />
          <p className="text-sm text-muted-foreground">No social accounts linked</p>
          <p className="text-xs text-muted-foreground/60 mt-1">
            Connect your social accounts to see performance data.
          </p>
        </div>
      </div>
    </ScrollArea>
  );
}
