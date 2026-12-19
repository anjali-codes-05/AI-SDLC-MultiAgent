/** Workflow node flow visualisation — renders departments as vertical nodes. */

import type { WorkflowStep } from "../types";
import StatusBadge from "./StatusBadge";

interface NodeFlowProps {
  steps: WorkflowStep[];
}

function mapStatus(s: string) {
  if (s === "completed") return "completed";
  if (s === "running") return "running";
  if (s === "failed") return "failed";
  return "pending";
}

export default function NodeFlow({ steps }: NodeFlowProps) {
  const nodeColors: Record<string, string> = {
    completed: "border-green-500 bg-green-50",
    running: "border-blue-500 bg-blue-50",
    failed: "border-red-500 bg-red-50",
    pending: "border-gray-300 bg-white",
  };

  return (
    <div className="flex flex-col items-center py-6">
      {steps.map((step, idx) => (
        <div key={step.owner} className="flex flex-col items-center">
          {/* Node */}
          <div
            className={`w-64 p-4 rounded-xl border-2 shadow-sm transition-colors ${
              nodeColors[step.status] || nodeColors.pending
            }`}
          >
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs text-gray-400 font-mono">#{step.order}</span>
              <StatusBadge status={mapStatus(step.status)} />
            </div>
            <h3 className="font-semibold text-gray-900">{step.name}</h3>
            <p className="text-xs text-gray-500 mt-0.5">
              {step.owner} &rarr; {step.produces}
            </p>
          </div>

          {/* Arrow connector */}
          {idx < steps.length - 1 && (
            <div className="flex flex-col items-center py-1">
              <svg
                className={`w-6 h-6 ${
                  steps[idx + 1].status === "pending" && step.status !== "completed"
                    ? "text-gray-300"
                    : "text-indigo-500"
                }`}
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M19 14l-7 7m0 0l-7-7m7 7V3" />
              </svg>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
