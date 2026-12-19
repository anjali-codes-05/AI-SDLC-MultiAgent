/** Artifacts page — browse, search, preview, and download artifacts. */

import { useState } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useArtifacts, useArtifactContent } from "../hooks/useApi";

const deptOptions = [
  { value: "", label: "All departments" },
  { value: "planner", label: "Planner" },
  { value: "product", label: "Product" },
  { value: "architecture", label: "Architecture" },
  { value: "engineering", label: "Engineering" },
  { value: "quality", label: "Quality" },
  { value: "delivery", label: "Delivery" },
];

export default function Artifacts() {
  const [department, setDepartment] = useState("");
  const [search, setSearch] = useState("");
  const [selectedPath, setSelectedPath] = useState<string | null>(null);

  const { data: artifacts, loading, error } = useArtifacts(department, search);
  const { data: content, loading: contentLoading } = useArtifactContent(selectedPath);

  const selectedArtifact = artifacts?.find((a) => a.relative_path === selectedPath);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900">Artifacts</h2>
        <p className="text-gray-500 mt-1">Browse generated files</p>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        <select
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm bg-white"
          value={department}
          onChange={(e) => setDepartment(e.target.value)}
        >
          {deptOptions.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        <input
          type="text"
          placeholder="Search artifacts..."
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm flex-1 min-w-[200px]"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {/* Content area */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* File list */}
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-100 bg-gray-50 text-sm font-medium text-gray-700">
            Files ({artifacts?.length ?? 0})
          </div>
          {loading ? (
            <div className="p-8 text-center text-gray-400">Loading...</div>
          ) : error ? (
            <div className="p-4 text-red-600">{error}</div>
          ) : !artifacts || artifacts.length === 0 ? (
            <div className="p-8 text-center text-gray-400">No artifacts found.</div>
          ) : (
            <ul className="divide-y divide-gray-100 max-h-[500px] overflow-y-auto">
              {artifacts.map((a) => (
                <li key={a.relative_path}>
                  <button
                    onClick={() => setSelectedPath(a.relative_path)}
                    className={`w-full text-left px-4 py-3 text-sm hover:bg-gray-50 transition-colors ${
                      selectedPath === a.relative_path ? "bg-indigo-50 border-l-2 border-indigo-500" : ""
                    }`}
                  >
                    <div className="font-medium text-gray-900 truncate">
                      {a.logical_name || a.relative_path}
                    </div>
                    <div className="text-xs text-gray-500 mt-0.5 flex gap-3">
                      <span>{a.department}</span>
                      <span>{fmtSize(a.size_bytes)}</span>
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Preview pane */}
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-100 bg-gray-50 text-sm font-medium text-gray-700 flex items-center justify-between">
            <span>Preview</span>
            {selectedPath && (
              <a
                href={`/api/artifacts/download?path=${encodeURIComponent(selectedPath)}`}
                download
                className="text-indigo-600 hover:text-indigo-800 text-xs font-medium"
              >
                Download
              </a>
            )}
          </div>
          <div className="p-4 max-h-[500px] overflow-y-auto">
            {!selectedPath ? (
              <div className="text-center py-12 text-gray-400">
                Select an artifact to preview
              </div>
            ) : contentLoading ? (
              <div className="text-center py-12 text-gray-400">Loading content...</div>
            ) : content ? (
              <div className="prose prose-sm max-w-none prose-headings:text-gray-900 prose-a:text-indigo-600">
                <Markdown remarkPlugins={[remarkGfm]}>{content}</Markdown>
              </div>
            ) : (
              <div className="text-center py-12 text-red-500">Failed to load content.</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function fmtSize(bytes: number): string {
  if (bytes < 1024) return `${bytes}B`;
  const kb = bytes / 1024;
  if (kb < 1024) return `${kb.toFixed(1)}KB`;
  return `${(kb / 1024).toFixed(1)}MB`;
}
