"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { FolderOpen, Plus, Search } from "lucide-react";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  ContextMenu,
  ContextMenuContent,
  ContextMenuItem,
  ContextMenuSeparator,
  ContextMenuTrigger,
} from "@/components/ui/context-menu";
import { Button } from "@/components/ui/button";
import { useProjectStore } from "@/stores/project-store";
import { RenameProjectDialog } from "@/components/rename-project-dialog";
import { DeleteProjectDialog } from "@/components/delete-project-dialog";
import { TProject } from "@/types/project";

function formatRelativeTime(date: Date): string {
  const now = new Date();
  const d = date instanceof Date ? date : new Date(date);
  const diffMs = now.getTime() - d.getTime();
  const diffSec = Math.floor(diffMs / 1000);
  const diffMin = Math.floor(diffSec / 60);
  const diffHr = Math.floor(diffMin / 60);
  const diffDay = Math.floor(diffHr / 24);

  if (diffSec < 60) return "just now";
  if (diffMin < 60) return `${diffMin}m ago`;
  if (diffHr < 24) return `${diffHr}h ago`;
  if (diffDay < 30) return `${diffDay}d ago`;
  return d.toLocaleDateString();
}

export function ArchiveView() {
  const router = useRouter();
  const {
    savedProjects,
    loadAllProjects,
    getFilteredAndSortedProjects,
    duplicateProject,
    deleteProject,
    renameProject,
    createNewProject,
  } = useProjectStore();

  const [searchQuery, setSearchQuery] = useState("");
  const [sortOption, setSortOption] = useState("createdAt-desc");
  const [renameTarget, setRenameTarget] = useState<TProject | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<TProject | null>(null);

  useEffect(() => {
    loadAllProjects();
  }, [loadAllProjects]);

  const projects = getFilteredAndSortedProjects(searchQuery, sortOption);

  const handleOpen = (projectId: string) => {
    router.push(`/editor/${projectId}`);
  };

  const handleDuplicate = async (projectId: string) => {
    await duplicateProject(projectId);
  };

  const handleRename = async (newName: string) => {
    if (renameTarget) {
      await renameProject(renameTarget.id, newName);
      setRenameTarget(null);
    }
  };

  const handleDelete = async () => {
    if (deleteTarget) {
      await deleteProject(deleteTarget.id);
      setDeleteTarget(null);
    }
  };

  const handleNewProject = async () => {
    const id = await createNewProject("Untitled Project");
    router.push(`/editor/${id}`);
  };

  return (
    <div className="h-full flex flex-col">
      <div className="p-3 space-y-2 shrink-0">
        <div className="relative">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 size-3.5 text-muted-foreground" />
          <Input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search..."
            className="pl-8 h-8 text-sm bg-background border-border"
          />
        </div>
        <Select value={sortOption} onValueChange={setSortOption}>
          <SelectTrigger className="h-8 text-xs">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="createdAt-desc">Date (newest)</SelectItem>
            <SelectItem value="createdAt-asc">Date (oldest)</SelectItem>
            <SelectItem value="name-asc">Name (A-Z)</SelectItem>
            <SelectItem value="name-desc">Name (Z-A)</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <ScrollArea className="flex-1">
        {projects.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 px-4 text-center">
            <FolderOpen className="size-10 text-muted-foreground/40 mb-3" />
            <p className="text-sm text-muted-foreground">
              {searchQuery ? "No projects match your search" : "No saved clips yet"}
            </p>
            {!searchQuery && (
              <Button
                variant="outline"
                size="sm"
                className="mt-4"
                onClick={handleNewProject}
              >
                <Plus className="size-3.5 mr-1.5" />
                Create your first project
              </Button>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-2 p-3 pt-0">
            {projects.map((project) => (
              <ContextMenu key={project.id}>
                <ContextMenuTrigger>
                  <button
                    className="w-full text-left rounded-md bg-white/[0.04] hover:bg-white/[0.08] transition-colors overflow-hidden group"
                    onClick={() => handleOpen(project.id)}
                  >
                    <div className="aspect-video bg-muted/30 flex items-center justify-center">
                      {project.thumbnail ? (
                        <img
                          src={project.thumbnail}
                          alt={project.name}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <FolderOpen className="size-6 text-muted-foreground/30" />
                      )}
                    </div>
                    <div className="px-2 py-1.5">
                      <p className="text-xs font-medium truncate">
                        {project.name}
                      </p>
                      <p className="text-[0.65rem] text-muted-foreground">
                        {formatRelativeTime(project.updatedAt)}
                      </p>
                    </div>
                  </button>
                </ContextMenuTrigger>
                <ContextMenuContent>
                  <ContextMenuItem onClick={() => handleOpen(project.id)}>
                    Open
                  </ContextMenuItem>
                  <ContextMenuItem onClick={() => handleDuplicate(project.id)}>
                    Duplicate
                  </ContextMenuItem>
                  <ContextMenuItem onClick={() => setRenameTarget(project)}>
                    Rename
                  </ContextMenuItem>
                  <ContextMenuSeparator />
                  <ContextMenuItem
                    variant="destructive"
                    onClick={() => setDeleteTarget(project)}
                  >
                    Delete
                  </ContextMenuItem>
                </ContextMenuContent>
              </ContextMenu>
            ))}
          </div>
        )}
      </ScrollArea>

      <div className="p-3 shrink-0 border-t border-border/40">
        <Button
          variant="outline"
          size="sm"
          className="w-full"
          onClick={handleNewProject}
        >
          <Plus className="size-3.5 mr-1.5" />
          New Project
        </Button>
      </div>

      <RenameProjectDialog
        isOpen={!!renameTarget}
        onOpenChange={(open) => !open && setRenameTarget(null)}
        onConfirm={handleRename}
        projectName={renameTarget?.name || ""}
      />
      <DeleteProjectDialog
        isOpen={!!deleteTarget}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        onConfirm={handleDelete}
        projectName={deleteTarget?.name}
      />
    </div>
  );
}
