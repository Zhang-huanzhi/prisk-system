"use client";

import { useCallback, useState } from "react";
import type { Project, RecentProject } from "@/types/audit";

const RECENT_STORAGE_KEY = "prisk.recentProjects";
const MAX_RECENT_PROJECTS = 6;

export function readRecentProjects(): RecentProject[] {
  try {
    const raw = window.localStorage.getItem(RECENT_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as Array<string | RecentProject>;
    return parsed.map((item) =>
      typeof item === "string"
        ? { project_id: "", name: item.split(/[\\/]/).pop() ?? item, path: item }
        : item,
    );
  } catch {
    return [];
  }
}

function saveRecentProjects(items: RecentProject[]): void {
  try {
    window.localStorage.setItem(RECENT_STORAGE_KEY, JSON.stringify(items));
  } catch {
    // ignore storage quota errors
  }
}

export function useProjectHistory() {
  const [recentProjects, setRecentProjects] = useState<RecentProject[]>([]);

  const hydrateRecentProjects = useCallback((): RecentProject[] => {
    const recent = readRecentProjects();
    setRecentProjects(recent);
    return recent;
  }, []);

  const recordRecentProject = useCallback((loaded: Project): RecentProject[] => {
    const existing = readRecentProjects().filter((item) => item.path !== loaded.path);
    const updated = [
      { project_id: loaded.project_id, name: loaded.name, path: loaded.path },
      ...existing,
    ].slice(0, MAX_RECENT_PROJECTS);
    setRecentProjects(updated);
    saveRecentProjects(updated);
    return updated;
  }, []);

  return {
    recentProjects,
    hydrateRecentProjects,
    recordRecentProject,
  };
}
