/** Execution History page — timeline of department runs. */

import { useHistory } from "../hooks/useApi";
import StatusBadge from "../components/StatusBadge";

function fmtDuration(ms: number): string {
  if (ms < 1000) return `${ms.toFixed(0)}ms`;
  const s = ms / 1000;
  if (s < 60) return `${s.toFixed(1)}s`;
  return `${Math.floor(s / 60)}m ${Math.floor(s % 60)}s`;
}

function fmtTimestamp(ts: number): string {
  if (!ts) return "-";
  return new Date(ts * 1000).toLocaleString();
}

export default function History() {
  const { data, loading, error } = useHistory();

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

  const records = data?.records ?? [];
  const summary = data?.summary;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Execution History</h2>
        <p className="text-gray-500 mt-1">Timeline of department executions</p>
      </div>

      {/* Summary cards */}
      {summary && summary.total > 0 && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <SummaryCard label="Total Steps" value={String(summary.total)} />
          <SummaryCard label="Passed" value={String(summary.passed)} color="text-green-600" />
          <SummaryCard label="Failed" value={String(summary.failed)} color="text-red-600" />
          <SummaryCard label="Total Duration" value={fmtDuration(summary.total_duration_ms)} />
        </div>
      )}

      {/* Timeline */}
      {records.length === 0 ? (
        <div className="text-center py-20 text-gray-500">
          <p className="text-4xl mb-4">⏱</p>
          <p className="text-lg">No execution history.</p>
          <p className="text-sm mt-2">Run the pipeline to see history.</p>
        </div>
      ) : (
        <div className="relative">
          {/* Timeline line */}
          <div className="absolute left-6 top-0 bottom-0 w-0.5 bg-gray-200" />

          <div className="space-y-4">
            {records.map((rec, idx) => (
              <div key={idx} className="relative pl-14">
                {/* Dot */}
                <div
                  className={`absolute left-4 top-4 w-4 h-4 rounded-full border-2 border-white ${
                    rec.success ? "bg-green-500" : "bg-red-500"
                  }`}
                />

                {/* Card */}
                <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-4">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="font-semibold text-gray-900 capitalize">
                      {rec.department}
                    </h3>
                    <StatusBadge
                      status={rec.success ? "completed" : "failed"}
                      label={rec.success ? "Success" : "Failed"}
                    />
                  </div>
                  <div className="grid grid-cols-3 gap-4 text-xs text-gray-500">
                    <div>
                      <span className="block font-medium text-gray-700">Duration</span>
                      {fmtDuration(rec.duration_ms)}
                    </div>
                    <div>
                      <span className="block font-medium text-gray-700">Start</span>
                      {fmtTimestamp(rec.start_time)}
                    </div>
                    <div>
                      <span className="block font-medium text-gray-700">Finish</span>
                      {fmtTimestamp(rec.finish_time)}
                    </div>
                  </div>
                  {rec.failure_reason && (
                    <div className="mt-2 text-xs text-red-600 bg-red-50 rounded px-2 py-1">
                      {rec.failure_reason}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function SummaryCard({
  label,
  value,
  color,
}: {
  label: string;
  value: string;
  color?: string;
}) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
      <p className="text-xs text-gray-500 uppercase tracking-wide">{label}</p>
      <p className={`text-2xl font-bold mt-1 ${color || "text-gray-900"}`}>{value}</p>
    </div>
  );
}
