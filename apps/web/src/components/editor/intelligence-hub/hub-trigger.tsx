"use client";

import { useEffect } from "react";
import { Gauge } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { usePanelStore } from "@/stores/panel-store";

export function HubTrigger() {
  const { rightPanelVisible, toggleRightPanel } = usePanelStore();

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "i") {
        e.preventDefault();
        toggleRightPanel();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [toggleRightPanel]);

  return (
    <Tooltip delayDuration={10}>
      <TooltipTrigger asChild>
        <Button
          variant={rightPanelVisible ? "default" : "secondary"}
          size="icon"
          className="size-8"
          onClick={toggleRightPanel}
        >
          <Gauge className="size-4" />
        </Button>
      </TooltipTrigger>
      <TooltipContent side="bottom" sideOffset={4}>
        <span className="text-sm">
          Intelligence Hub
          <kbd className="ml-2 text-xs opacity-60">Cmd+I</kbd>
        </span>
      </TooltipContent>
    </Tooltip>
  );
}
