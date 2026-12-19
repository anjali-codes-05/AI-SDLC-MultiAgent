/** Represents an artifact file discovered by the backend registry. */
export interface ArtifactEntry {
  relative_path: string;
  absolute_path: string;
  size_bytes: number;
  department: string;
  logical_name: string;
}

/** A single execution record from the pipeline. */
export interface HistoryRecord {
  department: string;
  start_time: number;
  finish_time: number;
  duration_ms: number;
  success: boolean;
  failure_reason: string;
}

/** Execution history payload from the backend. */
export interface HistoryData {
  records: HistoryRecord[];
  summary: {
    total: number;
    passed: number;
    failed: number;
    total_duration_ms: number;
  };
}

/** Summary of the current project. */
export interface ProjectSummary {
  project_name: string;
  project_idea: string;
  status: string;
  completion_pct: number;
  artifacts_count: number;
  steps_passed: number;
  steps_total: number;
  total_duration_ms: number;
  last_step: string;
  has_session: boolean;
}

/** A step in the workflow with its runtime status. */
export interface WorkflowStep {
  order: number;
  name: string;
  owner: string;
  produces: string;
  status: "pending" | "running" | "completed" | "failed";
}

/** Application settings. */
export interface AppSettings {
  model_name: string;
  approval_required: boolean;
  max_retries: number;
  continue_on_error: boolean;
  history_enabled: boolean;
  openrouter_base_url: string;
}

/** Node in the artifact directory tree. */
export interface ArtifactTreeNode {
  name: string;
  type: "directory";
  children: ArtifactTreeNode[];
  files: { name: string; path: string; size_bytes: number; logical_name: string }[];
}
