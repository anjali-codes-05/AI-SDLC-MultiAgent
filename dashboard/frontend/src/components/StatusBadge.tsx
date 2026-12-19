/** Reusable status badge with colour-coding. */

interface StatusBadgeProps {
  status: "completed" | "running" | "failed" | "pending" | "success" | "error" | "warning" | "info";
  label?: string;
}

const styles: Record<string, string> = {
  completed: "bg-green-100 text-green-800",
  success: "bg-green-100 text-green-800",
  running: "bg-blue-100 text-blue-800",
  pending: "bg-gray-100 text-gray-600",
  failed: "bg-red-100 text-red-800",
  error: "bg-red-100 text-red-800",
  warning: "bg-yellow-100 text-yellow-800",
  info: "bg-cyan-100 text-cyan-800",
};

export default function StatusBadge({ status, label }: StatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium ${
        styles[status] || styles.pending
      }`}
    >
      <span
        className={`w-1.5 h-1.5 rounded-full ${
          status === "completed" || status === "success"
            ? "bg-green-500"
            : status === "running"
              ? "bg-blue-500 animate-pulse"
              : status === "failed" || status === "error"
                ? "bg-red-500"
                : "bg-gray-400"
        }`}
      />
      {label || status}
    </span>
  );
}
