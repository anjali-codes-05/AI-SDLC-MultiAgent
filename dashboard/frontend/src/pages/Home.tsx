/** Home page — project summary dashboard. */

import { useProjectSummary, useWorkflow } from "../hooks/useApi";
import StatusBadge from "../components/StatusBadge";
import NodeFlow from "../components/NodeFlow";

function fmtDuration(ms: number): string {
  if (ms < 1000) return `${ms.toFixed(0)}ms`;
  const s = ms / 1000;
  if (s < 60) return `${s.toFixed(1)}s`;
  return `${Math.floor(s / 60)}m ${Math.floor(s % 60)}s`;
}

export default function Home() {
  const { data: summary, loading, error } = useProjectSummary();
  const { data: steps } = useWorkflow();

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-gray-400">
        Loading...
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-red-600 bg-red-50 border border-red-200 rounded-lg p-4">
        Failed to load project summary: {error}
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="text-center py-20 text-gray-500">
        <p className="text-4xl mb-4">🏗</p>
        <p className="text-lg">No project data yet.</p>
        <p className="text-sm mt-2">Run the pipeline first: <code className="bg-gray-100 px-2 py-0.5 rounded">python main.py run</code></p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Project Dashboard</h2>
        <p className="text-gray-500 mt-1">
          {summary.project_name || "Unnamed project"}
        </p>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Current Stage" value={summary.status} />
        <StatCard
          label="Completion"
          value={`${summary.completion_pct}%`}
        />
        <StatCard
          label="Artifacts"
          value={String(summary.artifacts_count)}
        />
        <StatCard
          label="Execution Time"
          value={fmtDuration(summary.total_duration_ms)}
        />
      </div>

      {/* Progress bar */}
      <div>
        <div className="flex justify-between text-sm text-gray-600 mb-1">
          <span>Progress</span>
          <span>
            {summary.steps_passed}/{summary.steps_total} steps
          </span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-2.5">
          <div
            className="bg-indigo-600 h-2.5 rounded-full transition-all duration-500"
            style={{ width: `${Math.min(summary.completion_pct, 100)}%` }}
          />
        </div>
      </div>

      {/* Last step info */}
      {summary.last_step && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-sm text-blue-800">
          Last completed step: <strong>{summary.last_step}</strong>
        </div>
      )}

      {/* Workflow mini view */}
      {steps && steps.length > 0 && (
        <div>
          <h3 className="text-lg font-semibold text-gray-800 mb-3">
            Workflow Overview
          </h3>
          <NodeFlow steps={steps} />
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
      <p className="text-xs text-gray-500 uppercase tracking-wide">{label}</p>
      <p className="text-2xl font-bold text-gray-900 mt-1 capitalize">{value}</p>
    </div>
  );
}
