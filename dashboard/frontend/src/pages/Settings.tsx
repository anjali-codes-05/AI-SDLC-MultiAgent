/** Settings page — view current configuration. */

import { useSettings } from "../hooks/useApi";

export default function Settings() {
  const { data, loading, error } = useSettings();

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

  if (!data) {
    return (
      <div className="text-center py-20 text-gray-500">
        <p className="text-4xl mb-4">⚙</p>
        <p className="text-lg">Settings unavailable.</p>
        <p className="text-sm mt-2">Ensure configuration is set up.</p>
      </div>
    );
  }

  const fields: [string, string | boolean | number][] = [
    ["Model Name", data.model_name],
    ["Base URL", data.openrouter_base_url],
    ["Approval Required", data.approval_required],
    ["Max Retries", data.max_retries],
    ["Continue on Error", data.continue_on_error],
    ["History Enabled", data.history_enabled],
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Settings</h2>
        <p className="text-gray-500 mt-1">Current pipeline configuration</p>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-gray-100 bg-gray-50 text-sm font-medium text-gray-700">
          Configuration
        </div>
        <dl className="divide-y divide-gray-100">
          {fields.map(([label, value]) => (
            <div key={label} className="px-4 py-3 sm:grid sm:grid-cols-3 sm:gap-4">
              <dt className="text-sm font-medium text-gray-700">{label}</dt>
              <dd className="mt-1 sm:mt-0 sm:col-span-2 text-sm text-gray-900">
                {typeof value === "boolean" ? (
                  <span
                    className={`inline-flex items-center gap-1.5 ${
                      value ? "text-green-600" : "text-gray-400"
                    }`}
                  >
                    <span
                      className={`w-2 h-2 rounded-full ${
                        value ? "bg-green-500" : "bg-gray-300"
                      }`}
                    />
                    {value ? "Enabled" : "Disabled"}
                  </span>
                ) : (
                  value
                )}
              </dd>
            </div>
          ))}
        </dl>
      </div>

      <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 text-sm text-yellow-800">
        <strong>Note:</strong> Settings are read-only from the dashboard.
        Modify <code className="bg-yellow-100 px-1 rounded">.env</code> or{" "}
        <code className="bg-yellow-100 px-1 rounded">config/settings.yaml</code> to change configuration.
      </div>
    </div>
  );
}
