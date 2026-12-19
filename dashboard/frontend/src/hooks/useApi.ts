import { useState, useEffect, useCallback } from "react";
import type {
  ArtifactEntry,
  HistoryData,
  ProjectSummary,
  WorkflowStep,
  AppSettings,
  ArtifactTreeNode,
} from "../types";

const BASE = "/api";

async function fetchJson<T>(url: string): Promise<T> {
  const res = await fetch(`${BASE}${url}`);
  if (!res.ok) {
    throw new Error(`API error ${res.status}: ${res.statusText}`);
  }
  return res.json();
}

async function fetchText(url: string): Promise<string> {
  const res = await fetch(`${BASE}${url}`);
  if (!res.ok) {
    throw new Error(`API error ${res.status}: ${res.statusText}`);
  }
  return res.text();
}

/** Generic hook for fetching data from an API endpoint. */
export function useApi<T>(url: string) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchJson<T>(url);
      setData(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }, [url]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { data, loading, error, refresh };
}

/** Fetch project summary. */
export function useProjectSummary() {
  return useApi<ProjectSummary>("/project/summary");
}

/** Fetch workflow steps with status. */
export function useWorkflow() {
  return useApi<WorkflowStep[]>("/workflow");
}

/** Fetch artifacts with optional filters. */
export function useArtifacts(department?: string, search?: string) {
  const params = new URLSearchParams();
  if (department) params.set("department", department);
  if (search) params.set("search", search);
  const qs = params.toString();
  return useApi<ArtifactEntry[]>(`/artifacts${qs ? `?${qs}` : ""}`);
}

/** Fetch artifact content by path. */
export function useArtifactContent(path: string | null) {
  const [data, setData] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!path) {
      setData(null);
      return;
    }
    setLoading(true);
    setError(null);
    fetchText(`/artifacts/content?path=${encodeURIComponent(path)}`)
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [path]);

  return { data, loading, error };
}

/** Fetch execution history. */
export function useHistory() {
  return useApi<HistoryData>("/history");
}

/** Fetch settings. */
export function useSettings() {
  return useApi<AppSettings>("/settings");
}

/** Fetch log file content. */
export function useLogs(type: "execution" | "errors", maxLines = 200) {
  const [data, setData] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const text = await fetchText(`/logs/${type}?max_lines=${maxLines}`);
      setData(text);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }, [type, maxLines]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { data, loading, error, refresh };
}

/** Fetch artifact tree. */
export function useArtifactTree() {
  return useApi<ArtifactTreeNode[]>("/artifacts/tree");
}
