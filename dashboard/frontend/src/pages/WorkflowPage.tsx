/** Workflow page — visualises every department as a node with status. */

import { useWorkflow } from "../hooks/useApi";
import NodeFlow from "../components/NodeFlow";

export default function WorkflowPage() {
  const { data: steps, loading, error } = useWorkflow();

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

  if (!steps || steps.length === 0) {
    return (
      <div className="text-center py-20 text-gray-500">
        <p className="text-4xl mb-4">🔄</p>
        <p className="text-lg">No workflow data.</p>
        <p className="text-sm mt-2">Run the pipeline to populate the workflow.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Workflow</h2>
        <p className="text-gray-500 mt-1">
          SDLC pipeline — {steps.filter((s) => s.status === "completed").length}/
          {steps.length} completed
        </p>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-4 text-xs text-gray-600">
        <span className="flex items-center gap-1">
          <span className="w-3 h-3 rounded-full bg-green-500" /> Completed
        </span>
        <span className="flex items-center gap-1">
          <span className="w-3 h-3 rounded-full bg-blue-500 animate-pulse" /> Running
        </span>
        <span className="flex items-center gap-1">
          <span className="w-3 h-3 rounded-full bg-red-500" /> Failed
        </span>
        <span className="flex items-center gap-1">
          <span className="w-3 h-3 rounded-full bg-gray-300" /> Pending
        </span>
      </div>

      {/* Flow visualization */}
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
        <NodeFlow steps={steps} />
      </div>
    </div>
  );
}
