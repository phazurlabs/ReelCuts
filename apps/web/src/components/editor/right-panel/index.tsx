"use client";

import { TabBar } from "./tabbar";
import { useRightPanelStore, RightPanelTab } from "./store";
import { Separator } from "@/components/ui/separator";
import { ScoreView } from "./views/score-view";
import { DealsView } from "./views/deals-view";
import { SocialView } from "./views/social-view";
import { IntentView } from "./views/intent-view";
import { AnalyticsView } from "./views/analytics-view";
import { ArchiveView } from "./views/archive-view";

const viewMap: Record<RightPanelTab, React.ReactNode> = {
  score: <ScoreView />,
  deals: <DealsView />,
  social: <SocialView />,
  intent: <IntentView />,
  analytics: <AnalyticsView />,
  archive: <ArchiveView />,
};

export function RightPanel() {
  const { activeTab } = useRightPanelStore();

  return (
    <div className="h-full flex bg-panel">
      <div className="flex-1 overflow-hidden">{viewMap[activeTab]}</div>
      <Separator orientation="vertical" />
      <TabBar />
    </div>
  );
}
