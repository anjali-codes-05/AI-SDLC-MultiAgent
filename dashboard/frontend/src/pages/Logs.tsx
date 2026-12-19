/** Logs page — view execution.log and errors.log. */

import { useState } from "react";
import { useLogs } from "../hooks/useApi";
import StatusBadge from "../components/StatusBadge";

export default function Logs() {
  const [tab, setTab] = useState<"execution" | "errors">("execution");
  const [maxLines, setMaxLines] = useState(200);
  const { data, loading, error, refresh } = useLogs(tab, maxLines);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Logs</h2>
        <p className="text-gray-500 mt-1">Structured log output from the pipeline</p>
      </div>

      {/* Controls */}
      <div className="flex flex-wrap items-center gap-3">
        <button
          onClick={() => setTab("execution")}
          className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
            tab === "execution"
              ? "bg-indigo-600 text-white"
              : "bg-gray-100 text-gray-700 hover:bg-gray-200"
          }`}
        >
          execution.log
        </button>
        <button
          onClick={() => setTab("errors")}
          className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
            tab === "errors"
              ? "bg-indigo-600 text-white"
              : "bg-gray-100 text-gray-700 hover:bg-gray-200"
          }`}
        >
          errors.log
        </button>

        <select
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm bg-white ml-auto"
          value={maxLines}
          onChange={(e) => setMaxLines(Number(e.target.value))}
        >
          <option value={50}>50 lines</option>
          <option value={200}>200 lines</option>
          <option value={500}>500 lines</option>
          <option value={1000}>1000 lines</option>
        </select>

        <button
          onClick={refresh}
          className="px-3 py-2 text-sm text-gray-600 hover:text-gray-900 bg-gray-100 rounded-lg hover:bg-gray-200"
        >
          Refresh
        </button>
      </div>

      {/* Log content */}
      <div className="bg-gray-900 rounded-xl border border-gray-700 shadow-sm overflow-hidden">
        <div className="px-4 py-2 border-b border-gray-700 bg-gray-800 text-xs text-gray-400 flex items-center gap-2">
          <StatusBadge status={tab === "errors" ? "error" : "info"} label={tab} />
          <span className="ml-auto">
            {loading ? "Loading..." : `${(data ?? "").split("\n").length} lines`}
          </span>
        </div>
        <pre className="p-4 text-sm font-mono text-green-300 overflow-auto max-h-[600px] leading-relaxed whitespace-pre-wrap">
          {loading
            ? "Loading..."
            : error
              ? `Error: ${error}`
              : data || "(empty)"}
        </pre>
      </div>
    </div>
  );
}
