import {
  Gauge,
  Handshake,
  Share2,
  Target,
  BarChart3,
  FolderOpen,
  LucideIcon,
} from "lucide-react";
import { create } from "zustand";
import { persist } from "zustand/middleware";

export type RightPanelTab =
  | "score"
  | "deals"
  | "social"
  | "intent"
  | "analytics"
  | "archive";

export type TabGroup = "intelligence" | "content";

export interface RightPanelTabConfig {
  icon: LucideIcon;
  label: string;
  group: TabGroup;
}

export const rightPanelTabs: Record<RightPanelTab, RightPanelTabConfig> = {
  score: { icon: Gauge, label: "Score", group: "intelligence" },
  deals: { icon: Handshake, label: "Deals", group: "intelligence" },
  social: { icon: Share2, label: "Social", group: "intelligence" },
  intent: { icon: Target, label: "Intent", group: "intelligence" },
  analytics: { icon: BarChart3, label: "Analytics", group: "intelligence" },
  archive: { icon: FolderOpen, label: "Archive", group: "content" },
};

interface RightPanelStore {
  activeTab: RightPanelTab;
  setActiveTab: (tab: RightPanelTab) => void;
}

export const useRightPanelStore = create<RightPanelStore>()(
  persist(
    (set) => ({
      activeTab: "score",
      setActiveTab: (tab) => set({ activeTab: tab }),
    }),
    {
      name: "right-panel",
    }
  )
);
