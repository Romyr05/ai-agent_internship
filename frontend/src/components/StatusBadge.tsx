import { Badge } from "@/components/ui/badge"
import { STATUS_LABELS, type JobStatus } from "@/lib/types"

const STATUS_STYLES: Record<JobStatus, string> = {
  pending: "bg-amber-100 text-amber-800",
  approved: "bg-green-100 text-green-800",
  rejected: "bg-red-100 text-red-800",
  posted: "bg-blue-100 text-blue-800",
  failed: "bg-red-200 text-red-900",
  expired: "bg-gray-200 text-gray-600",
  superseded: "bg-gray-100 text-gray-500",
}

export function StatusBadge({ status }: { status: JobStatus }) {
  return <Badge className={STATUS_STYLES[status]}>{STATUS_LABELS[status]}</Badge>
}
