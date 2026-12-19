/** Projects page — displays current and past project sessions. */

import { useProjectSummary } from "../hooks/useApi";
import StatusBadge from "../components/StatusBadge";

function fmtTimestamp(ts: number): string {
  if (!ts) return "-";
  return new Date(ts * 1000).toLocaleString();
}

export default function Projects() {
  const { data: summary, loading, error } = useProjectSummary();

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
        {error}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Projects</h2>
        <p className="text-gray-500 mt-1">Current pipeline session</p>
      </div>

      {!summary || !summary.has_session ? (
        <div className="text-center py-20 text-gray-500">
          <p className="text-4xl mb-4">📋</p>
          <p className="text-lg">No projects yet.</p>
          <p className="text-sm mt-2">
            Run <code className="bg-gray-100 px-2 py-0.5 rounded">python main.py run</code> to start a project.
          </p>
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-left">
              <tr>
                <th className="px-4 py-3 font-medium text-gray-600">Project</th>
                <th className="px-4 py-3 font-medium text-gray-600">Idea</th>
                <th className="px-4 py-3 font-medium text-gray-600">Status</th>
                <th className="px-4 py-3 font-medium text-gray-600">Steps</th>
                <th className="px-4 py-3 font-medium text-gray-600">Artifacts</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              <tr className="hover:bg-gray-50 transition-colors">
                <td className="px-4 py-3 font-medium">
                  {summary.project_name || "Unnamed"}
                </td>
                <td className="px-4 py-3 text-gray-600 max-w-xs truncate">
                  {summary.project_idea || "-"}
                </td>
                <td className="px-4 py-3">
                  <StatusBadge
                    status={
                      summary.status === "failed"
                        ? "failed"
                        : summary.status === "completed" || summary.status === "delivery"
                          ? "completed"
                          : "running"
                    }
                    label={summary.status}
                  />
                </td>
                <td className="px-4 py-3">
                  {summary.steps_passed}/{summary.steps_total}
                </td>
                <td className="px-4 py-3">{summary.artifacts_count}</td>
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
